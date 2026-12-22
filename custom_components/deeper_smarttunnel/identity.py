"""Private physical binding and persistent alias quarantine, without telemetry.

No raw identifier leaves the client. Hashes are linkable local identifiers, not
anonymous data. This registry never authorizes a writer: cross-HA arbitration is
unverified. Existing per-entry journals/cooldowns are preserved, never merged.
"""

import asyncio
import copy
import hashlib
import re
from datetime import timedelta

from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .errors import ApiError, HistoryError, UnknownResponse
from .history import _verified_save, safe_load
from .reinitialize import settled_save
from .response import check_business_error

HASH = re.compile(r"^[a-f0-9]{64}$")
ENTRY = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
FIELD = "physical_binding_v1"


def identity_digest(first, second):
    for data in (first, second):
        check_business_error(data)
        if not isinstance(data, dict) or len(data) > 32:
            raise UnknownResponse()
        allowed = (
            {"deviceId"}
            if data is first
            else {"deviceId", "SN", "cpuCount", "cpuModel", "totalMem", "tempInCelsius"}
        )
        if data.keys() - allowed:
            raise UnknownResponse()
        value = data.get("deviceId")
        if not isinstance(value, str):
            raise UnknownResponse()
        try:
            encoded = value.encode()
        except UnicodeError:
            raise UnknownResponse() from None
        if not 1 <= len(encoded) <= 256 or any(
            ord(c) < 33 or ord(c) == 127 for c in value
        ):
            raise UnknownResponse()
    if first["deviceId"] != second["deviceId"]:
        raise UnknownResponse()
    return hashlib.sha256(
        (DOMAIN + ":physical-identity:v1\0" + first["deviceId"]).encode()
    ).hexdigest()


def registry(hass):
    return hass.data.setdefault(DOMAIN, {}).setdefault(
        "identity_registry", Registry(hass)
    )


class Registry:
    def __init__(self, hass):
        self.hass = hass
        self.lock = asyncio.Lock()
        self.store = Store(hass, 1, f"{DOMAIN}.physical_bindings", private=True)
        self.loaded = False
        self.fault = False
        self.bindings = {}
        self.query_jobs = {}
        self.query_ready = {}
        self.reservations = {}

    async def _load(self):
        if self.loaded:
            return
        self.loaded = True
        try:
            data = await safe_load(self.hass, self.store)
            if data is None:
                return
            if (
                not isinstance(data, dict)
                or set(data) != {"bindings"}
                or not isinstance(data["bindings"], dict)
                or len(data["bindings"]) > 1000
            ):
                raise ValueError
            for entry_id, row in data["bindings"].items():
                if (
                    not ENTRY.fullmatch(entry_id)
                    or not isinstance(row, dict)
                    or set(row) != {"digest", "claims", "quarantine"}
                    or not isinstance(row["digest"], str)
                    or not HASH.fullmatch(row["digest"])
                    or not isinstance(row["claims"], list)
                    or not 1 <= len(row["claims"]) <= 8
                    or len(set(row["claims"])) != len(row["claims"])
                    or any(
                        not isinstance(v, str) or not HASH.fullmatch(v)
                        for v in row["claims"]
                    )
                    or row["digest"] not in row["claims"]
                    or (
                        len(row["claims"]) > 1
                        and row["quarantine"] != "identity_changed"
                    )
                    or (
                        len(row["claims"]) == 1
                        and row["quarantine"] == "identity_changed"
                    )
                    or row["quarantine"]
                    not in {None, "identity_changed", "legacy_unbound"}
                ):
                    raise ValueError
            self.bindings = data["bindings"]
        except asyncio.CancelledError:
            self.loaded = False
            raise
        except (OSError, HistoryError, ValueError, TypeError):
            self.fault = True

    async def _save(self):
        try:
            await settled_save(
                _verified_save(
                    self.store,
                    copy.deepcopy({"bindings": self.bindings}),
                    "Identity storage verification failed",
                )
            )
        except asyncio.CancelledError:
            self.fault = True
            raise
        except (OSError, HistoryError, ValueError):
            self.fault = True

    def duplicates(self, entry_id, digest):
        known = {key for key, row in self.bindings.items() if digest in row["claims"]}
        known.update(
            e.entry_id
            for e in self.hass.config_entries.async_entries(DOMAIN)
            if e.data.get(FIELD) == digest
        )
        return bool(known - {entry_id})

    async def check_flow(self, entry, digest, flow_id):
        """Reserve simultaneous flows without network or yielding during decision."""
        async with self.lock:
            await self._load()
            if self.fault or not isinstance(digest, str) or not HASH.fullmatch(digest):
                return "unknown"  # read-only setup remains possible
            active = {
                f["flow_id"] for f in self.hass.config_entries.flow.async_progress()
            }
            self.reservations = {
                k: v for k, v in self.reservations.items() if k in active
            }
            entry_id = entry.entry_id if entry else ""
            previous = self.bindings.get(entry_id)
            if previous and (previous["digest"] != digest or previous["quarantine"]):
                return "identity_changed"
            if entry and entry.data.get(FIELD) and entry.data[FIELD] != digest:
                return "identity_changed"
            if entry and previous is None and not entry.data.get(FIELD):
                # An optional observation at the proposed origin alone cannot
                # prove an existing entry's old physical owner. Same-origin
                # credential recovery is read-only; URL changes need a binding.
                return "unknown"
            if self.duplicates(entry_id, digest) or any(
                v == digest for k, v in self.reservations.items() if k != flow_id
            ):
                return "duplicate"
            self.reservations[flow_id] = digest
            return "verified"

    async def observe(self, entry, digest):
        async with self.lock:
            await self._load()
            if self.fault:
                return "storage_error"
            if not isinstance(digest, str) or not HASH.fullmatch(digest):
                return "unknown"
            previous = self.bindings.get(entry.entry_id)
            if previous:
                if previous["digest"] != digest:
                    previous["quarantine"] = "identity_changed"
                    if digest not in previous["claims"]:
                        if len(previous["claims"]) >= 8:
                            self.fault = True
                            return "storage_error"
                        previous["claims"].append(digest)
                    await self._save()
            else:
                if len(self.bindings) >= 1000:
                    self.fault = True
                    return "storage_error"
                # A nonempty/corrupt journal predates the identity binding. Never
                # guess its physical owner or reset it to establish eligibility.
                try:
                    legacy = await safe_load(
                        self.hass,
                        Store(
                            self.hass,
                            1,
                            f"{DOMAIN}.{entry.entry_id}.reinitialize",
                            private=True,
                        ),
                    )
                    known_empty = (
                        isinstance(legacy, dict)
                        and set(legacy) == {"enabled", "records"}
                        and type(legacy["enabled"]) is bool
                        and isinstance(legacy["records"], list)
                        and legacy["records"] == []
                    )
                    unbound = legacy is not None and not known_empty
                except (OSError, HistoryError, ValueError):
                    unbound = True
                stored = entry.data.get(FIELD)
                if stored is not None and (
                    not isinstance(stored, str) or not HASH.fullmatch(stored)
                ):
                    self.fault = True
                    return "storage_error"
                self.bindings[entry.entry_id] = {
                    "digest": stored or digest,
                    "claims": list(dict.fromkeys([stored or digest, digest])),
                    "quarantine": "identity_changed"
                    if stored and stored != digest
                    else "legacy_unbound"
                    if unbound
                    else None,
                }
                await self._save()
            return self.status(entry.entry_id, digest)

    def status(self, entry_id, digest):
        if self.fault:
            return "storage_error"
        binding = self.bindings.get(entry_id)
        if binding and binding["quarantine"]:
            return binding["quarantine"]
        if not binding or binding["digest"] != digest:
            return "unknown"
        if self.duplicates(entry_id, digest):
            return "duplicate"
        return "verified"


class Identity:
    def __init__(self, hass, entry, client):
        self.hass, self.entry, self.client = hass, entry, client
        self.registry = registry(hass)
        self.digest = None
        self.observation = "unknown"
        self.last_success = None
        self.available = False
        self.closed = False

    async def refresh(self, *, under_lock=False):
        if self.closed:
            return
        self.available = False
        try:
            digest = await (
                self.client._identify_under_lock()
                if under_lock
                else self.client.identify()
            )
            self.observation = await self.registry.observe(self.entry, digest)
            if self.observation not in {"unknown", "storage_error"}:
                self.digest = digest
                self.last_success = dt_util.utcnow()
                self.available = True
        except ApiError:
            self.observation = "unavailable"

    def view(self):
        stale = (
            not self.available
            or self.last_success is None
            or dt_util.utcnow() - self.last_success > timedelta(minutes=10)
        )
        status = self.observation
        if self.available:
            status = self.registry.status(self.entry.entry_id, self.digest)
        return {
            "status": status,
            "stale": stale,
            "last_verified": self.last_success.isoformat()
            if self.last_success
            else None,
            "write_blocked": "identity_"
            + (
                "closed"
                if self.closed
                else "stale"
                if stale
                else "one_controller_unverified"
                if status == "verified"
                else status
            ),
        }

    def journal_bound(self):
        return self.registry.status(self.entry.entry_id, self.digest) == "verified"

    async def close(self):
        # Persistent bindings deliberately survive unload/removal/restart. No
        # network request waits on registry lock; cannot free another alias writer.
        self.closed = True
        self.available = False

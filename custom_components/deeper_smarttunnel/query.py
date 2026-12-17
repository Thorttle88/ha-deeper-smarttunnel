"""Bounded native lookup observations, not packet routes or repair instructions."""

import asyncio
import copy
import hashlib
import json
from dataclasses import asdict, dataclass
from ipaddress import ip_address
from time import monotonic
from uuid import uuid4

from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from .errors import ApiError, AuthenticationError, UnknownResponse
from .inspector import resources
from .inventory import Category, firmware_version, record_key
from .models import normalize_domain
from .operational import DpnMode, TunnelInfo
from .response import check_business_error

QUERY_PATHS = {
    "domain": "/api/smartRoute/getRoutingRecord/domain",
    "ip": "/api/smartRoute/getRoutingRecord/ip",
}
MAX_BATCH = 20
QUERY_INTERVAL = 1.0
AUDIT_TIMEOUT = 180
REPORT_TTL = 600


class AuditError(ValueError):
    def __init__(self, reason):
        self.category = "audit_" + reason
        super().__init__(self.category)


def query_resource(value):
    rows, errors = resources(value)
    if errors or len(rows) != 1:
        raise AuditError("invalid")
    row = rows[0]
    if row["kind"] == "ip" and ip_address(row["resource"]).version != 4:
        raise AuditError("ipv6_unverified")
    return row["kind"], row["resource"]


@dataclass(frozen=True)
class QueryObservation:
    resource: str
    kind: str
    tunnel: str
    user: bool
    blocked: bool
    observed_at: str


def parse_query(data, kind, value):
    check_business_error(data)
    if not isinstance(data, dict) or set(data) != {
        "domain",
        "ip",
        "tunnelCode",
        "user",
        "blocked",
    }:
        raise UnknownResponse()
    if type(data["user"]) is not bool or type(data["blocked"]) is not bool:
        raise UnknownResponse()
    other = "ip" if kind == "domain" else "domain"
    if data[other] is not None or not isinstance(data[kind], str):
        raise UnknownResponse()
    try:
        echo = (
            normalize_domain(data[kind])
            if kind == "domain"
            else str(ip_address(data[kind]))
        )
        if echo != value:
            raise ValueError
        tunnel = data["tunnelCode"]
        if (
            not isinstance(tunnel, str)
            or not 1 <= len(tunnel) <= 32
            or not all(c.isascii() and (c.isalnum() or c in "_-") for c in tunnel)
        ):
            raise ValueError
    except (ValueError, TypeError):
        raise UnknownResponse() from None
    return QueryObservation(
        value, kind, tunnel, data["user"], data["blocked"], dt_util.utcnow().isoformat()
    )


def query_meaning(observation, tunnels):
    if observation.tunnel == "ZZ" and not observation.user and not observation.blocked:
        return "routing_not_found"
    if (
        observation.tunnel not in {"ZZ", "LL"}
        and observation.tunnel in tunnels
        and not observation.blocked
    ):
        return "reported_lookup"
    return "query_unverified"


def evidence(snapshot, kind, value, observation=None):
    categories = (
        (Category.SMART_DOMAIN, Category.DIRECT_DOMAIN)
        if kind == "domain"
        else (Category.SMART_IP, Category.DIRECT_IP)
    )
    exact = [
        {"category": c.value, **asdict(r)}
        for c in categories
        for r in snapshot.section(c).records
        if record_key(r) == value
    ]
    expected = next((r.get("tunnel") for r in exact if "tunnel" in r), None)
    comparable = (
        expected is not None
        and len(exact) == 1
        and all(snapshot.section(c).status == "available" for c in categories)
    )
    row = {
        "resource": value,
        "kind": kind,
        "exact": exact,
        "expected": expected,
        "state": "unchecked",
        "query": None,
        "meaning": None,
        "target_differs": False,
        "assignment_missing": False,
        "actual_route": "not_observed",
        "error": None,
    }
    if observation is not None:
        meaning = query_meaning(observation, snapshot.tunnels)
        row.update(query=asdict(observation), meaning=meaning, state="unknown")
        if (
            comparable
            and expected in snapshot.tunnels
            and meaning != "query_unverified"
        ):
            row["target_differs"] = expected != observation.tunnel
            row["assignment_missing"] = not observation.user
            row["state"] = (
                "mismatching"
                if row["target_differs"] or row["assignment_missing"]
                else "matching"
            )
    return row


def runtime_complete(snapshot):
    """Minimum fresh lookup context, never a firmware or connectivity approval.

    Optional geography and unset DPN targets are not write safety evidence.
    Missing active metrics remain unknown, not zero; known zero is valid context.
    """
    observations = (snapshot.dpn, snapshot.node_selection, snapshot.tunnel_details)
    if firmware_version(snapshot.firmware) is None or any(
        o.status != "available" or o.stale or not o.last_success for o in observations
    ):
        return False
    try:
        if any(dt_util.parse_datetime(o.last_success) is None for o in observations):
            return False
    except (TypeError, ValueError):
        return False
    if not isinstance(snapshot.dpn.value, DpnMode) or snapshot.dpn.value.mode not in {
        "smart",
        "full",
        "disabled",
    }:
        return False
    if snapshot.node_selection.value not in {"none", "random", "domain", "rr"}:
        return False
    details = snapshot.tunnel_details.value
    if not isinstance(details, tuple) or any(
        not isinstance(t, TunnelInfo) for t in details
    ):
        return False
    if len(details) != len(snapshot.tunnels) or {t.code for t in details} != set(
        snapshot.tunnels
    ):
        return False
    for tunnel in details:
        if type(tunnel.active_ips) is not int or tunnel.active_ips < 0:
            return False
        if {"active_ips", "active_ip"}.intersection(tunnel.unavailable_fields):
            return False
        if tunnel.active_ips > 0 and not tunnel.active_ip:
            return False
        if tunnel.active_ip is not None:
            if not isinstance(tunnel.active_ip, str):
                return False
            try:
                ip_address(tunnel.active_ip)
            except (ValueError, TypeError):
                return False
    return True


def context_verification(before, after):
    """Separate complete configuration equality from complete runtime evidence."""
    if not before["configuration_complete"] or not after["configuration_complete"]:
        return "incomplete"
    if before["fingerprint"] != after["fingerprint"]:
        return "configuration_changed"
    if not before["runtime_complete"] or not after["runtime_complete"]:
        return "runtime_context_incomplete"
    if before["runtime_fingerprint"] != after["runtime_fingerprint"]:
        return "runtime_context_changed"
    return "unchanged"


def snapshot_context(snapshot):
    configuration = {
        c.value: {
            "status": snapshot.section(c).status,
            "records": sorted(
                (asdict(r) for r in snapshot.section(c).records),
                key=lambda r: json.dumps(r, sort_keys=True),
            ),
        }
        for c in Category
    }
    dpn = asdict(snapshot.dpn.value) if snapshot.dpn.value is not None else None
    config = {
        "firmware": snapshot.firmware,
        "categories": configuration,
        "members": sorted(snapshot.tunnels),
        "dpn": dpn,
        "dpn_status": snapshot.dpn.status,
        "node_mode": snapshot.node_selection.value,
    }
    fingerprint = hashlib.sha256(
        json.dumps(config, sort_keys=True).encode()
    ).hexdigest()
    details = snapshot.tunnel_details
    return {
        "fingerprint": fingerprint,
        "runtime_fingerprint": hashlib.sha256(
            json.dumps(
                {
                    "dpn": {
                        "status": snapshot.dpn.status,
                        "stale": snapshot.dpn.stale,
                        "value": dpn,
                    },
                    "node_selection": {
                        "status": snapshot.node_selection.status,
                        "stale": snapshot.node_selection.stale,
                        "value": snapshot.node_selection.value,
                    },
                    "status": snapshot.tunnel_details.status,
                    "value": sorted(
                        (asdict(t) for t in (snapshot.tunnel_details.value or ())),
                        key=lambda t: t["code"],
                    ),
                    "stale": snapshot.tunnel_details.stale,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest(),
        "configuration_complete": all(
            snapshot.section(c).status == "available" for c in Category
        ),
        "runtime_complete": runtime_complete(snapshot),
        "firmware": snapshot.firmware,
        "category_counts": {
            c.value: len(snapshot.section(c).records)
            if snapshot.section(c).status == "available"
            else None
            for c in Category
        },
        "dpn": {"status": snapshot.dpn.status, "value": dpn},
        "tunnels": {
            "status": details.status,
            "members": list(snapshot.tunnels),
            "observations": [
                {
                    "code": t.code,
                    "active_count": t.active_ips,
                    "has_active_ip": bool(t.active_ip),
                    "country": t.country,
                }
                for t in (details.value or ())
            ],
        },
        "read_at": dt_util.utcnow().isoformat(),
    }


def selection(snapshot, text, category, tunnel):
    chosen = [Category(category)] if category != "all" else list(Category)
    eligible = {}
    counts = {}
    group_totals = {}
    for c in chosen:
        section = snapshot.section(c)
        counts[c.value] = (
            None
            if section.status != "available"
            else sum(
                not tunnel or getattr(r, "tunnel", None) == tunnel
                for r in section.records
            )
        )
        for r in section.records:
            if not tunnel or getattr(r, "tunnel", None) == tunnel:
                eligible[("domain" if "domain" in c.value else "ip", record_key(r))] = (
                    None
                )
    for c in chosen:
        for r in snapshot.section(c).records:
            if not tunnel or getattr(r, "tunnel", None) == tunnel:
                key = c.value + ":" + getattr(r, "tunnel", "direct")
                group_totals[key] = group_totals.get(key, 0) + 1
    if text:
        rows, errors = resources(text)
        if errors:
            raise AuditError("invalid")
        values = [query_resource(r["resource"]) for r in rows]
    else:
        values = list(eligible)[:MAX_BATCH]
    if not values:
        raise AuditError(
            "category_unavailable"
            if any(v is None for v in counts.values())
            else "empty"
        )
    if len(values) > MAX_BATCH:
        raise AuditError("limit")
    return values, {
        "category": category,
        "tunnel": tunnel,
        "eligible_resources": len(eligible)
        if all(v is not None for v in counts.values())
        else None,
        "category_totals": counts,
        "group_totals": group_totals,
        "selection": "explicit" if text else "first_bounded_sample",
        "exhaustive": set(values) == set(eligible)
        and all(v is not None for v in counts.values()),
    }


def summary(rows):
    result = {
        key: sum(r["state"] == key for r in rows)
        for key in ("matching", "mismatching", "unknown", "unchecked")
    }
    result.update(
        selected=len(rows),
        checked=len(rows) - result["unchecked"],
        errors=sum(bool(r["error"]) for r in rows),
        comparable=result["matching"] + result["mismatching"],
    )
    return result


def grouped(rows):
    result = {}
    for row in rows:
        for exact in row["exact"]:
            key = exact["category"] + ":" + exact.get("tunnel", "direct")
            result.setdefault(key, []).append(row)
    return {key: summary(value) for key, value in result.items()}


class AuditManager:
    """One in-memory explicit job per entry, never persisted or auto-resumed."""

    def __init__(self, hass, entry, coordinator):
        self.hass, self.entry, self.coordinator = hass, entry, coordinator
        self.lock = asyncio.Lock()
        self.task = None
        self.report = None
        self.closed = False
        self.owner = None
        self.expires = 0
        self.final_snapshot = None
        self.expiry_handle = None

    async def start(self, owner, text="", category="all", tunnel=""):
        async with self.lock:
            if self.closed or self.task is not None and not self.task.done():
                raise AuditError("busy")
            # Validate before scheduling; no query resources in logs/exceptions.
            snapshot = self.coordinator.data
            values, scope = await self.hass.async_add_executor_job(
                selection, snapshot, text, category, tunnel
            )
            if self.expiry_handle:
                self.expiry_handle.cancel()
            self.owner = owner
            initial_rows = await self.hass.async_add_executor_job(
                lambda: [evidence(snapshot, *v) for v in values]
            )
            self.report = {
                "id": uuid4().hex,
                "entry_id": self.entry.entry_id,
                "state": "preparing",
                "scope": scope,
                "rows": initial_rows,
                "before": None,
                "after": None,
                "started": dt_util.utcnow().isoformat(),
                "finished": None,
                "verification": "pending",
                "configuration_equal": None,
                "runtime_verified": False,
                "stale": True,
                "error": None,
            }
            self.expires = monotonic() + REPORT_TTL + AUDIT_TIMEOUT
            self.task = self.hass.async_create_background_task(
                self._run(values), "Deeper explicit query audit"
            )
            return self._view()

    def _view(self):
        result = copy.deepcopy(self.report)
        if result["stale"]:
            for row in result["rows"]:
                row["provisional_state"] = row["state"]
                if row["state"] != "unchecked":
                    row["state"] = "unknown"
        result["counts"] = summary(result["rows"])
        result["groups"] = grouped(result["rows"])
        return result

    async def _read(self):
        snapshot = await self.coordinator.client.read()
        self.coordinator.last_success = dt_util.utcnow()
        self.coordinator.async_set_updated_data(snapshot)
        return snapshot

    def _unverified(self):
        self.report["runtime_verified"] = False
        for row in self.report["rows"]:
            if row["state"] != "unchecked":
                row["state"] = "unknown"

    async def _run(self, values):
        try:
            async with asyncio.timeout(AUDIT_TIMEOUT):
                before = await self._read()
                values, scope = await self.hass.async_add_executor_job(
                    selection,
                    before,
                    "\n".join(v for _, v in values),
                    self.report["scope"]["category"],
                    self.report["scope"]["tunnel"],
                )
                # Selection is frozen; fresh scope denominators may differ.
                scope["selection"] = self.report["scope"]["selection"]
                initial_rows = await self.hass.async_add_executor_job(
                    lambda: [evidence(before, *v) for v in values]
                )
                self.report.update(
                    before=await self.hass.async_add_executor_job(
                        snapshot_context, before
                    ),
                    scope=scope,
                    rows=initial_rows,
                    state="running",
                )
                for index, (kind, resource) in enumerate(values):
                    try:
                        observation = await self.coordinator.client.query(resource)
                        self.report["rows"][
                            index
                        ] = await self.hass.async_add_executor_job(
                            evidence, before, kind, resource, observation
                        )
                    except AuthenticationError as err:
                        self.report["rows"][index].update(
                            state="unknown", error=err.category
                        )
                        raise
                    except ApiError as err:
                        self.report["rows"][index].update(
                            state="unknown", error=err.category
                        )
                    except Exception:
                        self.report["rows"][index].update(
                            state="unknown", error="internal_error"
                        )
                        raise
                self.report["state"] = "verifying"
                after = await self._read()
                self.final_snapshot = after
                self.report["after"] = await self.hass.async_add_executor_job(
                    snapshot_context, after
                )
                verification = context_verification(
                    self.report["before"], self.report["after"]
                )
                same = verification == "unchanged"
                self.report.update(
                    verification=verification,
                    stale=not same,
                    state="completed",
                    configuration_equal=self.report["before"]["fingerprint"]
                    == self.report["after"]["fingerprint"]
                    if self.report["before"]["configuration_complete"]
                    and self.report["after"]["configuration_complete"]
                    else None,
                    runtime_verified=same,
                )
                if not same:
                    self._unverified()
        except asyncio.CancelledError:
            self.report.update(state="cancelled", verification="incomplete", stale=True)
            self._unverified()
        except (ApiError, TimeoutError) as err:
            self.report.update(
                state="failed",
                verification="incomplete",
                stale=True,
                error=getattr(err, "category", "timeout"),
            )
            self._unverified()
            if isinstance(err, AuthenticationError):
                self.entry.async_start_reauth(self.hass)
            self.coordinator.async_set_update_error(UpdateFailed("Audit read failed"))
        except Exception:
            # Never include exception text/tracebacks or raw input in reports.
            self.report.update(
                state="failed",
                verification="incomplete",
                stale=True,
                runtime_verified=False,
                error="internal_error",
            )
            self._unverified()
        finally:
            self.report["finished"] = dt_util.utcnow().isoformat()
            self.expires = monotonic() + REPORT_TTL
            if not self.closed:
                self.expiry_handle = self.hass.loop.call_later(REPORT_TTL, self._expire)

    def _expire(self):
        if self.expiry_handle:
            self.expiry_handle.cancel()
        if self.lock.locked():
            self.expiry_handle = self.hass.loop.call_later(1, self._expire)
            return
        self.expiry_handle = None
        self.report = None
        self.final_snapshot = None
        self.owner = None

    def _validate(self, job_id, owner):
        if (
            self.report is None
            or self.report["id"] != job_id
            or self.owner != owner
            or monotonic() > self.expires
        ):
            raise AuditError("expired")

    async def status(self, job_id, owner):
        async with self.lock:
            self._validate(job_id, owner)
            if self.report["state"] == "completed":
                if not self.coordinator.last_update_success:
                    self.report["stale"] = True
                elif self.final_snapshot is not self.coordinator.data:
                    snapshot = self.coordinator.data
                    current = await self.hass.async_add_executor_job(
                        snapshot_context, snapshot
                    )
                    verification = context_verification(self.report["after"], current)
                    if verification != "unchanged":
                        self.report.update(stale=True, verification=verification)
                    # Remember exactly what was hashed, not a newer cache object.
                    self.final_snapshot = snapshot
                if self.report["stale"]:
                    self._unverified()
            return self._view()

    async def cancel(self, job_id, owner):
        async with self.lock:
            self._validate(job_id, owner)
            if self.task and not self.task.done():
                self.task.cancel()
                try:
                    await self.task
                except asyncio.CancelledError:
                    self.report.update(
                        state="cancelled", verification="incomplete", stale=True
                    )
                    self._unverified()
            return self._view()

    async def close(self):
        async with self.lock:
            self.closed = True
            if self.expiry_handle:
                self.expiry_handle.cancel()
            if self.task and not self.task.done():
                self.task.cancel()
                try:
                    await self.task
                except asyncio.CancelledError:
                    self.report.update(
                        state="cancelled", verification="incomplete", stale=True
                    )
                    self._unverified()
            self.report = None

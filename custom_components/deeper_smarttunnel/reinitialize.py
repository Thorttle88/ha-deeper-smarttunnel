"""One deliberately gated tunnel POST; durable intent and no replay."""

import asyncio
import copy
import hashlib
import json
import re
import time
from ipaddress import ip_address
from uuid import uuid4

from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .errors import ApiError, AuthenticationError, HistoryError, UnknownResponse
from .history import _verified_save, safe_load
from .models import code
from .operational import DpnMode, TunnelInfo
from .panel_data import country_names

# No owner firmware has passed the separately approved mutation acceptance yet.
# This is a release policy, not a UI/config-entry flag that can bypass validation.
VERIFIED_FIRMWARES = frozenset()
POST_TIMEOUT = 15
COOLDOWN = 300  # Conservative local policy; not an AtomOS limit/health claim.
STATES = {"pending", "acknowledged", "failed", "unknown"}


class ReinitializeError(ValueError):
    def __init__(self, reason):
        self.category = f"reinit_{reason}"
        super().__init__(self.category)


async def settled_save(coro):
    """Drain atomic executor writes on cancellation before releasing ownership."""
    task = asyncio.create_task(coro)
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if not task.cancelled():
            task.exception()
        raise


class ReinitializeManager:
    def __init__(self, hass, entry, coordinator, *, verified=None, clock=time.time):
        self.hass, self.entry, self.coordinator = hass, entry, coordinator
        self.verified = VERIFIED_FIRMWARES if verified is None else frozenset(verified)
        self.clock = clock
        self.lock = asyncio.Lock()
        self.store = Store(
            hass, 1, f"{DOMAIN}.{entry.entry_id}.reinitialize", private=True
        )
        self.enabled = False
        self.records = []
        self.ticket = None
        self.fault = False
        self.loaded = False
        self.closed = False
        self.country_codes = frozenset()

    async def load(self):
        if self.loaded:
            return
        self.loaded = True
        try:
            labels = await self.hass.async_add_executor_job(country_names)
            self.country_codes = frozenset(labels["en"])
            data = await safe_load(self.hass, self.store)
            if data is None:
                return
            if (
                not isinstance(data, dict)
                or set(data) != {"enabled", "records"}
                or type(data["enabled"]) is not bool
                or not isinstance(data["records"], list)
                or len(data["records"]) > 20
            ):
                raise ValueError
            ids = set()
            for row in data["records"]:
                if (
                    not isinstance(row, dict)
                    or set(row)
                    != {
                        "id",
                        "tunnel",
                        "started",
                        "state",
                        "reconciled",
                        "post_read",
                        "backup",
                    }
                    or not re.fullmatch(r"[a-f0-9]{32}", row["id"])
                    or row["id"] in ids
                    or row["state"] not in STATES
                    or type(row["started"]) not in {int, float}
                    or not 0 <= row["started"] < 1e12
                    or any(
                        type(row[k]) is not bool for k in ("reconciled", "post_read")
                    )
                    or not re.fullmatch(r"[a-f0-9]{64}", row["backup"])
                ):
                    raise ValueError
                # These combinations can only arise from corruption/editing, not
                # from our state machine. Never let them bypass unknown blocking.
                if (
                    (
                        row["state"] == "pending"
                        and (row["reconciled"] or row["post_read"])
                    )
                    or (
                        row["state"] == "unknown"
                        and row["reconciled"]
                        and not row["post_read"]
                    )
                    or (
                        row["state"] in {"acknowledged", "failed"}
                        and (row["reconciled"] or not row["post_read"])
                    )
                ):
                    raise ValueError
                code(row["tunnel"])
                ids.add(row["id"])
            self.enabled, self.records = data["enabled"], data["records"]
            # Crash after intent or POST: outcome unknown. Never replay on startup.
            identity = getattr(self.coordinator, "identity", None)
            if (
                any(r["state"] == "pending" for r in self.records)
                and identity is not None
                and identity.journal_bound()
            ):
                for row in self.records:
                    if row["state"] == "pending":
                        row["state"] = "unknown"
                await self._save()
        except (OSError, ValueError, TypeError, KeyError, HistoryError):
            self.fault = True
            self.enabled = False

    async def _save(self):
        try:
            await settled_save(
                _verified_save(
                    self.store,
                    copy.deepcopy(
                        {
                            "enabled": self.enabled,
                            "records": self.records,
                        }
                    ),
                    "Tunnel operation journal verification failed",
                )
            )
        except (OSError, ValueError, HistoryError):
            self.fault = True
            raise ReinitializeError("journal_error") from None

    def view(self, firmware):
        pending = any(
            r["state"] in {"pending", "unknown"} and not r["reconciled"]
            for r in self.records
        )
        remaining = (
            max(0, int(COOLDOWN - (self.clock() - self.records[-1]["started"]) + 1))
            if self.records
            else 0
        )
        reason = (
            "journal_error"
            if self.fault
            else "closed"
            if self.closed
            else "firmware_unverified"
            if firmware not in self.verified
            else self.coordinator.identity.view()["write_blocked"]
            if getattr(self.coordinator, "identity", None) is not None
            and self.coordinator.identity.view()["write_blocked"]
            else "identity_unknown"
            if getattr(self.coordinator, "identity", None) is None
            else "outcome_unknown"
            if pending
            else "disabled"
            if not self.enabled
            else "cooldown"
            if remaining
            else None
        )
        return {
            "enabled": self.enabled,
            "firmware_verified": firmware in self.verified,
            "blocked": f"reinit_{reason}" if reason else None,
            "retry_after": remaining,
            "records": copy.deepcopy(self.records),
        }

    def _guard(self, firmware):
        reason = self.view(firmware)["blocked"]
        if reason:
            raise ReinitializeError(reason.removeprefix("reinit_"))

    async def _fresh(self):
        # Caller already owns client.lock. Do not call public read() recursively.
        try:
            snapshot = await self.coordinator.client._read_under_lock()
        except ApiError as err:
            self.coordinator.async_set_update_error(
                UpdateFailed(translation_domain=DOMAIN, translation_key=err.category)
            )
            if isinstance(err, AuthenticationError):
                self.entry.async_start_reauth(self.hass)
            raise
        self.coordinator.last_success = dt_util.utcnow()
        self.coordinator.async_set_updated_data(snapshot)
        return snapshot

    def _info(self, snapshot, tunnel):
        """Only explicit ISO country and validated current metrics can be confirmed."""
        details = snapshot.tunnel_details
        if (
            details.status != "available"
            or details.stale
            or not isinstance(details.value, tuple)
        ):
            raise UnknownResponse()
        info = next(
            (
                t
                for t in details.value
                if isinstance(t, TunnelInfo) and t.code == tunnel
            ),
            None,
        )
        if (
            info is None
            or not isinstance(info.country, str)
            or info.country not in self.country_codes
            or type(info.active_ips) is not int
            or info.active_ips < 0
            or info.unavailable_fields
            or (info.active_ips > 0 and info.active_ip is None)
        ):
            raise UnknownResponse()
        if info.active_ip is not None:
            if not isinstance(info.active_ip, str):
                raise UnknownResponse()
            try:
                ip_address(info.active_ip)
            except ValueError:
                raise UnknownResponse() from None
        return info

    async def _post_read(self, tunnel):
        snapshot = await self._fresh()
        self._info(snapshot, tunnel)
        return snapshot

    def _target(self, snapshot, tunnel):
        code(tunnel)
        if tunnel in {"ZZ", "LL"} or tunnel not in snapshot.tunnels:
            raise ReinitializeError("membership_changed")
        dpn, details = snapshot.dpn, snapshot.tunnel_details
        if any(o.status != "available" or o.stale for o in (dpn, details)):
            raise ReinitializeError("observation_unavailable")
        state = dpn.value
        # Read models intentionally allow missing optional fields. Write safety
        # cannot: no firmware/mode has verified an explicit "unset" encoding yet.
        if not isinstance(state, DpnMode) or state.mode not in {
            "smart",
            "full",
            "disabled",
        }:
            raise ReinitializeError("observation_unavailable")
        protected = (state.selected, state.smart_backup, state.full_target)
        for target in protected:
            try:
                code(target)
            except (ValueError, TypeError):
                raise ReinitializeError("observation_unavailable") from None
            if target in {"ZZ", "LL"} or target not in snapshot.tunnels:
                raise ReinitializeError("observation_unavailable")
        if tunnel in protected:
            raise ReinitializeError("protected_tunnel")
        try:
            info = self._info(snapshot, tunnel)
        except UnknownResponse:
            raise ReinitializeError("observation_unavailable") from None
        # No IPs, credentials, account data or route lists enter the challenge.
        target = {
            "tunnel": tunnel,
            "country": info.country,
            "firmware": snapshot.firmware,
            "mode": state.mode,
            "protected": [state.selected, state.smart_backup, state.full_target],
        }
        digest = hashlib.sha256(json.dumps(target, sort_keys=True).encode()).hexdigest()
        return info, digest

    def _guard_identity(self):
        identity = getattr(self.coordinator, "identity", None)
        reason = (
            identity.view()["write_blocked"]
            if identity is not None
            else "identity_unknown"
        )
        if reason:
            raise ReinitializeError(reason)

    async def configure(self, enabled, confirmed):
        async with self.lock:
            await self.load()
            if self.fault or self.closed:
                raise ReinitializeError("journal_error")
            if enabled:
                if not confirmed:
                    raise ReinitializeError("confirmation_required")
                async with self.coordinator.client.lock:
                    snapshot = await self._fresh()
                if snapshot.firmware not in self.verified:
                    raise ReinitializeError("firmware_unverified")
                await self.coordinator.identity.refresh()
                self._guard_identity()
            self.enabled = enabled
            self.ticket = None
            await self._save()
            return self.view(self.coordinator.data.firmware)

    async def prepare(self, tunnel, user):
        async with self.lock:
            await self.load()
            self._guard(self.coordinator.data.firmware)
            async with self.coordinator.client.lock:
                snapshot = await self._fresh()
                await self.coordinator.identity.refresh(under_lock=True)
                self._guard(snapshot.firmware)
                info, digest = self._target(snapshot, tunnel)
            nonce = uuid4().hex
            self.ticket = (nonce, user, tunnel, digest, time.monotonic() + 60)
            return {
                "confirmation": nonce,
                "tunnel": tunnel,
                "country": info.country,
                "device": self.entry.title,
                "expires_in": 60,
            }

    async def execute(self, tunnel, nonce, user, confirmed):
        async with self.lock:
            await self.load()
            self._guard(self.coordinator.data.firmware)
            ticket, self.ticket = self.ticket, None
            if (
                not confirmed
                or not ticket
                or ticket[:3] != (nonce, user, tunnel)
                or time.monotonic() > ticket[4]
            ):
                raise ReinitializeError("confirmation_required")
            # Backup lock -> client lock order is unchanged; never acquire the
            # backup lock while owning the client lock. Manager lock serializes writes.
            backup = await self.coordinator.backups.create(self.coordinator.client)
            if backup.get("complete") is not True or not re.fullmatch(
                r"[a-f0-9]{64}", str(backup.get("fingerprint", ""))
            ):
                raise ReinitializeError("backup_required")
            async with self.coordinator.client.lock:
                snapshot = await self._fresh()
                await self.coordinator.identity.refresh(under_lock=True)
                self._guard(snapshot.firmware)
                _, digest = self._target(snapshot, tunnel)
                if digest != ticket[3] or time.monotonic() > ticket[4]:
                    raise ReinitializeError("membership_changed")
                row = {
                    "id": uuid4().hex,
                    "tunnel": tunnel,
                    "started": self.clock(),
                    "state": "pending",
                    "reconciled": False,
                    "post_read": False,
                    "backup": backup["fingerprint"],
                }
                self.records = [*self.records[-19:], row]
                try:
                    await self._save()  # Durable verified intent BEFORE the sole POST.
                    async with asyncio.timeout(POST_TIMEOUT):
                        accepted = await self.coordinator.client._refresh_tunnel_once(
                            tunnel
                        )
                    row["state"] = "acknowledged" if accepted else "failed"
                    try:
                        await self._post_read(tunnel)
                        row["post_read"] = True
                    except ApiError:
                        row["state"] = "unknown"
                    await self._save()
                except asyncio.CancelledError:
                    row["state"] = "unknown"
                    await self._save()
                    raise
                except (ApiError, TimeoutError):
                    row["state"] = "unknown"
                    # Re-read is allowed to recover a session; POST is never retried.
                    try:
                        await self._post_read(tunnel)
                        row["post_read"] = True
                    except ApiError:
                        pass
                    await self._save()
                except ReinitializeError:
                    row["state"] = "unknown"
                    self.fault = True
                    raise
                except Exception:
                    row["state"] = "unknown"
                    await self._save()
                    raise ReinitializeError("outcome_unknown") from None
            return self.view(self.coordinator.data.firmware)

    async def reconcile(self, operation_id, confirmed):
        async with self.lock:
            await self.load()
            if not confirmed or self.fault or self.closed:
                raise ReinitializeError("confirmation_required")
            row = next((r for r in self.records if r["id"] == operation_id), None)
            if not row or row["state"] != "unknown" or row["reconciled"]:
                raise ReinitializeError("outcome_unknown")
            async with self.coordinator.client.lock:
                try:
                    await self._post_read(row["tunnel"])
                except UnknownResponse:
                    raise ReinitializeError("observation_unavailable") from None
            # Explicit operator review lifts blocking; never relabel as success.
            row["reconciled"] = True
            row["post_read"] = True
            self.ticket = None
            await self._save()
            return self.view(self.coordinator.data.firmware)

    async def close(self):
        async with self.lock:
            self.closed = True
            self.ticket = None

"""Versioned per-entry local inventory storage, without credentials."""

import asyncio
from dataclasses import asdict
from uuid import uuid4

from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .errors import HistoryError
from .planning import fingerprint


async def save_backup(hass, entry_id, snapshot):
    """Save/read back a complete or explicitly partial routing snapshot."""
    from homeassistant.core import CoreState

    if hass.state in {CoreState.stopping, CoreState.final_write, CoreState.stopped}:
        raise ValueError("Backup unavailable during shutdown")
    from .history import append_history, preserve_legacy

    await preserve_legacy(hass, entry_id)
    payload = await hass.async_add_executor_job(encode_backup, snapshot)
    # Keep the compatibility file only if absent. Existing v1/v2 files stay intact;
    # every new backup is stored as a separate verified history item instead.
    legacy = Store(hass, 2, f"{DOMAIN}.{entry_id}.backup_v2", private=True)
    from .history import safe_load

    try:
        existing = await safe_load(hass, legacy)
    except HistoryError:
        existing = True  # Corrupt original stays untouched, already listed above.
    if existing is None:
        await legacy.async_save(payload)
        if (
            await Store(
                hass, 2, f"{DOMAIN}.{entry_id}.backup_v2", private=True
            ).async_load()
            != payload
        ):
            raise ValueError("Backup verification failed")
    await append_history(hass, entry_id, payload, backup_id=payload["operation_id"])
    if hass.state in {CoreState.stopping, CoreState.final_write, CoreState.stopped}:
        raise ValueError("Backup unavailable during shutdown")
    return {
        "fingerprint": payload["fingerprint"],
        "domains": len(snapshot.routes),
        "format": 2,
        "complete": payload["complete"],
    }


def encode_backup(snapshot):
    from .inventory import Category

    sections = {}
    for category in Category:
        section = snapshot.section(category)
        sections[category.value] = {
            "status": section.status,
            "records": [asdict(row) for row in section.records],
            "checksum": fingerprint(section.records)
            if section.status == "available"
            else None,
        }
    payload = {
        "format": 2,
        "operation_id": uuid4().hex,
        "complete": snapshot.complete,
        "sections": sections,
        "tunnels": list(snapshot.tunnels),
        "firmware": snapshot.firmware,
    }
    payload["fingerprint"] = backup_fingerprint(
        sections, payload["tunnels"], snapshot.firmware
    )
    return payload


def backup_fingerprint(sections, tunnels, firmware=None):
    import hashlib
    import json

    return hashlib.sha256(
        json.dumps(
            {"sections": sections, "tunnels": tunnels, "firmware": firmware},
            sort_keys=True,
        ).encode()
    ).hexdigest()


def decode_backup(payload):
    """Strictly read both public formats; no operation restores device settings."""
    from .api import Snapshot
    from .inventory import (
        Category,
        DirectDomain,
        DirectIP,
        Section,
        SmartIP,
        firmware_version,
    )
    from .models import Route, code, index_routes

    if not isinstance(payload, dict) or type(payload.get("format")) is not int:
        raise ValueError("Invalid backup format")
    allowed = (
        {"format", "operation_id", "fingerprint", "routes", "tunnels"}
        if payload["format"] == 1
        else {
            "format",
            "operation_id",
            "fingerprint",
            "complete",
            "sections",
            "tunnels",
            "firmware",
        }
    )
    if payload.keys() - allowed:
        raise ValueError("Unknown backup fields")
    tunnels = payload.get("tunnels")
    if not isinstance(tunnels, list) or any(not isinstance(t, str) for t in tunnels):
        raise ValueError("Invalid tunnels")
    tunnels = tuple(code(t) for t in tunnels)
    if len(tunnels) != len(set(tunnels)):
        raise ValueError("Duplicate tunnel")

    def route(row):
        if set(row) != {"domain", "region", "country", "tunnel"}:
            raise ValueError("Unknown backup record fields")
        return Route.parse([row[k] for k in ("domain", "region", "country", "tunnel")])

    try:
        if payload["format"] == 1:
            routes = tuple(sorted(route(row) for row in payload["routes"]))
            index_routes(routes)
            if fingerprint(routes) != payload["fingerprint"]:
                raise ValueError("Invalid checksum")
            return Snapshot(routes, tunnels)
        if payload["format"] != 2 or set(payload["sections"]) != {
            c.value for c in Category
        }:
            raise ValueError("Invalid backup sections")
        sections = []
        for category in Category:
            data = payload["sections"][category.value]
            rows = data["records"]
            if not isinstance(rows, list):
                raise ValueError("Invalid records")
            records = []
            for row in rows:
                expected_keys = {
                    Category.SMART_DOMAIN: {"domain", "region", "country", "tunnel"},
                    Category.DIRECT_DOMAIN: {"domain"},
                    Category.SMART_IP: {"ip", "tunnel"},
                    Category.DIRECT_IP: {"ip"},
                }[category]
                if set(row) != expected_keys:
                    raise ValueError("Unknown backup record fields")
                if category == Category.SMART_DOMAIN:
                    records.append(route(row))
                elif category == Category.DIRECT_DOMAIN:
                    records.append(DirectDomain(row["domain"]))
                elif category == Category.SMART_IP:
                    records.append(SmartIP(row["ip"], row["tunnel"]))
                else:
                    records.append(DirectIP(row["ip"]))
            section = Section(category, data["status"], tuple(sorted(records)))
            expected = (
                fingerprint(section.records) if section.status == "available" else None
            )
            if data["checksum"] != expected:
                raise ValueError("Invalid checksum")
            sections.append(section)
        firmware = payload.get("firmware")
        if firmware is not None and firmware_version(firmware) is None:
            raise ValueError("Invalid firmware metadata")
        snapshot = Snapshot(
            sections[0].records,
            tunnels,
            tuple(s for s in sections[1:] if s.status != "unknown"),
            firmware,
        )
        if (
            sections[0].status != "available"
            or type(payload["complete"]) is not bool
            or payload["complete"] != snapshot.complete
        ):
            raise ValueError("Invalid completeness")
        if payload["fingerprint"] != backup_fingerprint(
            payload["sections"], list(tunnels), firmware
        ):
            raise ValueError("Invalid fingerprint")
        return snapshot
    except (KeyError, TypeError, AttributeError):
        raise ValueError("Invalid backup") from None


async def load_backup(hass, entry_id):
    """Prefer verified v2; fallback v1 never loses its unknown category states."""
    from .history import history_index, history_payload

    items = await history_index(hass, entry_id)
    if items:
        return await hass.async_add_executor_job(
            decode_backup, await history_payload(hass, entry_id, items[-1]["id"])
        )
    payload = await Store(
        hass, 2, f"{DOMAIN}.{entry_id}.backup_v2", private=True
    ).async_load()
    if payload is None:
        payload = await Store(
            hass, 1, f"{DOMAIN}.{entry_id}.backup", private=True
        ).async_load()
    return (
        await hass.async_add_executor_job(decode_backup, payload)
        if payload is not None
        else None
    )


async def migrate_backup(hass, entry_id):
    """Copy v1 into verified partial v2; leave the legacy file intact."""
    from .history import preserve_legacy, safe_load

    for version, key in ((2, "backup_v2"), (1, "backup")):
        try:
            payload = await safe_load(
                hass, Store(hass, version, f"{DOMAIN}.{entry_id}.{key}", private=True)
            )
        except HistoryError:
            await preserve_legacy(hass, entry_id)
            continue
        if payload is None:
            continue
        try:
            snapshot = await hass.async_add_executor_job(decode_backup, payload)
        except (ValueError, KeyError, TypeError):
            await preserve_legacy(hass, entry_id)
            continue
        if version == 2:
            return snapshot
        break
    else:
        return None
    await save_backup(hass, entry_id, snapshot)
    return snapshot


class BackupManager:
    """One manager per loaded device: serialize read, persist and verification."""

    def __init__(self, hass, entry_id):
        self.hass = hass
        self.entry_id = entry_id
        self.lock = asyncio.Lock()
        self.closed = False

    async def create(self, client):
        # Lock order: backup lock -> client's operation lock; never the reverse.
        async with self.lock:
            if self.closed:
                raise ValueError("Backup manager closed")
            snapshot = await client.read()

            async def persist():
                # Migration can also write via the executor. Shield/drain it
                # together with the new snapshot before releasing ownership.
                await migrate_backup(self.hass, self.entry_id)
                return await save_backup(self.hass, self.entry_id, snapshot)

            task = asyncio.create_task(persist())
            try:
                return await asyncio.shield(task)
            except asyncio.CancelledError:
                # HA storage uses executor I/O: cancellation does not stop that
                # disk write. Keep ownership until persistence has fully drained.
                while not task.done():
                    try:
                        await asyncio.shield(task)
                    except asyncio.CancelledError:
                        continue
                    except Exception:
                        break
                if not task.cancelled():
                    task.exception()  # Retrieve an error, never report success.
                raise

    async def close(self):
        """Drain persistence before reload can create another manager."""
        async with self.lock:
            self.closed = True

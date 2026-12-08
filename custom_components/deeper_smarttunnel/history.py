"""Append-only private backups; legacy files are never removed or overwritten."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import uuid4

from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .errors import HistoryError

MAX_HISTORY = 500


def history_store(hass, entry_id, suffix="index"):
    return Store(hass, 1, f"{DOMAIN}.{entry_id}.history.{suffix}", private=True)


async def history_index(hass, entry_id):
    data = await history_store(hass, entry_id).async_load()
    if data is None:
        return []
    if (
        not isinstance(data, dict)
        or type(data.get("format")) is not int
        or data.get("format") != 1
        or not isinstance(data.get("items"), list)
    ):
        raise HistoryError("backup_corrupt")
    items = data["items"]
    if (
        len(items) > MAX_HISTORY
        or any(not valid_id(row.get("id")) for row in items if isinstance(row, dict))
        or any(not isinstance(row, dict) for row in items)
    ):
        raise HistoryError("backup_corrupt")
    allowed = {"id", "created", "format", "complete", "fingerprint", "source"}
    for row in items:
        if (
            row.keys() - allowed
            or row.get("source") not in {"panel", "legacy_v1", "legacy_v2"}
            or type(row.get("complete")) is not bool
        ):
            raise HistoryError("backup_corrupt")
        if row.get("format") is not None and (
            type(row["format"]) is not int or row["format"] not in {1, 2}
        ):
            raise HistoryError("backup_corrupt")
    if len({r["id"] for r in items}) != len(items):
        raise ValueError("Duplicate backup history")
    return items


def valid_id(value):
    return (
        isinstance(value, str)
        and len(value) == 32
        and all(c in "0123456789abcdef" for c in value)
    )


async def history_payload(hass, entry_id, backup_id):
    from .backup import decode_backup

    if not valid_id(backup_id):
        raise ValueError("Invalid backup identifier")
    if backup_id not in {row["id"] for row in await history_index(hass, entry_id)}:
        raise HistoryError("backup_not_found")
    data = await history_store(hass, entry_id, backup_id).async_load()
    try:
        decode_backup(data)
    except (ValueError, KeyError, TypeError):
        raise HistoryError("backup_corrupt") from None
    return data


async def append_history(hass, entry_id, payload, *, source="panel", backup_id=None):
    """Caller holds the device backup lock, including executor cancellation drain."""
    from .backup import decode_backup

    try:
        snapshot = decode_backup(payload)
    except (ValueError, KeyError, TypeError):
        if not source.startswith("legacy_v"):
            raise
        snapshot = None
    items = await history_index(hass, entry_id)
    backup_id = backup_id or uuid4().hex
    if any(row["id"] == backup_id for row in items):
        if await history_store(hass, entry_id, backup_id).async_load() != payload:
            raise ValueError("Backup history conflict")
        return backup_id
    if len(items) >= MAX_HISTORY:
        raise HistoryError("backup_history_full")
    store = history_store(hass, entry_id, backup_id)
    if await store.async_load() is not None:
        raise ValueError("Backup history conflict")
    await store.async_save(payload)
    if await history_store(hass, entry_id, backup_id).async_load() != payload:
        raise ValueError("Backup history verification failed")
    item = {
        "id": backup_id,
        "created": datetime.now(UTC).isoformat() if source == "panel" else None,
        "format": payload.get("format")
        if isinstance(payload, dict)
        and type(payload.get("format")) is int
        and payload["format"] in {1, 2}
        else None,
        "complete": snapshot.complete if snapshot else False,
        "fingerprint": payload.get("fingerprint") if snapshot else None,
        "source": source,
    }
    index = {
        "format": 1,
        "items": [*items, item],
        "deleted": await deleted_legacy(hass, entry_id),
    }
    await history_store(hass, entry_id).async_save(index)
    if await history_store(hass, entry_id).async_load() != index:
        raise ValueError("Backup index verification failed")
    await prune_history(hass, entry_id)
    return backup_id


async def preserve_legacy(hass, entry_id):
    deleted = await deleted_legacy(hass, entry_id)
    for version, key in ((1, "backup"), (2, "backup_v2")):
        payload = await Store(
            hass, version, f"{DOMAIN}.{entry_id}.{key}", private=True
        ).async_load()
        if payload is not None:
            digest = hashlib.sha256(
                json.dumps(payload, sort_keys=True).encode()
            ).hexdigest()[:32]
            if digest not in deleted:
                await append_history(
                    hass,
                    entry_id,
                    payload,
                    source=f"legacy_v{version}",
                    backup_id=digest,
                )


async def history_limit(hass, entry_id):
    data = await Store(
        hass, 1, f"{DOMAIN}.{entry_id}.history_settings", private=True
    ).async_load()
    limit = data.get("limit", 20) if isinstance(data, dict) else 20
    if type(limit) is not int or not 2 <= limit <= 200:
        raise ValueError("Invalid backup retention")
    return limit


async def set_history_limit(hass, entry_id, limit):
    if type(limit) is not int or not 2 <= limit <= 200:
        raise ValueError("Invalid backup retention")
    key = f"{DOMAIN}.{entry_id}.history_settings"
    store = Store(hass, 1, key, private=True)
    payload = {"limit": limit}
    await store.async_save(payload)
    if await Store(hass, 1, key, private=True).async_load() != payload:
        raise ValueError("Retention verification failed")


async def prune_history(hass, entry_id):
    """Run only after the new payload and index have been verified."""
    items = await history_index(hass, entry_id)
    regular = [row for row in items if row["source"] == "panel"]
    complete = [row["id"] for row in regular if row.get("complete") is True]
    protected = complete[-1] if complete else None
    limit = await history_limit(hass, entry_id)
    removed = []
    while len(regular) > limit:
        candidate = next((r for r in regular if r["id"] != protected), None)
        if candidate is None:
            break
        regular.remove(candidate)
        removed.append(candidate["id"])
    if removed:
        index = {
            "format": 1,
            "items": [r for r in items if r["id"] not in removed],
            "deleted": await deleted_legacy(hass, entry_id),
        }
        await history_store(hass, entry_id).async_save(index)
        if await history_store(hass, entry_id).async_load() != index:
            raise ValueError("Retention verification failed")
        for backup_id in removed:
            await history_store(hass, entry_id, backup_id).async_remove()


async def delete_history(hass, entry_id, backup_id):
    items = await history_index(hass, entry_id)
    if backup_id not in {r["id"] for r in items}:
        raise HistoryError("backup_not_found")
    deleted = await deleted_legacy(hass, entry_id)
    if any(r["id"] == backup_id and r["source"].startswith("legacy_v") for r in items):
        deleted = list(set([*deleted, backup_id]))
    payload = {
        "format": 1,
        "items": [r for r in items if r["id"] != backup_id],
        "deleted": deleted,
    }
    await history_store(hass, entry_id).async_save(payload)
    if await history_store(hass, entry_id).async_load() != payload:
        raise ValueError("Delete verification failed")
    await history_store(hass, entry_id, backup_id).async_remove()


async def list_history(hass, entry_id):
    from .backup import decode_backup
    from .inventory import Category

    items = []
    for row in reversed(await history_index(hass, entry_id)):
        item = {**row}
        try:
            payload = await history_payload(hass, entry_id, row["id"])
            snapshot = decode_backup(payload)
            item.update(
                {
                    "status": "complete" if snapshot.complete else "partial",
                    "firmware": snapshot.firmware,
                    "size": len(
                        json.dumps(payload, ensure_ascii=False, indent=2).encode()
                    ),
                    "tunnels": len(snapshot.tunnels),
                    "categories": {
                        c.value: {
                            "status": snapshot.section(c).status,
                            "count": len(snapshot.section(c).records)
                            if snapshot.section(c).status == "available"
                            else None,
                            "checksum": payload.get("sections", {})
                            .get(c.value, {})
                            .get("checksum")
                            or (
                                payload.get("fingerprint")
                                if payload["format"] == 1 and c == Category.SMART_DOMAIN
                                else None
                            ),
                        }
                        for c in Category
                    },
                }
            )
        except (ValueError, TypeError, KeyError):
            item.update({"status": "corrupt", "complete": False})
        items.append(item)
    return items


async def deleted_legacy(hass, entry_id):
    data = await history_store(hass, entry_id).async_load()
    deleted = data.get("deleted", []) if isinstance(data, dict) else []
    if (
        not isinstance(deleted, list)
        or len(deleted) > MAX_HISTORY
        or any(not valid_id(key) for key in deleted)
    ):
        raise HistoryError("backup_corrupt")
    return deleted

"""Recoverable per-device history. Caller owns BackupManager.lock and drains writes.

Payload -> journal -> index; deletion intent -> index -> physical unlink. The
independent journal keeps tombstones even when the disposable index is damaged.
No unknown file is deleted, and legacy originals are never renamed or overwritten.
"""

import hashlib
import json
import re
from datetime import UTC, datetime
from operator import eq
from pathlib import Path
from uuid import uuid4

from homeassistant.exceptions import UnsupportedStorageVersionError
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .errors import HistoryError

MAX_HISTORY = 500


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{32}", value) is not None


def history_store(hass, entry_id, suffix="index"):
    if not isinstance(entry_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,128}", entry_id
    ):
        raise ValueError("Invalid history owner")
    if suffix not in {"index", "journal"} and not valid_id(suffix):
        raise ValueError("Invalid backup identifier")
    return Store(hass, 1, f"{DOMAIN}.{entry_id}.history.{suffix}", private=True)


def _signature(path):
    path = Path(path)
    if path.is_symlink():
        raise OSError("Unsafe history file")
    try:
        s = path.stat()
    except FileNotFoundError:
        return None
    return s.st_ino, s.st_mtime_ns, s.st_ctime_ns, s.st_size


def _check_json(path, version=None):
    """Do not let HA Store quarantine/rename an invalid original on load."""
    signature = _signature(path)
    if signature is not None:
        try:
            envelope = json.loads(Path(path).read_bytes())
            if (
                not isinstance(envelope, dict)
                or "data" not in envelope
                or type(envelope.get("version")) is not int
                or (version is not None and envelope["version"] != version)
                or envelope["data"] is None
            ):
                raise ValueError("Invalid storage envelope")
        except (ValueError, UnicodeError):
            raise HistoryError("backup_corrupt") from None
        return envelope["data"]
    return None


async def safe_load(hass, store):
    physical = await hass.async_add_executor_job(_check_json, store.path, store.version)
    if physical is not None:
        return physical
    try:
        return await store.async_load()
    except UnsupportedStorageVersionError:
        raise HistoryError("backup_corrupt") from None


async def _verified_save(store, payload, message):
    await store.async_save(payload)
    fresh = Store(store.hass, store.version, store.key, private=True)
    try:
        persisted = await safe_load(store.hass, fresh)
    except HistoryError:
        raise HistoryError("backup_storage_error", message) from None
    if not await store.hass.async_add_executor_job(eq, persisted, payload):
        raise HistoryError("backup_storage_error", message)


def _validate_index(data):
    if data is None:
        return None
    if (
        not isinstance(data, dict)
        or data.get("format") != 1
        or type(data.get("format")) is not int
    ):
        raise HistoryError("backup_index_corrupt")
    items, deleted = data.get("items"), data.get("deleted", [])
    if not isinstance(items, list) or len(items) > MAX_HISTORY:
        raise HistoryError("backup_index_corrupt")
    allowed = {"id", "created", "format", "complete", "fingerprint", "source"}
    for row in items:
        if not isinstance(row, dict) or not valid_id(row.get("id")):
            raise HistoryError("backup_index_corrupt")
        if row.keys() - allowed:
            # An unexpected private field must never be reflected or silently
            # accepted as metadata. Preserve the index for administrator review.
            raise HistoryError("backup_index_corrupt")
        if (
            row.get("source") not in {"panel", "legacy_v1", "legacy_v2", "recovered"}
            or type(row.get("complete")) is not bool
        ):
            raise HistoryError("backup_index_corrupt")
        if row.get("format") is not None and (
            type(row["format"]) is not int or row["format"] not in {1, 2}
        ):
            raise HistoryError("backup_index_corrupt")
        if row.get("created") is not None and (
            not isinstance(row["created"], str) or len(row["created"]) > 64
        ):
            raise HistoryError("backup_index_corrupt")
        if row.get("fingerprint") is not None and not re.fullmatch(
            r"[a-f0-9]{64}", str(row["fingerprint"])
        ):
            raise HistoryError("backup_index_corrupt")
    if (
        len({r["id"] for r in items}) != len(items)
        or not isinstance(deleted, list)
        or any(not valid_id(i) for i in deleted)
    ):
        raise HistoryError("backup_index_corrupt")
    return {"format": 1, "items": items, "deleted": sorted(set(deleted))}


async def _read_registry(hass, entry_id, suffix):
    try:
        return _validate_index(
            await safe_load(hass, history_store(hass, entry_id, suffix))
        )
    except HistoryError:
        return False  # Distinct from absent. I/O failures are never swallowed.


def _scan(path, prefix):
    root = Path(path).parent
    if not root.exists():
        return {}
    return {
        p.name[len(prefix) :]: _signature(p)
        for p in root.iterdir()
        if p.name.startswith(prefix)
        and valid_id(p.name[len(prefix) :])
        and not p.is_symlink()
    }


async def _files(hass, entry_id):
    store = history_store(hass, entry_id)
    return await hass.async_add_executor_job(
        _scan, store.path, f"{DOMAIN}.{entry_id}.history."
    )


def _summary(payload):
    from .backup import decode_backup
    from .inventory import Category

    try:
        snapshot = decode_backup(payload)
    except (ValueError, KeyError, TypeError):
        return {"status": "corrupt", "complete": False}
    return {
        "status": "complete" if snapshot.complete else "partial",
        "complete": snapshot.complete,
        "firmware": snapshot.firmware,
        "size": len(json.dumps(payload, ensure_ascii=False, indent=2).encode()),
        "tunnels": len(snapshot.tunnels),
        "categories": {
            c.value: {
                "status": snapshot.section(c).status,
                "count": len(snapshot.section(c).records)
                if snapshot.section(c).status == "available"
                else None,
                "checksum": payload.get("sections", {}).get(c.value, {}).get("checksum")
                or (
                    payload.get("fingerprint")
                    if payload["format"] == 1 and c == Category.SMART_DOMAIN
                    else None
                ),
            }
            for c in Category
        },
    }


async def _metadata(hass, entry_id, row, signature=None, *, verify=False):
    store = history_store(hass, entry_id, row["id"])
    signature = signature or await hass.async_add_executor_job(_signature, store.path)
    cache = hass.data.setdefault(f"{DOMAIN}_history_metadata", {}).setdefault(
        entry_id, {}
    )
    previous = cache.get(row["id"])
    if not verify and signature is not None and previous and previous[0] == signature:
        return {**row, **previous[1]}
    if signature is None:
        summary = {"status": "missing", "complete": False}
    else:
        try:
            payload = await safe_load(hass, store)
            summary = await hass.async_add_executor_job(_summary, payload)
        except HistoryError:
            summary = {"status": "corrupt", "complete": False}
    cache[row["id"]] = signature, summary
    return {**row, **summary}


async def _commit(hass, entry_id, data):
    # Tombstones/intent must be durable before the index can stop referencing a
    # payload. A failed commit is surfaced, while reconciliation can finish it.
    await _verified_save(
        history_store(hass, entry_id, "journal"),
        data,
        "Backup journal verification failed",
    )
    await _verified_save(
        history_store(hass, entry_id), data, "Backup index verification failed"
    )


async def reconcile_history(hass, entry_id):
    index = await _read_registry(hass, entry_id, "index")
    journal = await _read_registry(hass, entry_id, "journal")
    files = await _files(hass, entry_id)
    if (
        (index is False and not journal)
        or (journal is False and not index)
        or (index is None and journal is None and files)
    ):
        # Both authorities lost: cannot establish which files were deliberately
        # deleted. Do not resurrect them or perform retention automatically.
        raise HistoryError("backup_index_corrupt")
    base = journal or index or {"format": 1, "items": [], "deleted": []}
    deleted = set(base["deleted"])
    if index:
        deleted.update(index["deleted"])
    items = [r for r in base["items"] if r["id"] not in deleted]
    known = {r["id"] for r in items}
    for backup_id in sorted(files.keys() - known - deleted):
        if len(items) >= MAX_HISTORY:
            raise HistoryError("backup_history_full")
        row = {
            "id": backup_id,
            "created": None,
            "format": None,
            "complete": False,
            "fingerprint": None,
            "source": "recovered",
        }
        metadata = await _metadata(hass, entry_id, row, files[backup_id])
        row["complete"] = metadata["complete"]
        if metadata["status"] not in {"corrupt", "missing"}:
            payload = await safe_load(hass, history_store(hass, entry_id, backup_id))
            row.update(format=payload["format"], fingerprint=payload["fingerprint"])
        items.append(row)
    data = {"format": 1, "items": items, "deleted": sorted(deleted)}
    if index != data or journal != data:
        await _commit(hass, entry_id, data)
    # Replaying durable deletion intent is safe; unknown orphan files are never
    # unlinked. Original legacy files are outside this exact filename namespace.
    for backup_id in deleted & files.keys():
        await history_store(hass, entry_id, backup_id).async_remove()
    return items


async def history_index(hass, entry_id):
    return await reconcile_history(hass, entry_id)


async def history_payload(hass, entry_id, backup_id):
    from .backup import decode_backup

    if not valid_id(backup_id):
        raise ValueError("Invalid backup identifier")
    if backup_id not in {r["id"] for r in await history_index(hass, entry_id)}:
        raise HistoryError("backup_not_found")
    store = history_store(hass, entry_id, backup_id)
    if await hass.async_add_executor_job(_signature, store.path) is None:
        raise HistoryError("backup_missing")
    data = await safe_load(hass, store)
    if data is None:
        raise HistoryError("backup_missing")
    try:
        await hass.async_add_executor_job(decode_backup, data)
    except (ValueError, KeyError, TypeError):
        raise HistoryError("backup_corrupt") from None
    return data


async def append_history(hass, entry_id, payload, *, source="panel", backup_id=None):
    summary = await hass.async_add_executor_job(_summary, payload)
    if summary["status"] == "corrupt" and source == "panel":
        raise HistoryError("backup_corrupt")
    items = await history_index(hass, entry_id)
    backup_id = backup_id or uuid4().hex
    if any(row["id"] == backup_id for row in items):
        if await safe_load(hass, history_store(hass, entry_id, backup_id)) != payload:
            raise ValueError("Backup history conflict")
        return backup_id
    if len(items) >= MAX_HISTORY:
        raise HistoryError("backup_history_full")
    store = history_store(hass, entry_id, backup_id)
    await _verified_save(store, payload, "Backup history verification failed")
    item = {
        "id": backup_id,
        "created": datetime.now(UTC).isoformat() if source == "panel" else None,
        "format": payload.get("format")
        if isinstance(payload, dict)
        and type(payload.get("format")) is int
        and payload["format"] in {1, 2}
        else None,
        "complete": summary["complete"],
        "fingerprint": payload.get("fingerprint")
        if summary["status"] != "corrupt"
        else None,
        "source": source,
    }
    await _commit(
        hass,
        entry_id,
        {
            "format": 1,
            "items": [*items, item],
            "deleted": await deleted_legacy(hass, entry_id),
        },
    )
    await _metadata(hass, entry_id, item)
    await prune_history(hass, entry_id)
    return backup_id


async def preserve_legacy(hass, entry_id):
    items = await history_index(hass, entry_id)
    deleted = await deleted_legacy(hass, entry_id)
    tokens = hass.data.setdefault(f"{DOMAIN}_history_legacy", {}).setdefault(
        entry_id, {}
    )
    for version, key in ((1, "backup"), (2, "backup_v2")):
        store = Store(hass, version, f"{DOMAIN}.{entry_id}.{key}", private=True)
        signature = await hass.async_add_executor_job(_signature, store.path)
        if signature is not None and tokens.get(key) == signature:
            continue
        try:
            payload = await safe_load(hass, store)
        except HistoryError:
            # Keep raw invalid JSON exactly where it is. The marker is not an
            # exportable snapshot; its ID tracks the bytes, not a guessed date.
            raw = await hass.async_add_executor_job(Path(store.path).read_bytes)
            digest = await hass.async_add_executor_job(
                lambda: hashlib.sha256(raw).hexdigest()[:32]
            )
            payload = {"corrupt_legacy": True}
        else:
            if payload is None:
                continue
            digest = await hass.async_add_executor_job(
                lambda: hashlib.sha256(
                    json.dumps(payload, sort_keys=True).encode()
                ).hexdigest()[:32]
            )
            # A compatibility v2 produced by an already indexed operation is
            # that same snapshot, not an additional unknown-date legacy copy.
            if (
                version == 2
                and isinstance(payload, dict)
                and (
                    payload.get("operation_id") in deleted
                    or any(r["id"] == payload.get("operation_id") for r in items)
                )
            ):
                if signature is not None:
                    tokens[key] = signature
                continue
        if digest not in deleted:
            await append_history(
                hass, entry_id, payload, source=f"legacy_v{version}", backup_id=digest
            )
        if signature is not None:
            tokens[key] = signature


async def history_limit(hass, entry_id):
    data = await safe_load(
        hass, Store(hass, 1, f"{DOMAIN}.{entry_id}.history_settings", private=True)
    )
    limit = data.get("limit", 20) if isinstance(data, dict) else 20
    if type(limit) is not int or not 2 <= limit <= 200:
        raise ValueError("Invalid backup retention")
    return limit


async def set_history_limit(hass, entry_id, limit):
    """Persist only. Retention runs after the next successfully verified backup."""
    if type(limit) is not int or not 2 <= limit <= 200:
        raise ValueError("Invalid backup retention")
    await _verified_save(
        Store(hass, 1, f"{DOMAIN}.{entry_id}.history_settings", private=True),
        {"limit": limit},
        "Retention verification failed",
    )


async def prune_history(hass, entry_id):
    items = await history_index(hass, entry_id)
    regular = [r for r in items if r["source"] in {"panel", "recovered"}]
    limit = await history_limit(hass, entry_id)
    if len(regular) <= limit:
        return
    protected = None
    uncertain = False
    # Index metadata is only a hint. Validate candidate payloads, newest first.
    for row in reversed(regular):
        signature = await hass.async_add_executor_job(
            _signature, history_store(hass, entry_id, row["id"]).path
        )
        if signature is None:
            return  # No durable payload proof: never prune on an in-memory cache.
        metadata = await _metadata(hass, entry_id, row, signature, verify=True)
        if metadata["status"] == "missing":
            return  # Uncertain loss: do not automatically remove valuable files.
        uncertain |= metadata["status"] == "corrupt"
        if metadata["complete"]:
            protected = row["id"]
            break
    if (uncertain or any(r["complete"] for r in regular)) and protected is None:
        return
    limit = await history_limit(hass, entry_id)
    removed = []
    while len(regular) > limit:
        candidate = next((r for r in regular if r["id"] != protected), None)
        if candidate is None:
            break
        regular.remove(candidate)
        removed.append(candidate["id"])
    if removed:
        await _commit(
            hass,
            entry_id,
            {
                "format": 1,
                "items": [r for r in items if r["id"] not in removed],
                "deleted": sorted(
                    set(await deleted_legacy(hass, entry_id)) | set(removed)
                ),
            },
        )
        for backup_id in removed:
            await history_store(hass, entry_id, backup_id).async_remove()


async def delete_history(hass, entry_id, backup_id):
    items = await history_index(hass, entry_id)
    if not valid_id(backup_id) or backup_id not in {r["id"] for r in items}:
        raise HistoryError("backup_not_found")
    deleted = sorted(set(await deleted_legacy(hass, entry_id)) | {backup_id})
    await _commit(
        hass,
        entry_id,
        {
            "format": 1,
            "items": [r for r in items if r["id"] != backup_id],
            "deleted": deleted,
        },
    )
    await history_store(hass, entry_id, backup_id).async_remove()


async def list_history(hass, entry_id):
    items = await history_index(hass, entry_id)
    files = await _files(hass, entry_id)
    return [
        await _metadata(hass, entry_id, row, files.get(row["id"]))
        for row in reversed(items)
    ]


async def deleted_legacy(hass, entry_id):
    data = await safe_load(hass, history_store(hass, entry_id, "journal"))
    return _validate_index(data)["deleted"] if data else []


async def history_summary(hass, entry_id):
    """Overview count only: do not decode every stored snapshot on page open.

    Indexed completeness is deliberately not presented as verified integrity.
    Opening History loads/stat-validates the detailed metadata cache instead.
    """
    return [
        {"id": row["id"], "status": "unknown"}
        for row in await history_index(hass, entry_id)
    ]

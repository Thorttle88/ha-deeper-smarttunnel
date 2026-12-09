"""Real private files: corruption, interruption, tombstones and retention safety."""

from dataclasses import asdict
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers.storage import Store
from test_inventory import full_snapshot

from custom_components.deeper_smarttunnel.api import Snapshot
from custom_components.deeper_smarttunnel.backup import (
    BackupManager,
    encode_backup,
    save_backup,
)
from custom_components.deeper_smarttunnel.const import DOMAIN
from custom_components.deeper_smarttunnel.errors import HistoryError
from custom_components.deeper_smarttunnel.history import (
    append_history,
    delete_history,
    history_index,
    history_payload,
    history_store,
    list_history,
    preserve_legacy,
    reconcile_history,
    set_history_limit,
)
from custom_components.deeper_smarttunnel.planning import fingerprint


@pytest.fixture
def hass_storage():
    """Exercise real HA Store I/O instead of the toolkit's in-memory Store."""
    yield {}


@pytest.fixture(autouse=True)
def isolated_storage(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)


async def write_raw(hass, path, content):
    def write():
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(content)

    await hass.async_add_executor_job(write)


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("damage", ["json", "checksum"])
async def test_corrupt_legacy_does_not_block_new_backup(hass, version, damage):
    snapshot = full_snapshot()
    store = Store(
        hass,
        version,
        f"{DOMAIN}.synthetic.{'backup' if version == 1 else 'backup_v2'}",
        private=True,
    )
    if damage == "json":
        original = b'{"version":'
        await write_raw(hass, store.path, original)
    else:
        payload = (
            encode_backup(snapshot)
            if version == 2
            else {
                "format": 1,
                "routes": [asdict(r) for r in snapshot.routes],
                "tunnels": list(snapshot.tunnels),
                "fingerprint": fingerprint(snapshot.routes),
            }
        )
        payload["fingerprint"] = "0" * 64
        await store.async_save(payload)
        original = await hass.async_add_executor_job(Path(store.path).read_bytes)
    client = AsyncMock()
    client.read.return_value = snapshot
    result = await BackupManager(hass, "synthetic").create(client)
    assert result["complete"]
    assert await hass.async_add_executor_job(Path(store.path).read_bytes) == original
    items = await list_history(hass, "synthetic")
    corrupt = next(r for r in items if r["source"] == f"legacy_v{version}")
    assert corrupt["status"] == "corrupt"
    with pytest.raises(HistoryError, match="backup_corrupt"):
        await history_payload(hass, "synthetic", corrupt["id"])
    assert any(r["status"] == "complete" for r in items)
    await preserve_legacy(hass, "synthetic")
    assert len(await list_history(hass, "synthetic")) == len(items)


async def test_retention_revalidates_corrupt_newest_full(hass):
    await set_history_limit(hass, "synthetic", 2)
    a = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    b = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    await history_store(hass, "synthetic", b).async_save({"format": 2})
    await append_history(hass, "synthetic", encode_backup(Snapshot((), ())))
    await append_history(hass, "synthetic", encode_backup(Snapshot((), ())))
    assert a in {r["id"] for r in await history_index(hass, "synthetic")}
    assert (await history_payload(hass, "synthetic", a))["complete"]


async def test_orphan_after_payload_write_is_reconciled_after_restart(hass):
    await reconcile_history(hass, "synthetic")
    payload = encode_backup(full_snapshot())
    backup_id = payload["operation_id"]
    await history_store(hass, "synthetic", backup_id).async_save(payload)
    hass.data.pop(f"{DOMAIN}_history_metadata", None)
    rows = await list_history(hass, "synthetic")
    assert rows[0]["id"] == backup_id and rows[0]["status"] == "complete"
    assert rows[0]["created"] is None
    assert await history_payload(hass, "synthetic", backup_id) == payload


@pytest.mark.parametrize("damage", ["json", "schema", "missing"])
async def test_index_rebuilt_from_independent_journal(hass, damage):
    await save_backup(hass, "synthetic", full_snapshot())
    ids = {r["id"] for r in await history_index(hass, "synthetic")}
    store = history_store(hass, "synthetic")
    if damage == "json":
        await write_raw(hass, store.path, b'{"bad')
    elif damage == "schema":
        await store.async_save({"format": 99})
    else:
        await store.async_remove()
    assert {r["id"] for r in await reconcile_history(hass, "synthetic")} == ids


async def test_missing_payload_visible_and_retention_stops(hass):
    await set_history_limit(hass, "synthetic", 2)
    a = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    b = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    await history_store(hass, "synthetic", b).async_remove()
    await append_history(hass, "synthetic", encode_backup(Snapshot((), ())))
    rows = await list_history(hass, "synthetic")
    assert next(r for r in rows if r["id"] == b)["status"] == "missing"
    assert a in {r["id"] for r in rows}


@pytest.mark.parametrize("failure", ["index", "unlink"])
async def test_delete_intent_survives_failure_and_corrupt_index(hass, failure):
    backup_id = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    original_save, original_remove = Store.async_save, Store.async_remove

    async def save(store, data):
        if failure == "index" and store.key.endswith(".history.index"):
            raise OSError("synthetic disk fault")
        await original_save(store, data)

    async def remove(store):
        if failure == "unlink" and store.key.endswith(backup_id):
            raise OSError("synthetic disk fault")
        await original_remove(store)

    with (
        patch.object(Store, "async_save", save),
        patch.object(Store, "async_remove", remove),
    ):
        with pytest.raises(OSError):
            await delete_history(hass, "synthetic", backup_id)
    await write_raw(hass, history_store(hass, "synthetic").path, b'{"damaged')
    assert backup_id not in {
        r["id"] for r in await reconcile_history(hass, "synthetic")
    }
    assert (
        await hass.async_add_executor_job(
            Path(history_store(hass, "synthetic", backup_id).path).exists
        )
        is False
    )
    await preserve_legacy(hass, "synthetic")
    assert await history_index(hass, "synthetic") == []


async def test_both_registries_corrupt_fail_closed_without_resurrection(hass):
    backup_id = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    for suffix in ("index", "journal"):
        await write_raw(hass, history_store(hass, "synthetic", suffix).path, b'{"bad')
    with pytest.raises(HistoryError, match="backup_index_corrupt"):
        await list_history(hass, "synthetic")
    assert await hass.async_add_executor_job(
        Path(history_store(hass, "synthetic", backup_id).path).exists
    )


async def test_no_first_snapshot_duplication_and_retention_is_deferred(hass):
    await save_backup(hass, "synthetic", full_snapshot())
    await preserve_legacy(hass, "synthetic")
    assert len(await history_index(hass, "synthetic")) == 1
    for _ in range(3):
        await save_backup(hass, "synthetic", full_snapshot())
    await set_history_limit(hass, "synthetic", 2)
    assert len(await history_index(hass, "synthetic")) == 4
    await save_backup(hass, "synthetic", full_snapshot())
    assert len(await history_index(hass, "synthetic")) == 2


async def test_reconciliation_does_not_touch_other_entry_or_arbitrary_files(hass):
    await reconcile_history(hass, "synthetic")
    payload = encode_backup(full_snapshot())
    other = history_store(hass, "another", payload["operation_id"])
    await other.async_save(payload)
    await write_raw(
        hass, history_store(hass, "synthetic").path + ".notes", b"private synthetic"
    )
    assert await reconcile_history(hass, "synthetic") == []
    assert await other.async_load() == payload
    with pytest.raises(ValueError):
        history_store(hass, "../another")


async def test_deleted_first_compatibility_snapshot_never_reappears(hass):
    await save_backup(hass, "synthetic", full_snapshot())
    backup_id = (await history_index(hass, "synthetic"))[0]["id"]
    await delete_history(hass, "synthetic", backup_id)
    hass.data.pop(f"{DOMAIN}_history_metadata", None)
    await preserve_legacy(hass, "synthetic")
    assert await history_index(hass, "synthetic") == []
    assert (
        await Store(hass, 2, f"{DOMAIN}.synthetic.backup_v2", private=True).async_load()
        is not None
    )


async def test_committed_journal_recovers_interrupted_index_write(hass):
    await reconcile_history(hass, "synthetic")
    original = Store.async_save
    payload = encode_backup(full_snapshot())

    async def fail_index(store, data):
        if store.key.endswith(".history.index") and data["items"]:
            raise OSError("synthetic interrupted index write")
        await original(store, data)

    with patch.object(Store, "async_save", fail_index):
        with pytest.raises(OSError):
            await append_history(
                hass, "synthetic", payload, backup_id=payload["operation_id"]
            )
    hass.data.pop(f"{DOMAIN}_history_metadata", None)
    rows = await list_history(hass, "synthetic")
    assert len(rows) == 1 and rows[0]["status"] == "complete"
    assert rows[0]["id"] == payload["operation_id"]


async def test_corrupt_journal_rebuilt_from_valid_index_without_resurrection(hass):
    a = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    b = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    await delete_history(hass, "synthetic", a)
    await write_raw(hass, history_store(hass, "synthetic", "journal").path, b'{"bad')
    assert {r["id"] for r in await reconcile_history(hass, "synthetic")} == {b}
    assert (
        a in (await history_store(hass, "synthetic", "journal").async_load())["deleted"]
    )


async def test_warm_metadata_does_not_decode_all_payloads_and_detects_damage(hass):
    from custom_components.deeper_smarttunnel import history

    backup_id = await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    assert (await list_history(hass, "synthetic"))[0]["status"] == "complete"
    with patch.object(
        history, "_summary", side_effect=AssertionError("unexpected decode")
    ):
        assert (await list_history(hass, "synthetic"))[0]["status"] == "complete"
    payload = await history_payload(hass, "synthetic", backup_id)
    payload["fingerprint"] = "0" * 64
    await history_store(hass, "synthetic", backup_id).async_save(payload)
    assert (await list_history(hass, "synthetic"))[0]["status"] == "corrupt"


async def test_read_failure_stops_retention_without_deleting_anything(hass):
    from custom_components.deeper_smarttunnel import history

    for _ in range(3):
        await append_history(hass, "synthetic", encode_backup(full_snapshot()))
    await set_history_limit(hass, "synthetic", 2)
    before = await history_index(hass, "synthetic")
    with patch.object(
        history, "_metadata", side_effect=PermissionError("synthetic read failure")
    ):
        with pytest.raises(PermissionError):
            await history.prune_history(hass, "synthetic")
    assert await history_index(hass, "synthetic") == before


async def test_heavy_backup_work_and_file_helpers_run_in_executor(hass):
    import threading
    from contextlib import ExitStack

    from custom_components.deeper_smarttunnel import backup, history

    main_thread = threading.get_ident()
    calls = set()

    def checked(name, original):
        def run(*args, **kwargs):
            assert threading.get_ident() != main_thread, name
            calls.add(name)
            return original(*args, **kwargs)

        return run

    with ExitStack() as stack:
        for module, names in (
            (backup, ("encode_backup", "decode_backup")),
            (history, ("_check_json", "_scan", "_signature", "_summary")),
        ):
            for name in names:
                stack.enter_context(
                    patch.object(module, name, checked(name, getattr(module, name)))
                )
        await save_backup(hass, "synthetic", full_snapshot())
        await preserve_legacy(hass, "synthetic")
        assert (await list_history(hass, "synthetic"))[0]["complete"]
    assert {
        "encode_backup",
        "decode_backup",
        "_check_json",
        "_scan",
        "_signature",
        "_summary",
    } <= calls


async def test_overview_summary_never_decodes_all_history_or_trusts_complete(hass):
    from custom_components.deeper_smarttunnel import history

    await save_backup(hass, "synthetic", full_snapshot())
    hass.data.pop(f"{DOMAIN}_history_metadata", None)
    with patch.object(
        history, "_summary", side_effect=AssertionError("Overview decoded history")
    ):
        await preserve_legacy(hass, "synthetic")
        rows = await history.history_summary(hass, "synthetic")
    assert len(rows) == 1 and rows[0]["status"] == "unknown"
    assert "complete" not in rows[0]

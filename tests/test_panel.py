"""Native HA lifecycle, authenticated WebSocket, and append-only backup history."""

import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest
from ha_test_helpers import MockConfigEntry
from homeassistant.components.frontend import DATA_PANELS
from homeassistant.helpers.storage import Store
from test_ha import DATA, mock_client
from test_inventory import full_snapshot

from custom_components.deeper_smarttunnel.api import Snapshot
from custom_components.deeper_smarttunnel.backup import (
    BackupManager,
    encode_backup,
    load_backup,
    save_backup,
)
from custom_components.deeper_smarttunnel.const import DOMAIN
from custom_components.deeper_smarttunnel.history import (
    history_index,
    history_payload,
    history_store,
    list_history,
    set_history_limit,
)
from custom_components.deeper_smarttunnel.inventory import Category, Section
from custom_components.deeper_smarttunnel.panel import COMMAND, PANEL_PATH
from custom_components.deeper_smarttunnel.panel_data import compare_snapshots


@pytest.fixture
def hass_storage():
    """History durability/retention assertions exercise real HA Store files."""
    yield {}


@pytest.fixture(autouse=True)
def private_storage_path(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)


@pytest.fixture
async def panel_entry(hass):
    entry = MockConfigEntry(domain=DOMAIN, title="Synthetic device", data=DATA)
    entry.add_to_hass(hass)
    client = mock_client()
    client.login.return_value = client.read.return_value = full_snapshot()
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield entry, client
    if getattr(entry, "runtime_data", None) is not None:
        assert await hass.config_entries.async_unload(entry.entry_id)


async def ws_request(ws, action, entry_id=None, **extra):
    ws._panel_test_id = getattr(ws, "_panel_test_id", 0) + 1
    await ws.send_json(
        {
            "id": ws._panel_test_id,
            "type": COMMAND,
            "action": action,
            **({"entry_id": entry_id} if entry_id else {}),
            **extra,
        }
    )
    return await ws.receive_json()


async def test_panel_native_registration_reload_and_last_entry(hass, panel_entry):
    entry, client = panel_entry
    panel = hass.data[DATA_PANELS][PANEL_PATH]
    assert panel.require_admin
    assert panel.config["_panel_custom"]["module_url"].endswith("?v=0.1.3-alpha")
    second = MockConfigEntry(
        domain=DOMAIN, title="Second", data={**DATA, "url": "http://second.local"}
    )
    second.add_to_hass(hass)
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=mock_client()
    ):
        assert await hass.config_entries.async_setup(second.entry_id)
        assert len([p for p in hass.data[DATA_PANELS] if p == PANEL_PATH]) == 1
        assert await hass.config_entries.async_unload(entry.entry_id)
        assert PANEL_PATH in hass.data[DATA_PANELS]
        assert await hass.config_entries.async_unload(second.entry_id)
        assert PANEL_PATH not in hass.data[DATA_PANELS]
        assert await hass.config_entries.async_setup(entry.entry_id)
        assert PANEL_PATH in hass.data[DATA_PANELS]


async def test_ws_admin_device_inventory_and_no_filter_network_reads(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    ws = await hass_ws_client(hass)
    devices = await ws_request(ws, "devices")
    assert devices["success"] and devices["result"]["version"] == "0.1.3-alpha"
    assert len(devices["result"]["devices"]) == 1
    for category in Category:
        result = await ws_request(
            ws,
            "inventory",
            entry.entry_id,
            category=category.value,
            search="e",
            size=25,
        )
        assert result["success"]
        assert result["result"]["category"] == category.value
    client.read.assert_not_awaited()
    rendered = json.dumps(devices)
    assert DATA["password"] not in rendered and "cookie" not in rendered
    assert DATA["url"] not in rendered


@pytest.mark.parametrize(
    "action",
    [
        "devices",
        "inventory",
        "preview",
        "export",
        "backup",
        "backups",
        "download",
        "compare",
        "delete",
        "settings",
        "diagnostics",
        "refresh",
    ],
)
async def test_ws_nonadmin_rejected(
    hass, panel_entry, hass_ws_client, hass_read_only_access_token, action
):
    entry, client = panel_entry
    ws = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    result = await ws_request(ws, action, entry.entry_id)
    assert not result["success"] and result["error"]["code"] == "unauthorized"
    client.read.assert_not_awaited()


@pytest.mark.parametrize(
    "options",
    [
        {"page": 0},
        {"page": True},
        {"size": True},
        {"limit": True},
        {"size": 101},
        {"category": "fake"},
        {"search": "x" * 254},
        {"limit": 1},
        {"backup_id": "../../secrets"},
        {"csv": "x" * 2_000_001},
    ],
)
async def test_ws_request_bounds(hass, panel_entry, hass_ws_client, options):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, "inventory", entry.entry_id, **options)
    assert not result["success"]


async def test_ws_foreign_unloaded_entry_rejected(hass, panel_entry, hass_ws_client):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    for key in ("unknown", MockConfigEntry(domain="other", data={}).entry_id):
        result = await ws_request(ws, "inventory", key)
        assert not result["success"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not (await ws_request(ws, "inventory", entry.entry_id))["success"]


@pytest.mark.parametrize("category", tuple(Category))
async def test_ws_export_csv_json_preview_roundtrip(
    hass, panel_entry, hass_ws_client, category
):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    exported = await ws_request(ws, "export", entry.entry_id, category=category.value)
    assert exported["success"]
    preview = await ws_request(
        ws,
        "preview",
        entry.entry_id,
        category=category.value,
        mode="exact",
        csv=exported["result"]["content"],
    )
    assert preview["success"]
    assert preview["result"]["counts"] == {
        "additions": 0,
        "deletions": 0,
        "changes": 0,
        "unchanged": 1,
    }
    exported_json = await ws_request(
        ws, "export", entry.entry_id, category=category.value, format="json"
    )
    assert json.loads(exported_json["result"]["content"])["category"] == category.value


async def test_ws_backup_download_compare_delete_requires_confirmation(
    hass, panel_entry, hass_ws_client
):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    assert (await ws_request(ws, "backup", entry.entry_id))["success"]
    history = await ws_request(ws, "backups", entry.entry_id)
    backup_id = history["result"]["items"][0]["id"]
    result = await ws_request(
        ws, "download", entry.entry_id, backup_id=backup_id, format="json"
    )
    assert json.loads(result["result"]["content"])["format"] == 2
    result = await ws_request(ws, "compare", entry.entry_id, backup_id=backup_id)
    assert result["success"]
    assert result["result"]["sections"]["smart_domain"]["unchanged"]
    assert not (await ws_request(ws, "delete", entry.entry_id, backup_id=backup_id))[
        "success"
    ]
    assert (
        await ws_request(
            ws, "delete", entry.entry_id, backup_id=backup_id, confirm=True
        )
    )["success"]


async def test_history_preserves_original_v2_and_reads_latest(hass):
    initial = encode_backup(full_snapshot())
    await Store(hass, 2, f"{DOMAIN}.synthetic.backup_v2", private=True).async_save(
        initial
    )
    await save_backup(hass, "synthetic", Snapshot((), ()))
    assert await Store(hass, 2, f"{DOMAIN}.synthetic.backup_v2").async_load() == initial
    assert (await load_backup(hass, "synthetic")).routes == ()
    items = await list_history(hass, "synthetic")
    assert len(items) == 2
    migrated = next(i for i in items if i["source"] == "legacy_v2")
    assert migrated["created"] is None
    assert (await history_payload(hass, "synthetic", migrated["id"])) == initial


async def test_history_retention_keeps_last_full_and_legacy(hass):
    await Store(hass, 2, f"{DOMAIN}.synthetic.backup_v2", private=True).async_save(
        encode_backup(full_snapshot())
    )
    await set_history_limit(hass, "synthetic", 2)
    await save_backup(hass, "synthetic", full_snapshot())
    for _ in range(4):
        await save_backup(hass, "synthetic", Snapshot((), ()))
    items = await list_history(hass, "synthetic")
    regular = [r for r in items if r["source"] == "panel"]
    assert len(regular) == 2
    assert any(r["complete"] for r in regular)
    assert any(r["source"] == "legacy_v2" for r in items)


async def test_corrupted_history_is_visible_and_not_exported(hass):
    await save_backup(hass, "synthetic", full_snapshot())
    item = (await history_index(hass, "synthetic"))[-1]
    await history_store(hass, "synthetic", item["id"]).async_save(
        {"format": 2, "damaged": True}
    )
    assert (await list_history(hass, "synthetic"))[0]["status"] == "corrupt"
    with pytest.raises(ValueError):
        await history_payload(hass, "synthetic", item["id"])


async def test_history_index_write_failure_not_reported_success(hass):
    original = Store.async_save

    async def save(self, data):
        if self.key.endswith(".history.index"):
            return
        return await original(self, data)

    with patch.object(Store, "async_save", save):
        with pytest.raises(ValueError, match="index verification"):
            await save_backup(hass, "synthetic", full_snapshot())


def test_partial_comparison_never_invents_deletions():
    a = full_snapshot()
    b = Snapshot(a.routes, a.tunnels, (Section(Category.DIRECT_DOMAIN, "unavailable"),))
    result = compare_snapshots(a, b)
    for category in ("direct_domain", "smart_ip", "direct_ip"):
        assert result["sections"][category]["comparable"] is False
        assert "deletions" not in result["sections"][category]


async def test_history_concurrency_is_serialized(hass):
    manager = BackupManager(hass, "synthetic")
    client = AsyncMock()
    client.read.return_value = full_snapshot()
    await asyncio.gather(manager.create(client), manager.create(client))
    items = await list_history(hass, "synthetic")
    assert len([r for r in items if r["source"] == "panel"]) == 2


async def test_failed_registration_does_not_break_sensors_or_remove_foreign_panel(hass):
    from homeassistant.components import frontend
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, DOMAIN, {})
    frontend.async_register_built_in_panel(
        hass, component_name="history", frontend_url_path=PANEL_PATH
    )
    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=mock_client()
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert len(hass.states.async_all("sensor")) == 5
        assert await hass.config_entries.async_unload(entry.entry_id)
        assert hass.data[DATA_PANELS][PANEL_PATH].component_name == "history"


async def test_stale_snapshot_is_explicit_after_refresh_failure(
    hass, panel_entry, hass_ws_client
):
    from custom_components.deeper_smarttunnel.errors import DeviceUnavailable

    entry, client = panel_entry
    ws = await hass_ws_client(hass)
    client.read.side_effect = DeviceUnavailable()
    result = await ws_request(ws, "refresh", entry.entry_id)
    assert result["success"]
    assert result["result"]["stale"] is True
    assert result["result"]["available"] is False
    assert result["result"]["counts"]["smart_domain"] == 1


async def test_deleted_legacy_history_does_not_reappear(hass):
    from custom_components.deeper_smarttunnel.history import (
        delete_history,
        preserve_legacy,
    )

    await Store(hass, 2, f"{DOMAIN}.synthetic.backup_v2", private=True).async_save(
        encode_backup(full_snapshot())
    )
    await save_backup(hass, "synthetic", full_snapshot())
    await preserve_legacy(hass, "synthetic")
    legacy = next(
        r for r in await history_index(hass, "synthetic") if r["source"] == "legacy_v2"
    )
    await delete_history(hass, "synthetic", legacy["id"])
    await preserve_legacy(hass, "synthetic")
    assert legacy["id"] not in {r["id"] for r in await history_index(hass, "synthetic")}
    assert (
        await Store(hass, 2, f"{DOMAIN}.synthetic.backup_v2").async_load() is not None
    )


async def test_backup_schema_with_secret_field_cannot_be_exported(hass):
    from custom_components.deeper_smarttunnel.backup import decode_backup

    payload = encode_backup(full_snapshot())
    payload["password"] = "synthetic-secret"
    with pytest.raises(ValueError):
        decode_backup(payload)


async def test_history_reload_survives_new_manager(hass):
    first = BackupManager(hass, "synthetic")
    client = AsyncMock()
    client.read.return_value = full_snapshot()
    await first.create(client)
    await first.close()
    second = BackupManager(hass, "synthetic")
    before = await history_index(hass, "synthetic")
    await second.create(client)
    assert {r["id"] for r in before} <= {
        r["id"] for r in await history_index(hass, "synthetic")
    }
    await second.close()


async def test_ws_isolates_entry_inventory_and_history(
    hass, panel_entry, hass_ws_client
):
    from custom_components.deeper_smarttunnel.models import Route

    first, _ = panel_entry
    second = MockConfigEntry(
        domain=DOMAIN,
        title="Second device",
        data={**DATA, "url": "http://second.local"},
    )
    second.add_to_hass(hass)
    client = mock_client()
    client.login.return_value = client.read.return_value = Snapshot(
        (Route("second.example", "", "", "US"),), ("US",)
    )
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(second.entry_id)
        ws = await hass_ws_client(hass)
        a = await ws_request(ws, "inventory", first.entry_id)
        b = await ws_request(ws, "inventory", second.entry_id)
        assert a["result"]["rows"][0]["domain"] == "smart.example"
        assert b["result"]["rows"][0]["domain"] == "second.example"
        assert (await ws_request(ws, "backup", first.entry_id))["success"]
        assert (await ws_request(ws, "backups", second.entry_id))["result"][
            "items"
        ] == []
        assert await hass.config_entries.async_unload(second.entry_id)


async def test_existing_other_integration_entry_is_not_accessible(
    hass, panel_entry, hass_ws_client
):
    other = MockConfigEntry(domain="other", data={})
    other.add_to_hass(hass)
    other.runtime_data = object()
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, "inventory", other.entry_id)
    assert not result["success"]


async def test_invalid_ws_parameters_never_log_csv(
    hass, panel_entry, hass_ws_client, caplog
):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    secret = "private-list-sentinel.example"
    result = await ws_request(ws, "preview", entry.entry_id, csv=secret, page=0)
    assert not result["success"]
    assert secret not in caplog.text


async def test_history_index_extra_secret_is_not_serialized(hass):
    from custom_components.deeper_smarttunnel.history import list_history

    await save_backup(hass, "synthetic", full_snapshot())
    index = await history_store(hass, "synthetic").async_load()
    index["items"][0]["password"] = "synthetic-secret"
    await history_store(hass, "synthetic").async_save(index)
    recovered = await list_history(hass, "synthetic")
    assert recovered and "synthetic-secret" not in str(recovered)
    assert all("password" not in row for row in recovered)


@pytest.mark.parametrize(
    "category,csv_text",
    [("smart_domain", "unknown.example,,,ZZZ"), ("smart_ip", "192.0.2.1,ZZZ")],
)
async def test_unknown_tunnel_has_physical_line(
    hass, panel_entry, hass_ws_client, category, csv_text
):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(
        ws, "preview", entry.entry_id, category=category, csv=csv_text
    )
    assert result["error"]["code"] == "csv_unknown_tunnel"
    assert result["error"]["message"] == "line:1"


async def test_duplicate_csv_reports_both_lines(hass, panel_entry, hass_ws_client):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(
        ws,
        "preview",
        entry.entry_id,
        csv="duplicate.example,AMN,US,US\nduplicate.example,EUN,LV,US",
    )
    assert result["error"]["code"] == "csv_conflicting_duplicate"
    assert result["error"]["message"] == "line:2;first:1"


async def test_successful_ws_frames_are_redacted_but_unrelated_logs_remain(
    hass, panel_entry, hass_ws_client, caplog
):
    import logging

    from custom_components.deeper_smarttunnel.panel_privacy import (
        PRIVACY_FILTER,
        TRAFFIC_LOGGER,
        install_panel_privacy,
    )

    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, "export", entry.entry_id, format="json")
    assert result["success"] and "smart.example" in result["result"]["content"]
    assert "smart.example" not in caplog.text
    logger = logging.getLogger(TRAFFIC_LOGGER)
    logger.warning(
        "Unrelated frame %s",
        {"type": "other/integration", "value": "unrelated-visible"},
    )
    assert "unrelated-visible" in caplog.text
    install_panel_privacy()
    assert len([item for item in logger.filters if item.name == PRIVACY_FILTER]) == 1


@pytest.mark.parametrize("failure", ["setup", "registration"])
async def test_panel_failure_preserves_sensors_and_actions(hass, failure):
    entry = MockConfigEntry(domain=DOMAIN, title="Synthetic device", data=DATA)
    entry.add_to_hass(hass)
    client = mock_client()
    client.login.return_value = client.read.return_value = full_snapshot()
    target = (
        "custom_components.deeper_smarttunnel.setup_panel"
        if failure == "setup"
        else (
            "custom_components.deeper_smarttunnel.panel."
            "panel_custom.async_register_panel"
        )
    )
    with (
        patch("custom_components.deeper_smarttunnel.AtomOSClient", return_value=client),
        patch(target, side_effect=OSError("synthetic panel fault")),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        assert len(hass.states.async_all("sensor")) == 5
        assert all(
            hass.services.has_service(DOMAIN, service)
            for service in ("preview", "export", "backup")
        )
        assert await hass.config_entries.async_unload(entry.entry_id)

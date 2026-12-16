"""Synthetic multi-list inventory; vendor UI evidence is not a hardware test."""

import asyncio
from dataclasses import asdict
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers.storage import Store

from custom_components.deeper_smarttunnel.api import (
    LOGIN,
    ROUTING_PATHS,
    SOFTWARE,
    TUNNELS,
    WHITELIST,
    AtomOSClient,
    Snapshot,
)
from custom_components.deeper_smarttunnel.backup import (
    decode_backup,
    encode_backup,
    load_backup,
    migrate_backup,
    save_backup,
)
from custom_components.deeper_smarttunnel.category_csv import (
    CsvValidationError,
    export_category_csv,
    parse_category_csv,
    plan_category,
)
from custom_components.deeper_smarttunnel.const import DOMAIN
from custom_components.deeper_smarttunnel.errors import (
    DeviceUnavailable,
    SessionExpired,
    UnsafeDestination,
)
from custom_components.deeper_smarttunnel.inventory import (
    Category,
    DirectDomain,
    DirectIP,
    Section,
    SmartIP,
)
from custom_components.deeper_smarttunnel.models import Route
from custom_components.deeper_smarttunnel.planning import fingerprint

CATEGORIES = tuple(ROUTING_PATHS)
RECORDS = {
    Category.SMART_DOMAIN: Route("smart.example", "", "", "US"),
    Category.DIRECT_DOMAIN: DirectDomain("direct.example"),
    Category.SMART_IP: SmartIP("192.0.2.1", "US"),
    Category.DIRECT_IP: DirectIP("198.51.100.1"),
}
ROWS = {
    Category.DIRECT_DOMAIN: {"domainName": "direct.example"},
    Category.SMART_IP: {"ip": "192.0.2.1", "tunnelCode": "US"},
    Category.DIRECT_IP: {"ip": "198.51.100.1"},
}


@pytest.fixture
def hass_storage():
    """Backup durability uses real HA Store files, not virtual persistence."""
    yield {}


@pytest.fixture(autouse=True)
def private_storage_path(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)


def full_snapshot():
    return Snapshot(
        (RECORDS[Category.SMART_DOMAIN],),
        ("US",),
        tuple(Section(c, "available", (RECORDS[c],)) for c in CATEGORIES),
    )


def transport(payloads=None):
    async def request(method, path, **kwargs):
        assert method == "GET" or (method == "POST" and path == LOGIN)
        if path == LOGIN:
            return {"success": True}
        if path == TUNNELS:
            return [{"tunnelCode": "US"}]
        if path == SOFTWARE:
            return {"softwareVersion": "2.0.6.h3"}
        if path in {"/api/admin/getDeviceId", "/api/system-info/hardware-info"}:
            return {"deviceId": "synthetic-inventory"}
        if path == WHITELIST:
            return {"list": [], "total": 0}
        category = next(c for c, p in ROUTING_PATHS.items() if p == path)
        if payloads is not None:
            return payloads
        return {
            "list": [ROWS[category]] if kwargs["params"]["pageNo"] == 1 else [],
            "total": 1,
        }

    return request


async def test_expanded_inventory_reads_all_pages_and_no_writes():
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    client._request = AsyncMock(side_effect=transport())
    try:
        snapshot = await client.login()
        assert snapshot.complete
        for category in CATEGORIES:
            assert snapshot.section(category).records == (RECORDS[category],)
        assert (
            client._request.call_count == 10
        )  # login + Smart + tunnels + firmware + 3*2 pages
        assert sum(c.args[0] == "POST" for c in client._request.call_args_list) == 1
    finally:
        await client.close()


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize(
    "payload,error",
    [
        ({}, "missing_fields"),
        ({"list": []}, "completeness_unproven"),
        ({"list": [], "total": 1}, "pagination_error"),
        ({"list": [], "total": True}, "pagination_error"),
        ({"list": [], "total": 0, "pageNo": 2}, "pagination_error"),
        ({"list": [{}], "total": 1}, "missing_fields"),
        ({"list": [], "total": 0, "error": "synthetic"}, "business_error"),
        ([], "unknown_response"),
    ],
)
async def test_invalid_new_list_is_unavailable_not_empty(category, payload, error):
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    base = transport()

    async def request(method, path, **kwargs):
        if path == ROUTING_PATHS[category]:
            return payload
        return await base(method, path, **kwargs)

    client._request = AsyncMock(side_effect=request)
    try:
        snapshot = await client.read()
        assert snapshot.section(category).status == "unavailable"
        assert snapshot.section(category).error == error
        assert not snapshot.complete
        assert snapshot.section(Category.SMART_DOMAIN).status == "available"
    finally:
        await client.close()


@pytest.mark.parametrize("category", CATEGORIES)
async def test_duplicate_and_repeated_pages_rejected(category):
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    client._request = AsyncMock(return_value={"list": [ROWS[category]], "total": 2})
    try:
        from custom_components.deeper_smarttunnel.errors import PaginationError

        with pytest.raises(PaginationError):
            await client._read_section(category, ROUTING_PATHS[category])
    finally:
        await client.close()


async def test_empty_new_lists_are_available():
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    client._request = AsyncMock(side_effect=transport({"list": [], "total": 0}))
    try:
        snapshot = await client.read()
        assert snapshot.complete
        assert all(snapshot.section(c).records == () for c in Category)
    finally:
        await client.close()


async def test_extended_session_expiry_recovers_once_for_concurrent_requests():
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    base = transport()
    expired = True

    async def request(method, path, **kwargs):
        nonlocal expired
        await asyncio.sleep(0)
        if path == ROUTING_PATHS[Category.DIRECT_DOMAIN] and expired:
            expired = False
            raise SessionExpired()
        return await base(method, path, **kwargs)

    client._request = AsyncMock(side_effect=request)
    try:
        snapshots = await asyncio.wait_for(
            asyncio.gather(client.read(), client.read()), 5
        )
        assert all(s.complete for s in snapshots)
        assert client.recoveries == 1
        assert sum(c.args[1] == LOGIN for c in client._request.call_args_list) == 1
    finally:
        await client.close()


@pytest.mark.parametrize(
    "error,propagates", [(DeviceUnavailable(), False), (UnsafeDestination(), True)]
)
async def test_extended_connection_and_security_failures(error, propagates):
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    base = transport()

    async def request(method, path, **kwargs):
        if path in ROUTING_PATHS.values():
            raise error
        return await base(method, path, **kwargs)

    client._request = request
    try:
        if propagates:
            with pytest.raises(type(error)):
                await client.read()
        else:
            assert not (await client.read()).complete
    finally:
        await client.close()


@pytest.mark.parametrize("category", tuple(Category))
def test_csv_roundtrip_and_category_exact_isolation(category):
    snapshot = full_snapshot()
    section = snapshot.section(category)
    content = export_category_csv(section)
    parsed = parse_category_csv(("\ufeff" + content).encode(), category)
    assert parsed == section.records
    preview = plan_category(snapshot, parsed, category, mode="exact")
    assert preview.target == section.records
    assert not preview.additions and not preview.deletions and not preview.changes
    assert snapshot == full_snapshot()
    for other in Category:
        if other != category:
            assert snapshot.section(other) == full_snapshot().section(other)
    with pytest.raises(ValueError):
        plan_category(snapshot, (), category, mode="exact")


@pytest.mark.parametrize("category", CATEGORIES)
def test_unknown_not_empty_and_wrong_category_rejected(category):
    snapshot = Snapshot((), ())
    assert snapshot.section(category).status == "unknown"
    with pytest.raises(ValueError):
        export_category_csv(snapshot.section(category))
    with pytest.raises(ValueError):
        plan_category(snapshot, (), category)
    with pytest.raises(ValueError):
        Section(category, "available", (RECORDS[Category.SMART_DOMAIN],))


@pytest.mark.parametrize(
    "content,category,reason,line",
    [
        (b"bad", Category.DIRECT_DOMAIN, "invalid_domain", 1),
        (b"one.example,!,US,US", Category.SMART_DOMAIN, "invalid_region", 1),
        (b"one.example,AMN,!,US", Category.SMART_DOMAIN, "invalid_country", 1),
        (b"one.example,AMN,US,!", Category.SMART_DOMAIN, "invalid_tunnel", 1),
        (b"192.0.2.1,!", Category.SMART_IP, "invalid_tunnel", 1),
        (b"one.example\ntwo.example,extra", Category.DIRECT_DOMAIN, "column_count", 2),
        (b"192.0.2.1/24,US", Category.SMART_IP, "invalid_ip", 1),
        (b"fe80::1%eth0", Category.DIRECT_IP, "invalid_ip", 1),
        (b"192.0.2.1,US\n192.0.2.1,DE", Category.SMART_IP, "conflicting_duplicate", 2),
        (b"\xff", Category.DIRECT_IP, "invalid_encoding_or_csv", 0),
        (b"bad,AMN,US,US", Category.SMART_DOMAIN, "invalid_domain", 1),
    ],
)
def test_structured_csv_errors(content, category, reason, line):
    with pytest.raises(CsvValidationError) as err:
        parse_category_csv(content, category)
    assert (err.value.reason, err.value.line) == (reason, line)
    assert "192.0.2" not in str(err.value)


def test_backup_v2_roundtrip_and_tamper_detection():
    snapshot = full_snapshot()
    payload = encode_backup(snapshot)
    assert payload["complete"] is True
    assert decode_backup(payload) == snapshot
    payload["sections"]["direct_domain"]["records"] = []
    with pytest.raises(ValueError):
        decode_backup(payload)


async def test_legacy_migration_retains_original_and_unknown_sections(hass):
    snapshot = full_snapshot()
    legacy = {
        "format": 1,
        "routes": [asdict(r) for r in snapshot.routes],
        "tunnels": list(snapshot.tunnels),
        "fingerprint": fingerprint(snapshot.routes),
    }
    store = Store(hass, 1, f"{DOMAIN}.synthetic.backup", private=True)
    await store.async_save(legacy)
    migrated = await migrate_backup(hass, "synthetic")
    assert migrated.routes == snapshot.routes
    assert not migrated.complete
    assert (await load_backup(hass, "synthetic")) == migrated
    assert await Store(hass, 1, f"{DOMAIN}.synthetic.backup").async_load() == legacy
    assert await migrate_backup(hass, "synthetic") == migrated


async def test_failed_migration_preserves_v1(hass):
    snapshot = full_snapshot()
    legacy = {
        "format": 1,
        "routes": [asdict(r) for r in snapshot.routes],
        "tunnels": [],
        "fingerprint": fingerprint(snapshot.routes),
    }
    await Store(hass, 1, f"{DOMAIN}.synthetic.backup").async_save(legacy)
    with patch(
        "custom_components.deeper_smarttunnel.backup.Store.async_save", new=AsyncMock()
    ):
        with pytest.raises(ValueError, match="verification"):
            await migrate_backup(hass, "synthetic")
    assert await Store(hass, 1, f"{DOMAIN}.synthetic.backup").async_load() == legacy


async def test_partial_backup_is_never_complete(hass):
    snapshot = Snapshot((), ())
    response = await save_backup(hass, "synthetic", snapshot)
    assert response["complete"] is False
    assert not (await load_backup(hass, "synthetic")).complete
    assert (
        encode_backup(snapshot)["fingerprint"]
        != encode_backup(full_snapshot())["fingerprint"]
    )


@pytest.mark.parametrize("category", tuple(Category))
def test_exact_replaces_only_selected_category(category):
    replacement = {
        Category.SMART_DOMAIN: Route("replacement.example", "", "", "US"),
        Category.DIRECT_DOMAIN: DirectDomain("replacement.example"),
        Category.SMART_IP: SmartIP("203.0.113.1", "US"),
        Category.DIRECT_IP: DirectIP("203.0.113.2"),
    }[category]
    snapshot = full_snapshot()
    preview = plan_category(snapshot, (replacement,), category, mode="exact")
    assert preview.deletions == (RECORDS[category],)
    assert preview.additions == (replacement,)
    assert preview.target == (replacement,)
    assert all(
        row not in preview.deletions for c, row in RECORDS.items() if c != category
    )
    assert snapshot == full_snapshot()


@pytest.mark.parametrize("category", CATEGORIES)
async def test_new_lists_1053_complete_and_bounded(category):
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)

    async def request(method, path, **kwargs):
        assert method == "GET" and path == ROUTING_PATHS[category]
        start = (kwargs["params"]["pageNo"] - 1) * 100
        rows = []
        for i in range(start, min(start + 100, 1053)):
            if category == Category.DIRECT_DOMAIN:
                rows.append({"domainName": f"rule{i}.example"})
            else:
                # Documentation IPv6 range, generated synthetically.
                rows.append({"ip": f"2001:db8::{i + 1:x}", "tunnelCode": "US"})
        return {"list": rows, "total": 1053}

    client._request = AsyncMock(side_effect=request)
    try:
        records = await client._read_section(category, ROUTING_PATHS[category])
        assert len(records) == 1053
        assert client._request.call_count == 12
    finally:
        await client.close()


async def test_expanded_coordinator_reuses_initial_snapshot(hass):
    from ha_test_helpers import MockConfigEntry
    from test_ha import DATA

    from custom_components.deeper_smarttunnel.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    client._request = AsyncMock(side_effect=transport())
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.runtime_data.data.complete
        assert entry.runtime_data.data.firmware == "2.0.6.h3"
        assert client._request.call_count == 12
        assert sum(c.args[1] == LOGIN for c in client._request.call_args_list) == 1
        states = hass.states.async_all("sensor")
        assert len(states) == 5
        assert sorted(s.state for s in states) == ["0", "1", "1", "1", "1"]
        diagnostic = await async_get_config_entry_diagnostics(hass, entry)
        assert "direct.example" not in str(diagnostic)
        assert "192.0.2" not in str(diagnostic)
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_backup_cancellation_drains_migration(hass):
    from custom_components.deeper_smarttunnel.backup import BackupManager

    manager = BackupManager(hass, "synthetic")
    started, finish = asyncio.Event(), asyncio.Event()
    client = AsyncMock()
    client.read.return_value = full_snapshot()

    async def migrate(*args):
        started.set()
        await finish.wait()

    with patch(
        "custom_components.deeper_smarttunnel.backup.migrate_backup",
        side_effect=migrate,
    ):
        task = asyncio.create_task(manager.create(client))
        await started.wait()
        task.cancel()
        await asyncio.sleep(0)
        assert manager.lock.locked()
        finish.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not manager.lock.locked()
        assert (await load_backup(hass, "synthetic")).complete


@pytest.mark.parametrize("category", tuple(Category))
async def test_export_action_requires_admin_and_is_category_scoped(
    hass, hass_admin_user, hass_read_only_user, category
):
    from ha_test_helpers import MockConfigEntry
    from homeassistant.core import Context
    from homeassistant.exceptions import Unauthorized
    from test_ha import DATA, mock_client

    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    client = mock_client()
    client.login.return_value = client.read.return_value = full_snapshot()
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        for user in (None, hass_read_only_user):
            with pytest.raises(Unauthorized):
                await hass.services.async_call(
                    DOMAIN,
                    "export",
                    {"entry_id": entry.entry_id, "category": category.value},
                    blocking=True,
                    return_response=True,
                    context=Context(user_id=user.id if user else None),
                )
        response = await hass.services.async_call(
            DOMAIN,
            "export",
            {"entry_id": entry.entry_id, "category": category.value},
            blocking=True,
            return_response=True,
            context=Context(user_id=hass_admin_user.id),
        )
        assert response["category"] == category.value
        assert parse_category_csv(response["csv"].encode(), category) == (
            RECORDS[category],
        )
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_preview_category_and_csv_error_metadata(hass, hass_admin_user):
    from ha_test_helpers import MockConfigEntry
    from homeassistant.core import Context
    from homeassistant.exceptions import HomeAssistantError
    from test_ha import DATA, mock_client

    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    client = mock_client()
    client.login.return_value = client.read.return_value = full_snapshot()
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        context = Context(user_id=hass_admin_user.id)
        response = await hass.services.async_call(
            DOMAIN,
            "preview",
            {
                "entry_id": entry.entry_id,
                "category": "direct_domain",
                "mode": "exact",
                "csv": "replacement.example",
            },
            blocking=True,
            return_response=True,
            context=context,
        )
        assert response["category"] == "direct_domain"
        assert response["deletions"] == [{"domain": "direct.example"}]
        assert response["additions"] == [{"domain": "replacement.example"}]
        with pytest.raises(HomeAssistantError) as err:
            await hass.services.async_call(
                DOMAIN,
                "preview",
                {
                    "entry_id": entry.entry_id,
                    "category": "direct_domain",
                    "csv": "private-invalid",
                },
                blocking=True,
                return_response=True,
                context=context,
            )
        assert err.value.translation_key == "csv_invalid_domain"
        assert err.value.translation_placeholders == {"line": "1"}
        assert "private-invalid" not in str(err.value)
        client.read.return_value = Snapshot((), ())
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                DOMAIN,
                "export",
                {"entry_id": entry.entry_id, "category": "direct_domain"},
                blocking=True,
                return_response=True,
                context=context,
            )
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    "error_class", ["tls_error", "certificate_fingerprint_mismatch"]
)
async def test_new_lists_cannot_hide_tls_failure(error_class):
    from custom_components.deeper_smarttunnel.errors import (
        CertificateFingerprintMismatch,
        TlsError,
    )

    error = (
        TlsError() if error_class == "tls_error" else CertificateFingerprintMismatch()
    )
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    base = transport()

    async def request(method, path, **kwargs):
        if path == ROUTING_PATHS[Category.SMART_IP]:
            raise error
        return await base(method, path, **kwargs)

    client._request = request
    try:
        with pytest.raises(TlsError):
            await client.read()
    finally:
        await client.close()


@pytest.mark.parametrize("version", [None, {}, "device-secret", "2.0.6.h3", "2.0.6.h2"])
async def test_capabilities_are_observed_not_guessed_from_firmware(version):
    client = AtomOSClient("http://device.local", "a", "b", expanded_inventory=True)
    base = transport({"list": [], "total": 0})

    async def request(method, path, **kwargs):
        if path == SOFTWARE:
            return {"softwareVersion": version}
        return await base(method, path, **kwargs)

    client._request = request
    try:
        snapshot = await client.read()
        assert snapshot.complete
        assert snapshot.firmware == (
            version if isinstance(version, str) and version.startswith("2.") else None
        )
        assert decode_backup(encode_backup(snapshot)).firmware == snapshot.firmware
    finally:
        await client.close()

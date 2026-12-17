"""HA regression tests for masking, stable IDs, startup and diagnostics."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from ha_test_helpers import MockConfigEntry
from homeassistant.core import CoreState
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import TextSelectorType
from test_ha import DATA, SNAPSHOT, mock_client

from custom_components.deeper_smarttunnel.api import (
    LOGIN,
    TUNNELS,
    WHITELIST,
    AtomOSClient,
)
from custom_components.deeper_smarttunnel.backup import BackupManager, save_backup
from custom_components.deeper_smarttunnel.const import DOMAIN
from custom_components.deeper_smarttunnel.diagnostics import (
    async_get_config_entry_diagnostics,
    sanitize_diagnostics,
)
from custom_components.deeper_smarttunnel.errors import CompletenessError
from custom_components.deeper_smarttunnel.response import response_shape


@pytest.mark.parametrize("source", ["reconfigure", "reauth"])
async def test_flow_prefills_only_nonsecret_parameters(hass, source):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=DATA["url"])
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": source, "entry_id": entry.entry_id},
        data=entry.data if source == "reauth" else None,
    )
    fields = {
        key.schema: (key, selector)
        for key, selector in result["data_schema"].schema.items()
    }
    assert fields["url"][0].description["suggested_value"] == DATA["url"]
    assert fields["username"][0].description["suggested_value"] == DATA["username"]
    key, selector = fields["password"]
    assert selector.config["type"] == TextSelectorType.PASSWORD
    assert not key.description or "suggested_value" not in key.description
    assert DATA["password"] not in str(result["data_schema"])


@pytest.mark.parametrize("source", ["reconfigure", "reauth"])
async def test_reconfigure_entity_ids_unchanged(hass, source):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=DATA["url"])
    entry.add_to_hass(hass)
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient",
        side_effect=[mock_client(), mock_client()],
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        registry = er.async_get(hass)
        before = [
            (e.entity_id, e.unique_id)
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        ]
        with patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=mock_client(),
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": source, "entry_id": entry.entry_id},
                data={**DATA, "password": "new-synthetic"}
                if source == "reconfigure"
                else entry.data,
            )
            if source == "reauth":
                result = await hass.config_entries.flow.async_configure(
                    result["flow_id"], {**DATA, "password": "new-synthetic"}
                )
            assert result["reason"] == f"{source}_successful"
        await hass.async_block_till_done()
        after = [
            (e.entity_id, e.unique_id)
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        ]
        assert len(before) == 5 and after == before
        assert {uid for _, uid in before} >= {
            f"{entry.entry_id}_domains",
            f"{entry.entry_id}_tunnels",
        }
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_startup_exact_request_count(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=DATA["url"])
    entry.add_to_hass(hass)
    client = AtomOSClient(
        **{
            "url": DATA["url"],
            "username": DATA["username"],
            "password": DATA["password"],
        }
    )

    async def request(method, path, **kwargs):
        if path == LOGIN:
            assert method == "POST"
            return {"success": True}
        assert method == "GET"
        if path in {"/api/admin/getDeviceId", "/api/system-info/hardware-info"}:
            return {"deviceId": "synthetic-startup"}
        if path == TUNNELS:
            return [{"tunnelCode": "US"}]
        start = (kwargs["params"]["pageNo"] - 1) * 100
        return {
            "total": 1053,
            "list": [
                {
                    "domainName": f"domain{i}.example",
                    "regionCode": "AMN",
                    "countryCode": "US",
                    "tunnelCode": "US",
                }
                for i in range(start, min(1053, start + 100))
            ],
        }

    client._request = AsyncMock(side_effect=request)
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert (
            client._request.call_count == 16
        )  # login + 12 pages + tunnels + 2 identity reads
        assert sum(c.args[1] == WHITELIST for c in client._request.call_args_list) == 12
        assert len(entry.runtime_data.data.routes) == 1053
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_backup_creation_serializes_and_close_drains(hass):
    manager = BackupManager(hass, "synthetic")
    client = mock_client()
    started, release = asyncio.Event(), asyncio.Event()
    active = 0
    calls = 0

    async def persist(*args):
        nonlocal active, calls
        active += 1
        calls += 1
        assert active == 1
        started.set()
        await release.wait()
        active -= 1
        return {"domains": 1}

    with patch(
        "custom_components.deeper_smarttunnel.backup.save_backup", side_effect=persist
    ):
        first = asyncio.create_task(manager.create(client))
        await started.wait()
        second = asyncio.create_task(manager.create(client))
        await asyncio.sleep(0)
        assert calls == 1
        release.set()
        assert (
            await asyncio.wait_for(asyncio.gather(first, second), 1)
            == [{"domains": 1}] * 2
        )
    await manager.close()
    with pytest.raises(ValueError, match="closed"):
        await manager.create(client)


async def test_backup_failure_not_success_and_lock_released(hass):
    manager = BackupManager(hass, "synthetic")
    with patch(
        "custom_components.deeper_smarttunnel.backup.save_backup",
        side_effect=OSError("synthetic failure"),
    ):
        with pytest.raises(OSError):
            await manager.create(mock_client())
    assert not manager.lock.locked()
    with patch(
        "custom_components.deeper_smarttunnel.backup.save_backup",
        return_value={"domains": 1},
    ):
        assert await manager.create(mock_client()) == {"domains": 1}


async def test_backup_shutdown_does_not_report_persisted_success(hass):
    hass.set_state(CoreState.stopping)
    with pytest.raises(ValueError, match="shutdown"):
        await save_backup(hass, "synthetic", SNAPSHOT)
    hass.set_state(CoreState.not_running)


async def test_loaded_and_failed_diagnostics_are_redacted(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=DATA["url"])
    entry.add_to_hass(hass)
    client = AtomOSClient(DATA["url"], DATA["username"], DATA["password"])
    client.response_shapes["whitelist"] = response_shape(
        {
            "list": [{"domainName": "private-domain.example", "tunnelCode": "US"}],
            "token": "private-token",
            "cookies": "private-cookie",
            "url": "private-address",
        }
    )
    client._request = AsyncMock(side_effect=[{"success": True}, {"list": []}])
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["loaded"] is False
    assert result["last_error"] == "completeness_unproven"
    assert "whitelist" in result["response_shapes"]
    for value in (
        DATA["url"],
        DATA["username"],
        DATA["password"],
        "private-domain.example",
        "private-token",
        "private-cookie",
        "private-address",
    ):
        assert value not in json.dumps(result)
    # The loaded path never serializes the config entry either.
    entry.runtime_data = MagicMock(
        client=MagicMock(diagnostics=MagicMock(return_value=client.diagnostics()))
    )
    assert (await async_get_config_entry_diagnostics(hass, entry))["loaded"] is True
    del entry.runtime_data


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {
            "last_error": [],
            "last_auth_event": {},
            "response_shapes": {
                "whitelist": {
                    "type": [],
                    "fields": {"synthetic-token": {"value": "secret"}},
                }
            },
        },
    ],
)
def test_cached_diagnostics_untrusted_values(payload):
    assert "secret" not in str(sanitize_diagnostics(payload))


async def test_stale_identical_backup_cannot_prove_new_write(hass):
    await save_backup(hass, "synthetic", SNAPSHOT)
    with patch(
        "custom_components.deeper_smarttunnel.backup.Store.async_save",
        new_callable=AsyncMock,
    ):
        with pytest.raises(ValueError, match="verification"):
            await save_backup(hass, "synthetic", SNAPSHOT)


async def test_cancelled_backup_keeps_lock_until_disk_write_drains(hass):
    manager = BackupManager(hass, "synthetic")
    started, release = asyncio.Event(), asyncio.Event()

    async def persist(*args):
        started.set()
        await release.wait()
        return {"domains": 1}

    with patch(
        "custom_components.deeper_smarttunnel.backup.save_backup", side_effect=persist
    ):
        task = asyncio.create_task(manager.create(mock_client()))
        await started.wait()
        task.cancel()
        await asyncio.sleep(0)
        assert manager.lock.locked()
        close = asyncio.create_task(manager.close())
        await asyncio.sleep(0)
        assert not close.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        await close
        assert manager.closed


async def test_user_flow_never_prefills_rejected_password(hass):
    client = mock_client()
    client.login.side_effect = CompletenessError()
    with patch(
        "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
        return_value=client,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data=DATA
        )
    assert result["errors"]["base"] == "completeness_unproven"
    for key in result["data_schema"].schema:
        if key.schema == "password":
            assert not key.description or "suggested_value" not in key.description


async def test_native_diagnostics_download_requires_admin(hass_read_only_user):
    from aiohttp.test_utils import make_mocked_request
    from homeassistant.components.diagnostics import DownloadDiagnosticsView
    from homeassistant.exceptions import Unauthorized

    request = make_mocked_request("GET", "/api/diagnostics/config_entry/synthetic")
    request["hass_user"] = hass_read_only_user
    with pytest.raises(Unauthorized):
        await DownloadDiagnosticsView().get(request, "config_entry", "synthetic")


async def test_backup_locks_are_isolated_between_devices(hass):
    one, two = BackupManager(hass, "one"), BackupManager(hass, "two")
    async with one.lock:
        with patch(
            "custom_components.deeper_smarttunnel.backup.save_backup",
            return_value={"domains": 1},
        ):
            assert await asyncio.wait_for(two.create(mock_client()), 1) == {
                "domains": 1
            }

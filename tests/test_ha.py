"""HA lifecycle, config flows, permissions and per-device backups."""

from unittest.mock import AsyncMock, patch

import pytest
from ha_test_helpers import MockConfigEntry
from homeassistant import config_entries
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Context
from homeassistant.exceptions import Unauthorized
from homeassistant.setup import async_setup_component

from custom_components.deeper_smarttunnel.api import (
    ApiError,
    AtomOSClient,
    AuthenticationError,
    Snapshot,
)
from custom_components.deeper_smarttunnel.backup import save_backup
from custom_components.deeper_smarttunnel.const import DOMAIN
from custom_components.deeper_smarttunnel.models import Route

DATA = {"url": "http://device.local", "username": "admin", "password": "synthetic-only"}
SNAPSHOT = Snapshot((Route("example.com", "AMN", "US", "US"),), ("US",))


def mock_client():
    client = AsyncMock(spec=AtomOSClient)
    client.login.return_value = SNAPSHOT
    client.read.return_value = SNAPSHOT
    return client


async def test_user_flow(hass):
    client = mock_client()
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=client,
        ),
        patch(
            "custom_components.deeper_smarttunnel.async_setup_entry", return_value=True
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data=DATA
        )
        assert result["type"] == "create_entry"
        assert result["result"].unique_id == DATA["url"]
        await hass.async_block_till_done()
        duplicate = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data=DATA
        )
        assert duplicate["reason"] == "already_configured"
    client.close.assert_awaited()


@pytest.mark.parametrize(
    "error,key",
    [
        (AuthenticationError("Rejected"), "invalid_auth"),
        (ApiError("Bad schema"), "cannot_connect"),
    ],
)
async def test_flow_failures(hass, error, key):
    client = mock_client()
    client.login.side_effect = error
    with patch(
        "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
        return_value=client,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data=DATA
        )
    assert result["errors"] == {"base": key}
    client.close.assert_awaited_once()


async def test_lifecycle_and_two_devices(hass):
    one, two = mock_client(), mock_client()
    entries = []
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", side_effect=[one, two]
    ):
        for host in ("one", "two"):
            entry = MockConfigEntry(
                domain=DOMAIN,
                data={**DATA, "url": f"http://{host}.local"},
                unique_id=host,
            )
            entry.add_to_hass(hass)
            assert await hass.config_entries.async_setup(entry.entry_id)
            entries.append(entry)
        await hass.async_block_till_done()
    states = hass.states.async_all("sensor")
    assert len(states) == 10
    assert sum(state.state == "1" for state in states) == 4
    assert sum(state.state == STATE_UNAVAILABLE for state in states) == 6
    assert all(not state.attributes.get("routes") for state in states)
    one.read.side_effect = ApiError("offline")
    await entries[0].runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert (
        sum(
            state.state == STATE_UNAVAILABLE
            for state in hass.states.async_all("sensor")
        )
        == 8
    )
    for entry, client in zip(entries, (one, two), strict=True):
        assert await hass.config_entries.async_unload(entry.entry_id)
        client.close.assert_awaited_once()
        assert not hasattr(entry, "runtime_data")


async def test_reconfigure_and_reauth(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=DATA["url"])
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=mock_client(),
        ),
        patch.object(hass.config_entries, "async_reload", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": entry.entry_id},
            data={**DATA, "password": "new-synthetic"},
        )
        assert result["reason"] == "reconfigure_successful"
        assert entry.data["password"] == "new-synthetic"
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reauth", "entry_id": entry.entry_id},
            data=entry.data,
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**DATA, "password": "another-synthetic"}
        )
        assert result["reason"] == "reauth_successful"


async def test_services_permissions_and_backup(
    hass, hass_admin_user, hass_read_only_user
):
    assert await async_setup_component(hass, DOMAIN, {})
    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=mock_client()
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    for user in (None, hass_read_only_user):
        with pytest.raises(Unauthorized):
            await hass.services.async_call(
                DOMAIN,
                "backup",
                {"entry_id": entry.entry_id},
                blocking=True,
                return_response=True,
                context=Context(user_id=user.id if user else None),
            )
    ctx = Context(user_id=hass_admin_user.id)
    backup = await hass.services.async_call(
        DOMAIN,
        "backup",
        {"entry_id": entry.entry_id},
        blocking=True,
        return_response=True,
        context=ctx,
    )
    assert backup["domains"] == 1
    preview = await hass.services.async_call(
        DOMAIN,
        "preview",
        {"entry_id": entry.entry_id, "csv": "new.example,AMN,US,US"},
        blocking=True,
        return_response=True,
        context=ctx,
    )
    assert preview["target_count"] == 2
    assert len(preview["additions"]) == 1
    assert not preview["deletions"]
    from homeassistant.helpers.storage import Store

    saved = await Store(hass, 2, f"{DOMAIN}.{entry.entry_id}.backup_v2").async_load()
    assert "synthetic-only" not in str(saved)
    assert "username" not in saved
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_backup_verification_failure(hass):
    with (
        patch(
            "custom_components.deeper_smarttunnel.backup.Store.async_save",
            new_callable=AsyncMock,
        ),
        patch(
            "custom_components.deeper_smarttunnel.backup.Store.async_load",
            return_value=None,
        ),
    ):
        with pytest.raises(ValueError, match="verification"):
            await save_backup(hass, "synthetic", SNAPSHOT)


async def test_setup_failure_closes_session(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    client = mock_client()
    client.login.side_effect = AuthenticationError("Rejected")
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)
    client.close.assert_awaited_once()
    assert entry.state is config_entries.ConfigEntryState.SETUP_ERROR


async def test_expired_session_requests_reauth(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=DATA["url"])
    entry.add_to_hass(hass)
    client = mock_client()
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    client.read.side_effect = AuthenticationError("Expired")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert any(flow["context"]["source"] == "reauth" for flow in flows)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_reload(hass):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA)
    entry.add_to_hass(hass)
    first, second = mock_client(), mock_client()
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", side_effect=[first, second]
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        first.close.assert_awaited_once()
        assert entry.runtime_data.client is second
        assert await hass.config_entries.async_unload(entry.entry_id)
        second.close.assert_awaited_once()

"""Native HA authorization, isolated entries and safe single-operation commands."""

import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import test_panel

from custom_components.deeper_smarttunnel.operational import (
    DpnMode,
    TunnelInfo,
    observed,
)

panel_entry = test_panel.panel_entry
ws_request = test_panel.ws_request


@pytest.mark.parametrize(
    "action",
    [
        "tunnel_state",
        "tunnel_configure",
        "tunnel_prepare",
        "tunnel_execute",
        "tunnel_reconcile",
    ],
)
async def test_nonadmin_operation_rejected(
    hass, panel_entry, hass_ws_client, hass_read_only_access_token, action
):
    entry, client = panel_entry
    ws = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    result = await ws_request(ws, action, entry.entry_id)
    assert result["error"]["code"] == "unauthorized"
    client._refresh_tunnel_once.assert_not_called()
    await ws.close()


@pytest.mark.parametrize(
    "action",
    ["tunnel_configure", "tunnel_prepare", "tunnel_execute", "tunnel_reconcile"],
)
async def test_foreign_entry_operation_rejected(
    hass, panel_entry, hass_ws_client, action
):
    _, client = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, action, "foreign-entry")
    assert not result["success"]
    client._refresh_tunnel_once.assert_not_called()
    await ws.close()


async def test_unverified_firmware_cannot_enable_via_ws(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    client.lock = asyncio.Lock()
    client._read_under_lock.return_value = entry.runtime_data.data
    ws = await hass_ws_client(hass)
    result = await ws_request(
        ws, "tunnel_configure", entry.entry_id, enabled=True, confirm=True
    )
    assert result["error"]["code"] == "reinit_firmware_unverified"
    client._refresh_tunnel_once.assert_not_called()
    assert not entry.runtime_data.reinitialize.enabled
    await ws.close()


async def test_ws_challenge_single_post_cache_state_and_replay_block(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    c = entry.runtime_data
    c.identity = SimpleNamespace(
        refresh=AsyncMock(),
        close=AsyncMock(),
        journal_bound=lambda: True,
        view=lambda: {
            "status": "verified",
            "stale": False,
            "last_verified": None,
            "write_blocked": None,
        },
    )
    snap = replace(
        c.data,
        firmware="2.0.7.h2",
        tunnels=("US", "LV"),
        dpn=observed(DpnMode("smart", "US", "US", "US")),
        tunnel_details=observed(
            (
                TunnelInfo("US", country="US"),
                TunnelInfo("LV", country="LV", active_ips=1, active_ip="192.0.2.15"),
            )
        ),
    )
    c.async_set_updated_data(snap)
    client.lock = asyncio.Lock()
    client._read_under_lock.return_value = snap
    client._refresh_tunnel_once.return_value = True
    c.backups.create = AsyncMock(
        return_value={"complete": True, "fingerprint": "b" * 64}
    )
    c.reinitialize.verified = frozenset({"2.0.7.h2"})
    ws = await hass_ws_client(hass)
    assert (
        await ws_request(
            ws, "tunnel_configure", entry.entry_id, enabled=True, confirm=True
        )
    )["success"]
    challenge = (await ws_request(ws, "tunnel_prepare", entry.entry_id, tunnel="LV"))[
        "result"
    ]
    assert challenge["country"] == "LV" and challenge["device"] == entry.title
    result = await ws_request(
        ws,
        "tunnel_execute",
        entry.entry_id,
        tunnel="LV",
        confirmation=challenge["confirmation"],
        confirm=True,
    )
    assert result["result"]["records"][-1]["state"] == "acknowledged"
    replay = await ws_request(
        ws,
        "tunnel_execute",
        entry.entry_id,
        tunnel="LV",
        confirmation=challenge["confirmation"],
        confirm=True,
    )
    assert not replay["success"]
    client._refresh_tunnel_once.assert_awaited_once_with("LV")
    state = (await ws_request(ws, "tunnel_state", entry.entry_id))["result"]
    assert "192.0.2.15" not in json.dumps(state)
    assert challenge["confirmation"] not in json.dumps(state)
    assert set(hass.services.async_services()["deeper_smarttunnel"]) == {
        "backup",
        "export",
        "preview",
    }
    await ws.close()


async def test_successful_readback_clears_current_error_banner(
    hass, panel_entry, hass_ws_client
):
    from homeassistant.helpers.update_coordinator import UpdateFailed

    entry, _ = panel_entry
    coordinator = entry.runtime_data
    coordinator.async_set_update_error(
        UpdateFailed(
            translation_domain="deeper_smarttunnel", translation_key="cannot_connect"
        )
    )
    ws = await hass_ws_client(hass)
    failed = (await ws_request(ws, "inventory", entry.entry_id))["result"]
    assert not failed["available"] and failed["last_error"] == "cannot_connect"
    coordinator.async_set_updated_data(coordinator.data)
    recovered = (await ws_request(ws, "inventory", entry.entry_id))["result"]
    assert recovered["available"] and recovered["last_error"] is None
    await ws.close()

"""Synthetic local HA for browser acceptance; never contacts an AtomOS device.

Uses a temporary config directory and temporary admin token. Run only on a trusted
local test environment; never copy this fixture into a production HA installation.
"""

import argparse
import asyncio
import json
import logging
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import homeassistant  # noqa: E402,F401
from homeassistant.auth.const import GROUP_ID_ADMIN  # noqa: E402
from homeassistant.bootstrap import async_from_config_dict  # noqa: E402
from homeassistant.core import HomeAssistant  # noqa: E402

from custom_components.deeper_smarttunnel.api import (  # noqa: E402
    LOGIN,
    ROUTING_PATHS,
    SOFTWARE,
    TUNNELS,
    WHITELIST,
    AtomOSClient,
)
from custom_components.deeper_smarttunnel.inventory import Category  # noqa: E402


async def main(port, records, state_file):
    root = Path(tempfile.mkdtemp(prefix="deeper-ha-panel-"))
    (root / "custom_components").symlink_to(
        Path(__file__).resolve().parents[1] / "custom_components",
        target_is_directory=True,
    )
    hass = HomeAssistant(str(root))
    from homeassistant import loader

    loader.async_setup(hass)

    network_calls = 0
    originals = {}

    async def request(self, method, path, **kwargs):
        nonlocal network_calls
        network_calls += 1
        assert method == "GET" or (method == "POST" and path == LOGIN)
        if path == LOGIN:
            return {"success": True}
        if path == "/api/smartRoute/getDpnMode":
            return {
                "dpnMode": "smart",
                "tunnelCode": "LV",
                "smartTunnel": "LV",
                "fullTunnel": "US",
            }
        if path == "/api/smartRoute/nodeLbMode":
            return {"mode": "domain"}
        if path == SOFTWARE:
            return {"softwareVersion": "2.0.7.h2"}
        if path == TUNNELS:
            return [
                {
                    "tunnelCode": c,
                    "regionCode": "EUN",
                    "countryCode": c,
                    "activeNum": i + 1,
                    "activeIp": f"192.0.2.{i + 1}",
                }
                for i, c in enumerate(("US", "LV", "DE", "JP"))
            ]
        start = (kwargs["params"]["pageNo"] - 1) * 100
        if path == WHITELIST:
            rows = [
                {
                    "domainName": f"service{i:05}.example",
                    "regionCode": "EUN",
                    "countryCode": "LV",
                    "tunnelCode": ("LV", "DE", "JP")[i % 3],
                }
                for i in range(records)
            ]
        elif path == ROUTING_PATHS[Category.DIRECT_DOMAIN]:
            rows = [{"domainName": f"local{i}.example"} for i in range(7)]
        elif path == ROUTING_PATHS[Category.SMART_IP]:
            rows = [{"ip": f"192.0.2.{i + 1}", "tunnelCode": "LV"} for i in range(9)]
        else:
            rows = []
        return {"list": rows[start : start + 100], "total": len(rows)}

    AtomOSClient._request = request
    config = {
        "homeassistant": {
            "name": "Synthetic HA",
            "latitude": 0,
            "longitude": 0,
            "elevation": 0,
            "unit_system": "metric",
            "time_zone": "UTC",
        },
        "http": {"server_host": "127.0.0.1", "server_port": port},
        "frontend": {},
        "config": {},
    }
    from homeassistant.components.onboarding.const import STEPS
    from homeassistant.helpers.storage import Store

    await Store(hass, 4, "onboarding", private=True).async_save({"done": list(STEPS)})
    assert await async_from_config_dict(config, hass)
    from aiohttp import web
    from homeassistant.components.http import HomeAssistantView

    class ReadyView(HomeAssistantView):
        url = "/deeper-test-ready"
        name = "deeper-test-ready"
        requires_auth = False
        ready = False

        async def get(self, request):
            return web.Response(status=200 if self.ready else 503)

    class CoordinatorView(HomeAssistantView):
        # Development-only, admin authenticated and never part of distribution.
        url = "/deeper-test-coordinator"
        name = "deeper-test-coordinator"
        requires_auth = True

        async def post(self, request):
            from dataclasses import replace

            from homeassistant.components.http.const import KEY_HASS_USER
            from homeassistant.helpers.update_coordinator import UpdateFailed
            from homeassistant.util import dt as dt_util

            if not request[KEY_HASS_USER].is_admin:
                raise web.HTTPForbidden
            data = await request.json()
            entry = hass.config_entries.async_get_entry(data["entry_id"])
            if entry is None or entry.domain != "deeper_smarttunnel":
                raise web.HTTPBadRequest
            coordinator = entry.runtime_data
            originals.setdefault(entry.entry_id, coordinator.data)
            if data.get("state") == "unavailable":
                coordinator.async_set_update_error(
                    UpdateFailed(
                        translation_domain="deeper_smarttunnel",
                        translation_key="cannot_connect",
                    )
                )
            elif data.get("state") == "operational_unavailable":
                coordinator.async_set_updated_data(
                    replace(
                        coordinator.data,
                        dpn=coordinator.data.dpn.failed("device_unavailable"),
                        node_selection=coordinator.data.node_selection.failed(
                            "unknown_response"
                        ),
                    )
                )
            elif data.get("state") in {"available", "restore"}:
                original = originals[entry.entry_id]
                snapshot = (
                    original
                    if data["state"] == "restore"
                    else replace(original, routes=original.routes[:7])
                )
                coordinator.last_success = dt_util.utcnow()
                coordinator.async_set_updated_data(snapshot)
            return web.json_response({"network_calls": network_calls})

    hass.http.register_view(CoordinatorView())
    ready_view = ReadyView()
    hass.http.register_view(ready_view)
    user = await hass.auth.async_create_user(
        "Synthetic Admin", group_ids=[GROUP_ID_ADMIN]
    )
    refresh = await hass.auth.async_create_refresh_token(
        user,
        client_name="Synthetic browser tests",
        token_type="long_lived_access_token",
    )
    token = hass.auth.async_create_access_token(refresh)
    try:
        from pytest_homeassistant.common import MockConfigEntry
    except ImportError:
        from pytest_homeassistant_custom_component.common import MockConfigEntry
    for title in ("Deeper · Synthetic lab", "Deeper · Second device"):
        entry = MockConfigEntry(
            domain="deeper_smarttunnel",
            title=title,
            data={
                "url": "http://device.local",
                "username": "synthetic",
                "password": "synthetic-test-only",
            },
        )
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
    # Fail readiness before browser startup if native service metadata cannot load.
    from homeassistant.helpers.service import async_get_all_descriptions

    await async_get_all_descriptions(hass)
    await hass.async_start()
    payload = {
        "url": f"http://127.0.0.1:{port}",
        "access_token": token,
        "ha_version": homeassistant.const.__version__,
        "records": records,
    }
    Path(state_file).write_text(json.dumps(payload))
    os.chmod(state_file, 0o600)
    ready_view.ready = True
    print("Synthetic HA panel ready", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await hass.async_stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--records", type=int, default=1053)
    parser.add_argument("--state-file", default="/tmp/deeper-panel-session.json")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main(args.port, args.records, args.state_file))

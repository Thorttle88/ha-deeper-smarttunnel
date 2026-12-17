"""Read-only operational evidence, independent failures and old contracts."""

from unittest.mock import AsyncMock

import pytest
from test_inventory import transport

from custom_components.deeper_smarttunnel.api import TUNNELS, AtomOSClient
from custom_components.deeper_smarttunnel.backup import decode_backup, encode_backup
from custom_components.deeper_smarttunnel.errors import (
    ApiError,
    DeviceUnavailable,
    DnsError,
)
from custom_components.deeper_smarttunnel.operational import (
    DPN_MODE,
    NODE_MODE,
    dpn_mode,
    node_mode,
    tunnel_info,
)


@pytest.mark.parametrize("mode", ["smart", "full", "disabled"])
def test_dpn_raw_modes_and_optional_fields(mode):
    value = dpn_mode(
        {
            "dpnMode": mode,
            "smartTunnel": "ZZ",
            "fullTunnel": "LV",
            "extra": "safe metadata",
        }
    )
    assert value.mode == mode and value.smart_backup == "ZZ" and value.selected is None


@pytest.mark.parametrize("mode", ["none", "random", "domain", "rr"])
def test_confirmed_node_modes(mode):
    assert node_mode({"mode": mode}) == mode


@pytest.mark.parametrize("payload", [{}, {"dpnMode": "direct"}, {"success": False}])
def test_unknown_mode_is_not_guessed(payload):
    with pytest.raises(ApiError):
        dpn_mode(payload)


def test_active_count_is_not_rule_count_and_missing_is_unknown():
    rows = tunnel_info(
        [
            {
                "tunnelCode": "LV",
                "activeNum": 3,
                "activeIp": "192.0.2.1",
                "countryCode": "LV",
                "regionCode": "EUN",
            },
            {"tunnelCode": "XX"},
        ]
    )
    assert rows[0].active_ips == 3 and rows[0].active_ip == "192.0.2.1"
    assert rows[1].active_ips is None and rows[1].country is None


@pytest.mark.parametrize("value", [-1, True, "3"])
def test_bad_active_count_is_not_zero(value):
    row = tunnel_info([{"tunnelCode": "LV", "activeNum": value}])[0]
    assert row.active_ips is None and row.unavailable_fields == ("active_ips",)


async def test_two_optional_gets_reuse_tunnel_response_and_preserve_last_success():
    base = transport()
    failed = False

    async def request(method, path, **kwargs):
        assert method in {"GET", "POST"}
        if path == DPN_MODE:
            if failed:
                raise DeviceUnavailable()
            return {
                "dpnMode": "full",
                "tunnelCode": "US",
                "smartTunnel": "LV",
                "fullTunnel": "US",
            }
        if path == NODE_MODE:
            return {"mode": "domain"}
        data = await base(method, path, **kwargs)
        if path == TUNNELS:
            for row in data:
                row.update(
                    activeNum="bad" if failed else 2,
                    activeIp="192.0.2.2",
                    regionCode="AMN",
                    countryCode="US",
                )
        return data

    client = AtomOSClient(
        "http://device.local",
        "synthetic",
        "synthetic",
        expanded_inventory=True,
        operational_inventory=True,
    )
    client._request = AsyncMock(side_effect=request)
    try:
        snapshot = await client.login()
        assert (
            snapshot.dpn.value.mode == "full"
            and snapshot.node_selection.value == "domain"
        )
        assert snapshot.tunnel_details.value[0].active_ips == 2
        assert sum(c.args[1] == TUNNELS for c in client._request.call_args_list) == 1
        assert (
            client._request.call_count == 12
        )  # Previous expanded startup 10 + two independent GETs.
        payload = encode_backup(snapshot)
        assert set(payload) == {
            "format",
            "operation_id",
            "complete",
            "sections",
            "tunnels",
            "firmware",
            "fingerprint",
        }
        assert decode_backup(payload).tunnels == snapshot.tunnels
        before = snapshot.dpn.last_success
        failed = True
        newer = await client.read()
        assert newer.dpn.status == "unavailable" and newer.dpn.stale
        assert (
            newer.dpn.last_success == before and newer.dpn.value == snapshot.dpn.value
        )
        assert newer.node_selection.status == "available" and newer.complete
        assert newer.tunnel_details.status == "available"
        assert newer.tunnel_details.value[0].active_ips is None
        assert newer.tunnel_details.value[0].active_ip == "192.0.2.2"
        assert newer.tunnel_details.value[0].unavailable_fields == ("active_ips",)
        assert "192.0.2.2" not in str(client.diagnostics())
    finally:
        await client.close()


@pytest.mark.parametrize("invalid_ip", [[], {}, 7, True, "not-an-ip"])
def test_mixed_optional_fields_are_independent(invalid_ip):
    rows = tunnel_info(
        [
            {
                "tunnelCode": "LV",
                "activeNum": 3,
                "activeIp": invalid_ip,
                "regionCode": [],
                "countryCode": "LV",
            },
            {"tunnelCode": "DE", "activeNum": 0, "activeIp": "192.0.2.8"},
            {"tunnelCode": "US", "activeNum": "bad"},
            {"tunnelCode": "XX"},
        ]
    )
    assert rows[0].active_ips == 3 and rows[0].country == "LV"
    assert rows[0].active_ip is None
    assert rows[0].unavailable_fields == ("region", "active_ip")
    assert rows[1].active_ips == 0 and rows[1].active_ip == "192.0.2.8"
    assert rows[2].unavailable_fields == ("active_ips",)
    assert rows[3].active_ips is None and not rows[3].unavailable_fields


@pytest.mark.parametrize(
    "path",
    [
        DPN_MODE,
        NODE_MODE,
        "/api/system-info/software-info",
        "/api/smartRoute/getRoutingBlacklist/ip",
    ],
)
async def test_dns_failure_is_not_an_optional_observation(path):
    base = transport()

    async def request(method, current, **kwargs):
        if current == path:
            raise DnsError()
        if current == DPN_MODE:
            return {"dpnMode": "smart"}
        if current == NODE_MODE:
            return {"mode": "none"}
        return await base(method, current, **kwargs)

    client = AtomOSClient(
        "http://device.local",
        "synthetic",
        "synthetic",
        expanded_inventory=True,
        operational_inventory=True,
    )
    client._request = AsyncMock(side_effect=request)
    try:
        with pytest.raises(DnsError):
            await client.login()
    finally:
        await client.close()


async def test_tunnel_metadata_timestamp_precedes_get_and_later_pagination():
    """No extra metadata endpoint; long reads cannot falsely freshen targets."""
    from datetime import UTC, datetime, timedelta
    from unittest.mock import patch

    base = transport()
    start = datetime(2026, 12, 17, tzinfo=UTC)
    clock = start
    tunnel_calls = 0

    async def request(method, path, **kwargs):
        nonlocal clock, tunnel_calls
        if path == TUNNELS:
            tunnel_calls += 1
            clock += timedelta(seconds=20)  # Simulated GET latency.
        elif tunnel_calls:
            clock += timedelta(seconds=301)  # Later domain pagination.
        if path == DPN_MODE:
            return {"dpnMode": "smart"}
        if path == NODE_MODE:
            return {"mode": "domain"}
        return await base(method, path, **kwargs)

    client = AtomOSClient(
        "http://device.local",
        "synthetic",
        "synthetic",
        expanded_inventory=True,
        operational_inventory=True,
    )
    client._request = AsyncMock(side_effect=request)
    with patch("custom_components.deeper_smarttunnel.api.datetime") as mocked:
        mocked.now.side_effect = lambda _: clock
        try:
            result = await client.login()
            assert result.tunnel_details.last_success == start.isoformat()
            assert tunnel_calls == 1
        finally:
            await client.close()

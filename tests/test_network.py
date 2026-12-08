"""Origin allowlist and DNS rebinding: no real network or device access."""

import socket
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.deeper_smarttunnel.api import AtomOSClient
from custom_components.deeper_smarttunnel.errors import UnsafeDestination
from custom_components.deeper_smarttunnel.network import DeviceResolver, validate_url


@pytest.mark.parametrize("host", ["34.34.34.34", "11.22.33.44"])
@pytest.mark.parametrize("scheme", ["http", "https"])
def test_standard_atomos_addresses(host, scheme):
    assert validate_url(f"{scheme}://{host}/") == f"{scheme}://{host}"


@pytest.mark.parametrize(
    "url",
    [
        "http://34.34.34.35",
        "http://11.22.33.45",
        "http://example.com",
        "http://2130706433",
        "http://0x7f000001",
        "http://127.0.0.1",
        "http://169.254.169.254",
        "http://0.0.0.0",
        "http://[::1]",
        "http://[::ffff:127.0.0.1]",
        "http://[fe80::1%25eth0]",
        "http://user:pass@34.34.34.34",
        "http://34.34.34.34/api",
        "http://device.local?token=synthetic",
        "http://device.local#secret",
        "http://device.local.evil.example",
        "http://.local",
        "http://evil..local",
        "http://device.local:65536",
        "http://device.local:0",
    ],
)
def test_unsafe_origins(url):
    with pytest.raises(ValueError):
        validate_url(url)


def record(host):
    return {
        "hostname": "device.local",
        "host": host,
        "port": 80,
        "family": socket.AF_INET,
        "proto": 0,
        "flags": 0,
    }


@pytest.mark.parametrize(
    "addresses",
    [
        ["8.8.8.8"],
        ["127.0.0.1"],
        ["169.254.169.254"],
        ["::1"],
        [],
        ["10.0.0.2", "8.8.8.8"],
        ["10.0.0.2", "::ffff:8.8.8.8"],
    ],
)
async def test_dns_rejects_entire_unsafe_answer(addresses):
    resolver = DeviceResolver()
    try:
        with patch.object(
            resolver._resolver, "resolve", return_value=[record(a) for a in addresses]
        ):
            with pytest.raises(UnsafeDestination):
                await resolver.resolve("device.local", 80)
    finally:
        await resolver.close()


async def test_dns_rebinding_revalidated_before_send():
    client = AtomOSClient("http://device.local", "synthetic-user", "synthetic-secret")
    try:
        with patch.object(
            client._resolver._resolver,
            "resolve",
            side_effect=[
                [record("10.0.0.2")],
                [record("8.8.8.8")],
            ],
        ):
            assert (await client._resolver.resolve("device.local", 80))[0][
                "host"
            ] == "10.0.0.2"
            # Actual request path, without a socket: the bad resolver answer must
            # stop the connector before it can establish a TCP connection.
            with patch.object(
                client.session.connector,
                "_wrap_create_connection",
                new_callable=AsyncMock,
            ) as connect:
                with pytest.raises(UnsafeDestination):
                    await client.login()
                connect.assert_not_called()
        assert client.session.connector._use_dns_cache is False
    finally:
        await client.close()


async def test_dns_private_destination_change_requires_new_session():
    resolver = DeviceResolver()
    try:
        with patch.object(
            resolver._resolver,
            "resolve",
            side_effect=[
                [record("10.0.0.2")],
                [record("10.0.0.3")],
            ],
        ):
            await resolver.resolve("device.local", 80)
            with pytest.raises(UnsafeDestination, match="reload"):
                await resolver.resolve("device.local", 80)
    finally:
        await resolver.close()


@pytest.mark.parametrize("family", [socket.AF_INET, socket.AF_UNSPEC])
async def test_resolver_is_threaded_and_closed(family):
    import aiohttp

    resolver = DeviceResolver()
    assert isinstance(resolver._resolver, aiohttp.resolver.ThreadedResolver)
    with (
        patch.object(
            resolver._resolver, "resolve", return_value=[record("34.34.34.34")]
        ) as lookup,
        patch.object(resolver._resolver, "close", new_callable=AsyncMock) as close,
    ):
        await resolver.resolve("local.deeper.network", 443, family)
        lookup.assert_awaited_once_with("local.deeper.network", 443, family)
        await resolver.close()
        close.assert_awaited_once()

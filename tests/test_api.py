"""Mock transport, completeness, redaction and session isolation."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.deeper_smarttunnel.api import (
    ApiError,
    AtomOSClient,
    AuthenticationError,
    validate_url,
)


def row(i):
    return {
        "domainName": f"domain{i}.example",
        "regionCode": "AMN",
        "countryCode": "US",
        "tunnelCode": "US",
    }


async def test_paginated_inventory():
    client = AtomOSClient("http://device.local", "admin", "synthetic-secret")

    async def request(method, path, **kwargs):
        assert method == "GET"
        if path.endswith("listTunnels"):
            return [{"tunnelCode": "US"}]
        start = (kwargs["params"]["pageNo"] - 1) * 100
        return {
            "list": [row(i) for i in range(start, min(start + 100, 1053))],
            "total": 1053,
        }

    client._request = AsyncMock(side_effect=request)
    try:
        data = await client.read()
        assert len(data.routes) == 1053
        assert client._request.call_count == 13
    finally:
        await client.close()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        [],
        {"list": [], "total": 1},
        {"list": [row(1), row(1)], "total": 2},
        {"list": [], "total": True},
        {"list": [{}], "total": 1},
        {"list": [], "total": 0, "error": "DPN.CustomDomain.reachedMax"},
    ],
)
async def test_invalid_inventory(payload):
    client = AtomOSClient("http://device.local", "admin", "synthetic-secret")
    client._request = AsyncMock(return_value=payload)
    try:
        with pytest.raises(ApiError, match="incomplete") as err:
            await client.read()
        assert "synthetic-secret" not in str(err.value)
    finally:
        await client.close()


async def test_repeated_page():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(return_value={"list": [row(1)], "total": 1053})
    try:
        with pytest.raises(ApiError):
            await client.read()
    finally:
        await client.close()


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://user:pass@device.local",
        "http://device.local/api",
        "http://device.local?x=1",
        "ftp://device.local",
        "http://127.0.0.1",
    ],
)
def test_url_validation(url):
    with pytest.raises(ValueError):
        validate_url(url)


@pytest.mark.parametrize(
    "status,body,error",
    [
        (401, "{}", AuthenticationError),
        (403, "{}", AuthenticationError),
        (302, "{}", ApiError),
        (500, "secret", ApiError),
        (200, "<html>login</html>", ApiError),
    ],
)
async def test_http_errors(status, body, error):
    client = AtomOSClient("http://device.local", "a", "secret")
    response = AsyncMock()
    response.status = status
    response.content_length = len(body)

    async def chunks():
        yield body.encode()

    response.content.iter_chunked = MagicMock(return_value=chunks())
    context = AsyncMock()
    context.__aenter__.return_value = response
    from unittest.mock import patch

    try:
        with patch.object(client.session, "request", return_value=context) as request:
            with pytest.raises(error) as err:
                await client._request("GET", "/protected")
            assert "secret" not in str(err.value)
            assert request.call_args.kwargs["allow_redirects"] is False
    finally:
        await client.close()


async def test_login_checks_protected_endpoint_and_isolation():
    one = AtomOSClient("http://one.local", "a", "b")
    two = AtomOSClient("http://two.local", "c", "d")
    assert one.session.cookie_jar is not two.session.cookie_jar
    one._request = AsyncMock(
        side_effect=[{"success": True}, AuthenticationError("Rejected")]
    )
    try:
        with pytest.raises(AuthenticationError):
            await one.login()
        assert one._request.call_args_list[1].args[0] == "GET"
    finally:
        await one.close()
        await two.close()


@pytest.mark.parametrize(
    "pages",
    [
        [{"list": [row(1)], "total": 2}, {"list": [], "total": 3}],
        [{"list": [row(1)], "total": 1}, {"list": [row(2)], "total": 1}],
        [{"list": [], "total": 0}, {"error": "expired"}],
    ],
)
async def test_inconsistent_totals_and_tunnels(pages):
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(side_effect=pages)
    try:
        with pytest.raises(ApiError):
            await client.read()
    finally:
        await client.close()


async def test_reads_serialize_per_device():
    import asyncio

    client = AtomOSClient("http://device.local", "a", "b")
    in_request = False

    async def request(method, path, **kwargs):
        nonlocal in_request
        assert not in_request
        in_request = True
        await asyncio.sleep(0)
        in_request = False
        return [] if path.endswith("listTunnels") else {"list": [], "total": 0}

    client._request = request
    try:
        assert len(await asyncio.gather(client.read(), client.read())) == 2
    finally:
        await client.close()


async def test_timeout_not_retried():
    from unittest.mock import patch

    client = AtomOSClient("http://device.local", "a", "b")
    try:
        with patch.object(
            client.session, "request", side_effect=TimeoutError
        ) as request:
            with pytest.raises(ApiError, match="connection"):
                await client.login()
            assert request.call_count == 1
    finally:
        await client.close()


@pytest.mark.parametrize(
    "tunnels",
    [None, {}, [{"tunnelCode": "!"}], [{"tunnelCode": "US"}, {"tunnelCode": "US"}]],
)
async def test_bad_tunnels(tunnels):
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(side_effect=[{"list": [], "total": 0}, tunnels])
    try:
        with pytest.raises(ApiError):
            await client.read()
    finally:
        await client.close()


async def test_pagination_bound():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(return_value={"list": [], "total": 100001})
    try:
        with pytest.raises(ApiError):
            await client.read()
        assert client._request.call_count == 1
    finally:
        await client.close()


async def test_streamed_json_and_size_bound():
    from unittest.mock import patch

    client = AtomOSClient("http://device.local", "a", "b")
    response = AsyncMock()
    response.status = 200
    response.content_length = None
    context = AsyncMock()
    context.__aenter__.return_value = response

    async def chunks(parts):
        for part in parts:
            yield part

    try:
        with patch.object(client.session, "request", return_value=context):
            response.content.iter_chunked = MagicMock(
                return_value=chunks([b'{"li', b'st": [', b'], "total": 0}'])
            )
            assert await client._request("GET", "/protected") == {
                "list": [],
                "total": 0,
            }
            response.content.iter_chunked = MagicMock(
                return_value=chunks([b" " * 1_000_001, b" " * 1_000_000])
            )
            with pytest.raises(ApiError, match="too large"):
                await client._request("GET", "/protected")
    finally:
        await client.close()

"""Response compatibility policy without inventing AtomOS success codes."""

from unittest.mock import AsyncMock

import pytest

from custom_components.deeper_smarttunnel.api import AtomOSClient
from custom_components.deeper_smarttunnel.errors import (
    BusinessError,
    CompletenessError,
    MissingFields,
    PaginationError,
    TunnelFormatError,
    UnknownResponse,
)
from custom_components.deeper_smarttunnel.response import response_shape


@pytest.mark.parametrize(
    "metadata", [{"pageNo": 1}, {"pageSize": 100}, {"pageNo": 1, "pageSize": 100}]
)
async def test_checked_pagination_metadata(metadata):
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(side_effect=[{"list": [], "total": 0, **metadata}, []])
    try:
        assert (await client.read()).routes == ()
    finally:
        await client.close()


@pytest.mark.parametrize(
    "payload,error",
    [
        ({"list": []}, CompletenessError),
        ({"list": [], "pageNo": 1, "pageSize": 100}, CompletenessError),
        ({"list": [], "total": None}, PaginationError),
        ({"list": [], "total": 0, "pageNo": 2}, PaginationError),
        ({"list": [], "total": 0, "pageSize": "100"}, PaginationError),
        ({"total": 0}, MissingFields),
        ({"list": [{"domainName": "example.com"}], "total": 1}, MissingFields),
        ({"list": {}, "total": 0}, UnknownResponse),
        ({"list": [], "total": 0, "firmware": "synthetic"}, UnknownResponse),
        ({"list": [], "total": 0, "code": 0}, UnknownResponse),
        ({"list": [], "total": 0, "status": 200}, UnknownResponse),
        (
            {"list": [], "total": 0, "error": "DPN.CustomDomain.reachedMax"},
            BusinessError,
        ),
        ({"list": [], "total": 0, "success": False}, BusinessError),
    ],
)
async def test_error_categories(payload, error):
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(return_value=payload)
    try:
        with pytest.raises(error) as err:
            await client.read()
        assert client.last_error == err.value.category
    finally:
        await client.close()


async def test_tunnel_error_distinct_from_unknown_whitelist():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(
        side_effect=[{"list": [], "total": 0}, [{"countryCode": "US"}]]
    )
    try:
        with pytest.raises(TunnelFormatError):
            await client.read()
        assert client.last_error == "tunnel_format"
    finally:
        await client.close()


def test_response_shape_excludes_values_and_arbitrary_keys():
    payload = {
        "list": [{"domainName": "private-domain.example", "tunnelCode": "US"}],
        "total": 1,
        "password": "synthetic-secret",
        "token": "synthetic-token",
        "cookie": "synthetic-cookie",
        "private-domain.example": "secret",
        "network": "synthetic-address",
    }
    shaped = response_shape(payload)
    rendered = str(shaped)
    assert shaped["fields"]["list"]["item"]["fields"]["domainName"] == {
        "type": "string"
    }
    for value in (
        "private-domain.example",
        "US",
        "synthetic",
        "password",
        "token",
        "cookie",
        "network",
    ):
        assert value not in rendered
    assert shaped["other_fields"] == 5


async def test_business_error_in_route_not_ignored():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(
        return_value={
            "total": 1,
            "list": [
                {
                    "domainName": "example.com",
                    "regionCode": "AMN",
                    "countryCode": "US",
                    "tunnelCode": "US",
                    "error": "DPN.CustomDomain.reachedMax",
                }
            ],
        }
    )
    try:
        with pytest.raises(BusinessError):
            await client.read()
    finally:
        await client.close()

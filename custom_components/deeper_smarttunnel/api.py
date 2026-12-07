"""Local AtomOS transport. Only login may POST; never mutate routing."""

import asyncio
import ipaddress
import json
from dataclasses import dataclass

import aiohttp
from yarl import URL

from .models import Route, code, index_routes


class ApiError(Exception):
    """Safe error without device response, URL or credentials."""


class AuthenticationError(ApiError):
    """Protected endpoint rejected the session."""


def validate_url(value: str) -> str:
    """Require a bare local device origin, never an arbitrary public target."""
    try:
        url = URL(value)
        host = url.host
        if (
            url.scheme not in {"http", "https"}
            or not host
            or url.user is not None
            or url.password is not None
            or url.path not in {"", "/"}
            or url.query_string
            or url.fragment
        ):
            raise ValueError
        try:
            address = ipaddress.ip_address(host)
            local = (
                address.is_private
                and not address.is_loopback
                and not address.is_link_local
                and not address.is_unspecified
                and not address.is_reserved
            )
        except ValueError:
            local = host.endswith(".local")
        if not local:
            raise ValueError
        return str(url.with_path("")).rstrip("/")
    except (ValueError, TypeError):
        raise ValueError("Expected local device HTTP(S) origin") from None


@dataclass(frozen=True)
class Snapshot:
    """Complete inventory, kept out of entity attributes."""

    routes: tuple[Route, ...]
    tunnels: tuple[str, ...]


class AtomOSClient:
    """Isolated cookie jar and bounded requests for each configured device."""

    def __init__(self, url, username, password):
        self.url = validate_url(url)
        self.username, self.password = username, password
        self.session = aiohttp.ClientSession(
            cookie_jar=aiohttp.CookieJar(unsafe=True),
            timeout=aiohttp.ClientTimeout(total=15),
        )
        self.lock = asyncio.Lock()

    async def close(self):
        """Release connections on unload and failed setup."""
        await self.session.close()

    async def _request(self, method, path, **kwargs):
        try:
            async with self.session.request(
                method, self.url + path, allow_redirects=False, **kwargs
            ) as response:
                if response.status in {401, 403}:
                    raise AuthenticationError("Authentication required")
                if response.status != 200:
                    raise ApiError("Unexpected HTTP status")
                if response.content_length and response.content_length > 2_000_000:
                    raise ApiError("Response too large")
                raw = bytearray()
                async for chunk in response.content.iter_chunked(64 * 1024):
                    raw.extend(chunk)
                    if len(raw) > 2_000_000:
                        raise ApiError("Response too large")
                try:
                    return json.loads(raw)
                except (ValueError, UnicodeError):
                    raise ApiError("Expected JSON response") from None
        except (aiohttp.ClientError, TimeoutError):
            raise ApiError("Device connection failed") from None

    async def login(self):
        """Do not infer login success from undocumented response codes."""
        await self._request(
            "POST",
            "/api/admin/login",
            json={
                "username": self.username,
                "password": self.password,
            },
        )
        return await self.read()

    async def read(self):
        """Require complete, consistent pagination and validated tunnels."""
        async with self.lock:
            routes = []
            total = None
            try:
                for page in range(1, 1002):
                    data = await self._request(
                        "GET",
                        "/api/smartRoute/getRoutingWhitelist/domain",
                        params={"pageNo": page, "pageSize": 100},
                    )
                    # Intentionally strict until additional envelopes are evidenced.
                    if not isinstance(data, dict) or set(data) - {"list", "total"}:
                        raise ValueError
                    rows, count = data["list"], data["total"]
                    if (
                        not isinstance(rows, list)
                        or type(count) is not int
                        or not 0 <= count <= 100_000
                        or len(rows) > 100
                    ):
                        raise ValueError
                    if total is not None and count != total:
                        raise ValueError
                    total = count
                    for row in rows:
                        routes.append(
                            Route.parse(
                                [
                                    row[k]
                                    for k in (
                                        "domainName",
                                        "regionCode",
                                        "countryCode",
                                        "tunnelCode",
                                    )
                                ]
                            )
                        )
                    index_routes(routes)
                    if len(routes) > total or (not rows and len(routes) < total):
                        raise ValueError
                    if not rows and len(routes) == total:
                        break
                else:
                    raise ValueError
                tunnels = await self._request("GET", "/api/smartRoute/listTunnels")
                if not isinstance(tunnels, list):
                    raise ValueError
                codes = tuple(code(t["tunnelCode"]) for t in tunnels)
                if len(codes) != len(set(codes)):
                    raise ValueError
                return Snapshot(tuple(sorted(routes)), codes)
            except (ValueError, KeyError, TypeError, AttributeError):
                raise ApiError("Unsupported or incomplete inventory response") from None

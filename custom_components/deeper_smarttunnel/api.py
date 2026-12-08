"""Read-only AtomOS transport with isolated, serialized session recovery."""

import asyncio
import json
import ssl
from dataclasses import dataclass

import aiohttp

from .const import TLS_STRICT
from .errors import (
    ApiError,
    AuthenticationError,
    BusinessError,
    CompletenessError,
    DeviceUnavailable,
    DnsError,
    MissingFields,
    PaginationError,
    SessionExpired,
    TunnelFormatError,
    UnknownResponse,
    UnsafeDestination,
)
from .models import Route, code
from .network import DeviceResolver, validate_url
from .response import check_business_error, response_shape, whitelist_page
from .tls import TlsSettings, classify_tls_error

# Re-exported for existing alpha callers.
__all__ = [
    "ApiError",
    "AuthenticationError",
    "AtomOSClient",
    "Snapshot",
    "validate_url",
]
WHITELIST = "/api/smartRoute/getRoutingWhitelist/domain"
TUNNELS = "/api/smartRoute/listTunnels"
LOGIN = "/api/admin/login"
PAGE_SIZE = 100
MAX_RECORDS = 100_000


@dataclass(frozen=True)
class Snapshot:
    """Complete inventory, kept out of entity attributes and diagnostics."""

    routes: tuple[Route, ...]
    tunnels: tuple[str, ...]


class AtomOSClient:
    """One operation lock covers reads and at most one recovery login.

    Internal helpers never acquire the lock. A rejected recovery is latched so
    queued/concurrent callers cannot repeatedly attempt the same credentials.
    Only explicit login (or a new config entry session) clears this latch.
    """

    def __init__(
        self,
        url,
        username,
        password,
        *,
        tls_mode=TLS_STRICT,
        certificate_fingerprint=None,
    ):
        self.url = validate_url(url)
        self.tls = TlsSettings.for_url(self.url, tls_mode, certificate_fingerprint)
        self.username, self.password = username, password
        self._resolver = DeviceResolver()
        self.session = aiohttp.ClientSession(
            trust_env=False,
            connector=aiohttp.TCPConnector(
                resolver=self._resolver,
                use_dns_cache=False,
                ssl=self.tls.connector_ssl(),
            ),
            cookie_jar=aiohttp.CookieJar(unsafe=True),
            timeout=aiohttp.ClientTimeout(total=15),
        )
        self.lock = asyncio.Lock()
        self._reauth_required = False
        self.last_error = None
        self.last_auth_event = None
        self.recoveries = 0
        self.response_shapes = {}
        self.business_error_code = None

    async def close(self):
        """Release connections and the privately owned resolver."""
        await self.session.close()
        await self._resolver.close()

    def diagnostics(self):
        """Explicit allowlist: no entry data, URL, credentials or inventories."""
        return {
            "last_error": self.last_error,
            "last_auth_event": self.last_auth_event,
            "session_recoveries": self.recoveries,
            "reauth_required": self._reauth_required,
            "response_shapes": self.response_shapes.copy(),
            "business_error_code": self.business_error_code,
        }

    async def _request(self, method, path, **kwargs):
        operation = {WHITELIST: "whitelist", TUNNELS: "tunnels", LOGIN: "login"}.get(
            path, "other"
        )
        try:
            async with self.session.request(
                method, self.url + path, allow_redirects=False, **kwargs
            ) as response:
                if response.status in {401, 403}:
                    # No body is needed for auth semantics. Read a bounded sample
                    # only for structural evidence; malformed bodies stay 401/403.
                    try:
                        await self._read_json(response, operation, limit=4096)
                    except (ApiError, aiohttp.ClientError, TimeoutError):
                        pass  # The HTTP status alone retains auth semantics.
                    if path == LOGIN:
                        raise AuthenticationError()
                    raise SessionExpired()
                if 300 <= response.status < 400:
                    raise UnsafeDestination("Device redirect rejected")
                if response.status != 200:
                    raise DeviceUnavailable("Unexpected HTTP status")
                data = await self._read_json(response, operation)
                if (
                    isinstance(data, dict)
                    and data.get("error") == "DPN.CustomDomain.reachedMax"
                ):
                    self.business_error_code = "DPN.CustomDomain.reachedMax"
                check_business_error(data)
                return data
        except (
            aiohttp.ClientConnectorCertificateError,
            aiohttp.ServerFingerprintMismatch,
            aiohttp.ClientSSLError,
            ssl.SSLError,
        ) as err:
            raise classify_tls_error(err) from None
        except aiohttp.ClientConnectorDNSError:
            raise DnsError() from None
        except (aiohttp.ClientError, TimeoutError):
            raise DeviceUnavailable("Device connection failed") from None

    async def _read_json(self, response, operation, *, limit=2_000_000):
        """Bounded stream parsing; diagnostics records types, never values."""
        if response.content_length and response.content_length > limit:
            raise UnknownResponse("Response too large")
        raw = bytearray()
        async for chunk in response.content.iter_chunked(min(64 * 1024, limit + 1)):
            raw.extend(chunk)
            if len(raw) > limit:
                raise UnknownResponse("Response too large")
        try:
            data = json.loads(raw)
        except (ValueError, UnicodeError, RecursionError):
            self.response_shapes[operation] = {"type": "non_json"}
            raise UnknownResponse("Expected JSON response") from None
        self.response_shapes[operation] = response_shape(data)
        return data

    async def _login_and_read(self):
        """Login is validated exclusively by a subsequent protected inventory."""
        self.session.cookie_jar.clear()
        try:
            await self._request(
                "POST",
                LOGIN,
                json={
                    "username": self.username,
                    "password": self.password,
                },
            )
        except BusinessError:
            # Explicit rejection of the login operation, no code guessing.
            raise AuthenticationError() from None
        return await self._read_inventory()

    async def login(self):
        """Explicit authentication, without automatic retries of failed POST."""
        async with self.lock:
            self._reauth_required = False
            try:
                result = await self._login_and_read()
            except ApiError as err:
                self.last_error = err.category
                if isinstance(err, AuthenticationError):
                    self._reauth_required = True
                raise
            self.last_error = None
            return result

    async def read(self):
        """Read, or recover an expired session exactly once inside the lock."""
        async with self.lock:
            if self._reauth_required:
                self.last_error = "authentication_error"
                raise AuthenticationError()
            try:
                try:
                    result = await self._read_inventory()
                except SessionExpired:
                    self.last_auth_event = "session_expired"
                    try:
                        result = await self._login_and_read()
                    except AuthenticationError:
                        self._reauth_required = True
                        raise
                    self.recoveries += 1
            except ApiError as err:
                self.last_error = err.category
                raise
            self.last_error = None
            return result

    async def _read_inventory(self):
        """Fail closed if completeness cannot be proved; no inferred empty lists."""
        routes = {}
        total = None
        for page in range(1, MAX_RECORDS // PAGE_SIZE + 2):
            data = await self._request(
                "GET", WHITELIST, params={"pageNo": page, "pageSize": PAGE_SIZE}
            )
            rows = whitelist_page(data, page, PAGE_SIZE)
            if "total" not in data:
                # Upstream synthesizes total: its presence on hardware is unknown.
                raise CompletenessError()
            count = data["total"]
            if (
                type(count) is not int
                or not 0 <= count <= MAX_RECORDS
                or len(rows) > PAGE_SIZE
                or (total is not None and count != total)
            ):
                raise PaginationError()
            total = count
            for row in rows:
                if not isinstance(row, dict):
                    raise UnknownResponse()
                check_business_error(row)
                try:
                    values = [
                        row[k]
                        for k in (
                            "domainName",
                            "regionCode",
                            "countryCode",
                            "tunnelCode",
                        )
                    ]
                except KeyError:
                    raise MissingFields() from None
                try:
                    route = Route.parse(values)
                except (ValueError, TypeError, AttributeError):
                    raise UnknownResponse() from None
                if route.domain in routes:
                    raise PaginationError()
                routes[route.domain] = route
            if len(routes) > total or (not rows and len(routes) < total):
                raise PaginationError()
            if not rows and len(routes) == total:
                break
        else:
            raise PaginationError()
        tunnels = await self._request("GET", TUNNELS)
        check_business_error(tunnels)
        try:
            if not isinstance(tunnels, list):
                raise ValueError
            for tunnel in tunnels:
                check_business_error(tunnel)
            codes = tuple(code(t["tunnelCode"]) for t in tunnels)
            if len(codes) != len(set(codes)):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            raise TunnelFormatError() from None
        return Snapshot(tuple(sorted(routes.values())), codes)

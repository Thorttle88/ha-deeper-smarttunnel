"""Read-only AtomOS transport with isolated, serialized session recovery."""

import asyncio
import json
import ssl
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic

import aiohttp

from .auth import encrypt_password, validate_login_result
from .const import TLS_STRICT
from .errors import (
    ApiError,
    AtomosDecryptionError,
    AuthenticationError,
    BusinessError,
    CompletenessError,
    DeviceUnavailable,
    DnsAddressChanged,
    DnsError,
    LoginRequestError,
    MissingFields,
    PaginationError,
    SessionExpired,
    TlsError,
    TunnelFormatError,
    UnknownResponse,
    UnsafeDestination,
    UnsafeDnsAddress,
)
from .inventory import Category, Section, firmware_version, parse_record, record_key
from .models import Route, code
from .network import DeviceResolver, validate_url
from .operational import (
    DPN_MODE,
    NODE_MODE,
    Observation,
    dpn_mode,
    node_mode,
    observed,
    tunnel_info,
)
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
SOFTWARE = "/api/system-info/software-info"
DEVICE_ID = "/api/admin/getDeviceId"
HARDWARE_ID = "/api/system-info/hardware-info"
REFRESH_TUNNEL = "/api/smartRoute/refreshTunnel"
ROUTING_PATHS = {
    Category.DIRECT_DOMAIN: "/api/smartRoute/getRoutingBlacklist/domain",
    Category.SMART_IP: "/api/smartRoute/getRoutingWhitelist/ip",
    Category.DIRECT_IP: "/api/smartRoute/getRoutingBlacklist/ip",
}
NETWORK_EXCEPTION_NAMES = frozenset(
    {
        "ClientConnectorDNSError",
        "ClientConnectorCertificateError",
        "ServerFingerprintMismatch",
        "ClientConnectorSSLError",
        "ClientSSLError",
        "SSLError",
        "SSLCertVerificationError",
        "ClientConnectorError",
        "ClientConnectionError",
        "ClientOSError",
        "ServerDisconnectedError",
        "ConnectionTimeoutError",
        "SocketTimeoutError",
        "ServerTimeoutError",
        "TimeoutError",
        "ClientConnectionResetError",
        "ClientPayloadError",
    }
)


def safe_network_exception(error):
    """Export only known class identifiers, never arbitrary class names/text."""
    name = type(error).__name__
    return name if name in NETWORK_EXCEPTION_NAMES else "ClientError"


PAGE_SIZE = 100
MAX_RECORDS = 100_000


@dataclass(frozen=True)
class Snapshot:
    """Mandatory Smart inventory plus independently validated optional sections."""

    routes: tuple[Route, ...]
    tunnels: tuple[str, ...]
    sections: tuple[Section, ...] = ()
    firmware: str | None = None
    dpn: Observation = Observation()
    node_selection: Observation = Observation()
    tunnel_details: Observation = Observation()

    def section(self, category):
        if category == Category.SMART_DOMAIN:
            return Section(category, "available", self.routes)
        return next(
            (s for s in self.sections if s.category == category), Section(category)
        )

    @property
    def complete(self):
        return all(self.section(c).status == "available" for c in Category)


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
        expanded_inventory=False,
        operational_inventory=False,
        tls_mode=TLS_STRICT,
        certificate_fingerprint=None,
    ):
        self.operational_inventory = operational_inventory
        self._operational = (Observation(), Observation(), Observation())
        self.expanded_inventory = expanded_inventory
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
        self.last_operation = None
        self.http_status = None
        self.network_exception = None

    async def close(self):
        """Release connections and the privately owned resolver."""
        await self.session.close()
        await self._resolver.close()

    def diagnostics(self):
        """Explicit allowlist: no entry data, URL, credentials or inventories."""
        return {
            "last_error": self.last_error,
            "last_operation": self.last_operation,
            "http_status": self.http_status,
            "network_exception": self.network_exception,
            "last_auth_event": self.last_auth_event,
            "session_recoveries": self.recoveries,
            "reauth_required": self._reauth_required,
            "response_shapes": self.response_shapes.copy(),
            "business_error_code": self.business_error_code,
        }

    async def _request(self, method, path, **kwargs):
        operation = {
            **{p: c.value for c, p in ROUTING_PATHS.items()},
            WHITELIST: "whitelist",
            TUNNELS: "tunnels",
            LOGIN: "login",
            SOFTWARE: "firmware",
            DPN_MODE: "dpn_mode",
            NODE_MODE: "node_selection",
            REFRESH_TUNNEL: "tunnel_reinitialize",
            "/api/smartRoute/getRoutingRecord/domain": "query_domain",
            "/api/smartRoute/getRoutingRecord/ip": "query_ip",
        }.get(path, "other")
        self.last_operation = operation if operation != "other" else None
        self.http_status = None
        self.network_exception = None
        self.business_error_code = None
        try:
            async with self.session.request(
                method, self.url + path, allow_redirects=False, **kwargs
            ) as response:
                self.http_status = response.status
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
                if response.status == 304 and operation in {"query_domain", "query_ip"}:
                    raise UnknownResponse("Query has no validated cached body")
                if 300 <= response.status < 400:
                    raise UnsafeDestination("Device redirect rejected")
                if path == LOGIN and response.status in {400, 500}:
                    try:
                        data = await self._read_json(response, operation)
                    except (ApiError, aiohttp.ClientError, TimeoutError):
                        data = None
                    if (
                        response.status == 500
                        and isinstance(data, dict)
                        and "decryptionError" in data
                    ):
                        self.business_error_code = "decryptionError"
                        raise AtomosDecryptionError()
                    if response.status == 400:
                        raise LoginRequestError()
                if response.status != 200:
                    raise DeviceUnavailable("Unexpected HTTP status")
                data = await self._read_json(
                    response,
                    operation,
                    limit=16_384
                    if operation in {"query_domain", "query_ip"}
                    else 2_000_000,
                )
                if (
                    isinstance(data, dict)
                    and data.get("error") == "DPN.CustomDomain.reachedMax"
                ):
                    self.business_error_code = "DPN.CustomDomain.reachedMax"
                if path not in {LOGIN, REFRESH_TUNNEL}:
                    check_business_error(data)
                return data
        except (
            aiohttp.ClientConnectorCertificateError,
            aiohttp.ServerFingerprintMismatch,
            aiohttp.ClientSSLError,
            ssl.SSLError,
        ) as err:
            self.network_exception = safe_network_exception(err)
            raise classify_tls_error(err) from None
        except aiohttp.ClientConnectorDNSError as err:
            self.last_operation = "dns"
            self.network_exception = safe_network_exception(err)
            raise DnsError() from None
        except (UnsafeDnsAddress, DnsAddressChanged):
            self.last_operation = "dns"
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            self.network_exception = safe_network_exception(err)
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
        self.last_operation = "login"
        self.http_status = None
        self.network_exception = None
        # RSA/key loading is deliberately outside HA's event loop. There is no
        # plaintext fallback, discovery request or extra login attempt.
        encrypted_password = await asyncio.to_thread(encrypt_password, self.password)
        try:
            result = await self._request(
                "POST",
                LOGIN,
                json={
                    "username": self.username,
                    "password": encrypted_password,
                },
            )
        except BusinessError:
            # Explicit rejection of the login operation, no code guessing.
            raise AuthenticationError() from None
        validate_login_result(result)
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
            return await self._read_under_lock()

    async def _read_under_lock(self):
        """Same read recovery, caller must already own the operation lock."""
        if self._reauth_required:
            # Preserve the specific rejected-login diagnostic for queued
            # callers; do not overwrite decryption/protocol evidence.
            self.last_error = self.last_error or "authentication_error"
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

    async def query(self, resource):
        """Explicit domain/IPv4 lookup; one bounded auth recovery, no cache."""
        from .query import QUERY_INTERVAL, QUERY_PATHS, parse_query, query_resource

        kind, value = query_resource(resource)
        async with self.lock:
            if self._reauth_required:
                raise AuthenticationError()
            for attempt in range(2):
                await asyncio.sleep(
                    max(0, getattr(self, "_next_query", 0) - monotonic())
                )
                self._next_query = monotonic() + QUERY_INTERVAL
                try:
                    result = await self._request(
                        "GET",
                        QUERY_PATHS[kind],
                        params={"routingAddress": value},
                        headers={
                            "Cache-Control": "no-cache, no-store",
                            "Pragma": "no-cache",
                        },
                    )
                    return parse_query(result, kind, value)
                except SessionExpired:
                    self.last_auth_event = "session_expired"
                    if attempt:
                        self._reauth_required = True
                        raise
                    try:
                        await self._login_and_read()
                    except AuthenticationError:
                        self._reauth_required = True
                        raise
                    self.recoveries += 1

    async def identify(self):
        """Two fixed read-only identity observations; raw IDs never escape."""
        async with self.lock:
            return await self._identify_under_lock()

    async def _identify_under_lock(self):
        from .identity import identity_digest

        if self._reauth_required:
            raise AuthenticationError()
        try:
            first = await self._request("GET", DEVICE_ID)
            second = await self._request("GET", HARDWARE_ID)
        except SessionExpired:
            self.last_auth_event = "session_expired"
            try:
                await self._login_and_read()
            except AuthenticationError:
                self._reauth_required = True
                raise
            self.recoveries += 1
            try:
                first = await self._request("GET", DEVICE_ID)
                second = await self._request("GET", HARDWARE_ID)
            except AuthenticationError:
                self._reauth_required = True
                raise
        return await asyncio.to_thread(identity_digest, first, second)

    async def _refresh_tunnel_once(self, tunnel):
        """Fixed POST only; caller owns lock and persisted intent. No retries."""
        code(tunnel)
        data = await self._request("POST", REFRESH_TUNNEL, json={"tunnelCode": tunnel})
        if not isinstance(data, dict) or type(data.get("success")) is not bool:
            raise UnknownResponse()
        # Only success/reason are evidenced by the native consumer. Contradictory
        # or additional status/error envelopes cannot acknowledge a mutation.
        if (
            data.keys() - {"success", "reason"}
            or (
                "reason" in data
                and data["reason"] is not None
                and not isinstance(data["reason"], str)
            )
            or (data["success"] and data.get("reason"))
        ):
            raise UnknownResponse()
        return data["success"]

    async def _read_inventory(self):
        """Fail closed if completeness cannot be proved; no inferred empty lists."""
        routes = await self._read_section(Category.SMART_DOMAIN, WHITELIST)
        tunnel_read_started = datetime.now(UTC).isoformat()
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
        sections = []
        firmware = None
        if self.expanded_inventory:
            try:
                software = await self._request("GET", SOFTWARE)
                if isinstance(software, dict):
                    firmware = firmware_version(software.get("softwareVersion"))
            except (AuthenticationError, UnsafeDestination, DnsError, TlsError):
                raise
            except ApiError:
                pass  # Unknown firmware never implies unsupported list capability.

            for category, path in ROUTING_PATHS.items():
                try:
                    records = await self._read_section(category, path)
                    sections.append(Section(category, "available", records))
                except (AuthenticationError, UnsafeDestination, DnsError, TlsError):
                    raise
                except ApiError as err:
                    # No stable firmware capability map exists. A failed read is
                    # unavailable, not proof the firmware lacks this feature.
                    sections.append(
                        Section(category, "unavailable", error=err.category)
                    )
        dpn, node, details = self._operational
        if self.operational_inventory:
            try:
                details = Observation(
                    tunnel_info(tunnels), "available", tunnel_read_started
                )
            except (ValueError, KeyError, TypeError, ApiError):
                details = details.failed("unknown_response")
            observations = []
            for path, parser, previous in (
                (DPN_MODE, dpn_mode, dpn),
                (NODE_MODE, node_mode, node),
            ):
                try:
                    observations.append(
                        observed(parser(await self._request("GET", path)))
                    )
                except (AuthenticationError, UnsafeDestination, DnsError, TlsError):
                    raise
                except (ValueError, TypeError, KeyError, ApiError) as err:
                    observations.append(
                        previous.failed(getattr(err, "category", "unknown_response"))
                    )
            dpn, node = observations
            self._operational = dpn, node, details
        return Snapshot(routes, codes, tuple(sections), firmware, dpn, node, details)

    async def _read_section(self, category, path):
        records = {}
        total = None
        for page in range(1, MAX_RECORDS // PAGE_SIZE + 2):
            data = await self._request(
                "GET", path, params={"pageNo": page, "pageSize": PAGE_SIZE}
            )
            rows = whitelist_page(data, page, PAGE_SIZE)
            if "total" not in data:
                raise CompletenessError()
            count = data["total"]
            if (
                type(count) is not int
                or not 0 <= count <= MAX_RECORDS
                or len(rows) > PAGE_SIZE
                or (total is not None and total != count)
            ):
                raise PaginationError()
            total = count
            for row in rows:
                if not isinstance(row, dict):
                    raise UnknownResponse()
                check_business_error(row)
                try:
                    record = parse_record(category, row)
                except KeyError:
                    raise MissingFields() from None
                except (ValueError, TypeError, AttributeError):
                    raise UnknownResponse() from None
                key = record_key(record)
                if key in records:
                    raise PaginationError()
                records[key] = record
            if len(records) > total or (not rows and len(records) < total):
                raise PaginationError()
            if not rows:
                return tuple(sorted(records.values()))
        raise PaginationError()

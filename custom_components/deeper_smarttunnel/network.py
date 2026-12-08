"""Origin validation and DNS filtering at the actual connection boundary."""

import ipaddress
import socket

import aiohttp
from aiohttp.abc import AbstractResolver
from yarl import URL

# Deeper's official AtomOS FAQ; not a general public-IP exception.
ATOMOS_HOSTNAMES = frozenset({"local.deeper.network"})
ATOMOS_ADDRESSES = frozenset({"34.34.34.34", "11.22.33.44"})
LOCAL_NETWORKS = tuple(
    ipaddress.ip_network(value)
    for value in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "fc00::/7",
    )
)


def allowed_address(value: str) -> bool:
    """Allow only explicit device aliases, RFC1918 and IPv6 ULA addresses."""
    try:
        address = ipaddress.ip_address(value)
        return str(address) in ATOMOS_ADDRESSES or any(
            address in network for network in LOCAL_NETWORKS
        )
    except ValueError:
        return False


def validate_url(value: str) -> str:
    """Require a bare, unambiguous device origin, without credentials or redirects."""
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
            or "%" in host
            or url.port is None
            or not 1 <= url.port <= 65535
        ):
            raise ValueError
        if not allowed_address(host) and host not in ATOMOS_HOSTNAMES:
            if not host.endswith(".local") or len(host) > 253:
                raise ValueError
            # A .local name is only a candidate, not proof of a safe destination.
            import re

            if any(
                not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", p)
                for p in host.split(".")
            ):
                raise ValueError
        return str(url.with_path("")).rstrip("/")
    except (ValueError, TypeError):
        raise ValueError("Expected local device HTTP(S) origin") from None


class DeviceResolver(AbstractResolver):
    """Filter every DNS answer before aiohttp can connect or send any bytes.

    Reject the entire answer on mixed public/private results. The connector uses
    these exact numeric addresses, so there is no second unvalidated DNS lookup.
    DNS caching is disabled in the connector to revalidate reconnects/rebinding.
    """

    def __init__(self):
        self._resolver = aiohttp.resolver.ThreadedResolver()
        self._pinned = {}

    async def resolve(self, host, port=0, family=socket.AF_INET):
        from .errors import DnsAddressChanged, UnsafeDnsAddress

        records = await self._resolver.resolve(host, port, family)
        if not records or any(not allowed_address(r["host"]) for r in records):
            raise UnsafeDnsAddress("Unsafe device destination")
        addresses = frozenset(r["host"] for r in records)
        if host in self._pinned and not addresses <= self._pinned[host]:
            raise DnsAddressChanged("Device DNS destination changed; reload required")
        self._pinned.setdefault(host, addresses)
        return records

    async def close(self):
        await self._resolver.close()

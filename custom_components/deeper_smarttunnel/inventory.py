"""Typed routing categories; unknown is distinct from a verified empty list."""

import re
from dataclasses import dataclass
from enum import StrEnum
from ipaddress import ip_address

from .models import Route, code, normalize_domain, validated_field


class Category(StrEnum):
    SMART_DOMAIN = "smart_domain"
    DIRECT_DOMAIN = "direct_domain"
    SMART_IP = "smart_ip"
    DIRECT_IP = "direct_ip"


SmartDomain = Route  # Preserve the public four-column model and service contract.


@dataclass(frozen=True, order=True)
class DirectDomain:
    domain: str

    def __post_init__(self):
        object.__setattr__(
            self, "domain", validated_field("domain", normalize_domain, self.domain)
        )


@dataclass(frozen=True, order=True)
class SmartIP:
    ip: str
    tunnel: str

    def __post_init__(self):
        object.__setattr__(self, "ip", validated_field("ip", normalize_ip, self.ip))
        validated_field("tunnel", code, self.tunnel)


@dataclass(frozen=True, order=True)
class DirectIP:
    ip: str

    def __post_init__(self):
        object.__setattr__(self, "ip", validated_field("ip", normalize_ip, self.ip))


@dataclass(frozen=True)
class Section:
    """Only available sections carry records, including successfully empty ones."""

    category: Category
    status: str = "unknown"
    records: tuple[Route | DirectDomain | SmartIP | DirectIP, ...] = ()
    error: str | None = None

    def __post_init__(self):
        if not isinstance(self.category, Category) or not isinstance(
            self.records, tuple
        ):
            raise ValueError("Invalid category records")
        if self.status not in {"available", "unknown", "unavailable", "unsupported"}:
            raise ValueError("Invalid section status")
        if self.status != "available" and self.records:
            raise ValueError("Unavailable records")
        expected = {
            Category.SMART_DOMAIN: Route,
            Category.DIRECT_DOMAIN: DirectDomain,
            Category.SMART_IP: SmartIP,
            Category.DIRECT_IP: DirectIP,
        }[self.category]
        if any(type(row) is not expected for row in self.records):
            raise ValueError("Wrong category record")
        keys = [record_key(row) for row in self.records]
        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate record")


def record_key(row):
    return row.domain if isinstance(row, (Route, DirectDomain)) else row.ip


def normalize_ip(value):
    """Accept literal addresses only; CIDR/ranges need firmware evidence."""
    if not isinstance(value, str) or "%" in value:
        raise ValueError("Invalid IP network")
    return str(ip_address(value.strip()))


def parse_record(category, row):
    """Required names evidenced by the vendor UI; no Direct tunnel sentinel."""
    if category == Category.SMART_DOMAIN:
        return Route.parse(
            [row[k] for k in ("domainName", "regionCode", "countryCode", "tunnelCode")]
        )
    if category == Category.DIRECT_DOMAIN:
        return DirectDomain(row["domainName"])
    if category == Category.SMART_IP:
        return SmartIP(row["ip"], row["tunnelCode"])
    return DirectIP(row["ip"])


def firmware_version(value):
    """Allow only bounded version-like metadata; never arbitrary device text."""
    if (
        isinstance(value, str)
        and len(value) <= 64
        and re.fullmatch(r"[0-9]+(?:\.[0-9A-Za-z]+){1,5}", value)
    ):
        return value
    return None

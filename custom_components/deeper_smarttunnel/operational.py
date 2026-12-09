"""Read-only operational observations; routing and backup contracts stay separate."""

from dataclasses import dataclass
from datetime import UTC, datetime
from ipaddress import ip_address

from .errors import UnknownResponse
from .models import code
from .response import check_business_error

DPN_MODE = "/api/smartRoute/getDpnMode"
NODE_MODE = "/api/smartRoute/nodeLbMode"


@dataclass(frozen=True)
class DpnMode:
    mode: str
    selected: str | None = None
    smart_backup: str | None = None
    full_target: str | None = None


@dataclass(frozen=True)
class TunnelInfo:
    code: str
    region: str | None = None
    country: str | None = None
    active_ips: int | None = None
    active_ip: str | None = None


@dataclass(frozen=True)
class Observation:
    value: DpnMode | str | tuple[TunnelInfo, ...] | None = None
    status: str = "unknown"
    last_success: str | None = None
    error: str | None = None
    stale: bool = False

    def failed(self, reason):
        return Observation(
            self.value, "unavailable", self.last_success, reason, self.value is not None
        )


def observed(value):
    return Observation(value, "available", datetime.now(UTC).isoformat())


def optional_code(data, key):
    return code(data[key]) if data.get(key) is not None else None


def dpn_mode(data):
    check_business_error(data)
    if not isinstance(data, dict) or data.get("dpnMode") not in {
        "smart",
        "full",
        "disabled",
    }:
        raise UnknownResponse()
    return DpnMode(
        data["dpnMode"],
        optional_code(data, "tunnelCode"),
        optional_code(data, "smartTunnel"),
        optional_code(data, "fullTunnel"),
    )


def node_mode(data):
    check_business_error(data)
    if not isinstance(data, dict) or data.get("mode") not in {
        "none",
        "random",
        "domain",
        "rr",
    }:
        raise UnknownResponse()
    return data["mode"]


def tunnel_info(rows):
    result = []
    for row in rows:
        number = row.get("activeNum")
        if number is not None and (type(number) is not int or number < 0):
            raise UnknownResponse()
        ip = row.get("activeIp")
        if ip not in {None, ""}:
            if not isinstance(ip, str):
                raise UnknownResponse()
            ip = str(ip_address(ip))
        result.append(
            TunnelInfo(
                code(row["tunnelCode"]),
                optional_code(row, "regionCode"),
                optional_code(row, "countryCode"),
                number,
                ip or None,
            )
        )
    return tuple(result)

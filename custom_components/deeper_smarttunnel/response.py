"""Conservative schema validation and value-free compatibility evidence."""

from .errors import BusinessError, MissingFields, UnknownResponse

# Field *names* from API research. No arbitrary response keys reach diagnostics.
KNOWN_FIELDS = frozenset(
    {
        "list",
        "total",
        "pageNo",
        "pageSize",
        "domainName",
        "ip",
        "regionCode",
        "countryCode",
        "tunnelCode",
        "activeNum",
        "addedByUser",
        "activeIp",
        "notAuthenticated",
        "decryptionError",
        "error",
        "errors",
        "code",
        "success",
        "message",
        "msg",
        "data",
        "status",
    }
)


def response_shape(value, depth=0):
    """Bounded schema only: known names/types, never scalar values or raw keys."""
    if depth >= 3:
        return {"type": type_name(value)}
    if isinstance(value, dict):
        return {
            "type": "object",
            "fields": {
                k: response_shape(value[k], depth + 1)
                for k in sorted(KNOWN_FIELDS & value.keys())
            },
            "other_fields": min(len(value.keys() - KNOWN_FIELDS), 100),
        }
    if isinstance(value, list):
        # One structural sample, without list length or domain values.
        return {
            "type": "array",
            "item": response_shape(value[0], depth + 1) if value else None,
        }
    return {"type": type_name(value)}


def type_name(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, str):
        return "string"
    if isinstance(value, (int, float)):
        return "number"
    return "array" if isinstance(value, list) else "object"


def check_business_error(data):
    """Recognize explicit error indicators; do not guess numeric success codes."""
    if not isinstance(data, dict):
        return
    if any(data.get(k) not in (None, False, "", [], {}) for k in ("error", "errors")):
        raise BusinessError()
    if data.get("success") is False:
        raise BusinessError()
    # Status/code semantics are not documented. Even code=0/200 is not assumed OK.
    if any(k in data for k in ("code", "status", "message", "msg", "success")):
        raise UnknownResponse()


def whitelist_page(data, page, size):
    """Validate required list and optional, explicitly checked pagination echoes.

    Echoes are a defensive compatibility policy, not hardware-observed fields.
    Other unknown metadata is not interpreted as proof of success/completeness.
    """
    check_business_error(data)
    if not isinstance(data, dict):
        raise UnknownResponse()
    if "list" not in data:
        raise MissingFields()
    if not isinstance(data["list"], list):
        raise UnknownResponse()
    for key, expected in (("pageNo", page), ("pageSize", size)):
        if key in data and (type(data[key]) is not int or data[key] != expected):
            from .errors import PaginationError

            raise PaginationError()
    if data.keys() - {"list", "total", "pageNo", "pageSize", "error", "errors"}:
        raise UnknownResponse()
    return data["list"]

"""Validated immutable routing records."""

import re
from dataclasses import dataclass
from functools import partial


def normalize_domain(value: str) -> str:
    """Normalize DNS names without assuming suffix matching."""
    try:
        domain = value.strip().rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise ValueError("Invalid domain") from None
    if (
        len(domain) > 253
        or "." not in domain
        or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
            for part in domain.split(".")
        )
    ):
        raise ValueError("Invalid domain")
    return domain


def code(value: str, *, optional: bool = False) -> str:
    """Validate opaque AtomOS routing codes, without inventing countries."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,64}" if not optional else r"[A-Za-z0-9_-]{0,64}", value
    ):
        raise ValueError("Invalid routing code")
    return value


class RecordValidationError(ValueError):
    """Safe field identifier, never the rejected user value."""

    def __init__(self, field):
        self.field = field
        super().__init__(f"Invalid {field}")


def validated_field(field, validator, value):
    try:
        return validator(value)
    except (ValueError, TypeError, AttributeError):
        raise RecordValidationError(field) from None


@dataclass(frozen=True, order=True)
class Route:
    """One exact domain route."""

    domain: str
    region: str
    country: str
    tunnel: str

    @classmethod
    def parse(cls, values):
        """Validate all four fields."""
        domain, region, country, tunnel = values
        return cls(
            validated_field("domain", normalize_domain, domain),
            validated_field("region", partial(code, optional=True), region),
            validated_field("country", partial(code, optional=True), country),
            validated_field("tunnel", code, tunnel),
        )


def index_routes(routes):
    """Reject duplicates, including identical records in device responses."""
    result = {}
    for route in routes:
        if route.domain in result:
            raise ValueError("Duplicate domain")
        result[route.domain] = route
    return result

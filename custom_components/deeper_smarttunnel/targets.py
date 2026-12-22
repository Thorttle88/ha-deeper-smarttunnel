"""Read-only assignment evidence. No geography table or native import contract."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from .inventory import Category
from .models import code
from .operational import TunnelInfo
from .planning import fingerprint

MAX_METADATA_AGE = 300  # Approved local policy, not an AtomOS guarantee.


class TargetMetadataError(ValueError):
    """Safe structured reason without device/user data."""

    def __init__(self, reason):
        self.category = f"target_metadata_{reason}"
        super().__init__(self.category)


def diagnostic_export(artifact_type="diagnostic_diff"):
    """Additive envelope only; existing CSV/JSON payloads remain unchanged."""
    return {
        "kind": "diagnostic",
        "artifact_type": artifact_type,
        "import_ready": False,
        "native_lossless": False,
        "blocked_reasons": [
            "native_file_format_unverified",
            "native_import_semantics_unverified",
            "native_lossless_unavailable",
        ],
    }


@dataclass(frozen=True)
class TargetAssignment:
    region: str
    country: str
    tunnel: str
    observed_at: str
    validated_at: str
    quality: str = "complete_fresh"
    source: str = "listTunnels"
    max_age_seconds: int = MAX_METADATA_AGE


def metadata_timestamp(observation, *, now=None):
    """One O(1) freshness policy, also used immediately before WS enqueue."""
    now = now or datetime.now(UTC)
    if observation.stale:
        raise TargetMetadataError("stale")
    if observation.status != "available" or observation.error:
        raise TargetMetadataError("missing")
    try:
        timestamp = datetime.fromisoformat(observation.last_success)
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError
        age = (now - timestamp).total_seconds()
    except (TypeError, ValueError, OverflowError):
        raise TargetMetadataError("missing") from None
    if age < 0 or age > MAX_METADATA_AGE:
        raise TargetMetadataError("stale")
    return timestamp


def resolve_target(snapshot, category, tunnel, region="", country="", *, now=None):
    """Resolve a complete tuple only from one fresh per-device observation.

    Old region/country parameters are assertions, never overrides. Runtime node
    counts and exit-IP geography cannot supply assignment metadata.
    """
    try:
        category = Category(category)
        code(tunnel)
    except (ValueError, TypeError):
        raise TargetMetadataError("unsupported") from None
    if category not in {Category.SMART_DOMAIN, Category.SMART_IP} or tunnel in {
        "ZZ",
        "LL",
    }:
        raise TargetMetadataError("unsupported")
    if tunnel not in snapshot.tunnels:
        raise TargetMetadataError("inconsistent")
    if len(snapshot.tunnels) != len(set(snapshot.tunnels)):
        raise TargetMetadataError("ambiguous")
    observation = snapshot.tunnel_details
    now = now or datetime.now(UTC)
    timestamp = metadata_timestamp(observation, now=now)
    rows = observation.value
    if not isinstance(rows, tuple) or any(type(r) is not TunnelInfo for r in rows):
        raise TargetMetadataError("missing")
    try:
        codes = [code(r.code) for r in rows]
    except (ValueError, TypeError):
        raise TargetMetadataError("inconsistent") from None
    if len(codes) != len(set(codes)):
        raise TargetMetadataError("ambiguous")
    if set(codes) != set(snapshot.tunnels):
        raise TargetMetadataError("inconsistent")
    selected = next(r for r in rows if r.code == tunnel)
    if {"region", "country"}.intersection(selected.unavailable_fields):
        raise TargetMetadataError("inconsistent")
    if not selected.region or not selected.country:
        raise TargetMetadataError("missing")
    try:
        code(selected.region)
        code(selected.country)
    except (ValueError, TypeError):
        raise TargetMetadataError("inconsistent") from None
    for supplied, actual in ((region, selected.region), (country, selected.country)):
        if not isinstance(supplied, str) or supplied and supplied != actual:
            raise TargetMetadataError("inconsistent")
    return TargetAssignment(
        selected.region,
        selected.country,
        tunnel,
        timestamp.isoformat(),
        now.isoformat(),
    )


def target_options(snapshot, *, now=None):
    """Backend validated options, with safe disabled reasons, no active IP/ID."""
    now = now or datetime.now(UTC)
    result = []
    for tunnel in snapshot.tunnels:
        try:
            target = resolve_target(snapshot, Category.SMART_DOMAIN, tunnel, now=now)
            result.append({**asdict(target), "available": True, "error": None})
        except TargetMetadataError as err:
            result.append({"tunnel": tunnel, "available": False, "error": err.category})
    return result


def proposal_context(snapshot):
    """Fingerprint typed routing + assignment evidence, not native losslessness.

    Unchanged refresh timestamps do not mean a configuration change. Node metrics
    are unrelated to assignment tuples and never appear in this context or WS.
    """
    observation = snapshot.tunnel_details
    rows = observation.value if isinstance(observation.value, tuple) else ()
    payload = {
        "categories": [
            [
                c.value,
                snapshot.section(c).status,
                fingerprint(snapshot.section(c).records),
            ]
            for c in Category
        ],
        "members": sorted(snapshot.tunnels),
        "metadata_status": observation.status,
        "metadata_stale": observation.stale,
        "metadata_error": observation.error,
        "targets": sorted(
            (
                [
                    r.code,
                    r.region,
                    r.country,
                    sorted(set(r.unavailable_fields) & {"region", "country"}),
                ]
                for r in rows
                if type(r) is TunnelInfo
            ),
            key=lambda row: json.dumps(row, sort_keys=True),
        ),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

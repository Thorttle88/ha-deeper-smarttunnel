"""Bounded, offline configuration evidence and category-scoped Merge proposals.

No DNS, probing, native logs or priority inference. All expensive work is pure
and called in an executor by the panel. Inputs/results are never persisted.
"""

from dataclasses import asdict
from ipaddress import ip_address

from .category_csv import plan_category
from .inventory import Category, SmartIP, record_key
from .models import Route, normalize_domain
from .panel_data import difference
from .targets import diagnostic_export, proposal_context, resolve_target

MAX_RESOURCES = 100
MAX_INPUT = 30_000
MAX_MATCHES = 30


class InspectorError(ValueError):
    def __init__(self, reason):
        self.category = f"inspector_{reason}"
        super().__init__(self.category)


def resources(text):
    if not isinstance(text, str):
        raise InspectorError("size")
    try:
        size = len(text.encode())
    except UnicodeError:
        raise InspectorError("invalid") from None
    if size > MAX_INPUT:
        raise InspectorError("size")
    lines = text.lstrip("\ufeff").splitlines()
    if not 1 <= len(lines) <= MAX_RESOURCES:
        raise InspectorError("size")
    result, errors, seen = [], [], set()
    for number, value in enumerate(lines, 1):
        value = value.strip()
        try:
            try:
                normalized, kind = str(ip_address(value)), "ip"
            except ValueError:
                # Numeric malformed IPs must not become domain names. No URLs,
                # CIDR, ranges, zone IDs, wildcard or port syntax.
                if not value or all(c in "0123456789." for c in value):
                    raise ValueError
                normalized, kind = normalize_domain(value), "domain"
            if "%" in value or "/" in value or ":" in value and kind != "ip":
                raise ValueError
        except (ValueError, UnicodeError):
            errors.append({"line": number, "code": "invalid_resource"})
            continue
        if (kind, normalized) not in seen:
            seen.add((kind, normalized))
            result.append({"resource": normalized, "kind": kind, "line": number})
    return result, errors


def inspect(snapshot, text):
    requested, errors = resources(text)
    indexes = {
        c: {record_key(r): r for r in snapshot.section(c).records} for c in Category
    }
    rows = []
    for item in requested:
        key, kind = item["resource"], item["kind"]
        relevant = (
            (Category.SMART_DOMAIN, Category.DIRECT_DOMAIN)
            if kind == "domain"
            else (Category.SMART_IP, Category.DIRECT_IP)
        )
        exact, overlaps, issues = [], [], set()
        overlap_count = 0
        matched_categories = set()
        for category in relevant:
            section = snapshot.section(category)
            if section.status != "available":
                issues.add("category_unknown")
                continue
            targets = set()
            record = indexes[category].get(key)
            if record:
                matched_categories.add(category)
                exact.append({"category": category.value, **asdict(record)})
                if hasattr(record, "tunnel"):
                    targets.add(record.tunnel)
                if hasattr(record, "tunnel") and record.tunnel not in snapshot.tunnels:
                    issues.add("unknown_tunnel")
            if kind == "domain":
                for other, record in indexes[category].items():
                    if key.endswith("." + other) or other.endswith("." + key):
                        matched_categories.add(category)
                        if hasattr(record, "tunnel"):
                            targets.add(record.tunnel)
                        overlap_count += 1
                        if len(overlaps) < MAX_MATCHES:
                            overlaps.append(
                                {"category": category.value, **asdict(record)}
                            )
                        if (
                            hasattr(record, "tunnel")
                            and record.tunnel not in snapshot.tunnels
                        ):
                            issues.add("unknown_tunnel")
            if len(targets) > 1:
                issues.add("mixed_targets")
        if overlap_count and len(matched_categories) == 2:
            issues.add("potential_conflict")
        if len(exact) == 2:
            issues.add("smart_direct_conflict")
        if overlaps:
            issues.add("overlap_unproven")
        rows.append(
            {
                **item,
                "exact": exact,
                "overlaps": overlaps,
                "overlap_count": overlap_count,
                "overlaps_truncated": overlap_count > MAX_MATCHES,
                "issues": sorted(issues),
                "coverage": "exact_configured"
                if exact
                else "unknown"
                if "category_unknown" in issues
                else "no_exact_rule",
            }
        )
    return {
        "rows": rows,
        "errors": errors,
        "categories": {c.value: snapshot.section(c).status for c in Category},
        "capacity": {"limit": None, "headroom": None},
        "native_query": "contract_unverified",
        "native_logs": "consumption_retention_unverified",
        "app_acl": "precedence_unknown",
        "actual_route": "not_observed",
    }


def propose(snapshot, text, category, tunnel, region="", country=""):
    """Explicit target; no guessed geography, Direct moves or full-category Exact."""
    category = Category(category)
    if category not in {Category.SMART_DOMAIN, Category.SMART_IP}:
        raise InspectorError("target")
    report = inspect(snapshot, text)
    if report["errors"]:
        raise InspectorError("invalid")
    kind = "domain" if category == Category.SMART_DOMAIN else "ip"
    selected = [r for r in report["rows"] if r["kind"] == kind]
    if not selected or tunnel not in snapshot.tunnels or tunnel in {"ZZ", "LL"}:
        raise InspectorError("target")
    assignment = resolve_target(snapshot, category, tunnel, region, country)
    records = tuple(
        Route.parse(
            [
                r["resource"],
                assignment.region,
                assignment.country,
                tunnel,
            ]
        )
        if kind == "domain"
        else SmartIP(r["resource"], tunnel)
        for r in selected
    )
    preview = plan_category(snapshot, records, category, mode="merge")
    # Never return the entire inventory as unchanged, only the requested scope.
    keys = {record_key(r) for r in records}
    before = tuple(
        r for r in snapshot.section(category).records if record_key(r) in keys
    )
    after = tuple(r for r in preview.target if record_key(r) in keys)
    diff = difference(before, after)
    context = proposal_context(snapshot)
    # Expiry can cross while a large calculation is running in the executor.
    assignment = resolve_target(snapshot, category, tunnel, region, country)
    return {
        "category": category.value,
        "mode": "merge",
        "target_metadata": asdict(assignment),
        "proposal_context": context,
        "export_capabilities": diagnostic_export(),
        "fingerprint": preview.fingerprint,
        "source_count": len(snapshot.section(category).records),
        "target_count": len(preview.target),
        "excluded": len(report["rows"]) - len(selected),
        "counts": {k: len(v) for k, v in diff.items()},
        **diff,
        "conflicts": [r for r in selected if r["issues"]],
        "capacity": report["capacity"],
    }

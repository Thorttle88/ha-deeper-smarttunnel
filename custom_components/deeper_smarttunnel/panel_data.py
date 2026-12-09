"""Pure panel views; no HTTP calls, secrets, or frontend business rules."""

import json
from collections import Counter
from dataclasses import asdict
from functools import cache
from ipaddress import ip_address
from pathlib import Path

from .inventory import Category, record_key
from .planning import fingerprint


@cache
def country_names():
    """Load bundled presentation labels only in the inventory executor worker."""
    return json.loads(
        (Path(__file__).parent / "frontend" / "country_names.json").read_text()
    )


def filtered_records(section, options):
    search = options.get("search", "").casefold()
    rows = [asdict(r) for r in section.records]
    for key in ("tunnel", "region", "country"):
        if options.get(key):
            rows = [r for r in rows if r.get(key) == options[key]]
    rows = [
        r for r in rows if search in str(r.get("domain", r.get("ip", ""))).casefold()
    ]
    key = options.get("sort", "domain")
    # Old clients default to domain even for IP categories. Keep that contract,
    # but order literal addresses numerically, not lexicographically.
    if key == "domain" and section.category in {Category.SMART_IP, Category.DIRECT_IP}:
        key = "ip"

    names = (
        country_names().get(options["language"], {})
        if key == "country" and options.get("language")
        else {}
    )

    def value(row):
        item = row.get(key)
        if key == "route_type":
            item = "direct"
        if item is None or item == "":
            return None
        if key == "country":
            item = names.get(str(item).upper(), item)
        if key == "ip":
            address = ip_address(item)
            return (address.version, int(address))
        return str(item).casefold()

    rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
    known = [row for row in rows if value(row) is not None]
    unknown = [row for row in rows if value(row) is None]
    known.sort(key=value, reverse=options.get("descending", False))
    return known + unknown


def difference(before, after):
    """One typed diff used by backup comparison and panel preview."""
    left = {record_key(row): row for row in before}
    right = {record_key(row): row for row in after}
    return {
        "additions": [asdict(right[k]) for k in sorted(right.keys() - left.keys())],
        "deletions": [asdict(left[k]) for k in sorted(left.keys() - right.keys())],
        "changes": [
            [asdict(left[k]), asdict(right[k])]
            for k in sorted(left.keys() & right.keys())
            if left[k] != right[k]
        ],
        "unchanged": [
            asdict(right[k])
            for k in sorted(left.keys() & right.keys())
            if left[k] == right[k]
        ],
    }


def compare_snapshots(before, after):
    sections = {}
    for category in Category:
        a, b = before.section(category), after.section(category)
        if a.status != "available" or b.status != "available":
            sections[category.value] = {
                "comparable": False,
                "before": a.status,
                "after": b.status,
            }
        else:
            sections[category.value] = {
                "comparable": True,
                **difference(a.records, b.records),
                "before_checksum": fingerprint(a.records),
                "after_checksum": fingerprint(b.records),
            }
    return {
        "sections": sections,
        "tunnels": {
            "additions": sorted(set(after.tunnels) - set(before.tunnels)),
            "deletions": sorted(set(before.tunnels) - set(after.tunnels)),
        },
    }


def statistics(snapshot):
    counts = {
        c.value: len(snapshot.section(c).records)
        if snapshot.section(c).status == "available"
        else None
        for c in Category
    }
    distribution = {}
    for category in (Category.SMART_DOMAIN, Category.SMART_IP):
        section = snapshot.section(category)
        distribution[category.value] = (
            dict(Counter(r.tunnel for r in section.records))
            if section.status == "available"
            else None
        )
    return {
        "counts": counts,
        "total_rules": sum(counts.values())
        if all(n is not None for n in counts.values())
        else None,
        "tunnels": list(snapshot.tunnels),
        "distribution": distribution,
    }

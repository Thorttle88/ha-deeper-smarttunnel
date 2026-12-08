"""Pure panel views; no HTTP calls, secrets, or frontend business rules."""

from collections import Counter
from dataclasses import asdict

from .inventory import Category, record_key
from .planning import fingerprint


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
    return sorted(
        rows,
        key=lambda row: str(
            row.get(key, row.get("domain", row.get("ip", "")))
        ).casefold(),
        reverse=options.get("descending", False),
    )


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

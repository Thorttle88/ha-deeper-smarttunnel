"""Pure CSV parsing and preview; no execution or network writes."""

import csv
import hashlib
import io
import json
from dataclasses import asdict, dataclass

from .errors import CsvValidationError, PreviewValidationError
from .models import RecordValidationError, Route, index_routes

MAX_CSV_BYTES = 2_000_000


def parse_csv(content: bytes, *, allowed_tunnels=None) -> tuple[Route, ...]:
    """Read strict UTF-8 (optional BOM), four columns, without a header."""
    if len(content) > MAX_CSV_BYTES:
        raise CsvValidationError(0, "too_large")
    rows = None
    try:
        rows = csv.reader(
            io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True
        )
        records = {}
        first_lines = {}
        for row in rows:
            if len(row) != 4:
                raise CsvValidationError(rows.line_num, "column_count")
            try:
                route = Route.parse(row)
            except RecordValidationError as err:
                raise CsvValidationError(
                    rows.line_num, f"invalid_{err.field}"
                ) from None
            except (ValueError, TypeError, AttributeError):
                raise CsvValidationError(rows.line_num, "invalid_record") from None
            if allowed_tunnels is not None and route.tunnel not in allowed_tunnels:
                raise CsvValidationError(rows.line_num, "unknown_tunnel")
            if route.domain in records and records[route.domain] != route:
                raise CsvValidationError(
                    rows.line_num,
                    "conflicting_duplicate",
                    first_line=first_lines[route.domain],
                )
            first_lines.setdefault(route.domain, rows.line_num)
            records[route.domain] = route
        return tuple(sorted(records.values()))
    except (UnicodeError, csv.Error):
        raise CsvValidationError(
            rows.line_num if rows else 0, "invalid_encoding_or_csv"
        ) from None


def fingerprint(routes) -> str:
    """Stable fingerprint of complete validated state."""
    from .inventory import record_key

    keys = [record_key(row) for row in routes]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate record")
    payload = [asdict(r) for r in sorted(routes)]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Preview:
    """Read-only diff. Exact mode still cannot execute anything."""

    fingerprint: str
    additions: tuple[Route, ...]
    deletions: tuple[Route, ...]
    changes: tuple[tuple[Route, Route], ...]
    target: tuple[Route, ...]


def plan(current, requested, tunnels, *, mode="merge") -> Preview:
    """Preserve existing routes by default; exact requires nonempty input."""
    before, incoming = index_routes(current), index_routes(requested)
    if mode not in {"merge", "exact"} or (mode == "exact" and not incoming):
        raise PreviewValidationError(
            "empty_exact" if mode == "exact" and not incoming else "operation_failed"
        )
    if any(r.tunnel not in tunnels for r in incoming.values()):
        raise PreviewValidationError("unknown_tunnel")
    target = before | incoming if mode == "merge" else incoming
    return Preview(
        fingerprint(current),
        tuple(target[k] for k in sorted(target.keys() - before.keys())),
        tuple(before[k] for k in sorted(before.keys() - target.keys())),
        tuple(
            (before[k], target[k])
            for k in sorted(before.keys() & target.keys())
            if before[k] != target[k]
        ),
        tuple(sorted(target.values())),
    )

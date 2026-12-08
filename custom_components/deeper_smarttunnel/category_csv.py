"""Category-scoped local CSV, never sent to vendor import/export endpoints."""

import csv
import io
from dataclasses import asdict, dataclass

from .errors import CsvValidationError, PreviewValidationError
from .inventory import Category, Section, parse_record, record_key
from .models import RecordValidationError
from .planning import MAX_CSV_BYTES, fingerprint, parse_csv, plan


def parse_category_csv(content, category, *, allowed_tunnels=None):
    category = Category(category)
    if category == Category.SMART_DOMAIN:
        return parse_csv(content, allowed_tunnels=allowed_tunnels)
    if len(content) > MAX_CSV_BYTES:
        raise CsvValidationError(0, "too_large")
    fields = {
        Category.DIRECT_DOMAIN: ("domainName",),
        Category.SMART_IP: ("ip", "tunnelCode"),
        Category.DIRECT_IP: ("ip",),
    }[category]
    records = {}
    first_lines = {}
    reader = None
    try:
        reader = csv.reader(
            io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True
        )
        for row in reader:
            if len(row) != len(fields):
                raise CsvValidationError(reader.line_num, "column_count")
            try:
                record = parse_record(category, dict(zip(fields, row, strict=True)))
            except RecordValidationError as err:
                raise CsvValidationError(
                    reader.line_num, f"invalid_{err.field}"
                ) from None
            except (ValueError, TypeError, AttributeError):
                raise CsvValidationError(reader.line_num, "invalid_record") from None
            if (
                category == Category.SMART_IP
                and allowed_tunnels is not None
                and record.tunnel not in allowed_tunnels
            ):
                raise CsvValidationError(reader.line_num, "unknown_tunnel")
            key = record_key(record)
            if key in records and records[key] != record:
                raise CsvValidationError(
                    reader.line_num,
                    "conflicting_duplicate",
                    first_line=first_lines[key],
                )
            first_lines.setdefault(key, reader.line_num)
            records[key] = record
    except (UnicodeError, csv.Error):
        raise CsvValidationError(
            reader.line_num if reader else 0, "invalid_encoding_or_csv"
        ) from None
    return tuple(sorted(records.values()))


def export_category_csv(section):
    if section.status != "available":
        raise PreviewValidationError("category_unavailable")
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerows(asdict(row).values() for row in sorted(section.records))
    return output.getvalue()


@dataclass(frozen=True)
class CategoryPreview:
    category: Category
    fingerprint: str
    additions: tuple
    deletions: tuple
    changes: tuple
    target: tuple


def plan_category(snapshot, requested, category, *, mode="merge"):
    """Exact can replace only this category; other sections are never targets."""
    category = Category(category)
    section = snapshot.section(category)
    if section.status != "available":
        raise PreviewValidationError("category_unavailable")
    Section(
        category, "available", tuple(requested)
    )  # Validate record types/uniqueness.
    if category == Category.SMART_DOMAIN:
        return plan(section.records, requested, snapshot.tunnels, mode=mode)
    before = {record_key(row): row for row in section.records}
    incoming = {record_key(row): row for row in requested}
    if mode not in {"merge", "exact"} or (mode == "exact" and not incoming):
        raise PreviewValidationError(
            "empty_exact" if mode == "exact" and not incoming else "operation_failed"
        )
    if category == Category.SMART_IP and any(
        row.tunnel not in snapshot.tunnels for row in requested
    ):
        raise PreviewValidationError("unknown_tunnel")
    target = before | incoming if mode == "merge" else incoming
    return CategoryPreview(
        category,
        fingerprint(section.records),
        tuple(target[k] for k in sorted(target.keys() - before.keys())),
        tuple(before[k] for k in sorted(before.keys() - target.keys())),
        tuple(
            (before[k], target[k])
            for k in sorted(before.keys() & target.keys())
            if before[k] != target[k]
        ),
        tuple(sorted(target.values())),
    )

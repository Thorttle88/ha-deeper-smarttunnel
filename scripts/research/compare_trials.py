"""Offline, allowlisted metadata comparison. No capture, device client or Apply."""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

MAX_BYTES = 1_000_000
ALIAS = re.compile(r"^[a-f0-9]{64}$")


def checked(value, allowed):
    if not isinstance(value, dict) or set(value) != set(allowed):
        raise ValueError("invalid_metadata")
    return value


def enum(value, choices):
    if value not in choices:
        raise ValueError("invalid_metadata")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("invalid_metadata")
        result[key] = value
    return result


def validate(data):
    checked(data, ["schema", "trials"])
    if (
        type(data["schema"]) is not int
        or data["schema"] != 1
        or not isinstance(data["trials"], list)
    ):
        raise ValueError("invalid_metadata")
    if not 1 <= len(data["trials"]) <= 30:
        raise ValueError("invalid_metadata")
    seen = set()
    for trial in data["trials"]:
        checked(
            trial, ["id", "pair", "condition", "mode", "topology", "exit", "requests"]
        )
        for key in ("id", "pair", "condition"):
            if not isinstance(trial[key], str) or not re.fullmatch(
                r"[A-Z][0-9]{1,3}", trial[key]
            ):
                raise ValueError("invalid_metadata")
        if trial["id"] in seen:
            raise ValueError("invalid_metadata")
        seen.add(trial["id"])
        enum(trial["mode"], ["smart", "full", "app"])
        enum(trial["topology"], ["hardware_only", "app_only", "stacked", "unknown"])
        if trial["exit"] is not None and (
            not isinstance(trial["exit"], str) or not ALIAS.fullmatch(trial["exit"])
        ):
            raise ValueError("invalid_metadata")
        if not isinstance(trial["requests"], list) or len(trial["requests"]) > 200:
            raise ValueError("invalid_metadata")
        requests = set()
        for row in trial["requests"]:
            checked(
                row,
                [
                    "host",
                    "step",
                    "status",
                    "error",
                    "protocol",
                    "family",
                    "duration_ms",
                    "route",
                    "route_basis",
                ],
            )
            if not isinstance(row["host"], str) or not ALIAS.fullmatch(row["host"]):
                raise ValueError("invalid_metadata")
            if not isinstance(row["step"], str) or not re.fullmatch(
                r"R[0-9]{1,3}", row["step"]
            ):
                raise ValueError("invalid_metadata")
            key = row["host"], row["step"]
            if key in requests:
                raise ValueError("invalid_metadata")
            requests.add(key)
            if type(row["status"]) is not int or row["status"] not in [
                0,
                *range(100, 600),
            ]:
                raise ValueError("invalid_metadata")
            if (
                type(row["duration_ms"]) is not int
                or not 0 <= row["duration_ms"] <= 300000
            ):
                raise ValueError("invalid_metadata")
            enum(
                row["error"],
                [
                    "none",
                    "dns",
                    "tls",
                    "timeout",
                    "reset",
                    "blocked",
                    "other",
                    "unknown",
                ],
            )
            enum(row["protocol"], ["h1", "h2", "h3", "unknown"])
            enum(row["family"], ["v4", "v6", "unknown"])
            enum(row["route"], ["direct", "tunnel", "blocked", "unknown"])
            enum(row["route_basis"], ["native_log", "query_only", "unknown"])
    return data


def compare(data):
    """Report differences, not causes. HTTP success is not application success."""
    validate(data)
    groups = defaultdict(list)
    for trial in data["trials"]:
        groups[trial["pair"]].append(trial)
    comparisons = []
    for trials in groups.values():
        for smart in (t for t in trials if t["mode"] == "smart"):
            left = {(r["host"], r["step"]): r for r in smart["requests"]}
            for other in (t for t in trials if t["mode"] != "smart"):
                reasons = []
                if smart["condition"] != other["condition"]:
                    reasons.append("different_condition")
                if not smart["exit"] or smart["exit"] != other["exit"]:
                    reasons.append("exit_unknown_or_different")
                if smart["topology"] != "hardware_only" or other["topology"] != (
                    "app_only" if other["mode"] == "app" else "hardware_only"
                ):
                    reasons.append("topology_uncontrolled")
                right = {(r["host"], r["step"]): r for r in other["requests"]}
                differences = []
                for key in sorted(left.keys() & right.keys()):
                    a, b = left[key], right[key]
                    fields = [k for k in a if a[k] != b[k]]
                    differences.append(
                        {
                            "host": key[0],
                            "step": key[1],
                            "changed_fields": fields,
                            "smart_error": a["error"],
                            "other_error": b["error"],
                            "route_evidence": "query_not_traffic"
                            if "query_only" in (a["route_basis"], b["route_basis"])
                            else "needs_temporal_correlation",
                        }
                    )
                comparisons.append(
                    {
                        "smart": smart["id"],
                        "other": other["id"],
                        "confounders": reasons,
                        "matched": differences,
                        "unmatched_smart": len(left.keys() - right.keys()),
                        "unmatched_other": len(right.keys() - left.keys()),
                        "conclusion": "differences_only_not_causal",
                    }
                )
    return {"schema": 1, "comparisons": comparisons, "apply": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        with args.input.open("rb") as file:
            raw = file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("invalid_metadata")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
        result = compare(data)
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(result, file, indent=2)
    except (OSError, ValueError, TypeError, RecursionError):
        parser.exit(2, "metadata_rejected_or_output_unavailable\n")


if __name__ == "__main__":
    main()

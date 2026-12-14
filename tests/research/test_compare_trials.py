"""Synthetic offline comparisons, strict privacy boundary and resource limits."""

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.research.compare_trials import compare, validate

FIXTURE = Path("docs/research/issue18/synthetic-trials.json")


def sample():
    return json.loads(FIXTURE.read_text())


def test_differences_do_not_claim_cause_route_or_application_success():
    result = compare(sample())
    row = result["comparisons"][0]
    assert row["confounders"] == ["exit_unknown_or_different"]
    assert row["matched"][0]["route_evidence"] == "query_not_traffic"
    assert "protocol" in row["matched"][0]["changed_fields"]
    assert row["conclusion"] == "differences_only_not_causal"
    assert result["apply"] is False


def test_unmatched_is_not_missing_domain_and_stacking_is_confounder():
    data = sample()
    data["trials"][1]["requests"][0]["host"] = "b" * 64
    data["trials"][1]["condition"] = "C2"
    data["trials"][1]["mode"] = "app"
    data["trials"][1]["topology"] = "stacked"
    row = compare(data)["comparisons"][0]
    assert row["matched"] == []
    assert row["unmatched_smart"] == row["unmatched_other"] == 1
    assert row["confounders"] == [
        "different_condition",
        "exit_unknown_or_different",
        "topology_uncontrolled",
    ]


@pytest.mark.parametrize(
    "where,key,value",
    [
        ("root", "cookie", "secret"),
        ("trial", "account", "private"),
        ("request", "url", "https://private.example/?token=secret"),
        ("request", "host", "private.example"),
        ("request", "host", "192.0.2.1"),
        ("request", "status", True),
        ("request", "duration_ms", -1),
        ("request", "duration_ms", 300001),
        ("request", "error", "raw exception"),
        (
            "trial",
            "exit",
            1111111111111111111111111111111111111111111111111111111111111111,
        ),
        ("trial", "topology", "assumed_safe"),
        ("root", "schema", True),
    ],
)
def test_allowlist_rejects_secrets_and_invalid_values(where, key, value):
    data = sample()
    target = data if where == "root" else data["trials"][0]
    if where == "request":
        target = target["requests"][0]
    target[key] = value
    with pytest.raises(ValueError, match="invalid_metadata"):
        validate(data)


def test_duplicate_trial_and_step_rejected():
    data = sample()
    data["trials"].append(deepcopy(data["trials"][0]))
    with pytest.raises(ValueError):
        validate(data)
    data = sample()
    data["trials"][0]["requests"] *= 2
    with pytest.raises(ValueError):
        validate(data)


@pytest.mark.parametrize(
    "kind", ["duplicate_key", "oversize", "private_field", "existing_output"]
)
def test_cli_fails_closed_without_echoing_private_content(tmp_path, kind):
    source, output = tmp_path / "private.json", tmp_path / "out.json"
    raw = json.dumps(sample())
    if kind == "duplicate_key":
        raw = '{"private":"sensitive","private":"sensitive"}'
    if kind == "oversize":
        raw = "sensitive" * 150000
    if kind == "private_field":
        raw = raw[:-1] + ',"cookie":"sensitive"}'
    if kind == "existing_output":
        output.write_text("preserve")
    source.write_text(raw)
    result = subprocess.run(
        [
            sys.executable,
            "scripts/research/compare_trials.py",
            str(source),
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "sensitive" not in result.stdout + result.stderr
    if kind == "existing_output":
        assert output.read_text() == "preserve"
    else:
        assert not output.exists()


def test_bounded_trial_and_request_counts():
    data = sample()
    data["trials"] *= 16
    with pytest.raises(ValueError):
        validate(data)
    data = sample()
    data["trials"][0]["requests"] *= 201
    with pytest.raises(ValueError):
        validate(data)

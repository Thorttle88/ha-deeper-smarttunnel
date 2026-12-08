"""Synthetic domain regressions."""

import pytest

from custom_components.deeper_smarttunnel.models import Route, normalize_domain
from custom_components.deeper_smarttunnel.planning import fingerprint, parse_csv, plan


def route(i, tunnel="US"):
    return Route(f"domain{i}.example", "AMN", "US", tunnel)


def test_1053_to_955():
    current = tuple(route(i) for i in range(1053))
    target = current[110:] + tuple(route(i) for i in range(1053, 1065))
    preview = plan(current, target, {"US"}, mode="exact")
    assert (len(preview.deletions), len(preview.additions), len(preview.target)) == (
        110,
        12,
        955,
    )
    assert not preview.changes
    assert len(plan(current, target, {"US"}).target) == 1065
    assert preview.fingerprint != fingerprint(target)
    assert preview.fingerprint == fingerprint(tuple(reversed(current)))


@pytest.mark.parametrize("ending", ["", "\n", "\r\n"])
def test_csv(ending):
    assert parse_csv(("\ufeffEXAMPLE.com.,AMN,US,US" + ending).encode()) == (
        Route("example.com", "AMN", "US", "US"),
    )
    assert normalize_domain("пример.рф") == "xn--e1afmkfd.xn--p1ai"


@pytest.mark.parametrize(
    "payload",
    [
        b"\xff",
        b"a,b,c",
        b"example.com,A,B,C\n\n",
        b"example.com,A,B,C\nexample.com,A,B,D",
        b"http://example.com,A,B,C",
        b"example.com,A,B,!",
        b'"unterminated',
    ],
)
def test_bad_csv(payload):
    with pytest.raises(ValueError):
        parse_csv(payload)


def test_conflicts_and_changes():
    original = (route(1),)
    assert len(plan(original, (route(1, "LV"),), {"LV"}).changes) == 1
    for requested, tunnels, mode in [
        ((), {"US"}, "exact"),
        ((route(2),), {"LV"}, "merge"),
        ((route(2), route(2)), {"US"}, "merge"),
    ]:
        with pytest.raises(ValueError):
            plan(original, requested, tunnels, mode=mode)

"""Configuration evidence is never an observed network route or mutation."""

from dataclasses import replace

import pytest
import test_panel
from test_inventory import full_snapshot as base_snapshot
from test_panel import ws_request

from custom_components.deeper_smarttunnel.inspector import (
    InspectorError,
    inspect,
    propose,
    resources,
)
from custom_components.deeper_smarttunnel.inventory import (
    Category,
    DirectDomain,
    Section,
)
from custom_components.deeper_smarttunnel.models import Route
from custom_components.deeper_smarttunnel.operational import TunnelInfo, observed

panel_entry = test_panel.panel_entry


def full_snapshot():
    # Opaque tunnel US deliberately differs from its authoritative country LV.
    return replace(
        base_snapshot(), tunnel_details=observed((TunnelInfo("US", "EUN", "LV"),))
    )


def test_normalization_idna_ipv6_duplicates_and_line_errors():
    rows, errors = resources(
        "\ufeffEXAMPLE.COM.\nexample.com\nBÜCHER.example\n2001:0db8::1\n999.1.1.1\nhttps://private.example/path\n*.example.com\n192.0.2.0/24"
    )
    assert [r["resource"] for r in rows] == [
        "example.com",
        "xn--bcher-kva.example",
        "2001:db8::1",
    ]
    assert [e["line"] for e in errors] == [5, 6, 7, 8]
    assert all(set(e) == {"line", "code"} for e in errors)


@pytest.mark.parametrize("value", ["", "x" * 30001, "例" * 10001, "\n" * 101])
def test_input_bounded(value):
    with pytest.raises(InspectorError):
        resources(value)


def test_exact_conflicts_overlap_boundary_missing_tunnel_and_unknown():
    snapshot = full_snapshot()
    snapshot = replace(
        snapshot,
        routes=(Route("example.com", "", "", "missing"),),
        sections=(
            Section(
                Category.DIRECT_DOMAIN,
                "available",
                (DirectDomain("example.com"), DirectDomain("child.example.com")),
            ),
            Section(Category.SMART_IP, "unknown"),
            Section(Category.DIRECT_IP, "available"),
        ),
    )
    result = inspect(snapshot, "example.com\nnotexample.com\n192.0.2.1")
    row = result["rows"][0]
    assert set(row["issues"]) == {
        "smart_direct_conflict",
        "unknown_tunnel",
        "potential_conflict",
        "overlap_unproven",
    }
    assert row["overlap_count"] == 1
    assert result["rows"][1]["coverage"] == "no_exact_rule"
    assert result["rows"][2]["coverage"] == "unknown"
    assert result["capacity"] == {"limit": None, "headroom": None}
    assert result["actual_route"] == "not_observed"


def test_overlaps_are_bounded_but_counted():
    snapshot = replace(
        full_snapshot(),
        routes=tuple(
            Route(f"r{i}.example.com", "", "", "DE" if i == 9999 else "US")
            for i in range(10000)
        ),
    )
    row = inspect(snapshot, "example.com")["rows"][0]
    assert row["overlap_count"] == 10000
    assert len(row["overlaps"]) == 30 and row["overlaps_truncated"]
    assert "mixed_targets" in row["issues"]  # include targets beyond display cap


@pytest.mark.parametrize(
    "category,text",
    [
        (Category.SMART_DOMAIN, "new.example\n192.0.2.4"),
        (Category.SMART_IP, "new.example\n192.0.2.4"),
    ],
)
def test_scoped_merge_no_deletions_or_other_category_changes(category, text):
    snapshot = full_snapshot()
    result = propose(snapshot, text, category, "US")
    assert result["mode"] == "merge" and result["excluded"] == 1
    assert result["counts"]["additions"] == 1
    assert result["deletions"] == []
    assert result["unchanged"] == []  # never expose entire inventory as scope
    assert result["target_count"] == len(snapshot.section(category).records) + 1
    assert len(snapshot.routes) == 1


@pytest.mark.parametrize(
    "category,tunnel,text",
    [
        (Category.DIRECT_DOMAIN, "US", "new.example"),
        (Category.SMART_DOMAIN, "ZZ", "new.example"),
        (Category.SMART_DOMAIN, "US", "192.0.2.1"),
        (Category.SMART_DOMAIN, "US", "https://secret.example/path"),
    ],
)
def test_invalid_proposals_fail_closed(category, tunnel, text):
    with pytest.raises(InspectorError):
        propose(full_snapshot(), text, category, tunnel)


async def test_admin_cached_no_network_and_stale_preview(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    entry.runtime_data.async_set_updated_data(full_snapshot())
    ws = await hass_ws_client(hass)
    client.read.reset_mock()
    result = await ws_request(
        ws, "inspect", entry.entry_id, resources="smart.example\n192.0.2.1"
    )
    assert result["success"] and len(result["result"]["rows"]) == 2
    assert result["result"]["actual_route"] == "not_observed"
    result = await ws_request(
        ws, "inspect_preview", entry.entry_id, resources="new.example", tunnel="US"
    )
    assert result["success"] and result["result"]["deletions"] == []
    entry.runtime_data.last_update_success = False
    result = await ws_request(ws, "inspect", entry.entry_id, resources="smart.example")
    assert result["result"]["stale"]
    result = await ws_request(
        ws, "inspect_preview", entry.entry_id, resources="new.example", tunnel="US"
    )
    assert result["error"]["code"] == "inspector_stale"
    client.read.assert_not_awaited()


async def test_invalid_envelope_and_foreign_entry(hass, panel_entry, hass_ws_client):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, "inspect", entry.entry_id, resources="x" * 30001)
    assert result["error"]["code"] == "invalid_format"
    result = await ws_request(ws, "inspect", "foreign", resources="new.example")
    assert not result["success"]


@pytest.mark.parametrize("action", ["inspect", "inspect_preview"])
async def test_nonadmin(
    hass, panel_entry, hass_ws_client, hass_read_only_access_token, action
):
    entry, client = panel_entry
    ws = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    result = await ws_request(ws, action, entry.entry_id, resources="secret.example")
    assert result["error"]["code"] == "unauthorized"
    client.read.assert_not_awaited()


def test_proposal_preserves_existing_manual_metadata_when_optional_blank():
    snapshot = replace(
        full_snapshot(), routes=(Route("smart.example", "EUN", "LV", "US"),)
    )
    result = propose(snapshot, "smart.example", Category.SMART_DOMAIN, "US")
    assert result["changes"] == [] and len(result["unchanged"]) == 1


def test_conflicting_parent_rules_without_exact_match():
    snapshot = replace(
        full_snapshot(),
        routes=(Route("example.com", "", "", "US"),),
        sections=(
            Section(
                Category.DIRECT_DOMAIN,
                "available",
                (DirectDomain("child.example.com"),),
            ),
        ),
    )
    row = inspect(snapshot, "deep.child.example.com")["rows"][0]
    assert row["exact"] == []
    assert "potential_conflict" in row["issues"]
    assert "smart_direct_conflict" not in row["issues"]
    assert row["coverage"] == "no_exact_rule"


def test_unknown_category_cannot_prove_conflict():
    snapshot = replace(
        full_snapshot(),
        routes=(Route("example.com", "", "", "US"),),
        sections=(Section(Category.DIRECT_DOMAIN, "unknown"),),
    )
    row = inspect(snapshot, "child.example.com")["rows"][0]
    assert row["coverage"] == "unknown"
    assert "category_unknown" in row["issues"]
    assert "potential_conflict" not in row["issues"]
    assert "smart_direct_conflict" not in row["issues"]


def test_malformed_unicode_input_is_structured_error():
    with pytest.raises(InspectorError) as err:
        resources("\ud800")
    assert err.value.category == "inspector_invalid"

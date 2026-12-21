"""Synthetic assignment evidence, never a native import or geography table."""

import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
import test_panel
from test_inventory import full_snapshot
from test_panel import ws_request

from custom_components.deeper_smarttunnel.backup import decode_backup, encode_backup
from custom_components.deeper_smarttunnel.category_csv import (
    export_category_csv,
    parse_category_csv,
)
from custom_components.deeper_smarttunnel.inspector import propose
from custom_components.deeper_smarttunnel.inventory import Category
from custom_components.deeper_smarttunnel.models import Route
from custom_components.deeper_smarttunnel.operational import (
    Observation,
    TunnelInfo,
)
from custom_components.deeper_smarttunnel.planning import fingerprint
from custom_components.deeper_smarttunnel.targets import (
    MAX_METADATA_AGE,
    TargetMetadataError,
    diagnostic_export,
    proposal_context,
    resolve_target,
    target_options,
)

panel_entry = test_panel.panel_entry

NOW = datetime(2026, 12, 17, tzinfo=UTC)
ROWS = (
    TunnelInfo("US", "AMN", "US"),
    TunnelInfo("LV", "EUN", "LV"),
    TunnelInfo("NL", "EUW", "NL"),
    TunnelInfo("opaque_7", "custom-region", "LV"),
)


def snapshot(*, rows=ROWS, when=None):
    return replace(
        full_snapshot(),
        tunnels=tuple(r.code for r in ROWS),
        tunnel_details=Observation(
            rows, "available", (when or datetime.now(UTC)).isoformat()
        ),
    )


@pytest.mark.parametrize(
    "before,after",
    [
        (None, "US"),
        ("LV", "US"),
        ("US", "LV"),
        ("NL", "US"),
        ("US", "US"),
        (None, "opaque_7"),
    ],
)
def test_tuple_resolution_replaces_all_fields_and_is_idempotent(before, after):
    old = Route("chosen.example", "wrong-region", "wrong-country", before or "LV")
    s = replace(
        snapshot(),
        routes=(() if before is None else (old,))
        + (Route("untouched.example", "", "", "LV"),),
    )
    result = propose(s, "chosen.example", Category.SMART_DOMAIN, after)
    target = next(r for r in ROWS if r.code == after)
    expected = {
        "domain": "chosen.example",
        "region": target.region,
        "country": target.country,
        "tunnel": after,
    }
    actual = result["additions"][0] if before is None else result["changes"][0][1]
    assert actual == expected
    assert result["deletions"] == []
    resolved = replace(s, routes=(Route(**expected), s.routes[-1]))
    again = propose(resolved, "chosen.example", Category.SMART_DOMAIN, after)
    assert not again["changes"] and not again["additions"]
    assert again["unchanged"] == [expected]
    assert resolved.routes[-1] == s.routes[-1]
    assert result["export_capabilities"] == diagnostic_export()


@pytest.mark.parametrize("category", [Category.SMART_DOMAIN, Category.SMART_IP])
@pytest.mark.parametrize(
    "kwargs", [{"region": "EUN"}, {"country": "LV"}, {"region": None}, {"country": 23}]
)
def test_old_parameters_are_assertions_not_overrides(category, kwargs):
    with pytest.raises(TargetMetadataError, match="inconsistent"):
        resolve_target(snapshot(), category, "US", **kwargs)


@pytest.mark.parametrize(
    "age,reason", [(0, None), (300, None), (300.001, "stale"), (-1, "stale")]
)
def test_metadata_age_boundary(age, reason):
    s = snapshot(when=NOW - timedelta(seconds=age))
    if reason:
        with pytest.raises(TargetMetadataError, match=reason):
            resolve_target(s, "smart_domain", "US", now=NOW)
    else:
        assert (
            resolve_target(s, "smart_domain", "US", now=NOW).max_age_seconds
            == MAX_METADATA_AGE
        )


@pytest.mark.parametrize(
    "observation,reason",
    [
        (Observation(), "missing"),
        (
            Observation(ROWS, "unavailable", NOW.isoformat(), "unknown_response"),
            "missing",
        ),
        (Observation(ROWS, "available", NOW.isoformat(), stale=True), "stale"),
        (Observation(ROWS, "available", None), "missing"),
        (Observation(ROWS, "available", "not-time"), "missing"),
        (Observation(ROWS, "available", "2026-12-17T00:00:00"), "missing"),
        (Observation([], "available", NOW.isoformat()), "missing"),
        (Observation((None,), "available", NOW.isoformat()), "missing"),
    ],
)
def test_observation_failures(observation, reason):
    with pytest.raises(TargetMetadataError, match=reason):
        resolve_target(
            replace(snapshot(), tunnel_details=observation),
            "smart_domain",
            "US",
            now=NOW,
        )


@pytest.mark.parametrize(
    "rows,reason",
    [
        (ROWS + (ROWS[0],), "ambiguous"),
        (ROWS[1:], "inconsistent"),
        (ROWS + (TunnelInfo("extra", "AMN", "US"),), "inconsistent"),
        ((replace(ROWS[0], country=None),) + ROWS[1:], "missing"),
        ((replace(ROWS[0], region=""),) + ROWS[1:], "missing"),
        ((replace(ROWS[0], region="<invalid>"),) + ROWS[1:], "inconsistent"),
        (
            (replace(ROWS[0], unavailable_fields=("country",)),) + ROWS[1:],
            "inconsistent",
        ),
        ((replace(ROWS[0], code=[]),) + ROWS[1:], "inconsistent"),
    ],
)
def test_catalog_ambiguity_and_inconsistent_fields(rows, reason):
    with pytest.raises(TargetMetadataError, match=reason):
        resolve_target(snapshot(rows=rows), "smart_domain", "US")


@pytest.mark.parametrize(
    "category,target",
    [
        ("direct_domain", "US"),
        ("direct_ip", "US"),
        ("unknown", "US"),
        ("smart_domain", "ZZ"),
        ("smart_domain", "LL"),
        ("smart_domain", None),
        ("smart_domain", "bad code"),
    ],
)
def test_unsupported(category, target):
    with pytest.raises(TargetMetadataError, match="unsupported"):
        resolve_target(snapshot(), category, target)


def test_missing_membership_and_duplicate_membership():
    s = snapshot()
    with pytest.raises(TargetMetadataError, match="inconsistent"):
        resolve_target(s, "smart_domain", "absent")
    with pytest.raises(TargetMetadataError, match="ambiguous"):
        resolve_target(replace(s, tunnels=s.tunnels + ("US",)), "smart_domain", "US")


def test_activity_and_ip_geography_never_determine_tuple_or_leak_into_options():
    rows = (
        replace(
            ROWS[0],
            active_ips=0,
            active_ip="2001:db8::1",
            unavailable_fields=("active_ips",),
        ),
    ) + ROWS[1:]
    s = snapshot(rows=rows)
    target = resolve_target(s, "smart_domain", "US")
    assert (target.region, target.country, target.tunnel) == ("AMN", "US", "US")
    data = json.dumps(target_options(s))
    assert "2001:db8" not in data and "active_ip" not in data


def test_context_ignores_clock_and_activity_but_tracks_config_quality_and_metadata():
    s = snapshot()
    base = proposal_context(s)
    changed = replace(
        s,
        tunnel_details=replace(
            s.tunnel_details,
            last_success=NOW.isoformat(),
            value=(replace(ROWS[0], active_ips=42),) + ROWS[1:],
        ),
    )
    assert proposal_context(changed) == base
    for other in [
        replace(s, routes=()),
        replace(s, tunnel_details=replace(s.tunnel_details, error="unknown_response")),
        snapshot(rows=(replace(ROWS[0], region="another"),) + ROWS[1:]),
    ]:
        assert proposal_context(other) != base
    # Duplicate malformed catalog must be displayable without sorting None against str.
    bad = snapshot(rows=ROWS + (replace(ROWS[0], country=None),))
    assert proposal_context(bad)
    assert not any(t["available"] for t in target_options(bad))


def test_legacy_csv_backup_and_two_column_ip_remain_unchanged():
    s = full_snapshot()
    for c in Category:
        records = s.section(c).records
        csv = export_category_csv(s.section(c))
        assert parse_category_csv(csv.encode(), c) == records
        assert fingerprint(records) == fingerprint(parse_category_csv(csv.encode(), c))
    assert export_category_csv(s.section(Category.SMART_IP)).strip() == "192.0.2.1,US"
    assert Route.parse(["old.example", "", "", "US"]) == Route(
        "old.example", "", "", "US"
    )
    decoded = decode_backup(encode_backup(s))
    assert decoded.routes == s.routes
    assert diagnostic_export()["import_ready"] is False


@pytest.mark.parametrize("changes,unchanged", [(1, 11), (4, 8)])
def test_historical_shape_1053_to_1073_with_correct_tuple(changes, unchanged):
    routes = tuple(
        Route(f"r{i}.example", "EUN", "LV", "LV")
        if i < changes
        else Route(f"r{i}.example", "AMN", "US", "US")
        for i in range(1053)
    )
    s = replace(snapshot(), routes=routes)
    text = "\n".join(
        [f"new{i}.example" for i in range(20)]
        + [f"r{i}.example" for i in range(changes + unchanged)]
        + [f"192.0.2.{i}" for i in range(1, 5)]
    )
    result = propose(s, text, Category.SMART_DOMAIN, "US")
    assert result["target_count"] == 1073
    assert result["counts"]["additions"] == 20
    assert result["counts"]["changes"] == changes
    assert len(result["unchanged"]) == unchanged and not result["deletions"]
    assert result["excluded"] == 4
    for row in result["additions"] + [r[1] for r in result["changes"]]:
        assert (row["region"], row["country"], row["tunnel"]) == ("AMN", "US", "US")
    # Scope is explicit input, never all inventory. Outside records are untouched.
    assert (
        len(result["changes"]) + len(result["unchanged"]) + 20
        == changes + unchanged + 20
    )
    assert s.routes == routes


async def test_ws_metadata_validation_provenance_and_no_hidden_reads(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    entry.runtime_data.async_set_updated_data(snapshot())
    client.read.reset_mock()
    ws = await hass_ws_client(hass)
    inventory = await ws_request(ws, "inventory", entry.entry_id)
    assert inventory["success"]
    assert inventory["result"]["merge_targets"][0]["source"] == "listTunnels"
    result = await ws_request(
        ws, "inspect_preview", entry.entry_id, resources="new.example", tunnel="US"
    )
    assert result["success"]
    assert result["result"]["provenance"]["entry_id"] == entry.entry_id
    assert result["result"]["provenance"]["source"] == "coordinator_cache"
    assert len(result["result"]["provenance"]["snapshot_id"]) == 64
    forged = await ws_request(
        ws,
        "inspect_preview",
        entry.entry_id,
        resources="new.example",
        tunnel="US",
        country="LV",
    )
    assert forged["error"]["code"] == "target_metadata_inconsistent"
    entry.runtime_data.async_set_updated_data(full_snapshot())
    missing = await ws_request(
        ws, "inspect_preview", entry.entry_id, resources="new.example", tunnel="US"
    )
    assert missing["error"]["code"] == "target_metadata_missing"
    client.read.assert_not_awaited()


async def test_ws_rejects_replaced_snapshot_even_with_equal_timestamp(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    entry.runtime_data.async_set_updated_data(snapshot())
    ws = await hass_ws_client(hass)
    from custom_components.deeper_smarttunnel import panel

    original_executor = hass.async_add_executor_job
    started = asyncio.Event()
    release = asyncio.Event()

    async def delayed(target, *args):
        if target is panel.propose:
            started.set()
            await release.wait()
        return await original_executor(target, *args)

    with patch.object(hass, "async_add_executor_job", side_effect=delayed):
        task = asyncio.create_task(
            ws_request(
                ws,
                "inspect_preview",
                entry.entry_id,
                resources="new.example",
                tunnel="US",
            )
        )
        try:
            await asyncio.wait_for(started.wait(), 5)
            entry.runtime_data.data = replace(entry.runtime_data.data, routes=())
        finally:
            release.set()
        result = await task
    assert result["error"]["code"] == "inspector_stale"
    client.read.assert_not_awaited()


async def test_targets_are_isolated_between_entries(hass, panel_entry, hass_ws_client):
    from ha_test_helpers import MockConfigEntry
    from test_ha import DATA, mock_client

    from custom_components.deeper_smarttunnel.const import DOMAIN

    first, _ = panel_entry
    first.runtime_data.async_set_updated_data(snapshot())
    second = MockConfigEntry(
        domain=DOMAIN,
        title="Synthetic second",
        data={**DATA, "url": "http://second.local"},
    )
    second.add_to_hass(hass)
    client = mock_client()
    second_data = snapshot(
        rows=(replace(ROWS[0], country="LV", region="different"),) + ROWS[1:]
    )
    client.login.return_value = client.read.return_value = second_data
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient", return_value=client
    ):
        assert await hass.config_entries.async_setup(second.entry_id)
        await hass.async_block_till_done()
        try:
            ws = await hass_ws_client(hass)
            for entry, expected in ((first, "US"), (second, "LV")):
                report = await ws_request(
                    ws,
                    "inspect_preview",
                    entry.entry_id,
                    resources="new.example",
                    tunnel="US",
                )
                assert report["success"]
                assert report["result"]["additions"][0]["country"] == expected
                assert report["result"]["provenance"]["entry_id"] == entry.entry_id
            invalid = await ws_request(
                ws,
                "inspect_preview",
                second.entry_id,
                resources="new.example",
                tunnel="US",
                format="native",
            )
            assert not invalid["success"]
        finally:
            assert await hass.config_entries.async_unload(second.entry_id)


async def test_export_capabilities_do_not_modify_payload_formats(
    hass, panel_entry, hass_ws_client
):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    exported = await ws_request(ws, "export", entry.entry_id, category="smart_ip")
    assert exported["success"]
    assert exported["result"]["content"] == "192.0.2.1,US\n"
    assert exported["result"]["export_capabilities"] == diagnostic_export(
        "current_configuration"
    )
    preview = await ws_request(
        ws,
        "preview",
        entry.entry_id,
        category="smart_domain",
        csv="legacy.example,,,US",
    )
    assert preview["success"]
    assert preview["result"]["additions"][0] == {
        "domain": "legacy.example",
        "region": "",
        "country": "",
        "tunnel": "US",
    }
    assert preview["result"]["export_capabilities"] == diagnostic_export()


def test_metadata_expiry_during_calculation_fails_closed():
    from custom_components.deeper_smarttunnel import inspector, targets

    s = snapshot(when=NOW)
    clock = NOW
    original_context = inspector.proposal_context

    def slow_context(value):
        nonlocal clock
        clock += timedelta(seconds=301)
        return original_context(value)

    with (
        patch.object(targets, "datetime") as mocked,
        patch.object(inspector, "proposal_context", side_effect=slow_context),
    ):
        mocked.now.side_effect = lambda _: clock
        mocked.fromisoformat.side_effect = datetime.fromisoformat
        with pytest.raises(TargetMetadataError, match="stale"):
            propose(s, "new.example", "smart_domain", "US")


@pytest.mark.parametrize("action", ["inspect_preview", "inventory", "refresh"])
@pytest.mark.parametrize("change", ["snapshot", "state", "runtime", "expiry"])
async def test_final_send_fence_after_response_serialization(
    hass, panel_entry, hass_ws_client, action, change
):
    """Change state after response-size executor, before send_result, without sleeps."""
    from custom_components.deeper_smarttunnel import panel, targets

    entry, client = panel_entry
    coordinator = entry.runtime_data
    captured = snapshot(when=NOW)
    coordinator.async_set_updated_data(captured)
    client.read.return_value = captured
    client.read.reset_mock()
    ws = await hass_ws_client(hass)
    original_executor = hass.async_add_executor_job
    clock = NOW
    crossed = False

    async def executor(target, *args):
        nonlocal crossed, clock
        result = await original_executor(target, *args)
        if target is getattr(panel, "encode_cached_response", None) or (
            getattr(target, "__module__", None) == panel.__name__
            and type(result) is int
        ):
            crossed = True
            if change == "snapshot":
                coordinator.data = replace(captured, firmware="9.9.9")
            elif change == "state":
                coordinator.last_update_success = False
            elif change == "runtime":
                entry.runtime_data = None
            else:
                clock += timedelta(seconds=301)
        return result

    with (
        patch.object(targets, "datetime") as mocked,
        patch.object(hass, "async_add_executor_job", side_effect=executor),
    ):
        mocked.now.side_effect = lambda _: clock
        mocked.fromisoformat.side_effect = datetime.fromisoformat
        try:
            result = await ws_request(
                ws, action, entry.entry_id, resources="new.example", tunnel="US"
            )
        finally:
            entry.runtime_data = coordinator
    assert crossed
    assert not result["success"]
    assert result["error"]["code"] == (
        "target_metadata_stale" if change == "expiry" else "inspector_stale"
    )
    if action != "refresh":
        client.read.assert_not_awaited()


@pytest.mark.parametrize(
    "boundary", ["filtered_records", "target_options", "proposal_context"]
)
async def test_inventory_rejects_mixed_generations_during_each_executor(
    hass, panel_entry, hass_ws_client, boundary
):
    from custom_components.deeper_smarttunnel import panel

    entry, client = panel_entry
    coordinator = entry.runtime_data
    captured = replace(snapshot(), firmware="1.2.3")
    coordinator.async_set_updated_data(captured)
    ws = await hass_ws_client(hass)
    original_executor = hass.async_add_executor_job
    crossed = False

    async def executor(target, *args):
        nonlocal crossed
        result = await original_executor(target, *args)
        if target is getattr(panel, boundary):
            crossed = True
            # Same last_success, different immutable data and firmware.
            coordinator.data = replace(captured, routes=(), firmware="9.9.9")
        return result

    with patch.object(hass, "async_add_executor_job", side_effect=executor):
        result = await ws_request(ws, "inventory", entry.entry_id)
    assert crossed and result["error"]["code"] == "inspector_stale"
    # Next cached request works, consistently using the new data throughout.
    consistent = await ws_request(ws, "inventory", entry.entry_id)
    assert consistent["success"]
    data = consistent["result"]
    assert data["rows"] == [] and data["firmware"] == "9.9.9"
    assert data["proposal_context"] == proposal_context(coordinator.data)
    assert data["merge_targets"][0]["country"] == "US"
    client.read.assert_not_awaited()


async def test_expired_options_do_not_block_cached_inventory(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    captured = snapshot(when=datetime.now(UTC) - timedelta(seconds=301))
    entry.runtime_data.async_set_updated_data(captured)
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, "inventory", entry.entry_id)
    assert result["success"] and result["result"]["available"]
    assert result["result"]["rows"]
    assert all(not t["available"] for t in result["result"]["merge_targets"])
    assert {t["error"] for t in result["result"]["merge_targets"]} == {
        "target_metadata_stale"
    }
    client.read.assert_not_awaited()


async def test_cached_inventory_preserves_captured_metadata_across_countdown_tick(
    hass, panel_entry, hass_ws_client
):
    from custom_components.deeper_smarttunnel import panel

    entry, client = panel_entry
    coordinator = entry.runtime_data
    coordinator.async_set_updated_data(snapshot())
    ws = await hass_ws_client(hass)
    original_executor = hass.async_add_executor_job
    original_view = coordinator.reinitialize.view
    remaining = 10

    def view(firmware):
        return {**original_view(firmware), "retry_after": remaining}

    async def executor(target, *args):
        nonlocal remaining
        result = await original_executor(target, *args)
        if target is panel.encode_cached_response:
            remaining = 9
        return result

    with (
        patch.object(coordinator.reinitialize, "view", side_effect=view),
        patch.object(hass, "async_add_executor_job", side_effect=executor),
    ):
        result = await ws_request(ws, "inventory", entry.entry_id)
    assert result["success"]
    assert result["result"]["reinitialize"]["retry_after"] == 10
    assert remaining == 9
    client.read.assert_not_awaited()

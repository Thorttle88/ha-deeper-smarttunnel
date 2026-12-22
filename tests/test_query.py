"""Synthetic contracts mirror reported evidence, never actual owner resources."""

import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import test_panel
from test_inventory import full_snapshot as inventory_snapshot
from test_panel import ws_request

from custom_components.deeper_smarttunnel.api import AtomOSClient
from custom_components.deeper_smarttunnel.errors import (
    AuthenticationError,
    DeviceUnavailable,
    SessionExpired,
    UnknownResponse,
)
from custom_components.deeper_smarttunnel.inventory import Category, SmartIP
from custom_components.deeper_smarttunnel.models import Route
from custom_components.deeper_smarttunnel.query import (
    AuditError,
    evidence,
    parse_query,
    query_meaning,
    query_resource,
    selection,
    summary,
)

base_panel_entry = test_panel.panel_entry


def full_snapshot():
    """Positive audits require observed runtime context, not fabricated equality."""
    from custom_components.deeper_smarttunnel.operational import DpnMode, TunnelInfo
    from custom_components.deeper_smarttunnel.operational import (
        observed as context_observed,
    )

    return replace(
        inventory_snapshot(),
        firmware="2.0.7.h2",
        dpn=context_observed(DpnMode("smart")),
        node_selection=context_observed("none"),
        tunnel_details=context_observed(
            (TunnelInfo("US", active_ips=1, active_ip="198.51.100.1"),)
        ),
    )


@pytest.fixture
async def panel_entry(base_panel_entry):
    entry, client = base_panel_entry
    snapshot = full_snapshot()
    client.read.return_value = client.login.return_value = snapshot
    entry.runtime_data.async_set_updated_data(snapshot)
    yield entry, client


def response(value="known.example", tunnel="US", user=True, blocked=False):
    domain = not value[0].isdigit()
    return {
        "domain": value if domain else None,
        "ip": None if domain else value,
        "tunnelCode": tunnel,
        "user": user,
        "blocked": blocked,
    }


def observed(value="known.example", tunnel="US", user=True, blocked=False):
    kind, normalized = query_resource(value)
    return parse_query(response(value, tunnel, user, blocked), kind, normalized)


@pytest.mark.parametrize("value", ["KNOWN.EXAMPLE.", "bücher.example", "192.0.2.1"])
def test_domain_ipv4_contract(value):
    kind, normalized = query_resource(value)
    raw = response(normalized)
    assert parse_query(raw, kind, normalized).resource == normalized


@pytest.mark.parametrize(
    "change",
    [
        {"user": 1},
        {"blocked": "false"},
        {"domain": None},
        {"ip": "192.0.2.1"},
        {"domain": "other.example"},
        {"tunnelCode": None},
        {"tunnelCode": "<img>"},
        {"extra": True},
        {"user": None},
        {"domain": ["known.example"]},
    ],
)
def test_reject_schema_types_echo_and_unknown_fields(change):
    with pytest.raises(UnknownResponse):
        parse_query({**response(), **change}, "domain", "known.example")


@pytest.mark.parametrize(
    "value",
    ["2001:db8::1", "192.0.2.0/24", "https://private.example/path", "999.1.1.1"],
)
def test_unsupported_resource_no_guessing(value):
    with pytest.raises((AuditError, ValueError)):
        query_resource(value)


@pytest.mark.parametrize(
    "user,blocked,expected",
    [
        (False, False, "routing_not_found"),
        (True, False, "query_unverified"),
        (False, True, "query_unverified"),
        (True, True, "query_unverified"),
    ],
)
def test_zz_exact_semantics(user, blocked, expected):
    assert (
        query_meaning(observed(tunnel="ZZ", user=user, blocked=blocked), ("US",))
        == expected
    )


def test_unknown_country_and_blocked_are_not_guessed():
    assert query_meaning(observed(tunnel="LL"), ("LL",)) == "query_unverified"
    assert query_meaning(observed(tunnel="XY"), ("US",)) == "query_unverified"
    assert query_meaning(observed(blocked=True), ("US",)) == "query_unverified"


def test_hardware_report_pattern_21_domains_and_4_of_9_ips_synthetic_only():
    snapshot = replace(
        full_snapshot(),
        tunnels=("US", "DE", "NL"),
        routes=tuple(
            Route(f"s{i}.example", "", "", t)
            for i, t in enumerate(["US"] * 10 + ["DE"] + ["NL"] * 10)
        ),
        sections=tuple(
            s for s in full_snapshot().sections if s.category != Category.SMART_IP
        ),
    )
    from custom_components.deeper_smarttunnel.inventory import Section
    from custom_components.deeper_smarttunnel.operational import TunnelInfo
    from custom_components.deeper_smarttunnel.operational import (
        observed as context_observed,
    )

    snapshot = replace(
        snapshot,
        tunnel_details=context_observed(
            tuple(
                TunnelInfo(c, "EUN", c, n, f"198.51.100.{i + 1}")
                for i, (c, n) in enumerate((("US", 3), ("DE", 1), ("NL", 4)))
            )
        ),
    )
    ips = tuple(
        SmartIP(f"192.0.2.{i + 1}", t)
        for i, t in enumerate(["US"] * 3 + ["NL"] + ["DE"] + ["NL"] * 4)
    )
    snapshot = replace(
        snapshot,
        sections=(*snapshot.sections, Section(Category.SMART_IP, "available", ips)),
    )
    domains = [
        evidence(snapshot, "domain", r.domain, observed(r.domain, r.tunnel))
        for r in snapshot.routes
    ]
    rows = [
        evidence(
            snapshot, "ip", r.ip, observed(r.ip, r.tunnel if i < 4 else "ZZ", i < 4)
        )
        for i, r in enumerate(ips)
    ]
    assert all(t.active_ips > 0 and t.active_ip for t in snapshot.tunnel_details.value)
    assert summary(domains)["matching"] == 21
    assert summary(rows)["matching"] == 4 and summary(rows)["mismatching"] == 5
    assert all(
        r["target_differs"]
        and r["assignment_missing"]
        and r["meaning"] == "routing_not_found"
        for r in rows[4:]
    )
    assert all(r["actual_route"] == "not_observed" for r in rows)
    assert not any("repair" in r for r in rows)


def test_user_false_is_independent_of_target_difference():
    snapshot = replace(full_snapshot(), routes=(Route("known.example", "", "", "US"),))
    row = evidence(snapshot, "domain", "known.example", observed(user=False))
    assert row["assignment_missing"] and not row["target_differs"]
    assert row["state"] == "mismatching"
    assert (
        evidence(snapshot, "domain", "absent.example", observed("absent.example"))[
            "state"
        ]
        == "unknown"
    )


def test_selection_bound_and_category_target_counts():
    snapshot = replace(
        full_snapshot(),
        routes=tuple(Route(f"s{i}.example", "", "", "US") for i in range(1053)),
    )
    selected, scope = selection(snapshot, "", "smart_domain", "US")
    assert (
        len(selected) == 20
        and scope["eligible_resources"] == 1053
        and not scope["exhaustive"]
    )
    assert scope["group_totals"] == {"smart_domain:US": 1053}
    with pytest.raises(AuditError):
        selection(snapshot, "\n".join(f"s{i}.example" for i in range(21)), "all", "")


async def test_fixed_get_no_cache_safe_session_recovery_and_rate_limit():
    c = AtomOSClient("http://query.local", "admin", "synthetic")
    c._request = AsyncMock(side_effect=[SessionExpired(), response(), response()])
    c._login_and_read = AsyncMock()
    sleeps = []

    async def sleep(value):
        sleeps.append(value)

    try:
        with patch(
            "custom_components.deeper_smarttunnel.api.asyncio.sleep", side_effect=sleep
        ):
            await c.query("KNOWN.EXAMPLE.")
            await c.query("known.example")
        assert c._login_and_read.await_count == 1 and c.recoveries == 1
        assert any(v > 0.8 for v in sleeps)
        for call in c._request.call_args_list:
            assert call.args == ("GET", "/api/smartRoute/getRoutingRecord/domain")
            assert call.kwargs["params"] == {"routingAddress": "known.example"}
            assert call.kwargs["headers"]["Pragma"] == "no-cache"
        c._request.side_effect = [SessionExpired(), SessionExpired()]
        with patch(
            "custom_components.deeper_smarttunnel.api.asyncio.sleep", side_effect=sleep
        ):
            with pytest.raises(SessionExpired):
                await c.query("known.example")
            count = c._login_and_read.await_count
            with pytest.raises(AuthenticationError):
                await c.query("known.example")
        assert c._login_and_read.await_count == count
    finally:
        await c.close()


async def test_http304_never_fabricates_query_body():
    c = AtomOSClient("http://query.local", "admin", "synthetic")
    reply = MagicMock(status=304)
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=reply)
    context.__aexit__ = AsyncMock(return_value=False)
    try:
        with patch.object(c.session, "request", return_value=context):
            with pytest.raises(UnknownResponse):
                await c._request("GET", "/api/smartRoute/getRoutingRecord/ip")
    finally:
        await c.close()


async def test_admin_audit_cache_progress_no_writes_export_and_owner(
    hass, panel_entry, hass_ws_client
):
    entry, client = panel_entry
    ws = await hass_ws_client(hass)
    client.query.side_effect = lambda value: observed(value, "US")
    result = await ws_request(
        ws, "audit_start", entry.entry_id, resources="smart.example"
    )
    assert result["success"]
    job = result["result"]["id"]
    manager = entry.runtime_data.audit
    await manager.task
    result = await ws_request(ws, "audit_status", entry.entry_id, audit_id=job)
    assert result["result"]["verification"] == "unchanged"
    assert result["result"]["counts"]["matching"] == 1
    assert client.query.await_count == 1
    assert client.read.await_count == 2
    result = await ws_request(ws, "audit_export", entry.entry_id, audit_id=job)
    assert "password" not in result["result"]["content"]
    with pytest.raises(AuditError):
        await manager.status(job, "another-admin")


@pytest.mark.parametrize("change", ["configuration", "outage", "cancel", "query_error"])
async def test_drift_errors_and_cancel_are_not_confirmed_results(
    hass, panel_entry, change
):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = lambda value: observed(value, "US")
    if change == "configuration":
        client.read.side_effect = [
            full_snapshot(),
            replace(full_snapshot(), routes=(Route("smart.example", "", "", "DE"),)),
        ]
    elif change == "outage":
        client.read.side_effect = [full_snapshot(), DeviceUnavailable()]
    elif change == "query_error":
        client.query.side_effect = UnknownResponse()
    else:

        async def wait(value):
            await asyncio.sleep(10)
            return observed(value)

        client.query.side_effect = wait
    result = await manager.start("admin", "smart.example")
    if change == "cancel":
        await manager.cancel(result["id"], "admin")
    else:
        await manager.task
    report = await manager.status(result["id"], "admin")
    assert report["counts"]["matching"] == 0
    assert report["counts"]["unknown"] + report["counts"]["unchecked"] == 1
    if change == "cancel":
        assert client.read.await_count <= 1


async def test_busy_and_unload_cancel_no_replay(hass, panel_entry):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    gate = asyncio.Event()

    async def pending(value):
        await gate.wait()
        return observed(value)

    client.query.side_effect = pending
    result = await manager.start("admin", "known.example")
    with pytest.raises(AuditError):
        await manager.start("admin", "other.example")
    await manager.close()
    assert manager.report is None and manager.task.done()
    with pytest.raises(AuditError):
        await manager.status(result["id"], "admin")


@pytest.mark.parametrize(
    "action", ["audit_start", "audit_status", "audit_cancel", "audit_export"]
)
async def test_audit_nonadmin(
    hass, panel_entry, hass_ws_client, hass_read_only_access_token, action
):
    entry, client = panel_entry
    ws = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    result = await ws_request(
        ws, action, entry.entry_id, resources="known.example", audit_id="a" * 32
    )
    assert result["error"]["code"] == "unauthorized"
    client.query.assert_not_awaited()


async def test_progress_cancel_inflight_and_expiry(hass, panel_entry):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    started = asyncio.Event()

    async def blocked(value):
        started.set()
        await asyncio.Event().wait()

    client.query.side_effect = blocked
    result = await manager.start("admin", "known.example\nother.example")
    await started.wait()
    mid = await manager.status(result["id"], "admin")
    assert mid["counts"]["matching"] == 0 and mid["stale"]
    cancelled = await manager.cancel(result["id"], "admin")
    assert cancelled["state"] == "cancelled"
    assert client.query.await_count == 1 and client.read.await_count == 1
    manager._expire()
    assert manager.report is None
    with pytest.raises(AuditError):
        await manager.status(result["id"], "admin")


async def test_finished_report_detects_later_configuration_change(hass, panel_entry):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = lambda value: observed(value, "US")
    result = await manager.start("admin", "smart.example")
    await manager.task
    entry.runtime_data.async_set_updated_data(
        replace(full_snapshot(), tunnels=("US", "NL"))
    )
    report = await manager.status(result["id"], "admin")
    assert report["verification"] == "configuration_changed" and report["stale"]
    assert report["counts"]["matching"] == 0 and report["counts"]["unknown"] == 1


@pytest.mark.parametrize(
    "value", [None, [], {"domain": "known.example"}, {"error": "private-message"}]
)
def test_unknown_envelope_is_not_empty_or_direct(value):
    from custom_components.deeper_smarttunnel.errors import ApiError

    with pytest.raises(ApiError) as err:
        parse_query(value, "domain", "known.example")
    assert "private-message" not in str(err.value)


async def test_audit_timeout_is_bounded_and_no_hidden_queries(hass, panel_entry):
    entry, client = panel_entry
    manager = entry.runtime_data.audit

    async def stalled_read():
        await asyncio.Event().wait()

    client.read.side_effect = stalled_read
    with patch("custom_components.deeper_smarttunnel.query.AUDIT_TIMEOUT", 0):
        result = await manager.start("admin", "known.example")
        await manager.task
    report = await manager.status(result["id"], "admin")
    assert report["state"] == "failed" and report["error"] == "timeout"
    assert report["counts"]["matching"] == 0
    client.query.assert_not_awaited()


async def test_concurrent_queries_share_one_session_recovery():
    c = AtomOSClient("http://query.local", "admin", "synthetic")
    c._request = AsyncMock(side_effect=[SessionExpired(), response(), response()])
    c._login_and_read = AsyncMock()
    try:
        results = await asyncio.gather(
            c.query("known.example"), c.query("known.example")
        )
        assert len(results) == 2 and c._login_and_read.await_count == 1
    finally:
        await c.close()


@pytest.mark.parametrize(
    "status,code",
    [("unknown", "audit_category_unavailable"), ("available", "audit_empty")],
)
def test_unknown_sample_is_not_empty_configuration(status, code):
    from custom_components.deeper_smarttunnel.inventory import Section

    snapshot = replace(full_snapshot(), sections=(Section(Category.SMART_IP, status),))
    with pytest.raises(AuditError) as err:
        selection(snapshot, "", "smart_ip", "")
    assert err.value.category == code


@pytest.mark.parametrize("size", [1, 19, 20, 21, 25, 42, 99, 100])
async def test_p1a_bounded_explicit_job(panel_entry, size):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = observed
    values = [f"n{i}.example" for i in range(size)]
    job = await manager.start("owner", "\n".join(values))
    await manager.task
    report = await manager.status(job["id"], "owner")
    assert report["verification"] == "unchanged"
    assert report["counts"]["checked"] == size
    assert report["batch"] == report["batch_count"] == (size + 19) // 20
    assert [b["size"] for b in report["batches"]] == [
        min(20, size - i) for i in range(0, size, 20)
    ]
    assert all(b["finished"] for b in report["batches"])
    assert client.read.await_count == report["batch_count"] + 1
    assert [c.args[0] for c in client.query.await_args_list] == values
    assert report["before"]["snapshot_id"] != report["after"]["snapshot_id"]
    assert report["before"]["fingerprint"] == report["after"]["fingerprint"]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "\n".join(f"n{i}.example" for i in range(101)),
        r"escaped\.example",
        "bad:port",
        "2001:db8::1",
    ],
)
async def test_p1a_reject_invalid_without_io(panel_entry, text):
    entry, client = panel_entry
    with pytest.raises(ValueError):
        await entry.runtime_data.audit.start("admin", text or "   ")
    client.read.assert_not_awaited()
    client.query.assert_not_awaited()


async def test_p1a_normalized_duplicate_on_boundary(panel_entry):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = observed
    values = [
        "\ufeff BÜCHER.example. ",
        *[f"n{i}.example" for i in range(19)],
        "xn--bcher-kva.example",
        "192.0.2.1",
    ]
    await manager.start("admin", "\n".join(values))
    await manager.task
    assert client.query.await_count == 21
    assert manager.report["rows"][0]["resource"] == "xn--bcher-kva.example"


@pytest.mark.parametrize("case", ["cancel", "checkpoint", "transient", "unchanged"])
async def test_p1a_partial_observations(panel_entry, case):
    entry, client = panel_entry
    coordinator = entry.runtime_data
    manager = coordinator.audit
    original = coordinator.data
    changed = replace(
        original,
        routes=original.routes
        + tuple(Route(f"added{i}.example", "EUN", "LV", "US") for i in range(7)),
    )
    started = asyncio.Event()

    async def query(value):
        if value == "n20.example" and case == "cancel":
            started.set()
            await asyncio.Event().wait()
        if value == "n19.example" and case in {"transient", "unchanged"}:
            coordinator.async_set_updated_data(
                changed if case == "transient" else replace(original)
            )
            coordinator.async_set_updated_data(original)
        return observed(value)

    client.query.side_effect = query
    if case == "checkpoint":
        client.read.side_effect = [original, changed]
    job = await manager.start("admin", "\n".join(f"n{i}.example" for i in range(42)))
    if case == "cancel":
        await asyncio.wait_for(started.wait(), 5)
        await manager.cancel(job["id"], "admin")
    else:
        await manager.task
    report = await manager.status(job["id"], "admin")
    if case == "unchanged":
        assert report["verification"] == "unchanged"
        assert report["counts"]["checked"] == 42
        return
    assert report["stale"] and not report["runtime_verified"]
    assert report["counts"]["unchecked"] == 22 and report["counts"]["unknown"] == 20
    assert all(r["query"] for r in report["rows"][:20])
    assert report["verification"] == (
        "incomplete" if case == "cancel" else "configuration_changed"
    )
    assert client.query.await_count == (21 if case == "cancel" else 20)


async def test_p1a_batch_timeout_preserves_first(panel_entry):
    entry, client = panel_entry
    manager = entry.runtime_data.audit

    async def query(value):
        if value == "second.example":
            await asyncio.Event().wait()
        return observed(value)

    client.query.side_effect = query
    with patch("custom_components.deeper_smarttunnel.query.BATCH_TIMEOUT", 0.05):
        job = await manager.start(
            "admin", "first.example\nsecond.example\nthird.example"
        )
        await manager.task
    report = await manager.status(job["id"], "admin")
    assert report["error"] == "timeout"
    assert report["rows"][0]["query"] and report["counts"]["unchecked"] == 2
    assert report["stale"] and client.query.await_count == 2


async def test_p1a_related_views_share_stamp(hass, panel_entry, hass_ws_client):
    from test_targets import snapshot

    entry, client = panel_entry
    ws = await hass_ws_client(hass)
    entry.runtime_data.async_set_updated_data(snapshot())
    identifiers = []
    for action in ("inventory", "inspect", "inspect_preview"):
        result = (
            await ws_request(
                ws, action, entry.entry_id, resources="new.example", tunnel="US"
            )
        )["result"]
        identifiers.append(result["diagnostic_snapshot"]["snapshot_id"])
        if action == "inspect_preview":
            assert result["provenance"]["snapshot_id"] == identifiers[-1]
    assert len(set(identifiers)) == 1
    client.read.assert_not_awaited()


async def test_p1a_known_alias_excludes_second_job(hass, panel_entry):
    from custom_components.deeper_smarttunnel.query import AuditManager

    entry, client = panel_entry
    coordinator = entry.runtime_data
    coordinator.identity.digest = "synthetic-private-binding"
    other = AuditManager(hass, MagicMock(entry_id="alias"), coordinator)
    started = asyncio.Event()

    async def query(value):
        started.set()
        await asyncio.Event().wait()

    client.query.side_effect = query
    job = await coordinator.audit.start("owner", "n.example")
    await asyncio.wait_for(started.wait(), 5)
    with pytest.raises(AuditError, match="busy"):
        await other.start("other", "n.example")
    report = await coordinator.audit.cancel(job["id"], "owner")
    assert coordinator.identity.digest not in str(report)
    assert report["finished"]
    assert not coordinator.identity.registry.query_jobs
    await other.close()


@pytest.mark.parametrize("action", ["inspect", "audit_status", "audit_export"])
async def test_p1a_serialized_snapshot_replaced(
    hass, panel_entry, hass_ws_client, action
):
    from custom_components.deeper_smarttunnel import panel

    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = observed
    ws = await hass_ws_client(hass)
    job = (
        await ws_request(ws, "audit_start", entry.entry_id, resources="smart.example")
    )["result"]
    await manager.task
    original = hass.async_add_executor_job

    async def executor(fn, *args):
        result = await original(fn, *args)
        if fn is panel.encode_cached_response:
            entry.runtime_data.async_set_updated_data(
                replace(entry.runtime_data.data, routes=())
            )
        return result

    with patch.object(hass, "async_add_executor_job", side_effect=executor):
        result = await ws_request(
            ws, action, entry.entry_id, audit_id=job["id"], resources="smart.example"
        )
    assert result["error"]["code"] == "inspector_stale"

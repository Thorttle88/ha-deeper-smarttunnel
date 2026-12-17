"""PR28 review 7770205780: honest context, exact snapshots, safe terminal jobs."""

import asyncio
import json
from dataclasses import replace
from unittest.mock import patch

import pytest
import test_query as query_tests

from custom_components.deeper_smarttunnel.operational import Observation
from custom_components.deeper_smarttunnel.query import snapshot_context

base_panel_entry = query_tests.base_panel_entry
panel_entry = query_tests.panel_entry
full_snapshot = query_tests.full_snapshot
observed = query_tests.observed


def incomplete(snapshot, change):
    if change == "firmware":
        return replace(snapshot, firmware=None)
    if change == "firmware_literal":
        return replace(snapshot, firmware="unknown")
    if change == "node_unknown":
        return replace(snapshot, node_selection=Observation())
    if change == "node_value":
        return replace(
            snapshot, node_selection=replace(snapshot.node_selection, value="unknown")
        )
    if change == "dpn_value":
        return replace(snapshot, dpn=Observation())
    if change == "missing_tunnel":
        return replace(
            snapshot, tunnel_details=replace(snapshot.tunnel_details, value=())
        )
    if change == "active_unknown":
        return replace(
            snapshot,
            tunnel_details=replace(
                snapshot.tunnel_details,
                value=(replace(snapshot.tunnel_details.value[0], active_ips=None),),
            ),
        )
    if change == "active_ip_unknown":
        return replace(
            snapshot,
            tunnel_details=replace(
                snapshot.tunnel_details,
                value=(replace(snapshot.tunnel_details.value[0], active_ip=None),),
            ),
        )
    field, condition = change.split(":")
    obs = getattr(snapshot, field)
    update = (
        {"status": condition}
        if condition in {"unknown", "unavailable"}
        else {"stale": True}
        if condition == "stale"
        else {"last_success": None}
    )
    return replace(snapshot, **{field: replace(obs, **update)})


CHANGES = [
    f"{field}:{state}"
    for field in ("dpn", "node_selection", "tunnel_details")
    for state in ("unknown", "unavailable", "stale", "no_time")
] + [
    "firmware",
    "firmware_literal",
    "node_unknown",
    "node_value",
    "dpn_value",
    "missing_tunnel",
    "active_unknown",
    "active_ip_unknown",
]


@pytest.mark.parametrize("change", CHANGES)
async def test_equal_but_incomplete_runtime_never_verifies(hass, panel_entry, change):
    entry, client = panel_entry
    snapshot = incomplete(full_snapshot(), change)
    client.read.return_value = snapshot
    client.query.side_effect = lambda value: observed(value, "US")
    manager = entry.runtime_data.audit
    job = await manager.start("admin", "smart.example")
    await manager.task
    report = await manager.status(job["id"], "admin")
    assert report["state"] == "completed" and report["finished"]
    assert report["configuration_equal"] is True
    assert report["before"]["configuration_complete"]
    assert not report["before"]["runtime_complete"]
    assert report["verification"] == "runtime_context_incomplete"
    assert report["stale"] and not report["runtime_verified"]
    assert report["counts"]["matching"] == report["counts"]["mismatching"] == 0
    assert report["counts"]["unknown"] == 1
    assert report["rows"][0]["query"]["resource"] == "smart.example"


async def completed(panel_entry):
    entry, client = panel_entry
    client.query.side_effect = lambda value: observed(value, "US")
    manager = entry.runtime_data.audit
    job = await manager.start("admin", "smart.example")
    await manager.task
    assert manager.report["runtime_verified"]
    return entry, client, manager, job["id"]


def runtime_changed(snapshot):
    return replace(
        snapshot,
        tunnel_details=replace(
            snapshot.tunnel_details,
            value=(
                replace(snapshot.tunnel_details.value[0], active_ip="198.51.100.2"),
            ),
        ),
    )


async def test_runtime_only_drift_after_completion_marks_unknown(hass, panel_entry):
    entry, _, manager, job = await completed(panel_entry)
    changed = runtime_changed(entry.runtime_data.data)
    assert (
        snapshot_context(changed)["fingerprint"]
        == manager.report["after"]["fingerprint"]
    )
    entry.runtime_data.async_set_updated_data(changed)
    report = await manager.status(job, "admin")
    assert report["configuration_equal"] is True
    assert report["verification"] == "runtime_context_changed"
    assert not report["runtime_verified"] and report["stale"]
    assert report["counts"]["matching"] == 0 and report["counts"]["unknown"] == 1


async def test_snapshot_replaced_during_executor_is_checked_next_poll(
    hass, panel_entry
):
    entry, _, manager, job = await completed(panel_entry)
    original = entry.runtime_data.data
    first = replace(original)  # same evidence, a new coordinator snapshot
    latest = runtime_changed(original)
    entry.runtime_data.async_set_updated_data(first)
    entered, release = asyncio.Event(), asyncio.Event()
    executor = hass.async_add_executor_job

    async def delayed(function, *args):
        if function is snapshot_context:
            assert args == (first,)
            entered.set()
            await release.wait()
        return await executor(function, *args)

    with patch.object(hass, "async_add_executor_job", side_effect=delayed):
        pending = asyncio.create_task(manager.status(job, "admin"))
        await entered.wait()
        entry.runtime_data.async_set_updated_data(latest)
        release.set()
        await pending
    assert manager.final_snapshot is first  # never claim latest was hashed
    report = await manager.status(job, "admin")
    assert manager.final_snapshot is latest
    assert report["verification"] == "runtime_context_changed" and report["stale"]
    assert report["counts"]["matching"] == 0


@pytest.mark.parametrize("phase", ["preparing", "running", "verifying"])
@pytest.mark.parametrize("error_type", [ValueError, TypeError, RuntimeError])
async def test_unexpected_error_is_sanitized_terminal(
    hass, panel_entry, phase, error_type, caplog
):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = lambda value: observed(value, "US")
    error = error_type("PRIVATE-RESOURCE-AND-SECRET")
    if phase == "preparing":
        client.read.side_effect = error
    elif phase == "running":
        client.query.side_effect = error
    else:
        client.read.side_effect = [full_snapshot(), error]
    job = await manager.start("admin", "smart.example\nother.example")
    await manager.task  # no unhandled exception escapes background task
    report = await manager.status(job["id"], "admin")
    assert report["state"] == "failed" and report["finished"]
    assert (
        report["error"] == "internal_error" and report["verification"] == "incomplete"
    )
    assert report["stale"] and not report["runtime_verified"]
    assert report["counts"]["matching"] == report["counts"]["mismatching"] == 0
    assert "PRIVATE-RESOURCE-AND-SECRET" not in json.dumps(report)
    assert "PRIVATE-RESOURCE-AND-SECRET" not in caplog.text
    assert (
        client.query.await_count
        == {"preparing": 0, "running": 1, "verifying": 2}[phase]
    )


def test_known_zero_metrics_are_complete_not_healthy():
    snapshot = full_snapshot()
    zero = replace(
        snapshot,
        tunnel_details=replace(
            snapshot.tunnel_details,
            value=(
                replace(snapshot.tunnel_details.value[0], active_ips=0, active_ip=None),
            ),
        ),
    )
    assert snapshot_context(zero)["runtime_complete"]


@pytest.mark.parametrize("when", ["before", "after"])
async def test_executor_failure_is_terminal_and_sanitized(
    hass, panel_entry, when, caplog
):
    entry, client = panel_entry
    manager = entry.runtime_data.audit
    client.query.side_effect = lambda value: observed(value, "US")
    original = snapshot_context
    calls = 0

    def broken(snapshot):
        nonlocal calls
        calls += 1
        if calls == (1 if when == "before" else 2):
            raise TypeError("PRIVATE-EXECUTOR-PAYLOAD")
        return original(snapshot)

    with patch(
        "custom_components.deeper_smarttunnel.query.snapshot_context",
        side_effect=broken,
    ):
        job = await manager.start("admin", "smart.example")
        await manager.task
    report = await manager.status(job["id"], "admin")
    assert report["state"] == "failed" and report["error"] == "internal_error"
    assert report["finished"] and report["stale"] and not report["runtime_verified"]
    assert report["counts"]["matching"] == report["counts"]["mismatching"] == 0
    assert "PRIVATE-EXECUTOR-PAYLOAD" not in json.dumps(report) + caplog.text
    assert manager.task.exception() is None

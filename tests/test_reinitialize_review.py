"""PR #21 review: incomplete protection and corrupt semantics fail closed."""

from dataclasses import replace
from pathlib import Path

import pytest
import test_reinitialize_regressions as baseline

from custom_components.deeper_smarttunnel.operational import dpn_mode, observed
from custom_components.deeper_smarttunnel.reinitialize import (
    ReinitializeError,
    ReinitializeManager,
)

operation = baseline.operation
hass_storage = baseline.hass_storage


async def reject_target(manager, snapshot, phase):
    await manager.configure(True, True)
    plan = await manager.prepare("LV", "admin") if phase == "execute" else None
    manager.coordinator.client._read_under_lock.return_value = snapshot
    with pytest.raises(ReinitializeError, match="observation_unavailable"):
        if plan:
            await baseline.execute(manager, plan)
        else:
            await manager.prepare("LV", "admin")
    assert manager.records == []
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


@pytest.mark.parametrize("phase", ["prepare", "execute"])
@pytest.mark.parametrize("mode", ["smart", "full", "disabled"])
@pytest.mark.parametrize("field", ["tunnelCode", "smartTunnel", "fullTunnel"])
async def test_absent_protected_field_never_means_unset(operation, phase, mode, field):
    payload = dict(dpnMode=mode, tunnelCode="US", smartTunnel="US", fullTunnel="US")
    payload.pop(field)
    # This is a structurally available read observation, but insufficient for a write.
    snapshot = replace(operation.coordinator.data, dpn=observed(dpn_mode(payload)))
    await reject_target(operation, snapshot, phase)


@pytest.mark.parametrize("phase", ["prepare", "execute"])
@pytest.mark.parametrize("field", ["selected", "smart_backup", "full_target"])
@pytest.mark.parametrize("value", ["ZZ", "LL", "", "bad code", "CA", 123])
async def test_unknown_or_malformed_protected_identity_never_dispatches(
    operation, phase, field, value
):
    snapshot = operation.coordinator.data
    invalid = replace(snapshot.dpn.value, **{field: value})
    await reject_target(operation, replace(snapshot, dpn=observed(invalid)), phase)


@pytest.mark.parametrize("phase", ["prepare", "execute"])
@pytest.mark.parametrize(
    "field,value",
    [
        ("country", None),
        ("country", "XX"),
        ("country", "lv"),
        ("country", "USA"),
        ("active_ips", None),
        ("active_ips", -1),
        ("active_ips", True),
        ("active_ip", None),
        ("active_ip", "not-an-ip"),
        ("active_ip", 123),
        ("unavailable_fields", ("country",)),
    ],
)
async def test_country_and_actual_metrics_required_before_confirmation_and_dispatch(
    operation, phase, field, value
):
    snapshot = operation.coordinator.data
    details = tuple(
        replace(t, **{field: value}) if t.code == "LV" else t
        for t in snapshot.tunnel_details.value
    )
    await reject_target(
        operation, replace(snapshot, tunnel_details=observed(details)), phase
    )


async def test_explicit_zero_metrics_without_ip_are_known_not_missing(operation):
    manager = operation
    snapshot = manager.coordinator.data
    details = tuple(
        replace(t, active_ips=0, active_ip=None) if t.code == "LV" else t
        for t in snapshot.tunnel_details.value
    )
    manager.coordinator.client._read_under_lock.return_value = replace(
        snapshot, tunnel_details=observed(details)
    )
    plan = await baseline.ready(manager)
    state = await baseline.execute(manager, plan)
    assert state["records"][-1]["state"] == "acknowledged"
    assert state["records"][-1]["post_read"]


def row(state, reconciled, post_read):
    return dict(
        id="a" * 32,
        tunnel="LV",
        started=1.0,
        state=state,
        reconciled=reconciled,
        post_read=post_read,
        backup="b" * 64,
    )


@pytest.mark.parametrize(
    "state,reconciled,post_read",
    [
        ("pending", True, False),
        ("pending", True, True),
        ("pending", False, True),
        ("unknown", True, False),
        ("acknowledged", True, True),
        ("acknowledged", False, False),
        ("failed", True, True),
        ("failed", False, False),
    ],
)
async def test_inconsistent_journal_preserved_and_cannot_lift_unknown_gate(
    operation, state, reconciled, post_read
):
    manager = operation
    await manager.store.async_save(
        dict(enabled=True, records=[row(state, reconciled, post_read)])
    )
    path = Path(manager.store.path)
    original = await manager.hass.async_add_executor_job(path.read_bytes)
    restarted = ReinitializeManager(
        manager.hass, manager.entry, manager.coordinator, verified={"2.0.7.h2"}
    )
    await restarted.load()
    assert restarted.fault and not restarted.enabled
    assert restarted.view("2.0.7.h2")["blocked"] == "reinit_journal_error"
    with pytest.raises(ReinitializeError, match="journal_error"):
        await restarted.prepare("LV", "admin")
    assert await manager.hass.async_add_executor_job(path.read_bytes) == original
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


@pytest.mark.parametrize(
    "state,reconciled,post_read",
    [
        ("pending", False, False),
        ("unknown", False, False),
        ("unknown", False, True),
        ("unknown", True, True),
        ("acknowledged", False, True),
        ("failed", False, True),
    ],
)
async def test_consistent_journal_retains_compatibility_without_replay(
    operation, state, reconciled, post_read
):
    manager = operation
    await manager.store.async_save(
        dict(enabled=True, records=[row(state, reconciled, post_read)])
    )
    restarted = ReinitializeManager(
        manager.hass, manager.entry, manager.coordinator, verified={"2.0.7.h2"}
    )
    await restarted.load()
    assert not restarted.fault
    assert restarted.records[0]["state"] == ("unknown" if state == "pending" else state)
    assert restarted.records[0]["reconciled"] is reconciled
    if state == "pending" or (state == "unknown" and not reconciled):
        assert restarted.view("2.0.7.h2")["blocked"] == "reinit_outcome_unknown"
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()

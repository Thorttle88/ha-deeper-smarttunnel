"""Synthetic single-POST journal, fencing, restart and concurrency regressions."""

import asyncio
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from test_inventory import full_snapshot

from custom_components.deeper_smarttunnel.errors import SessionExpired, UnknownResponse
from custom_components.deeper_smarttunnel.operational import (
    DpnMode,
    TunnelInfo,
    observed,
)
from custom_components.deeper_smarttunnel.reinitialize import (
    ReinitializeError,
    ReinitializeManager,
)


@pytest.fixture
def hass_storage():
    yield {}


@pytest.fixture
def operation(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    snapshot = replace(
        full_snapshot(),
        firmware="2.0.7.h2",
        tunnels=("US", "LV"),
        dpn=observed(DpnMode("smart", "US", "US", "US")),
        tunnel_details=observed(
            (
                TunnelInfo("US", country="US"),
                TunnelInfo("LV", country="LV", active_ips=1, active_ip="192.0.2.15"),
            )
        ),
    )
    client = SimpleNamespace(
        lock=asyncio.Lock(),
        _read_under_lock=AsyncMock(return_value=snapshot),
        _refresh_tunnel_once=AsyncMock(return_value=True),
    )
    coordinator = SimpleNamespace(
        client=client,
        identity=SimpleNamespace(
            refresh=AsyncMock(),
            journal_bound=lambda: True,
            view=lambda: {"write_blocked": None},
        ),
        data=snapshot,
        last_success=None,
        async_set_update_error=Mock(),
        backups=SimpleNamespace(
            create=AsyncMock(return_value={"complete": True, "fingerprint": "b" * 64})
        ),
    )
    coordinator.async_set_updated_data = lambda data: setattr(coordinator, "data", data)
    entry = SimpleNamespace(
        entry_id="synthetic_entry", title="Synthetic device", async_start_reauth=Mock()
    )
    manager = ReinitializeManager(hass, entry, coordinator, verified={"2.0.7.h2"})
    return manager


async def ready(manager):
    await manager.configure(True, True)
    return await manager.prepare("LV", "admin")


async def execute(manager, plan):
    return await manager.execute("LV", plan["confirmation"], "admin", True)


async def test_default_off_and_unverified_policy_cannot_send(operation):
    manager = operation
    with pytest.raises(ReinitializeError, match="disabled"):
        await manager.prepare("LV", "admin")
    manager.verified = frozenset()
    with pytest.raises(ReinitializeError, match="firmware_unverified"):
        await manager.configure(True, True)
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


async def test_verified_intent_precedes_one_post_no_ip_in_journal(operation):
    manager = operation
    plan = await ready(manager)

    async def post(_):
        raw = await manager.hass.async_add_executor_job(
            Path(manager.store.path).read_text
        )
        record = json.loads(raw)["data"]["records"][-1]
        assert record["state"] == "pending"
        assert "192.0.2.15" not in raw
        assert manager.coordinator.client.lock.locked()
        return True

    manager.coordinator.client._refresh_tunnel_once.side_effect = post
    state = await execute(manager, plan)
    assert state["records"][-1]["state"] == "acknowledged"
    assert state["records"][-1]["post_read"] is True
    assert state["blocked"] == "reinit_cooldown"
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once_with("LV")
    with pytest.raises(ReinitializeError, match="cooldown"):
        await execute(manager, plan)


@pytest.mark.parametrize("error", [SessionExpired(), TimeoutError(), UnknownResponse()])
async def test_ambiguous_post_never_replayed_and_requires_reconciliation(
    operation, error
):
    manager = operation
    plan = await ready(manager)
    manager.coordinator.client._refresh_tunnel_once.side_effect = error
    try:
        await execute(manager, plan)
    except ReinitializeError as err:
        assert err.category == "reinit_outcome_unknown"
    row = manager.records[-1]
    assert row["state"] == "unknown"
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()
    with pytest.raises(ReinitializeError, match="outcome_unknown"):
        await manager.prepare("LV", "admin")
    await manager.reconcile(row["id"], True)
    assert row["state"] == "unknown" and row["reconciled"]
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()


async def test_restart_pending_never_replays_and_corrupt_file_is_preserved(operation):
    manager = operation
    plan = await ready(manager)
    await execute(manager, plan)
    manager.records[-1]["state"] = "pending"
    manager.records[-1]["post_read"] = False
    await manager._save()
    restarted = ReinitializeManager(
        manager.hass, manager.entry, manager.coordinator, verified={"2.0.7.h2"}
    )
    await restarted.load()
    assert restarted.records[-1]["state"] == "unknown"
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()
    path = Path(manager.store.path)
    await manager.hass.async_add_executor_job(path.write_text, '{"broken":')
    corrupt = ReinitializeManager(manager.hass, manager.entry, manager.coordinator)
    await corrupt.load()
    assert corrupt.fault and not corrupt.enabled
    assert await manager.hass.async_add_executor_job(path.read_text) == '{"broken":'


async def test_nonce_user_target_and_fresh_membership_fenced(operation):
    manager = operation
    plan = await ready(manager)
    with pytest.raises(ReinitializeError, match="confirmation_required"):
        await manager.execute("LV", plan["confirmation"], "other-admin", True)
    plan = await manager.prepare("LV", "admin")
    manager.coordinator.client._read_under_lock.return_value = replace(
        manager.coordinator.data, tunnels=("US",)
    )
    with pytest.raises(ReinitializeError, match="membership_changed"):
        await execute(manager, plan)
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


async def test_protected_selected_backup_and_full_target(operation):
    manager = operation
    await manager.configure(True, True)
    with pytest.raises(ReinitializeError, match="protected_tunnel"):
        await manager.prepare("US", "admin")
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


async def test_parallel_confirmations_and_reads_cannot_overlap_post(operation):
    manager = operation
    plan = await ready(manager)
    results = await asyncio.gather(
        execute(manager, plan), execute(manager, plan), return_exceptions=True
    )
    assert sum(isinstance(r, ReinitializeError) for r in results) == 1
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()


async def test_cancel_after_dispatch_persists_unknown_without_retry(operation):
    manager = operation
    plan = await ready(manager)
    started = asyncio.Event()

    async def post(_):
        started.set()
        await asyncio.Event().wait()

    manager.coordinator.client._refresh_tunnel_once.side_effect = post
    task = asyncio.create_task(execute(manager, plan))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert manager.records[-1]["state"] == "unknown"
    assert not manager.coordinator.client.lock.locked()
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()


async def test_backup_failure_prevents_any_post(operation):
    manager = operation
    plan = await ready(manager)
    manager.coordinator.backups.create.return_value = {"complete": False}
    with pytest.raises(ReinitializeError, match="backup_required"):
        await execute(manager, plan)
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


@pytest.mark.parametrize("accepted", [True, False])
async def test_unchanged_or_changed_ip_never_infers_success(operation, accepted):
    manager = operation
    plan = await ready(manager)
    manager.coordinator.client._refresh_tunnel_once.return_value = accepted
    state = await execute(manager, plan)
    assert state["records"][-1]["state"] == ("acknowledged" if accepted else "failed")
    assert state["records"][-1]["post_read"]
    # The exact same snapshot/IP is re-read; acceptance comes only from the reply.
    assert manager.coordinator.client._read_under_lock.await_count == 4


async def test_shared_client_lock_excludes_reads_during_post(operation):
    manager = operation
    plan = await ready(manager)
    dispatched, release, read_started = (
        asyncio.Event(),
        asyncio.Event(),
        asyncio.Event(),
    )

    async def post(_):
        dispatched.set()
        await release.wait()
        assert not read_started.is_set()
        return True

    async def read():
        async with manager.coordinator.client.lock:
            read_started.set()

    manager.coordinator.client._refresh_tunnel_once.side_effect = post
    task = asyncio.create_task(execute(manager, plan))
    await dispatched.wait()
    reader = asyncio.create_task(read())
    await asyncio.sleep(0)
    assert not read_started.is_set()
    release.set()
    await asyncio.wait_for(asyncio.gather(task, reader), 2)
    assert read_started.is_set()


async def test_intent_write_failure_prevents_post(operation):
    manager = operation
    plan = await ready(manager)
    manager.store.async_save = AsyncMock(side_effect=OSError("private path"))
    with pytest.raises(ReinitializeError, match="journal_error"):
        await execute(manager, plan)
    assert manager.fault and manager.records[-1]["state"] == "unknown"
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


async def test_terminal_write_failure_recovers_pending_as_unknown(operation):
    manager = operation
    plan = await ready(manager)
    save = manager.store.async_save

    async def fail_terminal(payload):
        if payload["records"][-1]["state"] != "pending":
            raise OSError("private path")
        await save(payload)

    manager.store.async_save = fail_terminal
    with pytest.raises(ReinitializeError, match="journal_error"):
        await execute(manager, plan)
    assert manager.fault
    restarted = ReinitializeManager(manager.hass, manager.entry, manager.coordinator)
    await restarted.load()
    assert restarted.records[-1]["state"] == "unknown"
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()


async def test_cancellation_during_intent_drains_store_without_post(operation):
    manager = operation
    plan = await ready(manager)
    save = manager.store.async_save
    writing, release = asyncio.Event(), asyncio.Event()

    async def delayed(payload):
        if payload["records"][-1]["state"] == "pending":
            writing.set()
            await release.wait()
        await save(payload)

    manager.store.async_save = delayed
    task = asyncio.create_task(execute(manager, plan))
    await writing.wait()
    task.cancel()
    await asyncio.sleep(0)
    assert manager.coordinator.client.lock.locked()
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, 2)
    assert manager.records[-1]["state"] == "unknown"
    assert not manager.coordinator.client.lock.locked()


async def test_cooldown_survives_restart_and_opt_out_preserves_unknown(operation):
    manager = operation
    plan = await ready(manager)
    manager.coordinator.client._refresh_tunnel_once.side_effect = TimeoutError()
    await execute(manager, plan)
    await manager.configure(False, False)
    restarted = ReinitializeManager(
        manager.hass, manager.entry, manager.coordinator, verified={"2.0.7.h2"}
    )
    await restarted.load()
    assert restarted.view("2.0.7.h2")["blocked"] == "reinit_outcome_unknown"
    assert restarted.view("2.0.7.h2")["retry_after"] > 0
    assert not restarted.enabled


@pytest.mark.parametrize(
    "payload,expected",
    [
        ({"success": True}, True),
        ({"success": False, "reason": "synthetic"}, False),
        ({}, None),
        ({"success": 1}, None),
        ("html", None),
        ({"success": True, "error": "synthetic"}, None),
        ({"success": True, "code": 500}, None),
        ({"success": True, "status": "error"}, None),
        ({"success": True, "reason": "rejected"}, None),
        ({"success": False, "reason": {"private": "data"}}, None),
    ],
)
async def test_fixed_api_post_strict_ack_payload(payload, expected):
    from custom_components.deeper_smarttunnel.api import REFRESH_TUNNEL, AtomOSClient

    client = AtomOSClient("http://device.local", "test", "synthetic")
    client._request = AsyncMock(return_value=payload)
    try:
        if expected is None:
            with pytest.raises(UnknownResponse):
                await client._refresh_tunnel_once("LV")
        else:
            assert await client._refresh_tunnel_once("LV") is expected
        client._request.assert_awaited_once_with(
            "POST", REFRESH_TUNNEL, json={"tunnelCode": "LV"}
        )
    finally:
        await client.close()


async def test_api_post_401_does_not_login_or_repeat():
    from custom_components.deeper_smarttunnel.api import AtomOSClient

    client = AtomOSClient("http://device.local", "test", "synthetic")
    client._request = AsyncMock(side_effect=SessionExpired())
    client._login_and_read = AsyncMock()
    try:
        with pytest.raises(SessionExpired):
            await client._refresh_tunnel_once("LV")
        client._request.assert_awaited_once()
        client._login_and_read.assert_not_called()
    finally:
        await client.close()


async def test_actual_timeout_is_bounded_and_single_post(operation, monkeypatch):
    import custom_components.deeper_smarttunnel.reinitialize as module

    manager = operation
    plan = await ready(manager)
    monkeypatch.setattr(module, "POST_TIMEOUT", 0.01)

    async def hang(_):
        await asyncio.Event().wait()

    manager.coordinator.client._refresh_tunnel_once.side_effect = hang
    state = await asyncio.wait_for(execute(manager, plan), 2)
    assert state["records"][-1]["state"] == "unknown"
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()


async def test_expired_confirmation_never_dispatches(operation):
    manager = operation
    plan = await ready(manager)
    manager.ticket = (*manager.ticket[:-1], manager.ticket[-1] - 120)
    with pytest.raises(ReinitializeError, match="confirmation_required"):
        await execute(manager, plan)
    manager.coordinator.client._refresh_tunnel_once.assert_not_called()


async def test_rejected_post_read_auth_uses_reauth_without_repeating_post(operation):
    from custom_components.deeper_smarttunnel.errors import AuthenticationError

    manager = operation
    plan = await ready(manager)
    snapshot = manager.coordinator.data
    manager.coordinator.client._read_under_lock.side_effect = [
        snapshot,
        AuthenticationError(),
    ]
    state = await execute(manager, plan)
    assert state["records"][-1]["state"] == "unknown"
    assert not state["records"][-1]["post_read"]
    manager.entry.async_start_reauth.assert_called_once()
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()


async def test_unavailable_optional_tunnel_read_is_not_verified_post_read(operation):
    manager = operation
    plan = await ready(manager)
    snapshot = manager.coordinator.data
    missing = replace(
        snapshot, tunnel_details=snapshot.tunnel_details.failed("unknown_response")
    )
    manager.coordinator.client._read_under_lock.side_effect = [snapshot, missing]
    state = await execute(manager, plan)
    assert state["records"][-1]["state"] == "unknown"
    assert not state["records"][-1]["post_read"]


async def test_reconciliation_needs_verified_actual_target_metrics(operation):
    manager = operation
    plan = await ready(manager)
    manager.coordinator.client._refresh_tunnel_once.side_effect = TimeoutError()
    await execute(manager, plan)
    row = manager.records[-1]
    snapshot = manager.coordinator.data
    missing = replace(snapshot, tunnel_details=observed((TunnelInfo("US"),)))
    manager.coordinator.client._read_under_lock.return_value = missing
    with pytest.raises(ReinitializeError, match="observation_unavailable"):
        await manager.reconcile(row["id"], True)
    assert not row["reconciled"]
    manager.coordinator.client._refresh_tunnel_once.assert_awaited_once()

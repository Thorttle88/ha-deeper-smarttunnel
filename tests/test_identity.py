"""Synthetic optional identity, alias isolation and durable fail-closed binding."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from ha_test_helpers import MockConfigEntry
from homeassistant.helpers.storage import Store

from custom_components.deeper_smarttunnel.api import (
    DEVICE_ID,
    HARDWARE_ID,
    AtomOSClient,
)
from custom_components.deeper_smarttunnel.const import DOMAIN
from custom_components.deeper_smarttunnel.errors import (
    DeviceUnavailable,
    UnknownResponse,
)
from custom_components.deeper_smarttunnel.identity import (
    FIELD,
    Identity,
    Registry,
    identity_digest,
)


@pytest.fixture
def hass_storage():
    yield {}


@pytest.fixture(autouse=True)
def private_directory(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)


def digest(value="synthetic-A"):
    return identity_digest(
        {"deviceId": value}, {"deviceId": value, "SN": "not-used", "cpuCount": 4}
    )


def entry(hass, name="one", data=None):
    e = MockConfigEntry(domain=DOMAIN, entry_id=name, data=data or {})
    e.add_to_hass(hass)
    return e


def client(value):
    return SimpleNamespace(identify=AsyncMock(return_value=value))


@pytest.mark.parametrize(
    "first,second",
    [
        ({}, {}),
        ({"deviceId": None}, {"deviceId": None}),
        ({"deviceId": True}, {"deviceId": True}),
        ({"deviceId": ""}, {"deviceId": ""}),
        ({"deviceId": "x" * 257}, {"deviceId": "x" * 257}),
        ({"deviceId": "A"}, {"deviceId": "a"}),
        ({"deviceId": " A"}, {"deviceId": " A"}),
        ({"deviceId": "x\n"}, {"deviceId": "x\n"}),
        ({"deviceId": "A", "error": "private-rejected"}, {"deviceId": "A"}),
        ([], []),
    ],
)
def test_malformed_missing_disagree_no_raw_in_error(first, second):
    from custom_components.deeper_smarttunnel.errors import ApiError

    with pytest.raises(ApiError) as caught:
        identity_digest(first, second)
    assert "private-rejected" not in str(caught.value)


def test_opaque_case_sensitive_no_sn_or_url_fallback():
    assert digest() != digest("synthetic-a")
    assert len(digest()) == 64
    with pytest.raises(UnknownResponse):
        identity_digest({"SN": "only-serial"}, {"SN": "only-serial"})


async def test_two_fixed_gets_no_post_raw_id_not_returned():
    c = AtomOSClient("http://identity.local", "admin", "synthetic")
    c._request = AsyncMock(return_value={"deviceId": "synthetic-A"})
    try:
        assert await c.identify() == digest()
        assert [call.args for call in c._request.call_args_list] == [
            ("GET", DEVICE_ID),
            ("GET", HARDWARE_ID),
        ]
    finally:
        await c.close()


async def test_aliases_serialized_both_block_even_unload_restart(hass):
    one, two = entry(hass, "one"), entry(hass, "two")
    a, b = Identity(hass, one, client(digest())), Identity(hass, two, client(digest()))
    await asyncio.gather(a.refresh(), b.refresh())
    assert a.view()["status"] == b.view()["status"] == "duplicate"
    await b.close()
    assert a.view()["status"] == "duplicate"
    hass.data[DOMAIN].pop("identity_registry")
    restarted = Identity(hass, one, client(digest()))
    await restarted.refresh()
    assert restarted.view()["status"] == "duplicate"
    assert "digest" not in json.dumps(restarted.view())
    assert "synthetic-A" not in json.dumps(restarted.view())


async def test_drift_latches_binding_and_journal_unchanged(hass):
    one = entry(hass)
    a = Identity(hass, one, client(digest()))
    await a.refresh()
    store = Store(hass, 1, f"{DOMAIN}.{one.entry_id}.reinitialize", private=True)
    payload = {"enabled": True, "records": [{"state": "unknown", "started": 123}]}
    await store.async_save(payload)
    a.client.identify.return_value = digest("replacement")
    await a.refresh()
    assert a.view()["status"] == "identity_changed"
    a.client.identify.return_value = digest()
    await a.refresh()
    assert a.view()["status"] == "identity_changed"
    assert await store.async_load() == payload
    assert a.registry.bindings[one.entry_id]["digest"] == digest()


async def test_unknown_and_failed_observation_preserve_last_success(hass):
    a = Identity(hass, entry(hass), client(digest()))
    await a.refresh()
    last = a.last_success
    assert a.view()["write_blocked"] == "identity_one_controller_unverified"
    a.client.identify.side_effect = DeviceUnavailable()
    await a.refresh()
    assert a.view()["stale"] and a.last_success == last
    assert a.view()["status"] == "unavailable"


async def test_legacy_nonempty_or_corrupt_journal_never_associated(hass):
    one = entry(hass)
    store = Store(hass, 1, f"{DOMAIN}.{one.entry_id}.reinitialize", private=True)
    payload = {"enabled": True, "records": [{"state": "pending", "started": 123}]}
    await store.async_save(payload)
    a = Identity(hass, one, client(digest()))
    await a.refresh()
    assert a.view()["status"] == "legacy_unbound"
    assert await store.async_load() == payload
    assert not a.journal_bound()


async def test_registry_corruption_and_write_failure_preserve_read_only(hass):
    from pathlib import Path

    reg = Registry(hass)
    await reg.store.async_save({"unexpected": "private"})
    raw = Path(reg.store.path).read_bytes()
    a = Identity(hass, entry(hass), client(digest()))
    await a.refresh()
    assert a.view()["status"] == "storage_error"
    assert Path(reg.store.path).read_bytes() == raw


async def test_flow_reservation_duplicate_and_reconfigure_drift(hass):
    one = entry(hass, "one", {FIELD: digest()})
    reg = Registry(hass)
    assert await reg.check_flow(None, digest(), "flow") == "duplicate"
    assert (
        await reg.check_flow(one, digest("replacement"), "flow") == "identity_changed"
    )
    assert await reg.check_flow(one, digest(), "flow") == "verified"
    assert await reg.check_flow(None, None, "flow") == "unknown"


async def test_distinct_devices_no_alias_and_private_storage(hass):
    a = Identity(hass, entry(hass, "one"), client(digest()))
    b = Identity(hass, entry(hass, "two"), client(digest("synthetic-B")))
    await asyncio.gather(a.refresh(), b.refresh())
    assert a.view()["status"] == b.view()["status"] == "verified"
    stored = await a.registry.store.async_load()
    assert "synthetic-A" not in json.dumps(stored)
    assert "SN" not in json.dumps(stored)


async def test_concurrent_config_flows_only_one_alias_created(hass):
    from unittest.mock import patch

    from test_ha import DATA, mock_client

    c = mock_client()
    c.identify.return_value = digest()
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=c,
        ),
        patch(
            "custom_components.deeper_smarttunnel.async_setup_entry", return_value=True
        ),
    ):
        results = await asyncio.gather(
            *[
                hass.config_entries.flow.async_init(
                    DOMAIN, context={"source": "user"}, data={**DATA, "url": url}
                )
                for url in ("http://first.local", "http://second.local")
            ]
        )
        assert sorted(r["type"] for r in results) == ["create_entry", "form"]
        blocked = next(r for r in results if r["type"] == "form")
        assert blocked["errors"]["base"] == "identity_duplicate"
        await hass.async_block_till_done()


@pytest.mark.parametrize("alias", ["http://alias.local", "http://34.34.34.34"])
async def test_reconfigure_verified_alias_preserves_unique_id_and_binding(hass, alias):
    from unittest.mock import patch

    from test_ha import DATA, mock_client

    one = entry(hass, "one", {**DATA, FIELD: digest()})
    hass.config_entries.async_update_entry(one, unique_id=DATA["url"])
    c = mock_client()
    c.identify.return_value = digest()
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=c,
        ),
        patch.object(hass.config_entries, "async_reload", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": one.entry_id},
            data={**DATA, "url": alias},
        )
        assert (
            result["type"] == "abort" and result["reason"] == "reconfigure_successful"
        )
        assert one.unique_id == DATA["url"] and one.data["url"] == alias
        assert one.data[FIELD] == digest()


async def test_registry_write_error_blocks_without_hiding_io_failure(hass):
    from unittest.mock import patch

    a = Identity(hass, entry(hass), client(digest()))
    with patch.object(
        a.registry.store, "async_save", side_effect=OSError("private-path")
    ):
        await a.refresh()
    assert a.view()["status"] == "storage_error"
    assert "private-path" not in json.dumps(a.view())


async def test_cancelled_binding_save_drains_and_quarantines(hass):
    from unittest.mock import patch

    a = Identity(hass, entry(hass), client(digest()))
    started, release = asyncio.Event(), asyncio.Event()
    save = a.registry.store.async_save

    async def delayed(payload):
        started.set()
        await release.wait()
        await save(payload)

    with patch.object(a.registry.store, "async_save", side_effect=delayed):
        task = asyncio.create_task(a.refresh())
        await started.wait()
        task.cancel()
        await asyncio.sleep(0)
        assert a.registry.lock.locked()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert a.registry.fault and not a.registry.lock.locked()
    assert await a.registry.store.async_load() is not None


async def test_identity_session_retry_bounded_and_failed_retry_latched():
    from custom_components.deeper_smarttunnel.errors import (
        AuthenticationError,
        SessionExpired,
    )

    c = AtomOSClient("http://identity.local", "admin", "synthetic")
    c._request = AsyncMock(
        side_effect=[
            SessionExpired(),
            {"deviceId": "synthetic-A"},
            {"deviceId": "synthetic-A"},
        ]
    )
    c._login_and_read = AsyncMock()
    try:
        assert await c.identify() == digest()
        assert c.recoveries == 1
        c._request.side_effect = [SessionExpired(), SessionExpired()]
        with pytest.raises(SessionExpired):
            await c.identify()
        count = c._login_and_read.await_count
        with pytest.raises(AuthenticationError):
            await c.identify()
        assert c._login_and_read.await_count == count == 2
    finally:
        await c.close()


async def test_corrupt_legacy_json_preserved_without_auto_binding(hass):
    from pathlib import Path

    one = entry(hass)
    store = Store(hass, 1, f"{DOMAIN}.{one.entry_id}.reinitialize", private=True)
    path = Path(store.path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"{invalid")
    a = Identity(hass, one, client(digest()))
    await a.refresh()
    assert a.view()["status"] == "legacy_unbound"
    assert path.read_bytes() == b"{invalid"


async def test_unbound_pending_journal_bytes_preserved_by_manager(hass):
    from pathlib import Path

    from custom_components.deeper_smarttunnel.reinitialize import ReinitializeManager

    one = entry(hass)
    store = Store(hass, 1, f"{DOMAIN}.{one.entry_id}.reinitialize", private=True)
    payload = {
        "enabled": True,
        "records": [
            {
                "id": "a" * 32,
                "tunnel": "US",
                "started": 123,
                "state": "pending",
                "reconciled": False,
                "post_read": False,
                "backup": "b" * 64,
            }
        ],
    }
    await store.async_save(payload)
    raw = Path(store.path).read_bytes()
    a = Identity(hass, one, client(digest()))
    await a.refresh()
    coordinator = SimpleNamespace(identity=a)
    manager = ReinitializeManager(hass, one, coordinator, verified={"2.0.7.h2"})
    await manager.load()
    assert not manager.fault
    assert manager.records[0]["state"] == "pending"
    assert manager.view("2.0.7.h2")["blocked"] == "reinit_identity_legacy_unbound"
    assert Path(store.path).read_bytes() == raw


async def test_stale_and_closed_identity_always_block(hass):
    from datetime import timedelta

    a = Identity(hass, entry(hass), client(digest()))
    await a.refresh()
    a.last_success -= timedelta(minutes=11)
    assert a.view()["write_blocked"] == "identity_stale"
    await a.close()
    calls = a.client.identify.await_count
    await a.refresh()
    assert a.client.identify.await_count == calls
    assert a.view()["write_blocked"] == "identity_closed"


async def test_reconfigure_replacement_never_adopted(hass):
    from unittest.mock import patch

    from test_ha import DATA, mock_client

    one = entry(hass, "one", {**DATA, FIELD: digest()})
    hass.config_entries.async_update_entry(one, unique_id=DATA["url"])
    c = mock_client()
    c.identify.return_value = digest("replacement")
    with patch(
        "custom_components.deeper_smarttunnel.config_flow.AtomOSClient", return_value=c
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": one.entry_id},
            data={**DATA, "url": "http://alias.local"},
        )
    assert result["errors"]["base"] == "identity_changed"
    assert one.data[FIELD] == digest() and one.data["url"] == DATA["url"]


async def test_optional_identity_failure_does_not_break_five_sensors(hass):
    from unittest.mock import patch

    from test_ha import DATA, mock_client

    one = entry(hass, "one", DATA)
    c = mock_client()
    c.identify.side_effect = DeviceUnavailable()
    with patch("custom_components.deeper_smarttunnel.AtomOSClient", return_value=c):
        assert await hass.config_entries.async_setup(one.entry_id)
        await hass.async_block_till_done()
        assert one.runtime_data.last_update_success
        assert one.runtime_data.identity.view()["status"] == "unavailable"
        assert len(hass.states.async_all("sensor")) == 5
        assert await hass.config_entries.async_unload(one.entry_id)


async def test_replacement_claim_quarantines_other_physical_alias(hass):
    a = Identity(hass, entry(hass, "one"), client(digest()))
    b = Identity(hass, entry(hass, "two"), client(digest("synthetic-B")))
    await asyncio.gather(a.refresh(), b.refresh())
    a.client.identify.return_value = digest("synthetic-B")
    await a.refresh()
    assert a.view()["status"] == "identity_changed"
    assert b.view()["status"] == "duplicate"
    a.client.identify.return_value = digest()
    await a.refresh()
    assert b.view()["status"] == "duplicate"


def test_authentication_markers_or_unknown_fields_cannot_attest_identity():
    with pytest.raises(UnknownResponse):
        identity_digest(
            {"deviceId": "synthetic-A", "notAuthenticated": True},
            {"deviceId": "synthetic-A"},
        )
    with pytest.raises(UnknownResponse):
        identity_digest(
            {"deviceId": "synthetic-A"},
            {"deviceId": "synthetic-A", "unknownMetadata": "unverified"},
        )


@pytest.mark.parametrize(
    "legacy",
    [
        {"records": []},
        {"enabled": 1, "records": []},
        {"enabled": False, "records": [], "extra": True},
    ],
)
async def test_only_valid_known_empty_legacy_can_bind(hass, legacy):
    one = entry(hass)
    store = Store(hass, 1, f"{DOMAIN}.{one.entry_id}.reinitialize", private=True)
    await store.async_save(legacy)
    a = Identity(hass, one, client(digest()))
    await a.refresh()
    assert a.view()["status"] == "legacy_unbound"
    assert await store.async_load() == legacy


@pytest.mark.parametrize(
    "claims,quarantine",
    [([digest(), digest("other")], None), ([digest()], "identity_changed")],
)
async def test_inconsistent_binding_state_fail_closed(hass, claims, quarantine):
    reg = Registry(hass)
    await reg.store.async_save(
        {
            "bindings": {
                "one": {"digest": digest(), "claims": claims, "quarantine": quarantine}
            }
        }
    )
    a = Identity(hass, entry(hass), client(digest()))
    await a.refresh()
    assert a.view()["status"] == "storage_error"


def test_malformed_unicode_identifier_is_safe_optional_api_error():
    with pytest.raises(UnknownResponse):
        identity_digest({"deviceId": "\ud800"}, {"deviceId": "\ud800"})


@pytest.mark.parametrize("source", ["reauth", "reconfigure"])
@pytest.mark.parametrize(
    "quarantine", ["duplicate", "identity_changed", "legacy_unbound"]
)
async def test_quarantined_entry_can_recover_credentials_at_same_origin(
    hass, source, quarantine
):
    from unittest.mock import patch

    from test_ha import DATA, mock_client

    from custom_components.deeper_smarttunnel.identity import registry

    one = entry(hass, "one", {**DATA, FIELD: digest()})
    hass.config_entries.async_update_entry(one, unique_id=DATA["url"])
    reg = registry(hass)
    await reg.observe(one, digest())
    if quarantine == "duplicate":
        other = entry(hass, "two", {**DATA, FIELD: digest()})
        await reg.observe(other, digest())
    elif quarantine == "identity_changed":
        await reg.observe(one, digest("replacement"))
    else:
        reg.bindings[one.entry_id]["quarantine"] = quarantine
        await reg._save()
    stored = await reg.store.async_load()
    c = mock_client()
    c.identify.return_value = digest()
    context = {"source": source, "entry_id": one.entry_id}
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=c,
        ),
        patch.object(hass.config_entries, "async_reload", return_value=True),
    ):
        if source == "reauth":
            flow = await hass.config_entries.flow.async_init(
                DOMAIN, context=context, data=one.data
            )
            result = await hass.config_entries.flow.async_configure(
                flow["flow_id"], {**DATA, "password": "synthetic-new"}
            )
        else:
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context=context, data={**DATA, "password": "synthetic-new"}
            )
    assert result["type"] == "abort"
    assert result["reason"] in {"reauth_successful", "reconfigure_successful"}
    assert one.data[FIELD] == digest() and one.unique_id == DATA["url"]
    assert one.data["password"] == "synthetic-new"
    assert await reg.store.async_load() == stored
    assert reg.status(one.entry_id, digest()) == quarantine


@pytest.mark.parametrize("bound", [True, False])
async def test_legacy_entry_alias_requires_previously_observed_binding(hass, bound):
    from unittest.mock import patch

    from test_ha import DATA, mock_client

    from custom_components.deeper_smarttunnel.identity import registry

    one = entry(hass, "one", DATA)
    hass.config_entries.async_update_entry(one, unique_id=DATA["url"])
    reg = registry(hass)
    if bound:
        await reg.observe(one, digest())
    c = mock_client()
    c.identify.return_value = digest()
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=c,
        ),
        patch.object(hass.config_entries, "async_reload", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "reconfigure", "entry_id": one.entry_id},
            data={**DATA, "url": "http://alias.local"},
        )
    if bound:
        assert result["reason"] == "reconfigure_successful"
        assert one.data[FIELD] == digest() and one.data["url"] == "http://alias.local"
    else:
        assert result["errors"]["base"] == "identity_unknown"
        assert one.data == DATA
    assert one.unique_id == DATA["url"]

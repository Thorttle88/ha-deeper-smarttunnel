"""One recovery per operation, no lock recursion or concurrent login storms."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from custom_components.deeper_smarttunnel.api import LOGIN, TUNNELS, AtomOSClient
from custom_components.deeper_smarttunnel.errors import (
    AuthenticationError,
    DeviceUnavailable,
    SessionExpired,
)


async def test_successful_session_recovery():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(
        side_effect=[SessionExpired(), {"success": True}, {"list": [], "total": 0}, []]
    )
    try:
        snapshot = await asyncio.wait_for(client.read(), 1)
        assert snapshot.routes == ()
        assert [c.args[0] for c in client._request.call_args_list] == [
            "GET",
            "POST",
            "GET",
            "GET",
        ]
        assert client.recoveries == 1
        assert client.last_auth_event == "session_expired"
        assert client.last_error is None
    finally:
        await client.close()


@pytest.mark.parametrize("rejection", [AuthenticationError(), SessionExpired()])
async def test_recovery_rejection_latched_for_concurrent_requests(rejection):
    client = AtomOSClient("http://device.local", "a", "bad-synthetic")
    client._request = AsyncMock(side_effect=[SessionExpired(), rejection])
    try:
        results = await asyncio.wait_for(
            asyncio.gather(*(client.read() for _ in range(5)), return_exceptions=True),
            1,
        )
        assert all(isinstance(r, AuthenticationError) for r in results)
        assert sum(c.args[0] == "POST" for c in client._request.call_args_list) == 1
        assert client.diagnostics()["reauth_required"]
        assert not client.lock.locked()
    finally:
        await client.close()


async def test_successful_concurrent_reads_login_once():
    client = AtomOSClient("http://device.local", "a", "b")
    expired = True
    posts = 0

    async def request(method, path, **kwargs):
        nonlocal expired, posts
        await asyncio.sleep(0)
        if path == LOGIN:
            posts += 1
            expired = False
            return {"success": True}
        if expired:
            raise SessionExpired()
        return [] if path == TUNNELS else {"list": [], "total": 0}

    client._request = AsyncMock(side_effect=request)
    try:
        results = await asyncio.wait_for(
            asyncio.gather(*(client.read() for _ in range(6))), 1
        )
        assert len(results) == 6
        assert posts == 1
        assert not client.lock.locked()
    finally:
        await client.close()


async def test_session_expires_again_after_login_no_loop():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(
        side_effect=[SessionExpired(), {"success": True}, SessionExpired()]
    )
    try:
        with pytest.raises(SessionExpired):
            await asyncio.wait_for(client.read(), 1)
        assert client._request.call_count == 3
        assert client._reauth_required
    finally:
        await client.close()


async def test_recovery_connection_failure_not_blindly_retried():
    client = AtomOSClient("http://device.local", "a", "b")
    client._request = AsyncMock(side_effect=[SessionExpired(), DeviceUnavailable()])
    try:
        with pytest.raises(DeviceUnavailable):
            await client.read()
        assert client._request.call_count == 2
        assert not client._reauth_required
    finally:
        await client.close()


async def test_cancel_read_releases_operation_lock():
    client = AtomOSClient("http://device.local", "a", "b")
    started = asyncio.Event()

    async def blocked(*args, **kwargs):
        started.set()
        await asyncio.Event().wait()

    client._request = blocked
    task = asyncio.create_task(client.read())
    try:
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not client.lock.locked()
    finally:
        await client.close()

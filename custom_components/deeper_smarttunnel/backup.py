"""Versioned per-entry local inventory storage, without credentials."""

import asyncio
from dataclasses import asdict
from uuid import uuid4

from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .planning import fingerprint


async def save_backup(hass, entry_id, snapshot):
    """Save and read back a complete snapshot before reporting success."""
    from homeassistant.core import CoreState

    if hass.state in {CoreState.stopping, CoreState.final_write, CoreState.stopped}:
        raise ValueError("Backup unavailable during shutdown")
    store = Store(hass, 1, f"{DOMAIN}.{entry_id}.backup", private=True)
    payload = {
        "format": 1,
        "operation_id": uuid4().hex,
        "fingerprint": fingerprint(snapshot.routes),
        "routes": [asdict(r) for r in snapshot.routes],
        "tunnels": list(snapshot.tunnels),
    }
    await store.async_save(payload)
    if hass.state in {CoreState.stopping, CoreState.final_write, CoreState.stopped}:
        raise ValueError("Backup unavailable during shutdown")
    # Use a fresh Store to verify persisted data rather than an in-memory cache.
    persisted = await Store(
        hass, 1, f"{DOMAIN}.{entry_id}.backup", private=True
    ).async_load()
    if persisted != payload:
        raise ValueError("Backup verification failed")
    return {"fingerprint": payload["fingerprint"], "domains": len(snapshot.routes)}


class BackupManager:
    """One manager per loaded device: serialize read, persist and verification."""

    def __init__(self, hass, entry_id):
        self.hass = hass
        self.entry_id = entry_id
        self.lock = asyncio.Lock()
        self.closed = False

    async def create(self, client):
        # Lock order: backup lock -> client's operation lock; never the reverse.
        async with self.lock:
            if self.closed:
                raise ValueError("Backup manager closed")
            snapshot = await client.read()
            task = asyncio.create_task(save_backup(self.hass, self.entry_id, snapshot))
            try:
                return await asyncio.shield(task)
            except asyncio.CancelledError:
                # HA storage uses executor I/O: cancellation does not stop that
                # disk write. Keep ownership until persistence has fully drained.
                while not task.done():
                    try:
                        await asyncio.shield(task)
                    except asyncio.CancelledError:
                        continue
                    except Exception:
                        break
                if not task.cancelled():
                    task.exception()  # Retrieve an error, never report success.
                raise

    async def close(self):
        """Drain persistence before reload can create another manager."""
        async with self.lock:
            self.closed = True

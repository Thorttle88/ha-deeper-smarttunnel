"""Versioned per-entry local inventory storage, without credentials."""

from dataclasses import asdict

from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .planning import fingerprint


async def save_backup(hass, entry_id, snapshot):
    """Save and read back a complete snapshot before reporting success."""
    store = Store(hass, 1, f"{DOMAIN}.{entry_id}.backup", private=True)
    payload = {
        "format": 1,
        "fingerprint": fingerprint(snapshot.routes),
        "routes": [asdict(r) for r in snapshot.routes],
        "tunnels": list(snapshot.tunnels),
    }
    await store.async_save(payload)
    # Use a fresh Store to verify persisted data rather than an in-memory cache.
    persisted = await Store(
        hass, 1, f"{DOMAIN}.{entry_id}.backup", private=True
    ).async_load()
    if persisted != payload:
        raise ValueError("Backup verification failed")
    return {"fingerprint": payload["fingerprint"], "domains": len(snapshot.routes)}

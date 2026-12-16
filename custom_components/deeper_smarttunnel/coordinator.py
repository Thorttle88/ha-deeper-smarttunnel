"""Home Assistant inventory polling and per-entry backup and operation ownership."""

import logging
from datetime import timedelta

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ApiError, AuthenticationError
from .backup import BackupManager
from .const import DOMAIN
from .identity import Identity
from .query import AuditManager
from .reinitialize import ReinitializeManager


class InventoryCoordinator(DataUpdateCoordinator):
    """Consume the verified login snapshot exactly once during first refresh."""

    def __init__(self, hass, entry, client):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=5),
        )
        self.client = client
        self.backups = BackupManager(hass, entry.entry_id)
        self._initial_snapshot = None
        self.last_success = None
        self.identity = Identity(hass, entry, client)
        self.audit = AuditManager(hass, entry, self)
        self.reinitialize = ReinitializeManager(hass, entry, self)

    async def _fetch(self, *, initial=False):
        try:
            snapshot = await (self.client.login() if initial else self.client.read())
            await self.identity.refresh()
            self.last_success = dt_util.utcnow()
            return snapshot
        except AuthenticationError as err:
            self.identity.available = False
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key=err.category,
            ) from None
        except ApiError as err:
            self.identity.available = False
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key=err.category,
            ) from None

    async def _async_setup(self):
        self._initial_snapshot = await self._fetch(initial=True)
        await self.reinitialize.load()

    async def _async_update_data(self):
        if self._initial_snapshot is not None:
            snapshot, self._initial_snapshot = self._initial_snapshot, None
            return snapshot
        return await self._fetch()

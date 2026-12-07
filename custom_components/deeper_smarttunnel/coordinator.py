"""Home Assistant inventory polling."""

from datetime import timedelta

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ApiError, AuthenticationError
from .const import DOMAIN


class InventoryCoordinator(DataUpdateCoordinator):
    """Publish only fully verified snapshots."""

    def __init__(self, hass, entry, client):
        import logging

        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=5),
        )
        self.client = client

    async def _async_update_data(self):
        try:
            return await self.client.read()
        except AuthenticationError:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="auth_required"
            ) from None
        except ApiError:
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="unavailable"
            ) from None

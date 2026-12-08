"""Inventory counts; full domain lists never enter Recorder."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .inventory import Category


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        InventorySensor(entry, key)
        for key in ("domains", "tunnels", "direct_domain", "smart_ip", "direct_ip")
    )


class InventorySensor(CoordinatorEntity, SensorEntity):
    """Stable per-entry count with coordinator availability."""

    _attr_has_entity_name = True

    def __init__(self, entry, key):
        super().__init__(entry.runtime_data)
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Deeper SmartTunnel",
        )

    @property
    def available(self):
        if not super().available:
            return False
        return (
            self.key in {"domains", "tunnels"}
            or self.coordinator.data.section(Category(self.key)).status == "available"
        )

    @property
    def native_value(self):
        data = self.coordinator.data
        if self.key not in {"domains", "tunnels"}:
            section = data.section(Category(self.key))
            return len(section.records) if section.status == "available" else None
        return len(data.routes if self.key == "domains" else data.tunnels)

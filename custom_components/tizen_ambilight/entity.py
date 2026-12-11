"""Base entity class for TizenAmbilight."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import format_base_url
from .const import DEFAULT_PORT, DOMAIN
from .coordinator import TizenAmbilightCoordinator


class TizenAmbilightEntity(CoordinatorEntity[TizenAmbilightCoordinator]):
    """Base entity linked to the TizenAmbilight TV device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: TizenAmbilightCoordinator, key: str) -> None:
        """Initialize base entity metadata."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_translation_key = key

    @property
    def device_info(self) -> DeviceInfo:
        """Return device metadata with a stable identifier across IP/port changes."""
        entry = self.coordinator.config_entry
        host = str(entry.data.get(CONF_HOST, ""))
        port = int(entry.data.get(CONF_PORT, DEFAULT_PORT))
        status = self.coordinator.data.status if self.coordinator.data else {}

        model = str(status.get("model") or "").strip() or "Samsung Tizen TV"
        sw_version = str(status.get("version") or "").strip() or None

        return DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Samsung / TizenAmbilight",
            model=model,
            name=entry.title,
            sw_version=sw_version,
            configuration_url=f"{format_base_url(host, port)}/api/status" if host else None,
        )

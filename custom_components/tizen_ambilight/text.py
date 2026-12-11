"""Text platform for TizenAmbilight."""

from __future__ import annotations

import ipaddress

from homeassistant.components.text import TextEntity, TextEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import TizenAmbilightConfigEntry, TizenAmbilightCoordinator
from .entity import TizenAmbilightEntity

IPV4_OR_EMPTY_PATTERN = (
    r"^\s*(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}"
    r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\s*$|^\s*$"
)

WLED_IP_DESCRIPTION = TextEntityDescription(
    key="wled_ip",
    translation_key="wled_ip",
    pattern=IPV4_OR_EMPTY_PATTERN,
    native_min=0,
    native_max=64,
    entity_category=EntityCategory.CONFIG,
    entity_registry_enabled_default=True,
    icon="mdi:ip-network",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TizenAmbilight text entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities([TizenAmbilightWledIpText(coordinator)])


class TizenAmbilightWledIpText(TizenAmbilightEntity, TextEntity):
    """Text entity for configuring the target WLED controller IPv4 address."""

    entity_description = WLED_IP_DESCRIPTION

    def __init__(self, coordinator: TizenAmbilightCoordinator) -> None:
        """Initialize the WLED IP text entity."""
        super().__init__(coordinator, WLED_IP_DESCRIPTION.key)

    @property
    def native_value(self) -> str | None:
        """Return the configured WLED IP address."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.config.get("wledIp")
        if val is None:
            return None
        return str(val)

    async def async_set_value(self, value: str) -> None:
        """Validate, trim, and send the WLED IP address to the TV."""
        cleaned = value.strip()
        if cleaned:
            try:
                ipaddress.IPv4Address(cleaned)
            except ValueError as err:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="invalid_ipv4",
                    translation_placeholders={"value": value},
                ) from err

        await self.coordinator.async_apply_config({"wledIp": cleaned})

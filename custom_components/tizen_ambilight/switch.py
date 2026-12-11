"""Switch platform for TizenAmbilight."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import TizenAmbilightConfigEntry, TizenAmbilightCoordinator
from .entity import TizenAmbilightEntity


@dataclass(frozen=True, kw_only=True)
class TizenAmbilightSwitchDescription(SwitchEntityDescription):
    """Describe a TizenAmbilight switch entity."""

    api_key: str
    is_int_bool: bool = False
    turn_on_action: str | None = None
    turn_off_action: str | None = None


SWITCH_DESCRIPTIONS: tuple[TizenAmbilightSwitchDescription, ...] = (
    TizenAmbilightSwitchDescription(
        key="output_enabled",
        translation_key="output_enabled",
        api_key="outputEnabled",
        icon="mdi:led-strip-variant",
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="test_pattern",
        translation_key="test_pattern",
        api_key="testPattern",
        turn_on_action="test_on",
        turn_off_action="test_off",
        icon="mdi:palette",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="paused",
        translation_key="paused",
        api_key="paused",
        turn_on_action="pause",
        turn_off_action="run",
        icon="mdi:pause-circle-outline",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="bars",
        translation_key="bars",
        api_key="bars",
        is_int_bool=True,
        icon="mdi:crop-free",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="bar_rows",
        translation_key="bar_rows",
        api_key="barRows",
        is_int_bool=True,
        icon="mdi:arrow-expand-vertical",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="edge_top",
        translation_key="edge_top",
        api_key="edgeTop",
        icon="mdi:border-top",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="edge_right",
        translation_key="edge_right",
        api_key="edgeRight",
        icon="mdi:border-right",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="edge_bottom",
        translation_key="edge_bottom",
        api_key="edgeBottom",
        icon="mdi:border-bottom",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="edge_left",
        translation_key="edge_left",
        api_key="edgeLeft",
        icon="mdi:border-left",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="adaptive_gamma",
        translation_key="adaptive_gamma",
        api_key="adaptiveGamma",
        is_int_bool=True,
        icon="mdi:brightness-auto",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
    ),
    TizenAmbilightSwitchDescription(
        key="hdr_linear",
        translation_key="hdr_linear",
        api_key="hdrLinear",
        icon="mdi:hdr",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
    TizenAmbilightSwitchDescription(
        key="gamut",
        translation_key="gamut",
        api_key="gamut",
        icon="mdi:palette-advanced",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TizenAmbilight switch entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        TizenAmbilightSwitch(coordinator, description) for description in SWITCH_DESCRIPTIONS
    )


class TizenAmbilightSwitch(TizenAmbilightEntity, SwitchEntity):
    """Representation of a TizenAmbilight switch setting."""

    entity_description: TizenAmbilightSwitchDescription

    def __init__(
        self,
        coordinator: TizenAmbilightCoordinator,
        description: TizenAmbilightSwitchDescription,
    ) -> None:
        """Initialize the switch entity."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return True if the switch is on."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.config.get(self.entity_description.api_key)
        if val is None:
            return None
        return bool(val)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        desc = self.entity_description
        if desc.turn_on_action is not None:
            await self.coordinator.async_send_action(desc.turn_on_action)
            return
        payload_val: int | bool = 1 if desc.is_int_bool else True
        await self.coordinator.async_apply_config({desc.api_key: payload_val})

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        desc = self.entity_description
        if desc.turn_off_action is not None:
            await self.coordinator.async_send_action(desc.turn_off_action)
            return
        payload_val: int | bool = 0 if desc.is_int_bool else False
        await self.coordinator.async_apply_config({desc.api_key: payload_val})

"""Select platform for TizenAmbilight."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CAPTURE_BACKEND_OPTIONS,
    HDR_MODE_TO_OPTION,
    MAP_REVERSE_TO_OPTION,
    OPTION_TO_HDR_MODE,
    OPTION_TO_MAP_REVERSE,
    OPTION_TO_SIGNAL_RANGE,
    SIGNAL_RANGE_TO_OPTION,
)
from .coordinator import TizenAmbilightConfigEntry, TizenAmbilightCoordinator
from .entity import TizenAmbilightEntity


@dataclass(frozen=True, kw_only=True)
class TizenAmbilightSelectDescription(SelectEntityDescription):
    """Describe a TizenAmbilight select entity."""

    api_key: str
    to_option: Callable[[Any], str | None]
    from_option: Callable[[str], int | str]


SELECT_DESCRIPTIONS: tuple[TizenAmbilightSelectDescription, ...] = (
    TizenAmbilightSelectDescription(
        key="map_reverse",
        translation_key="map_reverse",
        api_key="mapReverse",
        options=list(OPTION_TO_MAP_REVERSE),
        to_option=lambda val: MAP_REVERSE_TO_OPTION.get(int(bool(val))),
        from_option=lambda opt: OPTION_TO_MAP_REVERSE[opt],
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
        icon="mdi:swap-horizontal",
    ),
    TizenAmbilightSelectDescription(
        key="hdr_mode",
        translation_key="hdr_mode",
        api_key="hdr",
        options=list(OPTION_TO_HDR_MODE),
        to_option=lambda val: HDR_MODE_TO_OPTION.get(int(val)),
        from_option=lambda opt: OPTION_TO_HDR_MODE[opt],
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
        icon="mdi:hdr",
    ),
    TizenAmbilightSelectDescription(
        key="signal_range",
        translation_key="signal_range",
        api_key="range",
        options=list(OPTION_TO_SIGNAL_RANGE),
        to_option=lambda val: SIGNAL_RANGE_TO_OPTION.get(int(val)),
        from_option=lambda opt: OPTION_TO_SIGNAL_RANGE[opt],
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
        icon="mdi:contrast",
    ),
    TizenAmbilightSelectDescription(
        key="capture_backend",
        translation_key="capture_backend",
        api_key="captureBackend",
        options=list(CAPTURE_BACKEND_OPTIONS),
        to_option=lambda val: str(val) if str(val) in CAPTURE_BACKEND_OPTIONS else None,
        from_option=lambda opt: opt,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        icon="mdi:video-input-component",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TizenAmbilight select entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        TizenAmbilightSelect(coordinator, description) for description in SELECT_DESCRIPTIONS
    )


class TizenAmbilightSelect(TizenAmbilightEntity, SelectEntity):
    """Representation of a TizenAmbilight select setting."""

    entity_description: TizenAmbilightSelectDescription

    def __init__(
        self,
        coordinator: TizenAmbilightCoordinator,
        description: TizenAmbilightSelectDescription,
    ) -> None:
        """Initialize the select entity."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def current_option(self) -> str | None:
        """Return the currently selected option."""
        if not self.coordinator.data:
            return None
        raw = self.coordinator.data.config.get(self.entity_description.api_key)
        if raw is None:
            return None
        try:
            return self.entity_description.to_option(raw)
        except (TypeError, ValueError):
            return None

    async def async_select_option(self, option: str) -> None:
        """Apply the selected option on the TV."""
        api_val = self.entity_description.from_option(option)
        await self.coordinator.async_apply_config({self.entity_description.api_key: api_val})

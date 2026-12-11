"""Button platform for TizenAmbilight."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import TizenAmbilightConfigEntry, TizenAmbilightCoordinator
from .entity import TizenAmbilightEntity


@dataclass(frozen=True, kw_only=True)
class TizenAmbilightButtonDescription(ButtonEntityDescription):
    """Describe a TizenAmbilight action button."""

    action: str


BUTTON_DESCRIPTIONS: tuple[TizenAmbilightButtonDescription, ...] = (
    TizenAmbilightButtonDescription(
        key="blackout",
        translation_key="blackout",
        action="blackout",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=True,
        icon="mdi:led-off",
    ),
    TizenAmbilightButtonDescription(
        key="reset_config",
        translation_key="reset_config",
        action="reset_config",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        icon="mdi:restore",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TizenAmbilight button entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        TizenAmbilightButton(coordinator, description) for description in BUTTON_DESCRIPTIONS
    )


class TizenAmbilightButton(TizenAmbilightEntity, ButtonEntity):
    """Representation of a TizenAmbilight action button."""

    entity_description: TizenAmbilightButtonDescription

    def __init__(
        self,
        coordinator: TizenAmbilightCoordinator,
        description: TizenAmbilightButtonDescription,
    ) -> None:
        """Initialize the button entity."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Trigger the TV action."""
        await self.coordinator.async_send_action(self.entity_description.action)

"""Binary sensor platform for TizenAmbilight."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import TizenAmbilightConfigEntry, TizenAmbilightCoordinator
from .entity import TizenAmbilightEntity

_DIMS_RE = re.compile(r"(\d+)x(\d+)")


def parse_frame_dimensions(status: Mapping[str, Any]) -> tuple[int, int] | None:
    """Parse captured frame width x height from last_dims or fallback to last_status."""
    for field in ("last_dims", "last_status"):
        raw = status.get(field)
        if not isinstance(raw, str) or not raw:
            continue
        match = _DIMS_RE.search(raw)
        if match:
            width = int(match.group(1))
            height = int(match.group(2))
            if width > 0 and height > 0:
                return width, height
    return None


def _is_bars_detected(status: dict[str, Any]) -> bool | None:
    """Return True when black-bar detection is enabled and cropping is active."""
    bars = status.get("bars")
    if not isinstance(bars, dict):
        return None
    if not bars.get("enabled"):
        return False

    top = int(bars.get("top", 0))
    bottom = int(bars.get("bottom", 0))
    left = int(bars.get("left", 0))
    right = int(bars.get("right", 0))

    if top > 0 or left > 0:
        return True

    dims = parse_frame_dimensions(status)
    if dims is not None:
        frame_w, frame_h = dims
        if (0 < bottom < frame_h) or (0 < right < frame_w):
            return True

    return False


def _bars_detected_attrs(status: dict[str, Any]) -> dict[str, Any] | None:
    """Return black-bar geometry and parsed frame dimensions."""
    bars = status.get("bars")
    if not isinstance(bars, dict):
        return None
    attrs: dict[str, Any] = {
        "enabled": bars.get("enabled"),
        "row_test": bars.get("row_test"),
        "top": bars.get("top"),
        "bottom": bars.get("bottom"),
        "left": bars.get("left"),
        "right": bars.get("right"),
        "adopted": bars.get("adopted"),
    }
    dims = parse_frame_dimensions(status)
    if dims is not None:
        attrs["frame_width"] = dims[0]
        attrs["frame_height"] = dims[1]
    return attrs


def _is_capture_healthy(status: dict[str, Any]) -> bool:
    """Return True when capture is running with zero consecutive failures."""
    if bool(status.get("paused")):
        return False
    if str(status.get("power_state", "")).strip().lower() == "standby":
        return False
    return int(status.get("consecutive_fail", 0)) == 0 and int(status.get("capture_ok", 0)) > 0


@dataclass(frozen=True, kw_only=True)
class TizenAmbilightBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a TizenAmbilight diagnostic binary sensor."""

    value_fn: Callable[[dict[str, Any]], bool | None]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


BINARY_SENSOR_DESCRIPTIONS: tuple[TizenAmbilightBinarySensorDescription, ...] = (
    TizenAmbilightBinarySensorDescription(
        key="bars_detected",
        translation_key="bars_detected",
        value_fn=_is_bars_detected,
        attrs_fn=_bars_detected_attrs,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:crop-free",
    ),
    TizenAmbilightBinarySensorDescription(
        key="capture_healthy",
        translation_key="capture_healthy",
        value_fn=_is_capture_healthy,
        attrs_fn=lambda s: {
            "power_state": s.get("power_state"),
            "paused": s.get("paused"),
            "consecutive_fail": s.get("consecutive_fail"),
            "capture_ok": s.get("capture_ok"),
            "capture_fail": s.get("capture_fail"),
            "loop_exceptions": s.get("loop_exceptions"),
        },
        device_class=BinarySensorDeviceClass.RUNNING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:heart-pulse",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TizenAmbilight binary sensor entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        TizenAmbilightBinarySensor(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class TizenAmbilightBinarySensor(TizenAmbilightEntity, BinarySensorEntity):
    """Representation of a TizenAmbilight diagnostic binary sensor."""

    entity_description: TizenAmbilightBinarySensorDescription

    def __init__(
        self,
        coordinator: TizenAmbilightCoordinator,
        description: TizenAmbilightBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor entity."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return True when the binary condition holds."""
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data.status)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return optional extra state attributes."""
        if not self.coordinator.data or self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data.status)

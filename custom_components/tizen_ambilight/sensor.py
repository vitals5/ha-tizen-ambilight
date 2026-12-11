"""Sensor platform for TizenAmbilight."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from .coordinator import TizenAmbilightConfigEntry, TizenAmbilightCoordinator
from .entity import TizenAmbilightEntity

MAX_STATE_LEN = 255


def _truncate_state(value: Any) -> str | None:
    """Safely convert and truncate string states to Home Assistant's 255-char limit."""
    if value is None:
        return None
    text = str(value)
    return text[:MAX_STATE_LEN]


def _int_value(key: str) -> Callable[[dict[str, Any]], StateType]:
    """Return an extractor for integer status fields."""

    def _extract(status: dict[str, Any]) -> StateType:
        val = status.get(key)
        return int(val) if val is not None else None

    return _extract


def _str_value(key: str) -> Callable[[dict[str, Any]], StateType]:
    """Return an extractor for truncated string status fields."""

    def _extract(status: dict[str, Any]) -> StateType:
        return _truncate_state(status.get(key))

    return _extract


def _active_band_px_value(status: dict[str, Any]) -> StateType:
    """Return numeric horizontal border depth in pixels."""
    band_x = status.get("band_x")
    if band_x is not None:
        return int(band_x)
    band_px = status.get("band_px")
    return int(band_px) if band_px is not None else None


def _active_band_px_attrs(status: dict[str, Any]) -> dict[str, Any]:
    """Return full band dimensions and config metadata as extra attributes."""
    band_x = status.get("band_x")
    band_y = status.get("band_y")
    dimensions = f"{band_x}x{band_y}" if band_x is not None and band_y is not None else None
    return {
        "band_x": band_x,
        "band_y": band_y,
        "dimensions": dimensions,
        "band_px": status.get("band_px"),
        "band_frac": status.get("band_frac"),
    }


def _active_bars_value(status: dict[str, Any]) -> StateType:
    """Format active crop rectangle from bars dict."""
    bars = status.get("bars")
    if not isinstance(bars, dict):
        return None
    left = bars.get("left", 0)
    top = bars.get("top", 0)
    right = bars.get("right", 0)
    bottom = bars.get("bottom", 0)
    return f"{left},{top}..{right},{bottom}"


def _active_bars_attrs(status: dict[str, Any]) -> dict[str, Any] | None:
    """Extract bars details as extra attributes."""
    bars = status.get("bars")
    if not isinstance(bars, dict):
        return None
    return {
        "enabled": bars.get("enabled"),
        "row_test": bars.get("row_test"),
        "top": bars.get("top"),
        "bottom": bars.get("bottom"),
        "left": bars.get("left"),
        "right": bars.get("right"),
        "adopted": bars.get("adopted"),
    }


@dataclass(frozen=True, kw_only=True)
class TizenAmbilightSensorDescription(SensorEntityDescription):
    """Describe a TizenAmbilight diagnostic sensor."""

    value_fn: Callable[[dict[str, Any]], StateType]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


SENSOR_DESCRIPTIONS: tuple[TizenAmbilightSensorDescription, ...] = (
    TizenAmbilightSensorDescription(
        key="window_fps",
        translation_key="window_fps",
        value_fn=lambda s: (
            round(float(s["window_fps"]), 1) if s.get("window_fps") is not None else None
        ),
        attrs_fn=lambda s: {"achieved_fps": s.get("achieved_fps")},
        native_unit_of_measurement="fps",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:speedometer",
    ),
    TizenAmbilightSensorDescription(
        key="capture_ok",
        translation_key="capture_ok",
        value_fn=_int_value("capture_ok"),
        native_unit_of_measurement="frames",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:check-circle-outline",
    ),
    TizenAmbilightSensorDescription(
        key="capture_fail",
        translation_key="capture_fail",
        value_fn=_int_value("capture_fail"),
        native_unit_of_measurement="frames",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:alert-circle-outline",
    ),
    TizenAmbilightSensorDescription(
        key="consecutive_fail",
        translation_key="consecutive_fail",
        value_fn=_int_value("consecutive_fail"),
        native_unit_of_measurement="frames",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:alert-outline",
    ),
    TizenAmbilightSensorDescription(
        key="mean_capture_ms",
        translation_key="mean_capture_ms",
        value_fn=lambda s: (
            round(float(s["mean_capture_ms"]), 1) if s.get("mean_capture_ms") is not None else None
        ),
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:timer-outline",
    ),
    TizenAmbilightSensorDescription(
        key="wled_sent_ok",
        translation_key="wled_sent_ok",
        value_fn=_int_value("wled_sent_ok"),
        native_unit_of_measurement="packets",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:lan-check",
    ),
    TizenAmbilightSensorDescription(
        key="wled_sent_fail",
        translation_key="wled_sent_fail",
        value_fn=_int_value("wled_sent_fail"),
        native_unit_of_measurement="packets",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:lan-disconnect",
    ),
    TizenAmbilightSensorDescription(
        key="zone_count",
        translation_key="zone_count",
        value_fn=_int_value("zone_count"),
        attrs_fn=lambda s: {
            "led_count": s.get("led_count"),
            "edges": s.get("edges"),
        },
        native_unit_of_measurement="zones",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:led-strip",
    ),
    TizenAmbilightSensorDescription(
        key="active_band_px",
        translation_key="active_band_px",
        value_fn=_active_band_px_value,
        attrs_fn=_active_band_px_attrs,
        native_unit_of_measurement="px",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:border-outside",
    ),
    TizenAmbilightSensorDescription(
        key="zone_layout",
        translation_key="zone_layout",
        value_fn=_str_value("zone_layout"),
        attrs_fn=lambda s: {
            "full_zone_layout": s.get("zone_layout"),
            "edges": s.get("edges"),
            "zone_sample_hex": s.get("zone_sample_hex"),
        },
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:vector-square",
    ),
    TizenAmbilightSensorDescription(
        key="backend_active",
        translation_key="backend_active",
        value_fn=_str_value("backend_active"),
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:video-input-component",
    ),
    TizenAmbilightSensorDescription(
        key="signal_info",
        translation_key="signal_info",
        value_fn=_str_value("signal"),
        attrs_fn=lambda s: {
            "full_signal": s.get("signal"),
            "adaptive": s.get("adaptive"),
            "tone": s.get("tone"),
        },
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:television-guide",
    ),
    TizenAmbilightSensorDescription(
        key="power_state",
        translation_key="power_state",
        value_fn=_str_value("power_state"),
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:power",
    ),
    TizenAmbilightSensorDescription(
        key="last_status",
        translation_key="last_status",
        value_fn=_str_value("last_status"),
        attrs_fn=lambda s: {
            "full_last_status": s.get("last_status"),
            "last_dims": s.get("last_dims"),
            "output_note": s.get("output_note"),
            "loop_exceptions": s.get("loop_exceptions"),
        },
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:information-outline",
    ),
    TizenAmbilightSensorDescription(
        key="active_bars",
        translation_key="active_bars",
        value_fn=_active_bars_value,
        attrs_fn=_active_bars_attrs,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:crop",
    ),
    TizenAmbilightSensorDescription(
        key="uptime",
        translation_key="uptime",
        value_fn=lambda s: (
            round(float(s["uptime_s"]), 1) if s.get("uptime_s") is not None else None
        ),
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:clock-outline",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up TizenAmbilight sensor entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        TizenAmbilightSensor(coordinator, description) for description in SENSOR_DESCRIPTIONS
    )


class TizenAmbilightSensor(TizenAmbilightEntity, SensorEntity):
    """Representation of a TizenAmbilight diagnostic sensor."""

    entity_description: TizenAmbilightSensorDescription

    def __init__(
        self,
        coordinator: TizenAmbilightCoordinator,
        description: TizenAmbilightSensorDescription,
    ) -> None:
        """Initialize the sensor entity."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType:
        """Return the sensor value from the latest status snapshot."""
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data.status)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return optional extra state attributes for this sensor."""
        if not self.coordinator.data or self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data.status)

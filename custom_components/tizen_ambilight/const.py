"""Constants for the TizenAmbilight integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "tizen_ambilight"

DEFAULT_PORT = 8765
MIN_PORT = 1024
MAX_PORT = 65535

DEFAULT_SCAN_INTERVAL = 5
MIN_SCAN_INTERVAL = 2
MAX_SCAN_INTERVAL = 60

API_TIMEOUT = 5
MAX_BODY_BYTES = 65536

PLATFORMS: tuple[Platform, ...] = (
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TEXT,
)

SERVICE_SET_CONFIG = "set_config"
SERVICE_SEND_ACTION = "send_action"
ATTR_ENTRY_ID = "entry_id"
ATTR_SETTINGS = "settings"
ATTR_ACTION = "action"

VALID_ACTIONS: tuple[str, ...] = (
    "pause",
    "run",
    "test_on",
    "test_off",
    "blackout",
    "reset_config",
)

MAP_REVERSE_TO_OPTION: dict[int, str] = {
    0: "clockwise",
    1: "counter_clockwise",
}
OPTION_TO_MAP_REVERSE: dict[str, int] = {v: k for k, v in MAP_REVERSE_TO_OPTION.items()}

HDR_MODE_TO_OPTION: dict[int, str] = {
    0: "sdr_bt709",
    1: "hdr_pq",
    2: "auto",
}
OPTION_TO_HDR_MODE: dict[str, int] = {v: k for k, v in HDR_MODE_TO_OPTION.items()}

SIGNAL_RANGE_TO_OPTION: dict[int, str] = {
    0: "auto",
    1: "full",
    2: "limited",
}
OPTION_TO_SIGNAL_RANGE: dict[str, int] = {v: k for k, v in SIGNAL_RANGE_TO_OPTION.items()}

CAPTURE_BACKEND_OPTIONS: tuple[str, ...] = (
    "video_plane",
    "ppi",
    "file",
)

"""Shared fixtures for TizenAmbilight tests."""

from __future__ import annotations

from collections.abc import Generator
from copy import deepcopy
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tizen_ambilight.const import DEFAULT_PORT, DEFAULT_SCAN_INTERVAL, DOMAIN

MOCK_HEALTH: dict[str, Any] = {
    "ok": True,
    "app": "dev.ritwickverma.TizenAmbilight",
    "version": "v16",
    "model": "GQ65Q95TCTXZG",
    "api_port": 8765,
}

MOCK_STATUS: dict[str, Any] = {
    "app": "dev.ritwickverma.TizenAmbilight",
    "version": "v16",
    "model": "GQ65Q95TCTXZG",
    "uptime_s": 124.5,
    "power_state": "on",
    "paused": False,
    "test_pattern": False,
    "output_enabled": True,
    "capture_ok": 630,
    "capture_fail": 0,
    "consecutive_fail": 0,
    "loop_exceptions": 0,
    "window_fps": 14.8273,
    "achieved_fps": 14.3587,
    "mean_capture_ms": 65.793,
    "last_status": "ok 720x540 YUV planes in memory (43,6 ms)",
    "last_dims": "720x540",
    "backend_active": "video_plane",
    "wled_ip": "192.168.178.50",
    "wled_port": 21324,
    "wled_sent_ok": 620,
    "wled_sent_fail": 0,
    "zone_count": 252,
    "led_count": 252,
    "band_px": 40,
    "band_frac": 0.08,
    "api_port": 8765,
    "settings_path": (
        "/opt/usr/home/owner/apps_rw/dev.ritwickverma.TizenAmbilight/data/settings.json"
    ),
    "config_source": "/opt/usr/apps/dev.ritwickverma.TizenAmbilight/res/config.json",
    "signal": "pq/full (from config/config, hdr=1 range=0 det=pq/full) p995=0,639 switches=2",
    "adaptive": "enabled=True gammaEff=1,271",
    "tone": "black=12 gamma=1,271 gain=1",
    "zone_layout": (
        "252 zones in clockwise edge order (All): top 85 (L->R), right 41 (T->B), "
        "bottom 85 (R->L), left 41 (B->T); border band 40x40 px"
    ),
    "band_x": 40,
    "band_y": 40,
    "edges": {"top": 85, "right": 41, "bottom": 85, "left": 41},
    "bars": {
        "enabled": True,
        "row_test": True,
        "top": 0,
        "bottom": 540,
        "left": 0,
        "right": 720,
        "adopted": 2,
    },
    "zone_sample_hex": ["top[0]=#0038b4", "right[0]=#112233"],
    "output_note": "sending DRGB to 192.168.178.50:21324",
}

MOCK_CONFIG: dict[str, Any] = {
    "wledIp": "192.168.178.50",
    "wledPort": 21324,
    "wledTimeout": 1,
    "outputEnabled": True,
    "ledCount": 252,
    "ledsTop": 85,
    "ledsRight": 41,
    "ledsBottom": 85,
    "ledsLeft": 41,
    "edgeTop": True,
    "edgeRight": True,
    "edgeBottom": True,
    "edgeLeft": True,
    "mapOffset": 0,
    "mapReverse": 0,
    "bandPx": 40,
    "bandFrac": 0.08,
    "hdr": 1,
    "range": 0,
    "peak": 203.0,
    "hdrLinear": True,
    "gamut": True,
    "gamma": 1.5,
    "adaptiveGamma": 1,
    "gammaMin": 1.15,
    "gammaMax": 1.6,
    "adaptTau": 2.0,
    "saturation": 1.0,
    "gain": 1.0,
    "black": 12.0,
    "floor": 0.0,
    "chromaFadeLo": 18.0,
    "chromaFadeHi": 40.0,
    "alpha": 0.25,
    "alphaFast": 0.75,
    "alphaCut": 18.0,
    "spatial": 0.5,
    "punch": 0.15,
    "punchFrames": 5,
    "bars": 1,
    "barRows": 1,
    "barThresh": 18,
    "barHold": 8,
    "staleMs": 6000.0,
    "staleLevel": 0.0,
    "targetFps": 25,
    "zoneSample": 3,
    "whiteR": 1.0,
    "whiteG": 1.0,
    "whiteB": 1.0,
    "ppiZones": 24,
    "ppiSettleMs": -1,
    "captureBackend": "video_plane",
    "controlUrl": "",
    "probeEndpoint": "",
    "statsIntervalSec": 5,
    "apiPort": 8765,
    "testPattern": False,
    "paused": False,
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading custom_components/tizen_ambilight in Home Assistant tests."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Create a standard MockConfigEntry for TizenAmbilight."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="TizenAmbilight (GQ65Q95TCTXZG)",
        data={
            CONF_HOST: "192.168.178.48",
            CONF_PORT: DEFAULT_PORT,
            CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
        },
        unique_id="192.168.178.48:8765",
    )


class FakeTizenAmbilightState:
    """In-memory stateful fake TV backend for integration tests."""

    def __init__(self) -> None:
        self.health = deepcopy(MOCK_HEALTH)
        self.status = deepcopy(MOCK_STATUS)
        self.config = deepcopy(MOCK_CONFIG)
        self.applied_patches: list[dict[str, Any]] = []
        self.actions: list[str] = []

    async def async_health(self) -> dict[str, Any]:
        return deepcopy(self.health)

    async def async_get_status(self) -> dict[str, Any]:
        return deepcopy(self.status)

    async def async_get_config(self) -> dict[str, Any]:
        return deepcopy(self.config)

    async def async_set_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        self.applied_patches.append(dict(patch))
        self.config.update(patch)
        if "outputEnabled" in patch:
            self.status["output_enabled"] = bool(patch["outputEnabled"])
        if "bandPx" in patch:
            self.status["band_px"] = int(patch["bandPx"])
            if int(patch["bandPx"]) > 0:
                self.status["band_x"] = int(patch["bandPx"])
                self.status["band_y"] = int(patch["bandPx"])
        if "wledIp" in patch:
            self.status["wled_ip"] = patch["wledIp"]
        return {
            "ok": True,
            "applied": list(patch.keys()),
            "config": deepcopy(self.config),
        }

    async def async_action(self, action: str) -> dict[str, Any]:
        self.actions.append(action)
        if action == "pause":
            self.config["paused"] = True
            self.status["paused"] = True
        elif action == "run":
            self.config["paused"] = False
            self.status["paused"] = False
        elif action == "test_on":
            self.config["testPattern"] = True
            self.status["test_pattern"] = True
        elif action == "test_off":
            self.config["testPattern"] = False
            self.status["test_pattern"] = False
        elif action == "reset_config":
            self.config = deepcopy(MOCK_CONFIG)
        return {
            "ok": True,
            "action": action,
            "config": deepcopy(self.config),
        }


@pytest.fixture
def mock_api_client() -> Generator[FakeTizenAmbilightState]:
    """Patch TizenAmbilightApiClient methods with an in-memory stateful TV fake."""
    state = FakeTizenAmbilightState()

    with (
        patch(
            "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
            new=AsyncMock(side_effect=state.async_health),
        ),
        patch(
            "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_get_status",
            new=AsyncMock(side_effect=state.async_get_status),
        ),
        patch(
            "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_get_config",
            new=AsyncMock(side_effect=state.async_get_config),
        ),
        patch(
            "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_set_config",
            new=AsyncMock(side_effect=state.async_set_config),
        ),
        patch(
            "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_action",
            new=AsyncMock(side_effect=state.async_action),
        ),
    ):
        yield state

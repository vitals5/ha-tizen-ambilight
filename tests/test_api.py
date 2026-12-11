"""Unit tests for the TizenAmbilight HTTP REST API client."""

from __future__ import annotations

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.tizen_ambilight.api import (
    TizenAmbilightApiClient,
    TizenAmbilightApiError,
    TizenAmbilightConnectionError,
    format_base_url,
    validate_flat_config_payload,
)

from .conftest import MOCK_CONFIG, MOCK_HEALTH, MOCK_STATUS


def test_format_base_url() -> None:
    """Verify IPv4, hostname, and IPv6 literal formatting."""
    assert format_base_url("192.168.178.48", 8765) == "http://192.168.178.48:8765"
    assert format_base_url(" tv.local ", 8765) == "http://tv.local:8765"
    assert format_base_url("fe80::1", 8765) == "http://[fe80::1]:8765"
    assert format_base_url("[fe80::1]", 8765) == "http://[fe80::1]:8765"


def test_validate_flat_config_payload_accepts_primitives() -> None:
    """Flat primitive payloads pass validation."""
    payload = {"wledIp": "192.168.178.50", "bandPx": 40, "gamma": 1.4, "outputEnabled": True}
    assert validate_flat_config_payload(payload) == payload


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"nested": {"a": 1}},
        {"arr": [1, 2, 3]},
        {"null_val": None},
        {"nan_val": float("nan")},
        {"inf_val": float("inf")},
        {"": "empty_key"},
        {123: "non_str_key"},
        "not_a_dict",
    ],
)
def test_validate_flat_config_payload_rejects_invalid(bad_payload: object) -> None:
    """Nested dicts, arrays, None, non-finite floats, and bad keys are rejected."""
    with pytest.raises(TizenAmbilightApiError):
        validate_flat_config_payload(bad_payload)  # type: ignore[arg-type]


def test_validate_flat_config_payload_rejects_oversized() -> None:
    """Payloads over 65536 bytes are rejected before hitting the TV."""
    with pytest.raises(TizenAmbilightApiError, match="exceeds"):
        validate_flat_config_payload({"wledIp": "x" * 70000})


async def test_api_client_get_endpoints(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Verify GET /api/health, /api/status, and /api/config."""
    aioclient_mock.get("http://192.168.178.48:8765/api/health", json=MOCK_HEALTH)
    aioclient_mock.get("http://192.168.178.48:8765/api/status", json=MOCK_STATUS)
    aioclient_mock.get("http://192.168.178.48:8765/api/config", json=MOCK_CONFIG)

    client = TizenAmbilightApiClient("192.168.178.48", 8765, async_get_clientsession(hass))
    assert client.base_url == "http://192.168.178.48:8765"
    assert await client.async_health() == MOCK_HEALTH
    assert await client.async_get_status() == MOCK_STATUS
    assert await client.async_get_config() == MOCK_CONFIG


async def test_api_client_set_config_and_action(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Verify POST /api/config and POST /api/action."""
    aioclient_mock.post(
        "http://192.168.178.48:8765/api/config",
        json={"ok": True, "applied": ["bandPx"], "config": {**MOCK_CONFIG, "bandPx": 30}},
    )
    aioclient_mock.post(
        "http://192.168.178.48:8765/api/action",
        json={"ok": True, "action": "blackout", "config": MOCK_CONFIG},
    )

    client = TizenAmbilightApiClient("192.168.178.48", 8765, async_get_clientsession(hass))
    res_cfg = await client.async_set_config({"bandPx": 30})
    assert res_cfg["applied"] == ["bandPx"]
    assert res_cfg["config"]["bandPx"] == 30

    res_act = await client.async_action("BLACKOUT")
    assert res_act["action"] == "blackout"

    with pytest.raises(TizenAmbilightApiError, match="Unsupported action"):
        await client.async_action("reboot")


async def test_api_client_connection_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Timeouts and ClientError raise TizenAmbilightConnectionError."""
    client = TizenAmbilightApiClient("192.168.178.48", 8765, async_get_clientsession(hass))

    aioclient_mock.get("http://192.168.178.48:8765/api/health", exc=TimeoutError())
    with pytest.raises(TizenAmbilightConnectionError):
        await client.async_health()

    aioclient_mock.clear_requests()
    aioclient_mock.get(
        "http://192.168.178.48:8765/api/status",
        exc=aiohttp.ClientError("connection refused"),
    )
    with pytest.raises(TizenAmbilightConnectionError):
        await client.async_get_status()


async def test_api_client_api_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """HTTP error codes, invalid JSON, non-object JSON, and ok=false raise ApiError."""
    client = TizenAmbilightApiClient("192.168.178.48", 8765, async_get_clientsession(hass))

    aioclient_mock.post(
        "http://192.168.178.48:8765/api/config",
        status=400,
        json={"ok": False, "error": "nested objects and arrays are not supported"},
    )
    with pytest.raises(TizenAmbilightApiError, match="nested objects"):
        await client.async_set_config({"bandPx": 20})

    aioclient_mock.clear_requests()
    aioclient_mock.get("http://192.168.178.48:8765/api/status", status=500, text="<html>err</html>")
    with pytest.raises(TizenAmbilightApiError, match="Invalid JSON"):
        await client.async_get_status()

    aioclient_mock.clear_requests()
    aioclient_mock.get("http://192.168.178.48:8765/api/config", json=[1, 2, 3])
    with pytest.raises(TizenAmbilightApiError, match="Expected JSON object"):
        await client.async_get_config()

    aioclient_mock.clear_requests()
    aioclient_mock.get(
        "http://192.168.178.48:8765/api/health",
        json={"ok": False, "error": "not ready"},
    )
    with pytest.raises(TizenAmbilightApiError, match="not ready"):
        await client.async_health()

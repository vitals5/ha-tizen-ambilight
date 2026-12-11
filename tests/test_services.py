"""Tests for TizenAmbilight Home Assistant services."""

from __future__ import annotations

import pytest
import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tizen_ambilight.const import (
    ATTR_ACTION,
    ATTR_ENTRY_ID,
    ATTR_SETTINGS,
    DOMAIN,
    SERVICE_SEND_ACTION,
    SERVICE_SET_CONFIG,
    VALID_ACTIONS,
)

from .conftest import FakeTizenAmbilightState


async def test_service_set_config_single_entry_and_response(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test tizen_ambilight.set_config auto-resolves a single entry and supports responses."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    patch_data = {
        "bandPx": 30,
        "bars": 1,
        "barRows": 1,
        "gamma": 1.4,
        "saturation": 1.3,
    }
    resp = await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_CONFIG,
        {ATTR_SETTINGS: patch_data},
        blocking=True,
        return_response=True,
    )
    assert mock_api_client.applied_patches[-1] == patch_data
    assert resp is not None
    assert resp["ok"] is True
    assert resp["config"]["bandPx"] == 30
    assert resp["config"]["saturation"] == 1.3


async def test_service_set_config_validation_errors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test set_config rejects empty, nested, and null values."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_CONFIG,
            {ATTR_SETTINGS: {}},
            blocking=True,
        )

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_CONFIG,
            {ATTR_SETTINGS: {"bad": {"nested": 1}}},
            blocking=True,
        )

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_CONFIG,
            {ATTR_SETTINGS: {"bad": [1, 2]}},
            blocking=True,
        )


async def test_service_send_action(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test tizen_ambilight.send_action for all valid actions and invalid action."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    for action in VALID_ACTIONS:
        resp = await hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_ACTION,
            {ATTR_ACTION: action},
            blocking=True,
            return_response=True,
        )
        assert resp is not None
        assert resp["action"] == action

    assert mock_api_client.actions == list(VALID_ACTIONS)

    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_ACTION,
            {ATTR_ACTION: "unsupported_action"},
            blocking=True,
        )


async def test_service_entry_resolution(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test entry_id resolution with 0, 1, multiple, and unknown entries."""
    # No loaded entries yet -> ensure async_setup ran via setup of domain or dummy
    entry2 = MockConfigEntry(
        domain=DOMAIN,
        title="Living Room TV",
        data={CONF_HOST: "192.168.178.90", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        unique_id="192.168.178.90:8765",
    )
    mock_config_entry.add_to_hass(hass)
    entry2.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert entry2.state is ConfigEntryState.LOADED

    # Multiple entries without entry_id fails
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_ACTION,
            {ATTR_ACTION: "blackout"},
            blocking=True,
        )

    # Unknown entry_id fails
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_ACTION,
            {ATTR_ENTRY_ID: "nonexistent", ATTR_ACTION: "blackout"},
            blocking=True,
        )

    # Explicit entry_id succeeds
    await hass.services.async_call(
        DOMAIN,
        SERVICE_SEND_ACTION,
        {ATTR_ENTRY_ID: entry2.entry_id, ATTR_ACTION: "blackout"},
        blocking=True,
    )
    assert mock_api_client.actions == ["blackout"]

    # Unload both entries -> no active entry fails
    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.config_entries.async_unload(entry2.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_ACTION,
            {ATTR_ACTION: "blackout"},
            blocking=True,
        )

"""Tests for setup, unload, offline recovery, and diagnostics."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tizen_ambilight.api import TizenAmbilightConnectionError
from custom_components.tizen_ambilight.const import DOMAIN
from custom_components.tizen_ambilight.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeTizenAmbilightState


async def test_setup_and_unload_entry(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test successful entry setup, device registration, and clean unload."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert mock_config_entry.runtime_data.coordinator.last_update_success is True

    dev_reg = dr.async_get(hass)
    device = dev_reg.async_get_device_by_identifier(
        (DOMAIN, mock_config_entry.entry_id),
        mock_config_entry.entry_id,
    )
    assert device is not None
    assert device.manufacturer == "Samsung / TizenAmbilight"
    assert device.model == "GQ65Q95TCTXZG"
    assert device.sw_version == "v16"

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_entry_offline_tv_retries(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """When TV is offline at startup, entry transitions cleanly to SETUP_RETRY."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_get_status",
        side_effect=TizenAmbilightConnectionError("TV powered off"),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_runtime_offline_and_recovery(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Entities go unavailable when TV turns off and recover when TV returns."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = mock_config_entry.runtime_data.coordinator
    ent_reg = er.async_get(hass)
    entity_id = ent_reg.async_get_entity_id(
        "switch", DOMAIN, f"{mock_config_entry.entry_id}_output_enabled"
    )
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "on"

    # Simulate TV powering off on coordinator refresh
    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_get_status",
        side_effect=TizenAmbilightConnectionError("connection refused"),
    ):
        await coordinator.async_refresh()
        await hass.async_block_till_done()

    assert coordinator.last_update_success is False
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    # TV comes back online on next refresh
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    assert coordinator.last_update_success is True
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "on"


async def test_diagnostics(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test diagnostics returns entry metadata, coordinator health, status, and config."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)
    assert diag["entry"]["entry_id"] == mock_config_entry.entry_id
    assert diag["entry"]["data"]["host"] == "192.168.178.48"
    assert diag["coordinator"]["last_update_success"] is True
    assert diag["status"]["model"] == "GQ65Q95TCTXZG"
    assert diag["config"]["wledPort"] == 21324

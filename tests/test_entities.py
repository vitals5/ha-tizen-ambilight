"""Tests for all TizenAmbilight entity platforms."""

from __future__ import annotations

import pytest
from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.number import ATTR_VALUE, SERVICE_SET_VALUE
from homeassistant.components.number import DOMAIN as NUMBER_DOMAIN
from homeassistant.components.select import ATTR_OPTION, SERVICE_SELECT_OPTION
from homeassistant.components.select import DOMAIN as SELECT_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.components.text import DOMAIN as TEXT_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tizen_ambilight.const import DOMAIN
from custom_components.tizen_ambilight.text import TizenAmbilightWledIpText

from .conftest import FakeTizenAmbilightState


def _entity_id(hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str) -> str:
    """Resolve entity_id from entity registry by unique_id."""
    ent_reg = er.async_get(hass)
    entity_id = ent_reg.async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
    assert entity_id is not None, f"Missing entity for {platform}.{key}"
    return entity_id


async def _enable_entity(
    hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str
) -> str:
    """Enable a disabled-by-default entity and reload the entry."""
    ent_reg = er.async_get(hass)
    entity_id = _entity_id(hass, entry, platform, key)
    ent_entry = ent_reg.async_get(entity_id)
    assert ent_entry is not None
    assert ent_entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    ent_reg.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    return entity_id


async def test_switches_read_and_write(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test bool switches, 0/1 int switches, and action-backed switches."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    output_id = _entity_id(hass, mock_config_entry, SWITCH_DOMAIN, "output_enabled")
    bars_id = _entity_id(hass, mock_config_entry, SWITCH_DOMAIN, "bars")
    test_id = _entity_id(hass, mock_config_entry, SWITCH_DOMAIN, "test_pattern")
    paused_id = _entity_id(hass, mock_config_entry, SWITCH_DOMAIN, "paused")

    assert hass.states.get(output_id).state == STATE_ON
    assert hass.states.get(bars_id).state == STATE_ON
    assert hass.states.get(test_id).state == STATE_OFF
    assert hass.states.get(paused_id).state == STATE_OFF

    # Toggle output_enabled off (bool)
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: output_id}, blocking=True
    )
    assert mock_api_client.applied_patches[-1] == {"outputEnabled": False}
    assert hass.states.get(output_id).state == STATE_OFF

    # Toggle bars off (0/1 integer)
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: bars_id}, blocking=True
    )
    assert mock_api_client.applied_patches[-1] == {"bars": 0}
    assert hass.states.get(bars_id).state == STATE_OFF

    # Toggle bars back on (1)
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: bars_id}, blocking=True
    )
    assert mock_api_client.applied_patches[-1] == {"bars": 1}
    assert hass.states.get(bars_id).state == STATE_ON

    # Toggle action-backed test_pattern and paused
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: test_id}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: paused_id}, blocking=True
    )
    assert mock_api_client.actions == ["test_on", "pause"]
    assert hass.states.get(test_id).state == STATE_ON
    assert hass.states.get(paused_id).state == STATE_ON

    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: paused_id}, blocking=True
    )
    assert mock_api_client.actions[-1] == "run"
    assert hass.states.get(paused_id).state == STATE_OFF

    # Disabled-by-default advanced switch (hdr_linear)
    hdr_linear_id = await _enable_entity(hass, mock_config_entry, SWITCH_DOMAIN, "hdr_linear")
    assert hass.states.get(hdr_linear_id).state == STATE_ON


async def test_numbers_read_and_write(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test integer and float number entities including LEDs and band_px."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    band_px_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "band_px")
    leds_top_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "leds_top")
    leds_right_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "leds_right")
    leds_bottom_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "leds_bottom")
    leds_left_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "leds_left")
    gamma_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "gamma")
    alpha_id = _entity_id(hass, mock_config_entry, NUMBER_DOMAIN, "alpha")

    assert float(hass.states.get(band_px_id).state) == 40
    assert float(hass.states.get(leds_top_id).state) == 85
    assert float(hass.states.get(gamma_id).state) == 1.5

    for eid, val, key, expected in (
        (band_px_id, 28, "bandPx", 28),
        (leds_top_id, 80, "ledsTop", 80),
        (leds_right_id, 40, "ledsRight", 40),
        (leds_bottom_id, 80, "ledsBottom", 80),
        (leds_left_id, 40, "ledsLeft", 40),
        (gamma_id, 1.35, "gamma", 1.35),
        (alpha_id, 0.3, "alpha", 0.3),
    ):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: eid, ATTR_VALUE: val},
            blocking=True,
        )
        assert mock_api_client.applied_patches[-1] == {key: expected}
        assert type(mock_api_client.applied_patches[-1][key]) is type(expected)

    # Disabled-by-default number (ppi_settle_ms supports -1)
    ppi_settle_id = await _enable_entity(hass, mock_config_entry, NUMBER_DOMAIN, "ppi_settle_ms")
    assert float(hass.states.get(ppi_settle_id).state) == -1
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: ppi_settle_id, ATTR_VALUE: 15},
        blocking=True,
    )
    assert mock_api_client.applied_patches[-1] == {"ppiSettleMs": 15}


async def test_selects_read_and_write(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test select entities map cleanly between HA options and API codes."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    hdr_id = _entity_id(hass, mock_config_entry, SELECT_DOMAIN, "hdr_mode")
    range_id = _entity_id(hass, mock_config_entry, SELECT_DOMAIN, "signal_range")
    rev_id = _entity_id(hass, mock_config_entry, SELECT_DOMAIN, "map_reverse")

    assert hass.states.get(hdr_id).state == "hdr_pq"
    assert hass.states.get(range_id).state == "auto"
    assert hass.states.get(rev_id).state == "clockwise"

    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: hdr_id, ATTR_OPTION: "auto"},
        blocking=True,
    )
    assert mock_api_client.applied_patches[-1] == {"hdr": 2}
    assert hass.states.get(hdr_id).state == "auto"

    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: range_id, ATTR_OPTION: "full"},
        blocking=True,
    )
    assert mock_api_client.applied_patches[-1] == {"range": 1}

    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: rev_id, ATTR_OPTION: "counter_clockwise"},
        blocking=True,
    )
    assert mock_api_client.applied_patches[-1] == {"mapReverse": 1}

    backend_id = await _enable_entity(hass, mock_config_entry, SELECT_DOMAIN, "capture_backend")
    assert hass.states.get(backend_id).state == "video_plane"


async def test_text_wled_ip(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test WLED IPv4 validation, trimming, clearing, and invalid IP rejection."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    wled_id = _entity_id(hass, mock_config_entry, TEXT_DOMAIN, "wled_ip")
    assert hass.states.get(wled_id).state == "192.168.178.50"

    await hass.services.async_call(
        TEXT_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: wled_id, ATTR_VALUE: " 192.168.178.99 "},
        blocking=True,
    )
    assert mock_api_client.applied_patches[-1] == {"wledIp": "192.168.178.99"}
    assert hass.states.get(wled_id).state == "192.168.178.99"

    # Empty string disables WLED sending
    await hass.services.async_call(
        TEXT_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: wled_id, ATTR_VALUE: "  "},
        blocking=True,
    )
    assert mock_api_client.applied_patches[-1] == {"wledIp": ""}

    # Invalid IPv4 is rejected by HA pattern validation (ValueError)
    with pytest.raises(ValueError):
        await hass.services.async_call(
            TEXT_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: wled_id, ATTR_VALUE: "999.168.1.1"},
            blocking=True,
        )

    # Direct async_set_value also enforces IPv4 validation with ServiceValidationError
    entity = TizenAmbilightWledIpText(mock_config_entry.runtime_data.coordinator)
    with pytest.raises(ServiceValidationError):
        await entity.async_set_value("999.168.1.1")


async def test_buttons(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test blackout and reset_config action buttons."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    blackout_id = _entity_id(hass, mock_config_entry, BUTTON_DOMAIN, "blackout")
    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: blackout_id}, blocking=True
    )
    assert mock_api_client.actions == ["blackout"]

    reset_id = await _enable_entity(hass, mock_config_entry, BUTTON_DOMAIN, "reset_config")
    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: reset_id}, blocking=True
    )
    assert mock_api_client.actions[-1] == "reset_config"


async def test_sensors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test diagnostic sensors including active_band_px and active_bars attributes."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    fps_id = _entity_id(hass, mock_config_entry, SENSOR_DOMAIN, "window_fps")
    assert float(hass.states.get(fps_id).state) == 14.8

    band_id = _entity_id(hass, mock_config_entry, SENSOR_DOMAIN, "active_band_px")
    band_state = hass.states.get(band_id)
    assert float(band_state.state) == 40
    assert band_state.attributes["dimensions"] == "40x40"
    assert band_state.attributes["band_y"] == 40

    bars_id = _entity_id(hass, mock_config_entry, SENSOR_DOMAIN, "active_bars")
    bars_state = hass.states.get(bars_id)
    assert bars_state.state == "0,0..720,540"
    assert bars_state.attributes["adopted"] == 2

    zone_count_id = _entity_id(hass, mock_config_entry, SENSOR_DOMAIN, "zone_count")
    assert int(hass.states.get(zone_count_id).state) == 252

    power_id = _entity_id(hass, mock_config_entry, SENSOR_DOMAIN, "power_state")
    assert hass.states.get(power_id).state == "on"

    # Enable disabled-by-default sensor and verify state
    uptime_id = await _enable_entity(hass, mock_config_entry, SENSOR_DOMAIN, "uptime")
    assert float(hass.states.get(uptime_id).state) == 124.5


async def test_binary_sensors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test bars_detected (including empty last_dims fallback) and capture_healthy."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    bars_id = _entity_id(hass, mock_config_entry, BINARY_SENSOR_DOMAIN, "bars_detected")
    healthy_id = _entity_id(hass, mock_config_entry, BINARY_SENSOR_DOMAIN, "capture_healthy")

    # Initial frame 720x540 with bars 0..540 / 0..720 -> no cropping active
    assert hass.states.get(bars_id).state == STATE_OFF
    assert hass.states.get(healthy_id).state == STATE_ON

    # Simulate letterbox bars with empty last_dims (matching real v16 TV behavior)
    mock_api_client.status["last_dims"] = ""
    mock_api_client.status["last_status"] = "ok 720x540 YUV planes in memory (42,1 ms)"
    mock_api_client.status["bars"]["top"] = 68
    mock_api_client.status["bars"]["bottom"] = 472
    await mock_config_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    bars_state = hass.states.get(bars_id)
    assert bars_state.state == STATE_ON
    assert bars_state.attributes["frame_width"] == 720
    assert bars_state.attributes["frame_height"] == 540

    # Simulate bottom-only crop detected via fallback frame height
    mock_api_client.status["bars"]["top"] = 0
    mock_api_client.status["bars"]["bottom"] = 472
    await mock_config_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(bars_id).state == STATE_ON

    # Simulate bars disabled
    mock_api_client.status["bars"]["enabled"] = False
    await mock_config_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(bars_id).state == STATE_OFF

    # Simulate standby / paused / consecutive failures for capture_healthy
    mock_api_client.status["power_state"] = "standby"
    await mock_config_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(healthy_id).state == STATE_OFF

    mock_api_client.status["power_state"] = "on"
    mock_api_client.status["consecutive_fail"] = 3
    await mock_config_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(healthy_id).state == STATE_OFF

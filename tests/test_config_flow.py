"""Tests for TizenAmbilight config, reconfigure, and options flows."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tizen_ambilight.api import (
    TizenAmbilightApiError,
    TizenAmbilightConnectionError,
)
from custom_components.tizen_ambilight.const import DOMAIN

from .conftest import FakeTizenAmbilightState


async def test_user_flow_success(
    hass: HomeAssistant, mock_api_client: FakeTizenAmbilightState
) -> None:
    """Test successful user config flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    with patch(
        "custom_components.tizen_ambilight.async_setup_entry",
        return_value=True,
    ) as mock_setup:
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: " 192.168.178.48 ", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 10},
        )
        await hass.async_block_till_done()

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["title"] == "TizenAmbilight (GQ65Q95TCTXZG)"
    assert result2["data"] == {
        CONF_HOST: "192.168.178.48",
        CONF_PORT: 8765,
        CONF_SCAN_INTERVAL: 10,
    }
    assert result2["result"].unique_id == "192.168.178.48:8765"
    assert len(mock_setup.mock_calls) == 1


async def test_user_flow_fallback_title_without_model(
    hass: HomeAssistant, mock_api_client: FakeTizenAmbilightState
) -> None:
    """Test title falls back to host when model is empty."""
    mock_api_client.health["model"] = ""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    with patch("custom_components.tizen_ambilight.async_setup_entry", return_value=True):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.99", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["title"] == "TizenAmbilight (192.168.178.99)"


async def test_user_flow_errors_and_recovery(hass: HomeAssistant) -> None:
    """Test cannot_connect, invalid_response, unknown errors, and recovery."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
        side_effect=TizenAmbilightConnectionError("timeout"),
    ):
        res_conn = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.48", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )
    assert res_conn["type"] is FlowResultType.FORM
    assert res_conn["errors"] == {"base": "cannot_connect"}

    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
        return_value={"ok": True, "app": "other-app"},
    ):
        res_bad_app = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.48", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )
    assert res_bad_app["type"] is FlowResultType.FORM
    assert res_bad_app["errors"] == {"base": "invalid_response"}

    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
        side_effect=TizenAmbilightApiError("bad json"),
    ):
        res_api = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.48", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )
    assert res_api["type"] is FlowResultType.FORM
    assert res_api["errors"] == {"base": "invalid_response"}

    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
        side_effect=RuntimeError("boom"),
    ):
        res_unk = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.48", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )
    assert res_unk["type"] is FlowResultType.FORM
    assert res_unk["errors"] == {"base": "unknown"}

    with (
        patch(
            "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
            new=AsyncMock(
                return_value={"ok": True, "app": "dev.ritwickverma.TizenAmbilight", "model": "TV"}
            ),
        ),
        patch("custom_components.tizen_ambilight.async_setup_entry", return_value=True),
    ):
        res_ok = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.48", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )
    assert res_ok["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test abort when same host:port is already configured."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.168.178.48", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
    )
    assert result2["type"] is FlowResultType.ABORT
    assert result2["reason"] == "already_configured"


async def test_reconfigure_flow_success_and_collision(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test reconfigure flow updates host, port, unique_id, and checks collisions."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(mock_config_entry, options={CONF_SCAN_INTERVAL: 7})

    other_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Second TV",
        data={CONF_HOST: "192.168.178.60", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        unique_id="192.168.178.60:8765",
    )
    other_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    # Attempting to collide with other_entry aborts
    res_dup = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.168.178.60", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 12},
    )
    assert res_dup["type"] is FlowResultType.ABORT
    assert res_dup["reason"] == "already_configured"

    # Successful reconfigure to a new IP and port
    result2 = await mock_config_entry.start_reconfigure_flow(hass)
    with patch("custom_components.tizen_ambilight.async_setup_entry", return_value=True):
        res_ok = await hass.config_entries.flow.async_configure(
            result2["flow_id"],
            {CONF_HOST: "192.168.178.77", CONF_PORT: 8766, CONF_SCAN_INTERVAL: 15},
        )
        await hass.async_block_till_done()

    assert res_ok["type"] is FlowResultType.ABORT
    assert res_ok["reason"] == "reconfigure_successful"
    assert mock_config_entry.unique_id == "192.168.178.77:8766"
    assert mock_config_entry.data[CONF_HOST] == "192.168.178.77"
    assert mock_config_entry.data[CONF_PORT] == 8766
    assert mock_config_entry.data[CONF_SCAN_INTERVAL] == 15
    assert mock_config_entry.options[CONF_SCAN_INTERVAL] == 15


async def test_reconfigure_flow_errors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test error handling in reconfigure flow."""
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reconfigure_flow(hass)

    with patch(
        "custom_components.tizen_ambilight.api.TizenAmbilightApiClient.async_health",
        side_effect=TizenAmbilightConnectionError("offline"),
    ):
        res_err = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.178.99", CONF_PORT: 8765, CONF_SCAN_INTERVAL: 5},
        )
    assert res_err["type"] is FlowResultType.FORM
    assert res_err["errors"] == {"base": "cannot_connect"}


async def test_options_flow(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: FakeTizenAmbilightState,
) -> None:
    """Test options flow updates scan_interval and reloads integration."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_SCAN_INTERVAL: 20},
    )
    await hass.async_block_till_done()

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options == {CONF_SCAN_INTERVAL: 20}
    coordinator = mock_config_entry.runtime_data.coordinator
    assert coordinator.update_interval is not None
    assert coordinator.update_interval.total_seconds() == 20

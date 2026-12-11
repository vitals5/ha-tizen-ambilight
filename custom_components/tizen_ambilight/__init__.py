"""TizenAmbilight Home Assistant integration."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import (
    TizenAmbilightApiClient,
    TizenAmbilightApiError,
    validate_flat_config_payload,
)
from .const import (
    ATTR_ACTION,
    ATTR_ENTRY_ID,
    ATTR_SETTINGS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    PLATFORMS,
    SERVICE_SEND_ACTION,
    SERVICE_SET_CONFIG,
    VALID_ACTIONS,
)
from .coordinator import (
    TizenAmbilightConfigEntry,
    TizenAmbilightCoordinator,
    TizenAmbilightRuntimeData,
)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SET_CONFIG_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): str,
        vol.Required(ATTR_SETTINGS): dict,
    }
)

SEND_ACTION_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): str,
        vol.Required(ATTR_ACTION): vol.In(VALID_ACTIONS),
    }
)


def _resolve_coordinator(hass: HomeAssistant, entry_id: str | None) -> TizenAmbilightCoordinator:
    """Resolve the target coordinator from an explicit entry_id or single loaded entry."""
    if entry_id:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="entry_not_found",
                translation_placeholders={"entry_id": entry_id},
            )
        return entry.runtime_data.coordinator

    loaded_entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    if not loaded_entries:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="no_active_entry",
        )
    if len(loaded_entries) > 1:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="multiple_entries",
        )
    return loaded_entries[0].runtime_data.coordinator


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register domain-level services for TizenAmbilight."""

    async def async_handle_set_config(call: ServiceCall) -> ServiceResponse:
        """Apply an atomic flat config patch to the TV."""
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        raw_settings = call.data[ATTR_SETTINGS]
        if not raw_settings:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_settings",
                translation_placeholders={"error": "settings must not be empty"},
            )
        try:
            cleaned = validate_flat_config_payload(raw_settings)
        except TizenAmbilightApiError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_settings",
                translation_placeholders={"error": str(err)},
            ) from err

        resp = await coordinator.async_apply_config(cleaned)
        return resp if call.return_response else None

    async def async_handle_send_action(call: ServiceCall) -> ServiceResponse:
        """Trigger a named action on the TV."""
        coordinator = _resolve_coordinator(hass, call.data.get(ATTR_ENTRY_ID))
        action = str(call.data[ATTR_ACTION])
        resp = await coordinator.async_send_action(action)
        return resp if call.return_response else None

    if not hass.services.has_service(DOMAIN, SERVICE_SET_CONFIG):
        hass.services.async_register(
            DOMAIN,
            SERVICE_SET_CONFIG,
            async_handle_set_config,
            schema=SET_CONFIG_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SEND_ACTION):
        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND_ACTION,
            async_handle_send_action,
            schema=SEND_ACTION_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: TizenAmbilightConfigEntry) -> bool:
    """Set up TizenAmbilight from a config entry."""
    host = str(entry.data[CONF_HOST])
    port = int(entry.data.get(CONF_PORT, DEFAULT_PORT))
    scan_interval = int(
        entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
    )

    client = TizenAmbilightApiClient(host, port, async_get_clientsession(hass))
    coordinator = TizenAmbilightCoordinator(hass, entry, client, scan_interval)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = TizenAmbilightRuntimeData(
        client=client,
        coordinator=coordinator,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TizenAmbilightConfigEntry) -> bool:
    """Unload a TizenAmbilight config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

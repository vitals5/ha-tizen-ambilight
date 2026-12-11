"""Config flow, reconfigure flow, and options flow for TizenAmbilight."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    TizenAmbilightApiClient,
    TizenAmbilightApiError,
    TizenAmbilightConnectionError,
)
from .const import (
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_PORT,
    MAX_SCAN_INTERVAL,
    MIN_PORT,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class InvalidResponseError(Exception):
    """Raised when the target device does not identify as TizenAmbilight."""


async def _async_validate_input(hass: HomeAssistant, host: str, port: int) -> dict[str, Any]:
    """Validate host and port by querying GET /api/health."""
    cleaned_host = host.strip()
    if not cleaned_host:
        raise TizenAmbilightConnectionError("Host must not be empty")

    client = TizenAmbilightApiClient(cleaned_host, port, async_get_clientsession(hass))
    health = await client.async_health()
    app_name = str(health.get("app", ""))
    if health.get("ok") is not True or "TizenAmbilight" not in app_name:
        raise InvalidResponseError(
            f"Unexpected /api/health payload: ok={health.get('ok')}, app={app_name!r}"
        )
    return health


def _build_title(health: dict[str, Any], host: str) -> str:
    """Build a friendly config entry title from /api/health."""
    model = str(health.get("model") or "").strip()
    return f"TizenAmbilight ({model})" if model else f"TizenAmbilight ({host})"


class TizenAmbilightConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for TizenAmbilight."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle initial setup via UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input[CONF_PORT])
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])

            try:
                health = await _async_validate_input(self.hass, host, port)
            except TizenAmbilightConnectionError:
                errors["base"] = "cannot_connect"
            except (TizenAmbilightApiError, InvalidResponseError):
                errors["base"] = "invalid_response"
            except Exception:
                _LOGGER.exception("Unexpected error validating TizenAmbilight connection")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(f"{host.lower()}:{port}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=_build_title(health, host),
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )

        default_host = str(user_input.get(CONF_HOST, "")) if user_input else vol.UNDEFINED
        default_port = int(user_input.get(CONF_PORT, DEFAULT_PORT)) if user_input else DEFAULT_PORT
        default_scan = (
            int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
            if user_input
            else DEFAULT_SCAN_INTERVAL
        )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=default_host): str,
                vol.Required(CONF_PORT, default=default_port): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_PORT, max=MAX_PORT)
                ),
                vol.Required(CONF_SCAN_INTERVAL, default=default_scan): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguring host, port, and scan interval for an existing entry."""
        reconfigure_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input[CONF_PORT])
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])

            try:
                health = await _async_validate_input(self.hass, host, port)
            except TizenAmbilightConnectionError:
                errors["base"] = "cannot_connect"
            except (TizenAmbilightApiError, InvalidResponseError):
                errors["base"] = "invalid_response"
            except Exception:
                _LOGGER.exception("Unexpected error during TizenAmbilight reconfigure")
                errors["base"] = "unknown"
            else:
                new_unique_id = f"{host.lower()}:{port}"
                if new_unique_id != reconfigure_entry.unique_id and any(
                    entry.unique_id == new_unique_id
                    and entry.entry_id != reconfigure_entry.entry_id
                    for entry in self._async_current_entries()
                ):
                    return self.async_abort(reason="already_configured")

                new_options = dict(reconfigure_entry.options)
                if CONF_SCAN_INTERVAL in new_options:
                    new_options[CONF_SCAN_INTERVAL] = scan_interval

                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    unique_id=new_unique_id,
                    title=_build_title(health, host),
                    data_updates={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                    options=new_options,
                )

        default_host = (
            str(user_input.get(CONF_HOST, ""))
            if user_input
            else str(reconfigure_entry.data.get(CONF_HOST, ""))
        )
        default_port = (
            int(user_input.get(CONF_PORT, DEFAULT_PORT))
            if user_input
            else int(reconfigure_entry.data.get(CONF_PORT, DEFAULT_PORT))
        )
        default_scan = (
            int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
            if user_input
            else int(
                reconfigure_entry.options.get(
                    CONF_SCAN_INTERVAL,
                    reconfigure_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                )
            )
        )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=default_host): str,
                vol.Required(CONF_PORT, default=default_port): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_PORT, max=MAX_PORT)
                ),
                vol.Required(CONF_SCAN_INTERVAL, default=default_scan): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                ),
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> TizenAmbilightOptionsFlow:
        """Create the options flow handler."""
        return TizenAmbilightOptionsFlow()


class TizenAmbilightOptionsFlow(OptionsFlowWithReload):
    """Handle options flow for TizenAmbilight."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manage polling options."""
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])},
            )

        current_scan = int(
            self.config_entry.options.get(
                CONF_SCAN_INTERVAL,
                self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current_scan): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

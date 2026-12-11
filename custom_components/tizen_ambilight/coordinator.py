"""DataUpdateCoordinator and runtime data types for TizenAmbilight."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    TizenAmbilightApiClient,
    TizenAmbilightApiError,
    TizenAmbilightConnectionError,
)
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class TizenAmbilightData:
    """Latest status and configuration snapshot from the TV."""

    status: dict[str, Any]
    config: dict[str, Any]


@dataclass(slots=True)
class TizenAmbilightRuntimeData:
    """Runtime objects stored on the config entry."""

    client: TizenAmbilightApiClient
    coordinator: TizenAmbilightCoordinator


type TizenAmbilightConfigEntry = ConfigEntry[TizenAmbilightRuntimeData]


class TizenAmbilightCoordinator(DataUpdateCoordinator[TizenAmbilightData]):
    """Coordinator polling /api/status and /api/config from TizenAmbilight."""

    config_entry: TizenAmbilightConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: TizenAmbilightConfigEntry,
        client: TizenAmbilightApiClient,
        scan_interval: int,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client

    async def _async_update_data(self) -> TizenAmbilightData:
        """Fetch live status and runtime configuration in parallel."""
        try:
            status, config = await asyncio.gather(
                self.client.async_get_status(),
                self.client.async_get_config(),
            )
        except (TizenAmbilightConnectionError, TizenAmbilightApiError) as err:
            raise UpdateFailed(f"Failed to update TizenAmbilight data: {err}") from err

        return TizenAmbilightData(status=status, config=config)

    async def async_apply_config(self, patch: Mapping[str, Any]) -> dict[str, Any]:
        """Apply a config patch on the TV, push updated config, and refresh status."""
        try:
            resp = await self.client.async_set_config(patch)
        except TizenAmbilightConnectionError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err
        except TizenAmbilightApiError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="api_error",
                translation_placeholders={"error": str(err)},
            ) from err

        new_config = resp.get("config")
        if isinstance(new_config, dict) and self.data is not None:
            self.async_set_updated_data(
                TizenAmbilightData(status=self.data.status, config=new_config)
            )
        await self.async_request_refresh()
        return resp

    async def async_send_action(self, action: str) -> dict[str, Any]:
        """Send an action command to the TV, push updated config, and refresh status."""
        try:
            resp = await self.client.async_action(action)
        except TizenAmbilightConnectionError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err
        except TizenAmbilightApiError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="api_error",
                translation_placeholders={"error": str(err)},
            ) from err

        new_config = resp.get("config")
        if isinstance(new_config, dict) and self.data is not None:
            self.async_set_updated_data(
                TizenAmbilightData(status=self.data.status, config=new_config)
            )
        await self.async_request_refresh()
        return resp

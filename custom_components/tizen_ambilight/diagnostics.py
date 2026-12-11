"""Diagnostics support for TizenAmbilight."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import TizenAmbilightConfigEntry

TO_REDACT = {"password", "token", "api_key", "secret"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: TizenAmbilightConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a TizenAmbilight config entry."""
    coordinator = entry.runtime_data.coordinator
    data = coordinator.data

    return {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "update_interval_s": (
                coordinator.update_interval.total_seconds()
                if coordinator.update_interval is not None
                else None
            ),
        },
        "status": async_redact_data(dict(data.status), TO_REDACT) if data else None,
        "config": async_redact_data(dict(data.config), TO_REDACT) if data else None,
    }

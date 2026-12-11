"""TizenAmbilight Home Assistant integration.

See LASTENHEFT.md in the repository root for the full implementation specification.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up TizenAmbilight from a config entry (scaffold stub)."""
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry (scaffold stub)."""
    return True

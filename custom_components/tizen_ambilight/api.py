"""Async HTTP REST API client for TizenAmbilight."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import API_TIMEOUT, MAX_BODY_BYTES, VALID_ACTIONS

ConfigPrimitive = str | int | float | bool


class TizenAmbilightError(Exception):
    """Base exception for TizenAmbilight API errors."""


class TizenAmbilightConnectionError(TizenAmbilightError):
    """Exception raised when connecting to the TV fails or times out."""


class TizenAmbilightApiError(TizenAmbilightError):
    """Exception raised when the TV API returns an error or invalid payload."""


def format_base_url(host: str, port: int) -> str:
    """Build the HTTP base URL, bracketing IPv6 literals if needed."""
    cleaned_host = host.strip()
    if ":" in cleaned_host and not cleaned_host.startswith("["):
        cleaned_host = f"[{cleaned_host}]"
    return f"http://{cleaned_host}:{port}"


def validate_flat_config_payload(patch: Mapping[str, Any]) -> dict[str, ConfigPrimitive]:
    """Validate that a config patch contains only flat primitive JSON values."""
    if not isinstance(patch, Mapping):
        raise TizenAmbilightApiError("Config patch must be a mapping")

    cleaned: dict[str, ConfigPrimitive] = {}
    for key, value in patch.items():
        if not isinstance(key, str) or not key:
            raise TizenAmbilightApiError("Config keys must be non-empty strings")
        if (
            value is None
            or isinstance(value, (dict, list))
            or not isinstance(value, (str, int, float, bool))
        ):
            raise TizenAmbilightApiError(
                f"Config key '{key}' must be a primitive (str, int, float, bool); "
                f"got {type(value).__name__}"
            )
        if isinstance(value, float) and not math.isfinite(value):
            raise TizenAmbilightApiError(f"Config key '{key}' must be a finite number")
        cleaned[key] = value

    encoded = json.dumps(cleaned, allow_nan=False).encode("utf-8")
    if len(encoded) > MAX_BODY_BYTES:
        raise TizenAmbilightApiError(
            f"Payload size {len(encoded)} bytes exceeds {MAX_BODY_BYTES} byte limit"
        )

    return cleaned


class TizenAmbilightApiClient:
    """Async REST client for the embedded TizenAmbilight v16+ HTTP API."""

    def __init__(
        self,
        host: str,
        port: int,
        session: ClientSession,
        timeout: float = API_TIMEOUT,
    ) -> None:
        """Initialize the API client."""
        self._host = host.strip()
        self._port = port
        self._base_url = format_base_url(self._host, port)
        self._session = session
        self._timeout = timeout

    @property
    def base_url(self) -> str:
        """Return the base URL."""
        return self._base_url

    async def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request and parse the JSON response."""
        url = f"{self._base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                json=payload,
                timeout=ClientTimeout(total=self._timeout),
            ) as resp:
                status_code = resp.status
                raw_bytes = await resp.read()
        except (TimeoutError, ClientError) as err:
            raise TizenAmbilightConnectionError(
                f"Error communicating with TizenAmbilight at {url}: {err}"
            ) from err

        try:
            data = json.loads(raw_bytes)
        except ValueError as err:
            raise TizenAmbilightApiError(
                f"Invalid JSON from {method} {path} (HTTP {status_code}): {err}"
            ) from err

        if not isinstance(data, dict):
            raise TizenAmbilightApiError(
                f"Expected JSON object from {method} {path}, got {type(data).__name__}"
            )

        if status_code != 200:
            err_msg = data.get("error") or f"HTTP {status_code}"
            raise TizenAmbilightApiError(f"HTTP {status_code} from {method} {path}: {err_msg}")

        if data.get("ok") is False:
            err_msg = data.get("error") or "unknown error"
            raise TizenAmbilightApiError(f"API error from {method} {path}: {err_msg}")

        return data

    async def async_health(self) -> dict[str, Any]:
        """Fetch GET /api/health."""
        return await self._request("GET", "/api/health")

    async def async_get_status(self) -> dict[str, Any]:
        """Fetch GET /api/status."""
        return await self._request("GET", "/api/status")

    async def async_get_config(self) -> dict[str, Any]:
        """Fetch GET /api/config."""
        return await self._request("GET", "/api/config")

    async def async_set_config(self, patch: Mapping[str, Any]) -> dict[str, Any]:
        """Send a flat partial config update via POST /api/config."""
        cleaned = validate_flat_config_payload(patch)
        return await self._request("POST", "/api/config", payload=cleaned)

    async def async_action(self, action: str) -> dict[str, Any]:
        """Trigger a named action via POST /api/action."""
        normalized = action.strip().lower()
        if normalized not in VALID_ACTIONS:
            raise TizenAmbilightApiError(f"Unsupported action '{action}'")
        return await self._request("POST", "/api/action", payload={"action": normalized})

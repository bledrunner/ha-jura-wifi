"""Diagnostics with the pairing secrets redacted."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from . import JuraConfigEntry
from .const import CONF_AUTH_HASH, CONF_CONN_ID

TO_REDACT = {CONF_AUTH_HASH, CONF_CONN_ID, CONF_HOST, "new_hash"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: JuraConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "data": None
        if data is None
        else {
            "snapshot": async_redact_data(asdict(data.snapshot), TO_REDACT),
            "last_success": data.last_success.isoformat(),
            "last_attempt": data.last_attempt.isoformat(),
            "last_error": data.last_error,
        },
    }

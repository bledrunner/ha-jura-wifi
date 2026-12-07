"""JURA WiFi (read-only): maintenance and status values via local TCP port 51515."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later

from .const import FIRST_REFRESH_DELAY
from .coordinator import JuraCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

type JuraConfigEntry = ConfigEntry[JuraCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: JuraConfigEntry) -> bool:
    coordinator = JuraCoordinator(hass, entry)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Deliberately no async_config_entry_first_refresh: on failure HA would
    # retry the setup at short intervals and disturb the J.O.E. app.
    # The first poll is delayed because right after another session (e.g. the
    # test in the config flow) the machine rejects with @hp5:02.
    async def _first(_now) -> None:
        await coordinator.async_refresh()

    entry.async_on_unload(async_call_later(hass, FIRST_REFRESH_DELAY, _first))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: JuraConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

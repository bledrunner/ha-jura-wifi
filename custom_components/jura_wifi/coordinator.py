"""Polling coordinator: rare, short, failures stay silent until the next interval."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from . import api
from .const import (
    CONF_AUTH_HASH,
    CONF_CONN_ID,
    CONF_MACHINE_TYPE,
    DOMAIN,
    MAX_STALE,
    MAX_STATUS_AGE,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class JuraData:
    snapshot: api.JuraSnapshot
    last_success: datetime
    last_attempt: datetime
    last_error: str | None


class JuraCoordinator(DataUpdateCoordinator[JuraData]):
    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self._profile = None
        self._auth_strikes = 0

    async def _async_update_data(self) -> JuraData:
        entry = self.config_entry
        if self._profile is None:
            self._profile = await self.hass.async_add_executor_job(
                api.get_profile, entry.data.get(CONF_MACHINE_TYPE)
            )
        now = dt_util.utcnow()
        try:
            snap = await self.hass.async_add_executor_job(
                api.fetch,
                entry.data[CONF_HOST],
                entry.data[CONF_CONN_ID],
                entry.data[CONF_AUTH_HASH],
                self._profile,
            )
        except api.JuraAuthLost as exc:
            # Only ask for re-pairing after the second @hp5:01 in a row.
            self._auth_strikes += 1
            if self._auth_strikes < 2:
                exc = api.JuraBusy(f"pairing rejected ({exc}), attempt {self._auth_strikes}")
                return self._keep_old(now, exc)
            raise ConfigEntryAuthFailed(
                f"Pairing rejected by the machine ({exc}), please pair again"
            ) from exc
        except api.JuraBusy as exc:
            return self._keep_old(now, exc)

        self._auth_strikes = 0

        if snap.new_hash and snap.new_hash != entry.data[CONF_AUTH_HASH]:
            self.hass.config_entries.async_update_entry(
                entry, data={**entry.data, CONF_AUTH_HASH: snap.new_hash}
            )
        return JuraData(snap, now, now, None)

    def _keep_old(self, now: datetime, exc: Exception) -> JuraData:
        """App open, @hp5:02, reset: skip silently, try again next interval."""
        old = self.data
        _LOGGER.debug("JURA not reachable, next attempt at the next interval: %s", exc)
        if old is not None and now - old.last_success < MAX_STALE:
            return JuraData(old.snapshot, old.last_success, now, str(exc))
        raise UpdateFailed(f"JURA not reachable: {exc}") from exc

    def is_fresh(self) -> bool:
        """Show momentary values (status) only while the last poll is recent."""
        d = self.data
        return d is not None and dt_util.utcnow() - d.last_success < MAX_STATUS_AGE

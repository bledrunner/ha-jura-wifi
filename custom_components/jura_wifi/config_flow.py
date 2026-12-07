"""Setup: reuse an existing pairing or pair anew at the machine."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import api
from .const import (
    CONF_AUTH_HASH,
    CONF_CONN_ID,
    CONF_MACHINE_TYPE,
    DEFAULT_MACHINE_TYPE,
    DEFAULT_NAME,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class JuraWifiConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._base: dict[str, Any] = {}
        self._conn_id: str | None = None  # on reauth keep using the existing connection id

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(f"jura_wifi_{host}")
            self._abort_if_unique_id_configured()
            self._base = {
                CONF_NAME: user_input.get(CONF_NAME) or DEFAULT_NAME,
                CONF_HOST: host,
                CONF_MACHINE_TYPE: user_input.get(CONF_MACHINE_TYPE) or DEFAULT_MACHINE_TYPE,
            }
            profile = await self.hass.async_add_executor_job(
                api.get_profile, self._base[CONF_MACHINE_TYPE]
            )
            if profile is None:
                errors[CONF_MACHINE_TYPE] = "unknown_machine_type"
                return self._show_user_form(user_input, errors)
            conn_id = (user_input.get(CONF_CONN_ID) or "").strip()
            auth_hash = (user_input.get(CONF_AUTH_HASH) or "").strip()
            if not conn_id or not auth_hash:
                return await self.async_step_pair()
            data = {**self._base, CONF_CONN_ID: conn_id, CONF_AUTH_HASH: auth_hash}
            err = await self._test(data)
            if err is None:
                return self.async_create_entry(title=self._base[CONF_NAME], data=data)
            errors["base"] = err

        return self._show_user_form(user_input, errors)

    def _show_user_form(
        self, user_input: dict[str, Any] | None, errors: dict[str, str]
    ) -> ConfigFlowResult:
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_MACHINE_TYPE, default=DEFAULT_MACHINE_TYPE): str,
                vol.Optional(CONF_CONN_ID): str,
                vol.Optional(CONF_AUTH_HASH): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        if user_input:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pair anew. The user confirms "Connect" on the machine display with OK."""
        errors: dict[str, str] = {}
        if user_input is not None:
            profile = await self.hass.async_add_executor_job(
                api.get_profile, self._base.get(CONF_MACHINE_TYPE)
            )
            try:
                conn_id, auth_hash = await self.hass.async_add_executor_job(
                    api.pair, self._base[CONF_HOST], profile, self._conn_id
                )
            except api.JuraBusy as exc:
                _LOGGER.warning("JURA pairing failed: %s", exc)
                errors["base"] = "pair_failed"
            else:
                data = {**self._base, CONF_CONN_ID: conn_id, CONF_AUTH_HASH: auth_hash}
                if self.source == "reauth":
                    return self.async_update_reload_and_abort(
                        self._get_reauth_entry(), data=data
                    )
                return self.async_create_entry(title=self._base[CONF_NAME], data=data)
        return self.async_show_form(step_id="pair", data_schema=vol.Schema({}), errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        self._base = {
            CONF_NAME: entry_data.get(CONF_NAME, DEFAULT_NAME),
            CONF_HOST: entry_data[CONF_HOST],
            CONF_MACHINE_TYPE: entry_data.get(CONF_MACHINE_TYPE, DEFAULT_MACHINE_TYPE),
        }
        self._conn_id = entry_data.get(CONF_CONN_ID)
        return await self.async_step_pair()

    async def _test(self, data: dict[str, Any]) -> str | None:
        profile = await self.hass.async_add_executor_job(
            api.get_profile, data.get(CONF_MACHINE_TYPE)
        )
        try:
            await self.hass.async_add_executor_job(
                api.fetch, data[CONF_HOST], data[CONF_CONN_ID], data[CONF_AUTH_HASH], profile
            )
        except api.JuraAuthLost:
            return "invalid_auth"
        except api.JuraBusy as exc:
            _LOGGER.warning("JURA connection test failed: %s", exc)
            return "cannot_connect"
        return None

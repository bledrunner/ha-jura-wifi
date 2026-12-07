"""Common base of the JURA entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_MACHINE_TYPE, DOMAIN
from .coordinator import JuraCoordinator


class JuraEntity(CoordinatorEntity[JuraCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: JuraCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._key = key
        # The key is part of the unique_id and must never change.
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="JURA",
            model=entry.data.get(CONF_MACHINE_TYPE) or None,
        )

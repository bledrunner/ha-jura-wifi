"""Binary sensors from the pushed @TF status frame."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import JuraConfigEntry
from .coordinator import JuraCoordinator, JuraData
from .entity import JuraEntity


def _flag(name: str) -> Callable[[JuraData], bool]:
    def fn(d: JuraData) -> bool:
        s = d.snapshot
        return name in s.info or name in s.process or name in s.errors

    return fn


@dataclass(frozen=True, kw_only=True)
class JuraBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[JuraData], bool]


BINARY_SENSORS = [
    JuraBinaryDescription(
        key="coffee_ready",
        translation_key="coffee_ready",
        icon="mdi:coffee",
        value_fn=_flag("coffee_ready"),
    ),
    JuraBinaryDescription(
        key="energy_save",
        translation_key="energy_save",
        icon="mdi:leaf",
        value_fn=_flag("energy_safe"),
    ),
    JuraBinaryDescription(
        key="filter_active",
        translation_key="filter_active",
        icon="mdi:filter-check",
        value_fn=_flag("active_rf_filter"),
    ),
    JuraBinaryDescription(
        key="error",
        translation_key="error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: bool(d.snapshot.errors),
    ),
    JuraBinaryDescription(
        key="maintenance_due",
        translation_key="maintenance_due",
        device_class=BinarySensorDeviceClass.PROBLEM,
        icon="mdi:wrench-clock",
        value_fn=lambda d: bool(d.snapshot.process),
    ),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: JuraConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(JuraBinary(coordinator, d) for d in BINARY_SENSORS)


class JuraBinary(JuraEntity, BinarySensorEntity):
    entity_description: JuraBinaryDescription

    def __init__(self, coordinator: JuraCoordinator, description: JuraBinaryDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.is_fresh()

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

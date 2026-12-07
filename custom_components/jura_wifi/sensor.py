"""Sensors: maintenance in %, maintenance counters, brews per product, messages."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import JuraConfigEntry
from .const import KNOWN_PRODUCTS
from .coordinator import JuraCoordinator, JuraData
from .entity import JuraEntity

NO_DISPLAY = 255  # machine does not show this value (e.g. descale while a filter is active)

MESSAGE_OK = "ok"
MESSAGE_MAINTENANCE = "maintenance_due"
MESSAGE_ERROR = "error"


@dataclass(frozen=True, kw_only=True)
class JuraSensorDescription(SensorEntityDescription):
    value_fn: Callable[[JuraData], Any]
    attrs_fn: Callable[[JuraData], dict[str, Any]] | None = None
    status_value: bool = False  # momentary value: only available after a recent poll


def _pct(name: str) -> Callable[[JuraData], int | None]:
    def fn(d: JuraData) -> int | None:
        v = d.snapshot.percent.get(name)
        return None if v is None or v == NO_DISPLAY else v

    return fn


def _pct_attrs(name: str) -> Callable[[JuraData], dict[str, Any]]:
    def fn(d: JuraData) -> dict[str, Any]:
        v = d.snapshot.percent.get(name)
        return {"raw_value": v, "displayed": v is not None and v != NO_DISPLAY}

    return fn


def _cnt(name: str) -> Callable[[JuraData], int | None]:
    return lambda d: d.snapshot.counters.get(name)


def _messages(d: JuraData) -> str:
    s = d.snapshot
    if s.errors:
        return MESSAGE_ERROR
    if s.process:
        return MESSAGE_MAINTENANCE
    return MESSAGE_OK


PERCENT_SENSORS = [
    JuraSensorDescription(
        key=f"pct_{key}",
        translation_key=key,
        icon=icon,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_pct(field),
        attrs_fn=_pct_attrs(field),
    )
    for key, field, icon in (
        ("cleaning", "cleaning", "mdi:coffee-maker-check"),
        ("filter", "filter_change", "mdi:filter"),
        ("descale", "descale", "mdi:water-opacity"),
    )
]

COUNTER_SENSORS = [
    JuraSensorDescription(
        key=f"cnt_{field}",
        translation_key=f"count_{field}",
        icon="mdi:counter",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_cnt(field),
    )
    for field in (
        "cleaning",
        "filter_change",
        "descale",
        "cappu_clean",
        "cappu_rinse",
        "coffee_rinse",
    )
]

OTHER_SENSORS = [
    JuraSensorDescription(
        key="brews_total",
        translation_key="brews_total",
        icon="mdi:coffee",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: d.snapshot.total_brews,
    ),
    JuraSensorDescription(
        key="messages",
        translation_key="messages",
        icon="mdi:message-alert-outline",
        device_class=SensorDeviceClass.ENUM,
        options=[MESSAGE_OK, MESSAGE_MAINTENANCE, MESSAGE_ERROR],
        status_value=True,
        value_fn=_messages,
        attrs_fn=lambda d: {
            "errors": d.snapshot.errors,
            "maintenance": d.snapshot.process,
            "info": d.snapshot.info,
            "status_bits": d.snapshot.status_hex,
        },
    ),
    JuraSensorDescription(
        key="last_success",
        translation_key="last_success",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.last_success,
        attrs_fn=lambda d: {
            "last_attempt": d.last_attempt.isoformat(),
            "last_error": d.last_error,
        },
    ),
]


def _product_description(name: str) -> JuraSensorDescription:
    if name in KNOWN_PRODUCTS:
        naming: dict[str, Any] = {"translation_key": f"brews_{name}"}
    else:  # product without translation: plain English fallback name
        naming = {"name": f"Brews {name.replace('_', ' ')}"}
    return JuraSensorDescription(
        key=f"brews_{name}",
        **naming,
        icon="mdi:coffee-outline",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d, n=name: d.snapshot.products.get(n),
    )


async def async_setup_entry(
    hass: HomeAssistant, entry: JuraConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        JuraSensor(coordinator, desc)
        for desc in (*PERCENT_SENSORS, *COUNTER_SENSORS, *OTHER_SENSORS)
    )

    # Product sensors are created once the machine has reported them.
    known: set[str] = set()

    @callback
    def _add_products() -> None:
        data = coordinator.data
        if data is None:
            return
        new = [n for n in data.snapshot.products if n not in known]
        if not new:
            return
        known.update(new)
        async_add_entities(JuraSensor(coordinator, _product_description(n)) for n in new)

    _add_products()
    entry.async_on_unload(coordinator.async_add_listener(_add_products))


class JuraSensor(JuraEntity, SensorEntity):
    entity_description: JuraSensorDescription

    def __init__(self, coordinator: JuraCoordinator, description: JuraSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        if self.entity_description.status_value and not self.coordinator.is_fresh():
            return False
        return super().available

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        if fn is None or self.coordinator.data is None:
            return None
        return fn(self.coordinator.data)

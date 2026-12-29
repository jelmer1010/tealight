"""Battery and measurements."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .candle import CandleConfigEntry
from .entity import CandleEntity
from .protocol import State


@dataclass(frozen=True, kw_only=True)
class CandleSensorDescription(SensorEntityDescription):
    """A sensor, and where to find its value."""

    value: Callable[[State], float]


SENSORS = (
    CandleSensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=PERCENTAGE,
        value=lambda state: state.battery,
    ),
    CandleSensorDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
        value=lambda state: state.battery_mv / 1000,
    ),
    CandleSensorDescription(
        key="led_current",
        translation_key="led_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfElectricCurrent.MILLIAMPERE,
        suggested_display_precision=1,
        value=lambda state: state.led_ua / 1000,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CandleConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    async_add_entities(CandleSensor(entry.runtime_data, sensor) for sensor in SENSORS)


class CandleSensor(CandleEntity, SensorEntity):
    """A number from the broadcast."""

    entity_description: CandleSensorDescription

    @property
    def native_value(self) -> float | None:
        """The last value."""
        if not self.available:
            return None
        return self.entity_description.value(self.state_now)

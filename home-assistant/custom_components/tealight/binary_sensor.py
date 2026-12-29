"""Dock and faults."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .candle import CandleConfigEntry
from .entity import CandleEntity
from .protocol import State


@dataclass(frozen=True, kw_only=True)
class CandleBinaryDescription(BinarySensorEntityDescription):
    """A yes or no, and where to find it."""

    value: Callable[[State], bool]


SENSORS = (
    CandleBinaryDescription(
        key="docked",
        translation_key="docked",
        device_class=BinarySensorDeviceClass.PLUG,
        value=lambda state: state.docked,
    ),
    CandleBinaryDescription(
        key="led_fault",
        translation_key="led_fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda state: state.led_fault,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CandleConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    async_add_entities(CandleBinary(entry.runtime_data, sensor) for sensor in SENSORS)


class CandleBinary(CandleEntity, BinarySensorEntity):
    """A yes or no from the broadcast."""

    entity_description: CandleBinaryDescription

    @property
    def is_on(self) -> bool | None:
        """The last value."""
        if not self.available:
            return None
        return self.entity_description.value(self.state_now)

"""How much the flame flickers."""

from __future__ import annotations

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .candle import CandleConfigEntry
from .entity import CandleEntity

FLICKER = NumberEntityDescription(
    key="flicker",
    translation_key="flicker",
    entity_category=EntityCategory.CONFIG,
    native_unit_of_measurement=PERCENTAGE,
    native_min_value=0,
    native_max_value=100,
    native_step=1,
    mode=NumberMode.SLIDER,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CandleConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the flicker setting."""
    async_add_entities([Flicker(entry.runtime_data, FLICKER)])


class Flicker(CandleEntity, NumberEntity):
    """0 % is a steady light."""

    @property
    def native_value(self) -> float | None:
        """In percent; the candle counts to 255."""
        return round(self.state_now.flicker / 2.55) if self.available else None

    async def async_set_native_value(self, value: float) -> None:
        """Change it, also while the flame is off."""
        self.coordinator.set_flame(flicker=round(value * 2.55))

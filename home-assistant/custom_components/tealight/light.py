"""The flame."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
    LightEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .candle import CandleConfigEntry
from .entity import CandleEntity

FLAME = LightEntityDescription(key="flame", translation_key="flame", name=None)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CandleConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the flame."""
    async_add_entities([Flame(entry.runtime_data, FLAME)])


class Flame(CandleEntity, LightEntity):
    """The flame."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    @property
    def is_on(self) -> bool | None:
        """On the dock it is dark, whatever the setting."""
        if not self.available:
            return None
        return self.state_now.on and not self.state_now.docked

    @property
    def brightness(self) -> int | None:
        """1 to 255, the same scale as the candle."""
        return self.state_now.brightness if self.available else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Light it."""
        if ATTR_BRIGHTNESS in kwargs:
            self.coordinator.set_flame(on=True, brightness=kwargs[ATTR_BRIGHTNESS])
        else:
            self.coordinator.set_flame(on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Put it out."""
        self.coordinator.set_flame(on=False)

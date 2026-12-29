"""LED tealights over Bluetooth."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .candle import Candle, CandleConfigEntry

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: CandleConfigEntry) -> bool:
    """Set up one candle. It may be out of reach or in storage."""
    entry.runtime_data = candle = Candle(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(candle.async_start())
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CandleConfigEntry) -> bool:
    """Remove one candle."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

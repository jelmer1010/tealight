"""Find a candle, or put it away."""

from __future__ import annotations

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .candle import CandleConfigEntry
from .entity import CandleEntity
from .protocol import FIND, STORE

BUTTONS = {
    FIND: ButtonEntityDescription(
        key="find",
        translation_key="find",
        device_class=ButtonDeviceClass.IDENTIFY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    STORE: ButtonEntityDescription(
        key="store",
        translation_key="store",
        entity_category=EntityCategory.CONFIG,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CandleConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons."""
    async_add_entities(
        CandleButton(entry.runtime_data, description, number)
        for number, description in BUTTONS.items()
    )


class CandleButton(CandleEntity, ButtonEntity):
    """Sends a command."""

    def __init__(self, candle, description, number: int) -> None:
        """Remember which command."""
        super().__init__(candle, description)
        self._number = number

    async def async_press(self) -> None:
        """Send it."""
        if self._number == STORE and self.state_now.docked:
            raise ServiceValidationError(
                f"{self.coordinator.name} is on the dock. Lift it off to store it."
            )
        await self.coordinator.command(self._number)

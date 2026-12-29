"""What all entities of a candle share."""

from __future__ import annotations

from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothCoordinatorEntity,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityDescription

from .candle import Candle
from .protocol import State


class CandleEntity(PassiveBluetoothCoordinatorEntity[Candle]):
    """Something of a candle."""

    _attr_has_entity_name = True

    def __init__(self, candle: Candle, description: EntityDescription) -> None:
        """Tie the entity to its candle."""
        super().__init__(candle)
        self.entity_description = description
        self._attr_unique_id = f"{candle.address}-{description.key}"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, candle.address)},
            name=candle.name,
            model="LED tealight v3.0",
        )

    @property
    def state_now(self) -> State:
        """The candle's state. Home Assistant only asks for it while available."""
        return self.coordinator.state

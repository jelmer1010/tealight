"""One candle: reads its broadcasts, and connects for a moment to change something.

A Bluetooth proxy has room for a few connections and there may be dozens of candles, so
nobody stays connected. The candle is always right: it lights itself when it is lifted
off the dock, and a phone can change it too.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from dataclasses import replace
import logging
from time import monotonic
from typing import Any

from bleak import BleakClient
from bleak.exc import BleakError
import bleak_retry_connector
from bleak_retry_connector import establish_connection

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothDataUpdateCoordinator,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .protocol import COMMAND, DOMAIN, FLAME, STORE, State, flame, name, parse

_LOGGER = logging.getLogger(__name__)

PARALLEL = 3  # connections at a time through one proxy; an ESP32-C3 has room for 5
PERIOD = 1.005  # seconds between two broadcasts, with the random 0 to 10 ms in it
HEAD_START = 0.1  # seconds that a proxy needs before it listens for the right candle
HEARD = 10  # seconds; only connect to a candle that was heard this recently
KEEP = 600  # seconds that a new setting waits for a candle out of reach
ERRORS = (BleakError, TimeoutError, EOFError)

type CandleConfigEntry = ConfigEntry[Candle]


class Proxy:
    """Shares one Bluetooth proxy between the candles.

    It can connect to one candle at a time, and has to wait for a broadcast of that one.
    Broadcasts come at a steady pace, so we know who is next. Taking them in that order
    makes "all off" two to three times as fast as going down a list.
    """

    def __init__(self) -> None:
        """Start with nobody waiting."""
        self._waiting: dict[asyncio.Future[None], Candle] = {}
        self._connecting: Candle | None = None
        self._open = 0

    @asynccontextmanager
    async def place(self, candle: Candle) -> AsyncIterator[None]:
        """Wait for our turn to connect, and make room again afterwards."""
        ready = asyncio.get_running_loop().create_future()
        self._waiting[ready] = candle
        self._next()
        try:
            await ready
            yield
        finally:
            if self._waiting.pop(ready, None) is None:  # it had been our turn
                self._open -= 1
                self.connected(candle)

    def connected(self, candle: Candle) -> None:
        """Let the next one connect."""
        if self._connecting is candle:
            self._connecting = None
        self._next()

    def _next(self) -> None:
        if self._connecting or self._open == PARALLEL or not self._waiting:
            return
        start = monotonic() + HEAD_START
        ready = min(
            self._waiting,
            key=lambda ready: (self._waiting[ready].last_heard() - start) % PERIOD,
        )
        self._connecting = self._waiting.pop(ready)
        self._open += 1
        if not ready.done():  # cancelled at this very moment: place() cleans up
            ready.set_result(None)


class Candle(PassiveBluetoothDataUpdateCoordinator):
    """One candle."""

    def __init__(self, hass: HomeAssistant, entry: CandleConfigEntry) -> None:
        """Set up without touching the radio."""
        address: str = entry.data[CONF_ADDRESS]
        super().__init__(
            hass,
            _LOGGER,
            address,
            bluetooth.BluetoothScanningMode.PASSIVE,
            connectable=True,
        )
        self._entry = entry
        self._broadcast: State | None = None
        self._wanted: dict[str, Any] = {}
        self._give_up_at = 0.0
        self._sender: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._proxies: dict[str, Proxy] = hass.data.setdefault(
            DOMAIN, defaultdict(Proxy)
        )
        # Without this, Home Assistant sticks to one proxy for three minutes after
        # a start, also when the candle has moved to the next room
        bluetooth.async_set_fallback_availability_interval(hass, address, 3 * PERIOD)

    @property
    def name(self) -> str:
        """The same as on a phone."""
        return name(self.address)

    @property
    def available(self) -> bool:
        """Heard lately, in a language that we understand, and not in storage."""
        return (
            super().available
            and self._broadcast is not None
            and not self._broadcast.stored
        )

    @property
    def state(self) -> State:
        """The last broadcast, with the changes that are on their way."""
        assert self._broadcast is not None
        return replace(self._broadcast, **self._wanted)

    @callback
    def _async_handle_bluetooth_event(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        """Take over a broadcast that differs from the previous one."""
        if state := parse(service_info.service_data):
            self._broadcast = state
            super()._async_handle_bluetooth_event(service_info, change)

    @callback
    def set_flame(self, **changes: Any) -> None:
        """Change on, brightness or flicker. Returns at once; the latest setting wins."""
        self._wanted = self._wanted | changes
        self._give_up_at = monotonic() + KEEP
        if self._sender is None or self._sender.done():
            self._sender = self._entry.async_create_background_task(
                self.hass, self._send(), f"{self.name} send"
            )
        self.async_update_listeners()

    async def _send(self) -> None:
        """Try until the candle has the wanted setting."""
        heard_after = monotonic() - HEARD
        while self._wanted:
            if monotonic() > self._give_up_at:
                _LOGGER.warning("%s could not be reached and was not changed", self.name)
                self._wanted = {}
            elif self.last_heard() < heard_after:
                # Out of reach, or a phone is connected. Trying anyway would keep the
                # proxy busy for 20 seconds, while other candles wait.
                await asyncio.sleep(1)
            else:
                try:
                    async with self._connection() as client:
                        await self._send_all(client)
                except ERRORS as err:
                    _LOGGER.debug("%s: %s", self.name, err or type(err).__name__)
                    heard_after = monotonic()
        self.async_update_listeners()

    async def _send_all(self, client: BleakClient) -> None:
        """Someone may move a slider while we are busy, so go on until all is sent."""
        while wanted := self._wanted:
            on = wanted.get("on", self._broadcast.on)
            await client.write_gatt_char(
                FLAME,
                flame(on, wanted.get("brightness"), wanted.get("flicker")),
                response=True,
            )
            self._broadcast = replace(self._broadcast, **wanted)
            if self._wanted is wanted:
                self._wanted = {}

    async def command(self, number: int) -> None:
        """Flash or store. Unlike a setting this is now or never."""
        try:
            async with self._connection(attempts=3) as client:
                await client.write_gatt_char(COMMAND, bytes([number]), response=True)
        except ERRORS as err:
            raise HomeAssistantError(f"{self.name} could not be reached") from err
        if number == STORE:  # its last broadcasts say so too, but we may miss them
            self._broadcast = replace(self._broadcast, stored=True)
            self.async_update_listeners()

    def last_heard(self) -> float:
        """The time of the last broadcast."""
        info = bluetooth.async_last_service_info(self.hass, self.address, True)
        return info.time if info else 0.0

    @asynccontextmanager
    async def _connection(
        self, attempts: int = 1
    ) -> AsyncIterator[BleakClient]:
        """Connect when it is our turn."""
        info = bluetooth.async_last_service_info(self.hass, self.address, True)
        proxy = self._proxies[info.source if info else ""]
        async with self._lock, proxy.place(self):
            device = bluetooth.async_ble_device_from_address(
                self.hass, self.address, True
            )
            if device is None:
                raise BleakError("out of reach")
            client = await establish_connection(
                # Home Assistant replaces this class with one that knows the proxies,
                # so look it up now and not when this file is loaded
                bleak_retry_connector.BleakClientWithServiceCache,
                device,
                self.name,
                max_attempts=attempts,
            )
            proxy.connected(self)
            try:
                yield client
            except ERRORS:
                with suppress(*ERRORS):  # new firmware may have moved things
                    await client.clear_cache()
                raise
            finally:
                try:
                    await client.disconnect()
                except ERRORS as err:
                    _LOGGER.debug("%s: disconnecting: %s", self.name, err)

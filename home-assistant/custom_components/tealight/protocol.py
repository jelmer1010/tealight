"""What a candle says and understands. The same as firmware/README.md and src/ble.c."""

from __future__ import annotations

from dataclasses import dataclass
import struct

DOMAIN = "tealight"

SERVICE = "7ea11e00-5c3b-4f6a-9d0e-3b1c5a9f2d4e"
FLAME = "7ea11e01-5c3b-4f6a-9d0e-3b1c5a9f2d4e"
COMMAND = "7ea11e02-5c3b-4f6a-9d0e-3b1c5a9f2d4e"

FIND = 1
STORE = 2


@dataclass(frozen=True)
class State:
    """The contents of one broadcast."""

    on: bool
    brightness: int  # 1..255
    flicker: int  # 0..255
    docked: bool
    led_fault: bool
    stored: bool  # goes silent after two of these, until docked
    battery: int  # %
    battery_mv: int
    led_ua: int


def parse(service_data: dict[str, bytes]) -> State | None:
    """Read a broadcast. None when it is not one that we understand."""
    data = service_data.get(SERVICE)
    if data is None or len(data) < 10 or data[0] != 1:
        return None
    _, flags, brightness, flicker, battery, battery_mv, led_ua, _ = struct.unpack_from(
        "<BBBBBHHB", data
    )
    return State(
        on=bool(flags & 0x10),
        brightness=brightness,
        flicker=flicker,
        docked=bool(flags & 0x01),
        led_fault=bool(flags & 0x04),
        stored=bool(flags & 0x08),
        battery=battery,
        battery_mv=battery_mv,
        led_ua=led_ua,
    )


def flame(on: bool, brightness: int | None = None, flicker: int | None = None) -> bytes:
    """A new flame setting. What is left out stays as it is in the candle."""
    data = [on, brightness or 0]
    if flicker is not None:
        data.append(flicker)
    return bytes(data)


def name(address: str) -> str:
    """The same name the candle gives itself, which a passive scan doesn't show."""
    return "Tealight " + address.replace(":", "")[-4:].upper()

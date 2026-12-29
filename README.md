# Rechargeable BLE candles

Rechargeable LED candles with a warm 1800 K flame, controlled over **Bluetooth Low Energy (BLE)**. You control them from Home Assistant. Direct control over BLE, without Home Assistant, is [planned](#control-over-ble).

There are two kinds. They share the same circuit, firmware and Home Assistant link, and each has its own charging dock.

| [Tealight](tealight/README.md) | [Dinner candle](dinner-candle/README.md) |
|---|---|
| ![Assembled tealight](tealight/housing/pictures/candle.png) | ![Dinner candles, straight, tapered and twisted](dinner-candle/pictures/looks.png) |

> **Everything is designed, nothing is built yet.** The boards, housings, firmware and Home Assistant link have been checked and tested on a computer only. See [Status](#status).

## Which one?

| | Tealight | Dinner candle |
|---|---|---|
| Looks | A normal tealight | Straight, tapered or twisted, for a normal candlestick |
| Size without the flame | 39 mm wide, 15 mm high | 22 mm wide, 190 or 208 mm high |
| Runtime at 4 hours a day (estimate) | 35 to 39 days | 8 to 11 weeks |
| Battery | 902030, 500 mAh | Protected 14500 (AA size), 800 to 1000 mAh |
| Parts per candle | €5.53 | €6.43 |
| Dock | For 12, 6 or 3 candles | For up to 12 candles |
| Charging time (calculated) | 2.5 hours | 4 to 5 hours |
| 3D printer | Any | Must print 188 mm high, or 206 mm for tapered and twisted |

**The docks can't be swapped.** Never put a dinner candle in a tealight dock: its contacts are in other places.

## Overview

```
 tealights and dinner candles  ~~BLE~~  ESP32-C3 with ESPHome  ~~Wi-Fi~~  Home Assistant
    |                     |
    |                     ~~BLE~~  phone, without Home Assistant (planned)
    |
 charging docks, each on a USB-C charger
```

The candles have no buttons: they light up when you lift them off the dock and go out when you put them back. Home Assistant changes brightness and flicker, turns them on and off, and shows the battery. A light next to each place in the dock is red while a candle charges and green when it is full, so you can swap a full candle for an empty one.

| Tealight, cut open | Docks for tealights |
|---|---|
| ![Tealight cut open](tealight/housing/pictures/cutaway.png) | ![Charging docks for 12, 6 and 3 tealights](tealight/dock/pictures/sizes.png) |

| Dinner candle, cut open | Dock for dinner candles |
|---|---|
| ![Dinner candle cut open](dinner-candle/pictures/section.png) | ![Dock for 12 dinner candles](dinner-candle/pictures/dock.png) |

## Control over BLE

| Way | State |
|---|---|
| **Home Assistant** | Finished, not tried with real candles yet. An ESP32-C3 passes BLE on over Wi-Fi, so the candles only have to be near an ESP32: [guide](home-assistant/README.md) |
| **Directly, for example from a phone** | Planned. The firmware already accepts a direct connection and its messages are [documented](firmware/README.md#direct-control-without-home-assistant). There is no app of our own yet |

The candles use BLE because it runs about as long on one charge as the 433 MHz radio of the earlier version, and it works in both directions: a candle also reports its battery and whether it is on the dock.

## Goals

| Goal | Where it stands |
|---|---|
| Long runtime comes first | 35 to 39 days for the tealight, 8 to 11 weeks for the dinner candle, at 4 hours a day (estimates) |
| Less than €8 in parts per candle | €5.53 and €6.43, without housing, shipping and VAT |
| Light like a real flame: 1800 K, CRI 90 or higher | LED chosen for it, not measured yet |
| Control from Home Assistant, at least 20 candles | Tested with 20 and 50 emulated candles |
| Direct control over BLE, without Home Assistant | Planned, see [Control over BLE](#control-over-ble) |
| Little radio traffic, also with 50 candles | One short message per candle per second |
| Can be made at home | All parts on one side of the board, soldered on a small heater. The housings are 3D printed |
| Cheap tools | Programming with a Raspberry Pi Pico of about €4 and a PCB clamp |
| A cheap dock from common parts | For 12 candles: $6.47 in parts for tealights, $5.07 for dinner candles, without shipping |

The reasons behind the choices are in [`docs/decisions.md`](docs/decisions.md).

## Quick start

Everything you need is in the [latest release](https://github.com/jelmer1010/tealight/releases), in four packages. Each covers both candles and has a short guide inside.

| Package | Contents |
|---|---|
| `…-boards.zip` | Order files, parts lists and part positions for the boards of both candles and both docks |
| `…-print.zip` | STL files of both candles and all docks |
| `…-firmware.zip` | Candle firmware, the same for both, and the script that flashes it |
| `…-home-assistant.zip` | Integration, and the script that makes the BLE proxy |

**You also need:** a small heater and solder paste, a 3D printer, a Raspberry Pi Pico, a 6-pin PCB clamp with 2.54 mm between the pins, and an ESP32-C3 board.

Choose a candle, build **one** with its dock first, and test them before you make more.

1. **Order the boards** with the files of the boards package. The candle board must be **0.8 mm** thick. First read what has not been checked: [tealight](tealight/hardware/README.md#not-checked), [dinner candle](dinner-candle/README.md#not-checked).
2. **Print** the candle and its dock. No supports are needed.
3. **Solder the candle board:** [tealight](tealight/hardware/README.md#assembly), [dinner candle](dinner-candle/hardware/README.md#assembly). Keep the battery for later.
4. **Flash it.** Connect the Pico and the clamp as in the firmware package, and run in that folder:

   ```bash
   ./flash.sh
   ```

   For the first board, follow the [first power-up steps](firmware/README.md#first-power-up).
5. **Assemble the candle.** The steps for the tealight are at the top of [its housing model](tealight/housing/tealight_housing.scad), those for the dinner candle in [its guide](dinner-candle/README.md#building-it).
6. **Make the BLE proxy** with the ESP32-C3 on USB, in the folder of the Home Assistant package:

   ```bash
   ./flash-proxy.sh
   ```

   Then copy the integration to Home Assistant and add the candles, as in the [Home Assistant guide](home-assistant/README.md).
7. **Build the dock:** [for tealights](tealight/dock/README.md) or [for dinner candles](dinner-candle/dock/README.md).

To change something and build it yourself: `firmware/setup.sh` installs the tools, `firmware/build.sh` builds the firmware, and `release/make.sh <version>` makes all packages again.

## Status

| Part | Tealight | Dinner candle |
|---|---|---|
| Candle board | v3.0, KiCad checks done, not ordered | v1.0, KiCad checks done, not ordered |
| Housing | Fit checked by script, not printed | Three shapes, fit checked by script, not printed |
| Dock | Three sizes, checked by KiCad and script, not ordered or printed | One size, checked by KiCad and script, not ordered or printed |
| Firmware | Finished, tested in an emulator, never run on a board | The same firmware |
| Home Assistant link | Finished, tested with emulated candles, never used with real ones | The same link |
| Direct control without Home Assistant | Planned. Ready in the firmware, no app yet | The same |

## Folders

| Folder | Contents |
|---|---|
| [`tealight/`](tealight/README.md) | The tealight: `hardware/` (board), `housing/` and `dock/` |
| [`dinner-candle/`](dinner-candle/README.md) | The dinner candle: `hardware/` (board), `housing/` and `dock/` |
| [`firmware/`](firmware/README.md) | BLE firmware for both candles, its messages, programming and the first power-up |
| [`home-assistant/`](home-assistant/README.md) | Integration for both candles and the ESPHome file for the ESP32-C3 |
| [`release/`](release/) | Script and texts for a release |
| [`docs/`](docs/decisions.md) | Decisions, runtime and cost estimates, first design notes |
| `archive/` | Earlier versions of the tealight: v2.5 (433 MHz, complete) and the v2.4 board |

`CLAUDE.md` holds the working notes that Claude Code reads at the start of a session.

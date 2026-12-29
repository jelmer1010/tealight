# LED tealight

A rechargeable LED candle that you control from Home Assistant. It has a warm 1800 K flame, runs for about a month on one charge, and charges on a dock for 3, 6 or 12 candles.

![Assembled candle](housing/pictures/candle.png)

> **Everything is designed, nothing is built yet.** The boards, housings, firmware and Home Assistant link have been checked and tested on a computer only. See [Status](#status).

## Overview

```
 candles  ~~Bluetooth~~  ESP32-C3 with ESPHome  ~~Wi-Fi~~  Home Assistant
    |
 charging dock for 12, 6 or 3, on a USB-C charger
```

**The candle** is 39 mm wide, the size of a normal tealight. A 36 mm board with a Bluetooth chip lies at the bottom, with a 500 mAh battery on top of it. The LED sits inside the printed flame. The candle has no buttons: it lights up when you lift it off the dock and goes out when you put it back. Home Assistant changes brightness and flicker, turns it on and off, and shows the battery.

![Candle cut open](housing/pictures/cutaway.png)

| Board, top | Board, bottom |
|---|---|
| ![Top of the board with all parts](hardware/pictures/board_top.png) | ![Bottom of the board with the contacts](hardware/pictures/board_bottom.png) |

**The dock** comes in three sizes, for 12, 6 or 3 candles, and charges them in about 2.5 hours from one USB-C charger. A light next to each candle is red while it charges and green when it is full, so you can swap a full candle for an empty one.

![Charging docks for 12, 6 and 3 candles](dock/pictures/sizes.png)

![Candle in the dock, cut open](dock/pictures/section.png)

## Goals

| Goal | Where it stands |
|---|---|
| Long runtime comes first | 35 to 39 days at 4 hours a day (estimate) |
| Less than €8 in parts per candle | €5.53, without housing, shipping and VAT |
| Light like a real flame: 1800 K, CRI 90 or higher | LED chosen for it, not measured yet |
| Control from Home Assistant, at least 20 candles | Tested with 20 and 50 emulated candles |
| Little radio traffic, also with 50 candles | One short message per candle per second |
| Can be made at home | All parts on one side of the board, soldered on a small heater. The housings are 3D printed |
| Cheap tools | Programming with a Raspberry Pi Pico of about €4 and a PCB clamp |
| A cheap dock from common parts | $6.47 in parts for 12 candles, $1.68 for 3, without shipping |

The reasons behind the choices are in [`docs/decisions.md`](docs/decisions.md).

## Quick start

Everything you need is in the [latest release](https://github.com/jelmer1010/tealight/releases), in four packages. Each has a short guide inside.

| Package | Contents |
|---|---|
| `…-boards.zip` | Order files, parts lists and part positions for both boards |
| `…-print.zip` | STL files of the candle and of the docks for 12, 6 and 3 candles |
| `…-firmware.zip` | Candle firmware and the script that flashes it |
| `…-home-assistant.zip` | Integration, and the script that makes the Bluetooth proxy |

**You also need:** a small heater and solder paste, a 3D printer, a Raspberry Pi Pico, a 6-pin PCB clamp with 2.54 mm between the pins, and an ESP32-C3 board.

Build **one** candle and the dock for three first, and test them before you make more.

1. **Order the boards** with the files of the boards package. The candle board must be **0.8 mm** thick. Read [what has not been checked](hardware/README.md#not-checked) first.
2. **Print** the candle and one dock. No supports are needed.
3. **Solder the candle board** as in [Assembly](hardware/README.md#assembly). Keep the battery for later.
4. **Flash it.** Connect the Pico and the clamp as in the firmware package, and run in that folder:

   ```bash
   ./flash.sh
   ```

   For the first board, follow the [first power-up steps](firmware/README.md#first-power-up).
5. **Assemble the candle.** The steps are at the top of [`housing/tealight_housing.scad`](housing/tealight_housing.scad).
6. **Make the Bluetooth proxy** with the ESP32-C3 on USB, in the folder of the Home Assistant package:

   ```bash
   ./flash-proxy.sh
   ```

   Then copy the integration to Home Assistant and add the candles, as in the [Home Assistant guide](home-assistant/README.md).
7. **Build the dock** with [its guide](dock/README.md).

To change something and build it yourself: `firmware/setup.sh` installs the tools, `firmware/build.sh` builds the firmware, and `release/make.sh <version>` makes all packages again.

## Status

| Part | State |
|---|---|
| Candle board v3.0 | Finished, KiCad checks done, order files made, not ordered |
| Candle housing | Model finished, fit checked by script, not printed |
| Firmware | Finished, tested in an emulator, never run on a board |
| Home Assistant link | Finished, tested with emulated candles, never used with real ones |
| Charging dock | First design of the board and of housings in three sizes, checked by KiCad and script, not ordered or printed |

## Folders

| Folder | Contents |
|---|---|
| [`hardware/`](hardware/README.md) | Candle board: KiCad project, parts list, pictures and the scripts that make the board |
| [`housing/`](housing/) | Candle housing: OpenSCAD model, pictures and the scripts that check the fit |
| [`firmware/`](firmware/README.md) | Bluetooth firmware, programming and the first power-up |
| [`home-assistant/`](home-assistant/README.md) | Tealight integration and the ESPHome file for the ESP32-C3 |
| [`dock/`](dock/README.md) | Charging dock: board, housing, parts list and calculations |
| [`release/`](release/) | Script and texts for a release |
| [`docs/`](docs/decisions.md) | Decisions, runtime and cost estimates, first design notes |
| `archive/` | Earlier versions: v2.5 (433 MHz, complete) and the v2.4 board |

`CLAUDE.md` holds the working notes that Claude Code reads at the start of a session.

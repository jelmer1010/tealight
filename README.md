# LED tealight

A rechargeable LED candle that you control from Home Assistant. It has a warm 1800 K flame, runs for about a month on one charge, and charges on a dock together with eleven others.

![Assembled candle](housing/pictures/candle.png)

> **Everything is designed, nothing is built yet.** The boards, housings, firmware and Home Assistant link have been checked and tested on a computer only. See [Status](#status).

## Overview

```
 candles  ~~Bluetooth~~  ESP32-C3 with ESPHome  ~~Wi-Fi~~  Home Assistant
    |
 charging dock for 12, on a USB-C charger
```

**The candle** is 39 mm wide, the size of a normal tealight. A 36 mm board with a Bluetooth chip lies at the bottom, with a 500 mAh battery on top of it. The LED sits inside the printed flame. The candle has no buttons: it lights up when you lift it off the dock and goes out when you put it back. Home Assistant changes brightness and flicker, turns it on and off, and shows the battery.

![Candle cut open](housing/pictures/cutaway.png)

| Board, top | Board, bottom |
|---|---|
| ![Top of the board with all parts](hardware/pictures/board_top.png) | ![Bottom of the board with the contacts](hardware/pictures/board_bottom.png) |

**The dock** charges 12 candles in about 2.5 hours from one USB-C PD charger. A light next to each candle is red while it charges and green when it is full, so you can swap a full candle for an empty one.

![Charging dock with ten candles](dock/pictures/dock.png)

![Candle in the dock, cut open](dock/pictures/section.png)

## Goals

| Goal | Where it stands |
|---|---|
| Long runtime comes first | 35 to 39 days at 4 hours a day (estimate) |
| Less than €8 in parts per candle | €5.55, without housing, shipping and VAT |
| Light like a real flame: 1800 K, CRI 90 or higher | LED chosen for it, not measured yet |
| Control from Home Assistant, at least 20 candles | Tested with 20 and 50 emulated candles |
| Little radio traffic, also with 50 candles | One short message per candle per second |
| Can be made at home | All parts on one side of the board, soldered on a small heater. The housings are 3D printed |
| Cheap tools | Programming with a Raspberry Pi Pico of about €4 and a PCB clamp |
| A cheap dock from common parts | $7.59 in parts for 12 candles, without shipping |

The reasons behind the choices are in [`docs/decisions.md`](docs/decisions.md).

## Quick start

Build **one** candle first and test it before you make more. There are no order files (Gerbers) yet: export them from KiCad.

**You need:** the parts from the [candle's list](hardware/tealight_v3.0_BOM.csv), a small heater and solder paste, a 3D printer, a Raspberry Pi Pico, a 6-pin PCB clamp with 2.54 mm between the pins, and an ESP32-C3 board. For the dock also the [dock's list](dock/dock_parts.csv).

1. **Order the board.** Open `hardware/kicad/tealight.kicad_pro` in KiCad 8 or newer and read [what has not been checked](hardware/README.md#not-checked). The board must be **0.8 mm** thick.
2. **Solder it** as in [Assembly](hardware/README.md#assembly). Keep the battery for later.
3. **Program it.** Set up the Pico and connect the clamp as in the [firmware guide](firmware/README.md). Then, on Linux:

   ```bash
   cd firmware
   ./setup.sh
   ./build.sh
   ./flash.sh
   ```

   Follow the first power-up steps in the same guide.
4. **Print and assemble the candle.** Open `housing/tealight_housing.scad` in [OpenSCAD](https://openscad.org) and export the shell, the flame and its plug. The assembly steps are at the top of that file.
5. **Connect Home Assistant.** Write the Bluetooth proxy to the ESP32-C3, copy the integration to Home Assistant and add the candles, as in the [Home Assistant guide](home-assistant/README.md).
6. **Build the dock.** Follow [its guide](dock/README.md). For a first candle you can do without: 5 V on the two large contacts charges it too. Mind + and -.

## Status

| Part | State |
|---|---|
| Candle board v3.0 | Finished, KiCad checks done, not ordered |
| Candle housing | Model finished, fit checked by script, not printed |
| Firmware | Finished, tested in an emulator, never run on a board |
| Home Assistant link | Finished, tested with emulated candles, never used with real ones |
| Charging dock | First design of board and housing, checked by KiCad and script, not ordered or printed |

## Folders

| Folder | Contents |
|---|---|
| [`hardware/`](hardware/README.md) | Candle board: KiCad project, parts list, pictures and the scripts that make the board |
| [`housing/`](housing/) | Candle housing: OpenSCAD model, pictures and the scripts that check the fit |
| [`firmware/`](firmware/README.md) | Bluetooth firmware, programming and the first power-up |
| [`home-assistant/`](home-assistant/README.md) | Tealight integration and the ESPHome file for the ESP32-C3 |
| [`dock/`](dock/README.md) | Charging dock: board, housing, parts list and calculations |
| [`docs/`](docs/decisions.md) | Decisions, runtime and cost estimates, first design notes |
| `archive/` | Earlier versions: v2.5 (433 MHz, complete) and the v2.4 board |

`CLAUDE.md` holds the working notes that Claude Code reads at the start of a session.

# LED tealight

Rechargeable LED candle for Home Assistant: a 36 mm round board, a 902030 battery and a 3D-printed housing.

![Assembled candle](housing/pictures/candle.png)

## Status

| Part | State |
|---|---|
| Board v3.0 | Schematic and layout drawn, checked in KiCad 9.0.2 (ERC/DRC), not ordered |
| Housing | OpenSCAD model finished, not yet opened in OpenSCAD or printed |
| Candle firmware (BLE) | Written and tested in an emulator, never run on a board |
| Home Assistant link (BLE) | Integration and ESP32-C3 proxy written, tested with 20 emulated candles, never used with real ones |
| Charging dock | Not started, only a test cup in the housing model |

Nothing has been tested on real hardware yet.

## Folders

| Folder | Contents |
|---|---|
| `hardware/` | v3.0 KiCad project, BOM, pictures, and the Python scripts that generate the board |
| `firmware/` | Bluetooth firmware for the v3.0 board, with instructions for flashing and the first power-up |
| `home-assistant/` | The Tealight integration and the ESPHome file for the ESP32-C3 that passes Bluetooth on |
| `housing/` | OpenSCAD model, pictures and the scripts that check the fit |
| `docs/` | Decisions, runtime and cost estimates, and the first design notes |
| `archive/` | v2.5 (433 MHz, complete with firmware, controller and Gerbers) and the v2.4 board |

`CLAUDE.md` holds the working notes that Claude Code reads at the start of a session.

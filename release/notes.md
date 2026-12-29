Rechargeable LED candles for Home Assistant, now in **two kinds**: a tealight and a dinner candle. Both have a warm 1800 K flame and use the same firmware and Home Assistant link.

| | Tealight | Dinner candle (new) |
|---|---|---|
| Looks | 39 mm wide, like a normal tealight | Straight, tapered or twisted, for a normal candlestick |
| Runtime at 4 hours a day (estimate) | 35 to 39 days | 8 to 11 weeks |
| Dock | For 12, 6 or 3 candles | For up to 12 candles |
| Parts per candle | €5.53 | €6.43 |

> **Not yet built.** Everything has been checked and tested on a computer only: no board, print or firmware has been tried for real. Build one candle first.

### New in 3.1.0

- **Dinner candle:** a narrow board, shells in three shapes to print in a filament that looks like wax, and its own dock.
- The contact board for its foot snaps off the candle board, so there is nothing extra to order.
- The tealight, the firmware and the Home Assistant integration work as in 3.0.0. In the project, the files of the tealight moved to the folder `tealight/`.

### Versions

| Part | Version |
|---|---|
| Tealight board and its dock board | 3.0 and 1.0 |
| Dinner candle board and its dock board | 1.0 and 1.0 |
| Candle firmware | 3.1.0, the same as 3.0.0, built with Zephyr 4.5.1 |
| Home Assistant integration | 3.1.0, the same as 3.0.0, for Home Assistant 2026.10 or newer |
| Bluetooth proxy | ESP32-C3, built with ESPHome 2026.12.3 |

### Files

| Package | For |
|---|---|
| `tealight-3.1.0-boards.zip` | Ordering: Gerbers, parts lists and part positions of both candles and both docks |
| `tealight-3.1.0-print.zip` | Printing: STL files of both candles and all docks |
| `tealight-3.1.0-firmware.zip` | Flashing either candle |
| `tealight-3.1.0-home-assistant.zip` | Home Assistant and the Bluetooth proxy |

### Getting started

- **Choose** a candle and **order** its board and the board of its dock. The candle board must be 0.8 mm thick.
- **Print** the candle and its dock, without supports. For the dinner candle, print the sample first to choose a filament.
- **Solder** the candle board and **flash** it with a Raspberry Pi Pico: `./flash.sh`
- **Connect** an ESP32-C3 with USB: `./flash-proxy.sh`. Then copy the integration to Home Assistant and add the candles.
- **Put the candle on its own dock:** red is charging, green is full. Lift it, and it lights up. The docks can't be swapped.

Each package has a guide inside. The [README](https://github.com/jelmer1010/tealight#quick-start) has the whole story.

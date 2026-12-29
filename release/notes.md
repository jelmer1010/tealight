A rechargeable LED candle for Home Assistant, the size of a normal tealight. It has a warm 1800 K flame, runs for about a month on one charge (estimate), and charges on a dock for 12, 6 or 3 candles. Everything can be made at home from about €5.53 in parts per candle.

> **First release, not yet built.** Everything has been checked and tested on a computer only: no board, print or firmware has been tried for real. Build one candle first.

### Versions

| Part | Version |
|---|---|
| Candle board | 3.0 |
| Dock board | 1.0 |
| Candle firmware | 3.0.0, built with Zephyr 4.5.1 |
| Home Assistant integration | 3.0.0, for Home Assistant 2026.10 or newer |
| Bluetooth proxy | ESP32-C3, built with ESPHome 2026.12.3 |
| Candle housing | 39 mm wide, 43 mm high with the flame |

### Files

| Package | For |
|---|---|
| `tealight-3.0.0-boards.zip` | Ordering both boards: Gerbers, parts lists, part positions |
| `tealight-3.0.0-print.zip` | Printing: STL files of the candle and three sizes of dock |
| `tealight-3.0.0-firmware.zip` | Flashing the candle |
| `tealight-3.0.0-home-assistant.zip` | Home Assistant and the Bluetooth proxy |

### Getting started

- **Order** the boards. The candle board must be 0.8 mm thick.
- **Print** the candle and one dock, without supports.
- **Solder** the candle board and **flash** it with a Raspberry Pi Pico: `./flash.sh`
- **Connect** an ESP32-C3 with USB: `./flash-proxy.sh`. Then copy the integration to Home Assistant and add the candles.
- **Put the candle on the dock:** red is charging, green is full. Lift it, and it lights up.

Each package has a guide inside. The [README](https://github.com/jelmer1010/tealight#quick-start) has the whole story.

# LED tealight v2.5

Rechargeable LED candle with a 433 MHz receiver, controlled from Home Assistant.

| Folder | Contents |
|---|---|
| `jlcpcb/` | Upload these: Gerber zip, BOM and placement file |
| `kicad/` | Schematic, board, libraries, sourcing BOM with prices, design review |
| `firmware/` | Candle firmware: tested hex file, source and Makefile |
| `controller/` | ESPHome files for the ESP32-C3 with CC1101 |
| `docs/` | Build and programming guide, schematics for programming and controller |
| `simulator/` | The tests: simulated ATtiny412, scenarios, results |

Start with `docs/GUIDE.md`.

## Status
Beta. All automated checks pass, but nothing has been tested on real hardware yet. Order a small batch first, and see "Check before you order" at the end of the guide.

## Radio message
433.92 MHz, on-off keying, 400 us per unit. Sync 3 on, 3 off, start bit 1, 40 bits, stop bit 1. Bit 1 = on,off; bit 0 = off,on; highest bit first.

| Byte | Meaning |
|---|---|
| 1 | House, 0-255 |
| 2 | High half: 1 SET, 2 PAIR, 3 STORE. Low half: channel 1-7, 0 = all |
| 3 | Brightness, 0 = off |
| 4 | Flicker, 0 = steady |
| 5 | CRC-8, polynomial 0x07, start 0xFF, over bytes 1-4 |

A frame takes 36 ms and is repeated 36 times, because a candle listens once per second.

## Running the tests
On Linux with Python 3, numpy, scipy and gcc: `cd simulator && python3 run_tests.py`. To rebuild the firmware for the simulator you also need clang, lld and a copy of avr-libc: `AVR_LIBC=/path/to/avr-libc ./build.sh`.

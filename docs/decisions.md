# Decisions

There are two candles: the tealight and, since 29 December 2026, the dinner candle. Radio, power, firmware and Home Assistant are the same for both.

Goals: long runtime, under €8 in parts per candle, 1800 K light with CRI 90 or higher, control from Home Assistant.

## Tealight v3.0 (29 December 2026)

| Subject | Choice | Reason |
|---|---|---|
| Radio | Bluetooth Low Energy (BLE) | About the same runtime and cost as 433 MHz, but two-way |
| Chip | EFR32BG22C112F352GM32 | Sleeps at very low current and includes the radio |
| Power | TPS62740 step-down converter, 2.6 to 2.9 V | Longer runtime than the linear regulator in v2.5 |
| Charger | TP4057 | Cheap and small. No charge LED on the candle |
| Charge indication | In the dock, from the current it delivers | Saves parts in the candle |
| Charge current | 213 mA | 12 candles stay within the 3 A that a cheap USB-C power supply gives at 5 V |
| LED | L128-1890HA35000B1, 1800 K, CRI 90 | |
| Battery | 902030, 500 mAh, with protection board | Easy to find, about €2 |
| Contacts | Two 6 mm pads and an index groove in the housing | Replaces the concentric rings of v2.5 |
| Assembly | Parts placed by hand, reflowed on a small heater | All parts on top, flat bottom |
| Board | 36 mm, 2 layers, 0.8 mm | |
| Antenna matching | The circuit and values of the chip's data sheet | Our first version differed and lost about 0.3 dB on paper |

Parts cost is €5.53 per candle, of which €0.80 for the board is an estimate. Shell, wire, shipping and VAT are not included.

## Firmware (29 December 2026)

| Subject | Choice | Reason |
|---|---|---|
| Base | Zephyr 4.5.1 with the Silicon Labs radio library | Open source, and it builds and tests from the command line |
| First test | On the v3.0 board itself, no Explorer Kit | Owner's choice. Flash codes and a status message help to find faults |
| Leaving the dock | Always lights the flame | Lifting is the only switch the candle has. v2.5 kept on or off |
| Security | No pairing | A candle on a table. Anyone in range can control it |
| Programmer | Raspberry Pi Pico, €2 to €4, or a DAPLink | A J-Link costs far more |
| Programming contacts | Six in one row, 2.54 mm, for a cheap 6-pin PCB clamp | Owner's choice. One of them gives 5 V, so a bare board needs no battery. One stays empty, so a reversed clamp does no harm |
| Level of the programmer | 4.7 kΩ in series and a double Schottky diode to the supply, on the board | 3.3 V is too much for the 2.6 V chip. Resistors to ground would draw about 55 µA all the time, through the pull-up inside the chip |
| Updates | Only through the programming contacts | Updates over BLE need room for a second copy |
| LED brightness | Measured, then corrected with supply voltage and on-time | LEDs differ, and a lower supply saves battery |
| Timing in sleep | The chip's own oscillator, corrected with the 38.4 MHz crystal | No extra crystal. 500 ppm is within what Bluetooth allows |

## Home Assistant (29 December 2026)

| Subject | Choice | Reason |
|---|---|---|
| Where control lives | Our own Home Assistant integration, with standard ESPHome Bluetooth proxies | Owner's choice. The ESP32 needs no list of candles, and several ESP32s can share the work |
| Direct control over BLE, without Home Assistant | Planned for later | Owner's wish. The firmware already accepts it, so the boards don't change. How is still open: an app, a web page or something else |
| Number of candles | At least 20, tested with 50 | An ESP32-C3 has room for about 5 connections, so nobody stays connected |
| Reading the state | From the broadcast | Costs no connection. One message holds everything |
| Changing something | Connect, write, disconnect | A candle that listened for broadcasts itself would use far more current |
| Pace | One broadcast per second, never faster | Owner's choice, against disturbance. Each extra one per second also costs about 9 µA |
| Order | The candle that is about to broadcast goes first | An ESP32 can only connect just after a broadcast. This makes "all off" two to three times as fast by calculation |
| Listening while connecting | All the time, with a build flag | ESPHome's default listens half of the time and misses half of the broadcasts |

One broadcast takes 0.38 ms on each of three channels, which lie between the usual Wi-Fi channels:

| Candles | Broadcasts per second | Channel in use | Lost to another candle |
|---|---|---|---|
| 20 | 1 | 0.75% | about 1 in 67 |
| 50 | 1 | 2% | about 1 in 27 |
| 50 | 5 | 9% | about 1 in 6 |

A lost broadcast does no harm: the next one follows a second later. These are calculations, not measurements.

## Charging dock of the tealight (29 December 2026)

First design, not built. More in [`../tealight/dock/README.md`](../tealight/dock/README.md).

| Subject | Choice | Reason |
|---|---|---|
| Sizes | For 12, 6 and 3 candles, with 4, 2 and 1 board | Owner's choice. One model makes all three |
| Boards | Identical ones of 28 x 96.8 mm, for 3 candles each | Within the cheap 100 x 100 mm offer: five for $2.10. One large board was $10.40, separate small boards for the pins about $5 on top of a main board |
| Power | 5 V, 3 A from a USB-C PD charger, asked for with two resistors | A higher voltage needs a PD chip and a converter. The candles need 5 V |
| Charge light | A red/green 3 mm LED per candle, in its front right corner | Owner's choice. A full candle can be swapped at a glance |
| Two colours | One resistor for both. Red takes the voltage away from green | No extra parts. An empty place is green too |
| Measuring | 0.5 Ω in the ground wire and an LM339 per board | Common, cheap parts. The charger chip has a status pin, but that would need a third contact |
| Ground | The measuring resistors share one ground point | The current of the other boards shifted the level by up to 42 mV in the first layout, now 0.1 mV |
| Holding the candle | Its own weight, no magnets | Owner's choice. About 8 g per pin by calculation: the candle rests on the tips of the pins. The first design had magnets and a steel washer |
| Spring pins | Two per candle, 0.4 mm higher than the contacts | High enough to touch with all tolerances, low enough to lean only 1 degree. The index groove prevents a reversed contact |

## Dinner candle (29 December 2026)

First design, not built. More in [`../dinner-candle/README.md`](../dinner-candle/README.md).

| Subject | Choice | Reason |
|---|---|---|
| Circuit and firmware | The same as the tealight, read from the same file | One firmware, one Home Assistant link, one programmer |
| Battery | Protected 14500 (AA size) | Owner's choice. 1.6 to 2 times the capacity of the tealight's |
| Board | 14 x 44 mm | Just narrower than the cell, which sets the thickness |
| Antenna | Printed, from Infineon AN91445 | The tealight's antenna is wider than this board |
| Shell | Printed in a filament that looks like wax, in one piece | Best look for the least work. Dipping in wax fills the twist and needs a deep pot of hot wax. Casting looks most real, but needs a mould per shape and much work per candle |
| Shapes | Straight, tapered and twisted | Owner's choice, after the candles IKEA sells |
| Foot | 21.6 mm thick, 19 mm high | Fits a candlestick for normal 22 mm candles |
| Contact board | A snap-off part of the candle board | Owner's idea. Saves an order: $29.76 instead of $46.80 for 30, although JLCPCB charges it as a second design |
| Dock | Its own, for up to 12 | Owner's choice: firmer than an adapter ring in the tealight's dock |
| Dock board | One of 100 x 83.8 mm | Just inside the cheap size of 100 x 100 mm, so no wires between boards |
| Contacts | 5 V at the back, ground at the front, a key in the dock | One position only. The candle stands on the floor and the springs press against it |

## Radio options compared

Estimates at 4 hours a day, 90% brightness and 400 to 450 mAh usable. The scripts are in `estimates/`.

| Option | Runtime | Parts |
|---|---|---|
| v2.5: 433 MHz, linear regulator | 27–30 days | |
| 433 MHz FSK, ATtiny816 + CMT2219A | 35–39 days | €5.11 |
| **BLE, EFR32BG22 (chosen)** | **35–39 days** | **€5.21** |
| Same, pessimistic radio current | 33–37 days | €5.21 |
| BLE, CH592F | 26–29 days | €4.57 |
| Thread, nRF54L05 | 34–38 days | €7.12 |
| BLE, ESP32-C3 | 16–23 days | €5.74 |
| BLE or Zigbee, ESP32-H2 | 22–29 days | €6.10 |
| Wi-Fi, ESP32-C3 | 9–23 days | €5.68 |
| Matter over Thread, ESP32-C6, asks every 15 s | 23–25 days | about €5.90 |
| Same, asks every 1 to 2 s | 18–22 days | about €5.90 |

These costs were estimated before the board was drawn. The finished BOM comes to €5.53.
The ESP32-H21 may be an option later. It was not on sale when this was decided.

## Housing of the tealight

- 39 mm across, the same width as the IKEA SKATGÅS tealight. The shape is our own.
- The flame is 25 mm high and 8.6 mm wide on a 3 mm wick, 43 mm in total. It was 12 mm. The example is the rechargeable set of 4 with charging dock from HEMA: about 26 x 9 mm on a wick of almost 4 mm, measured from its photos.
- The flame is hollow above the LED, so the light also reaches the tip.
- The board snaps in from below. A key in the shell fits the board notch.
- The dock key fits one position only, so 5 V can't reach the wrong pad.
- The rim keeps the contacts 1 mm above the table.
- Snaps sit at the front and back, clear of the battery corners.

## Earlier versions

- **v1.0, v2.0:** design notes, in `history/`.
- **v2.4:** first KiCad board with a TPS62120 converter.
- **v2.5:** ATtiny412 and CMT2210LB at 433 MHz with an XC6206 regulator. Complete with firmware and controller, tested only in simulation.

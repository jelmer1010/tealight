# Charging dock for tealights

Charges 12, 6 or 3 candles at the same time from one USB-C charger. Each candle has its own light: **red while it charges, green when it is full**, so you can take out a full candle and put the next one in.

**Only for tealights.** A [dinner candle](../../dinner-candle/README.md) has other contacts and its [own dock](../../dinner-candle/dock/README.md). In this one it can short the pins or get the 5 V the wrong way round.

**First design. It has been checked on the computer only, nothing has been ordered, printed or built.**

![Docks for 12, 6 and 3 candles](pictures/sizes.png)

| Dock for | 12 candles | 6 candles | 3 candles |
|---|---|---|---|
| Boards | 4 | 2 | 1 |
| Size | 164 x 124 x 13.4 mm | 83 x 124 x 13.4 mm | 43 x 124 x 13.4 mm |
| Current at 5 V | 2.6 A | 1.3 A | 0.65 A |
| USB-C charger | 15 W or more | 7.5 W or more | Any |
| Parts, without shipping and filament | $6.47 | $3.27 | $1.68 |
| The same with the smallest orders (5 boards) | $9.21 | $7.41 | $6.55 |

Charging takes about 2.5 hours, and 80% is reached after 1.8 hours (calculated). Five boards are enough for one dock of 12 and one of 3.

## Using it

- Put the candle in with its groove to the front, where the USB socket is. Any other way it stays up 3 mm and gets no contact.
- The light in the front right corner belongs to that candle.
- An empty place is green too. A candle that stays green right after you put it in while it is not full makes no contact: put it in again or clean the contacts.
- Red turns green when the charge current falls below 15 to 45 mA. The charger chip in the candle stops at about 21 mA. If the light changes a little early, the candle is still about 99% full by calculation.
- Use a good, short USB-C cable. With a poor cable and a charger at the lowest allowed voltage, charging 12 candles takes up to 3 hours.
- **When the dock loses its power, all candles on it light up.** To a candle this is the same as being lifted.

## How it works

![Cut through one candle](pictures/section.png)

**Identical boards, one per three candles.** Each one is 28 x 96.8 mm and serves the three candles behind each other. Boards up to 100 x 100 mm are cheap: five pieces cost $2.10 at JLCPCB on 29 December 2026. One large board for 12 candles was $10.40, and separate small boards for the spring pins were dearer too. Only one board gets the USB socket with R9, R10 and C2: the second from the left, or the left one in a dock of two. Short wires link the boards.

**No USB-PD chip.** Two 5.1 kΩ resistors ask for 5 V at up to 3 A. PD chargers of 15 W and more offer that. A higher voltage would need a PD chip and a converter, and the candles need 5 V anyway.

**The light.** The charge current of a candle returns through 0.5 Ω. A comparator (LM339) checks whether there is more than 15 mV across it, which is 30 mA. The lights have a red and a green LED behind one shared 1 kΩ resistor. While the red one is on, it holds the voltage at about 2 V. That is too low for green, so green goes out by itself and no extra parts are needed.

**Shared ground point.** 15 mV is little. R1, R2, R3 and R8 therefore connect to ground at one spot, and the current of the other boards flows past it. That leaves 0.1 mV of error by calculation. In the first layout it was up to 42 mV, which would have given wrong lights.

**A fuse per board.** F1 resets itself after a short, for example by a coin on the spring pins.

**No magnets.** The candle rests on the spring pins with its own weight. The pins stand 0.4 mm higher than its contacts, so both always touch. A candle weighs about 20 g, which gives 8 g per pin. That is not enough to push the springs in, so the candle stands on the tips and leans back by 1 degree. By calculation the contacts may even be five times worse than normal without slowing down the charging.

![Schematic of one board](pictures/schematic.png)

## Building it

You need the parts in [`dock_parts.csv`](dock_parts.csv), which has a column for each size. The STL files and the order files for the board are in the [releases](https://github.com/jelmer1010/tealight/releases).

![Top and bottom of the board](pictures/board.png)

1. Print `tray` and `base` of your size, without supports. They come from [`tealight_dock.scad`](tealight_dock.scad): `cols` is the number of boards.
2. Solder the flat parts on the bottom of the boards. J11, R9, R10 and C2 go on one board only.
3. Solder the spring pins on the top. They have a flat base: put solder on the pad, stand the pin on it and heat the pad from below, through the hole. Keep them upright.
4. Put the lights in from the top, but don't solder them yet. The flat side goes to the square pad marked R, which is the front.
5. Lay the boards in the tray, push the lights into their holes until they stop, and solder them now. This way they all stick out the same.
6. Link the boards with wires of about 2 cm: 5V to 5V and GND to GND. Seen from above, the board with the USB socket is the second from the left, or the left one of two.
7. Measure between 5V and GND before you connect a charger: it must not be a short.
8. Screw on the base with M3 x 8 screws: seven for 12 candles, five for 6 and four for 3.

![The boards in the base](pictures/inside.png)

## First test

1. Connect a charger without candles. All lights must be green.
2. Hold a 100 Ω resistor between the two pins of a place (50 mA, 1/4 W or more). Its light must turn red. With 470 Ω (11 mA) it must stay green.
3. Put in one candle. Its flame goes out and the light turns red.

## Checked

- KiCad 9.0.2: ERC 0 findings, DRC 0 findings, no unconnected pads, board and schematic match.
- Resistance of the copper, the ground error, charging time and voltages, and the weight on the pins: calculated with the scripts in `calc/`.
- Housings of all three sizes: no part, wire, candle or USB plug hits another one. A candle fits in one position only, and touches both pins.
- Stock and prices at LCSC on 29 December 2026.

## Not checked

- Nothing has been built. Print the board 1:1 and lay the parts on it before ordering.
- How hot a full dock gets, and how the fuses behave when warm. They carry 0.64 A and are rated 0.77 A at 50 °C.
- Contact with only 8 g per pin. Try it with one candle and a dock for three first. If a light flickers or stays green, clean the contacts. Springs of 5 to 10 g would be the next thing to try.
- Every USB-C charger of 15 W should offer 5 V at 3 A, but we have tried none. The dock cannot see what a charger offers: a dock of 12 on a weak one makes the charger switch off or charges slower.

## Files

| Folder | Contents |
|---|---|
| `kicad/` | The board, made by the scripts |
| `generator/` | `make.sh` makes the board, the parts list and `board.scad`, and runs ERC and DRC. `make.sh route` also searches new tracks |
| `tealight_dock.scad` | The housing. Choose what to show with `part` |
| `calc/` | `charge.py` charging time, `copper.py` copper and ground error, `contact.py` weight on the pins |
| `tools/` | `export.sh` makes the STL files, `check.py` checks the fit, `pictures.sh` makes the pictures |

`make.sh` overwrites `kicad/`. Don't run it after changing the board by hand.

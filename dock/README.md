# Charging dock

Charges 12 candles at the same time from one USB-C charger. Each candle has its own light: **red while it charges, green when it is full**, so you can take out a full candle and put the next one in.

**First design. It has been checked on the computer only, nothing has been ordered, printed or built.**

![The dock with ten candles](pictures/dock.png)

| | |
|---|---|
| Size | 164 x 124 x 13.4 mm, 4 candles wide and 3 deep |
| Power | USB-C PD charger of 15 W or more. The dock uses 5 V, up to 2.6 A |
| Charging time | About 2.5 hours for 12 empty candles, 80% after 1.8 hours (calculated) |
| Parts | $7.59 for one dock, $9.91 with the smallest orders at LCSC. Shipping and filament are not included |

## Using it

- Put the candle in with its groove to the front, where the USB socket is. Any other way it stays up 3 mm and gets no contact.
- The light in the front right corner belongs to that candle.
- An empty place is green too. A candle that stays green right after you put it in while it is not full makes no contact: press it down or clean the contacts.
- Red turns green when the charge current falls below 15 to 45 mA. The charger chip in the candle stops at about 21 mA. If the light changes a little early, the candle is still about 99% full by calculation.
- Use a good, short USB-C cable. With a poor cable and a charger at the lowest allowed voltage, charging takes up to 2.8 hours.
- **When the dock loses its power, all candles on it light up.** To a candle this is the same as being lifted.

## How it works

![Cut through one candle](pictures/section.png)

**Four identical boards.** Each one is 28 x 96.8 mm and serves the three candles behind each other. Boards up to 100 x 100 mm are cheap: five pieces cost $2.10 at JLCPCB on 29 December 2026. One large board for all candles was $10.40, and separate small boards for the spring pins were dearer too. The fifth board is a spare. Only the second board from the left gets the USB socket with R9, R10 and C2. Short wires link the boards.

**No USB-PD chip.** Two 5.1 kΩ resistors ask for 5 V at up to 3 A. PD chargers of 15 W and more offer that. A higher voltage would need a PD chip and a converter, and the candles need 5 V anyway.

**The light.** The charge current of a candle returns through 0.5 Ω. A comparator (LM339) checks whether there is more than 15 mV across it, which is 30 mA. The lights have a red and a green LED behind one shared 1 kΩ resistor. While the red one is on, it holds the voltage at about 2 V. That is too low for green, so green goes out by itself and no extra parts are needed.

**Shared ground point.** 15 mV is little. R1, R2, R3 and R8 therefore connect to ground at one spot, and the current of the other boards flows past it. That leaves 0.1 mV of error by calculation. In the first layout it was up to 42 mV, which would have given wrong lights.

**A fuse per board.** F1 resets itself after a short, for example by a coin on the spring pins.

**Magnets.** A magnet under each place pulls on the steel washer under the candle with about 170 g by calculation. Two spring pins push back with at most 99 g.

![Schematic of one board](pictures/schematic.png)

## Building it

You need the parts in [`dock_parts.csv`](dock_parts.csv) and per candle one wide M3 washer (DIN 9021, 9 x 0.8 mm). It must be **steel**: stainless ones are often not magnetic. Glue it in the printed ring on the bottom of the candle board.

![Top and bottom of the board](pictures/board.png)

1. Print `tray` and `base` from [`tealight_dock.scad`](tealight_dock.scad), without supports. Both print the way they are exported.
2. Solder the flat parts on the bottom of the four boards. J11, R9, R10 and C2 go on one board only.
3. Solder the spring pins on the top. They have a flat base: put solder on the pad, stand the pin on it and heat the pad from below, through the hole. Keep them upright.
4. Put the lights in from the top, but don't solder them yet. The flat side goes to the square pad marked R, which is the front.
5. Glue the 12 magnets in the tray. They only need to attract the washers, so which way up doesn't matter.
6. Lay the boards in the tray, push the lights into their holes until they stop, and solder them now. This way they all stick out the same.
7. Link the boards with six wires of about 2 cm: 5V to 5V and GND to GND. The board with the USB socket is the second one from the left, seen from above.
8. Measure between 5V and GND before you connect a charger: it must not be a short.
9. Screw on the base with seven M3 x 8 screws.

![The boards in the base](pictures/inside.png)

## First test

1. Connect a charger without candles. All 12 lights must be green.
2. Hold a 100 Ω resistor between the two pins of a place (50 mA, 1/4 W or more). Its light must turn red. With 470 Ω (11 mA) it must stay green.
3. Put in one candle. Its flame goes out and the light turns red.

## Checked

- KiCad 9.0.2: ERC 0 findings, DRC 0 findings, no unconnected pads, board and schematic match.
- Resistance of the copper, the ground error, charging time and voltages, and the pull of the magnet: calculated with the scripts in `calc/`.
- Housing: no part, wire, candle or USB plug hits another one. A candle fits in one position only.
- Stock and prices at LCSC on 29 December 2026.

## Not checked

- Nothing has been built. Print the board 1:1 and lay the parts on it before ordering.
- How hot a full dock gets, and how the fuses behave when warm. They carry 0.64 A and are rated 0.77 A at 50 °C.
- Whether printed parts turn out close enough for the magnets: 0.3 mm more distance costs about a third of the pull.
- Every charger should offer 5 V at 3 A from 15 W, but we have tried none. Older USB chargers with a USB-A plug may give less.

## Files

| Folder | Contents |
|---|---|
| `kicad/` | The board, made by the scripts |
| `generator/` | `make.sh` makes the board, the parts list and `board.scad`, and runs ERC and DRC. `make.sh route` also searches new tracks |
| `tealight_dock.scad` | The housing. Choose what to show with `part` |
| `calc/` | `charge.py` charging time, `copper.py` copper and ground error, `magnet.py` magnet |
| `tools/` | `export.sh` makes the STL files, `check.py` checks the fit, `pictures.sh` makes the pictures |

`make.sh` overwrites `kicad/`. Don't run it after changing the board by hand.

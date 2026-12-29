# Charging dock for dinner candles

Charges up to 12 dinner candles from one USB-C charger. Each candle has its own light: **red while it charges, green when it is full**.

**First design. It has been checked on the computer only, nothing has been ordered, printed or built.**

![Dock with nine candles](../pictures/dock.png)

| | |
|---|---|
| Places | 12, in 4 columns of 3. You can use any number of them |
| Size | 117 x 89 x 26 mm. The candles stand 18 mm deep |
| USB-C charger | 15 W or more for 12 candles (2.6 A at 5 V) |
| Charging time | 4 to 5 hours with an 800 to 1000 mAh cell (calculated) |
| Parts, without shipping and filament | $5.07, or $9.07 with the smallest orders (5 boards) |

**Only for dinner candles.** Never put a dinner candle in the dock for [tealights](../../tealight/dock/README.md): its contacts are in other places, so it can short the pins or get the 5 V the wrong way round.

## Using it

- The groove in the foot goes to the front, away from the USB socket. Any other way the candle stays up about 3 mm and gets no contact.
- The light at the front right of a place belongs to that candle. An empty place is green too.
- A candle that stays green right after you put it in while it is not full makes no contact: put it in again or clean the contacts.
- **When the dock loses its power, all candles on it light up.** To a candle this is the same as being lifted.

## How it works

One board of 100 x 83.8 mm, just inside the size that is cheap to order. It has four times the circuit of the tealight's dock, with the same parts: 0.5 Ω in the ground wire of each candle, and an LM339 per column that switches the light at 30 mA. Each column has its own fuse that resets itself. The tealight's [dock page](../../tealight/dock/README.md#how-it-works) explains the circuit.

A dinner candle weighs about 75 g, more than the springs push up. It stands on the floor of its place and the pins press against it, which is a firmer contact than in the tealight's dock.

![Top and bottom of the board](../pictures/dock_board.png)

![Schematic](../pictures/dock_schematic.png)

## Building it

The parts are in [`dock_parts.csv`](dock_parts.csv). The STL files and the order files are in the [releases](https://github.com/jelmer1010/tealight/releases).

1. Print `tray` and `base`, without supports.
2. Solder the flat parts and the USB socket on the bottom of the board.
3. Solder the 24 spring pins on the top. Put solder on the pad, stand the pin on it and heat the pad from below, through the hole. Keep them upright.
4. Put the lights in from the top, but don't solder them yet. The flat side goes to the square pad marked R, which is the front. **Their legs must be at least 20 mm long.**
5. Lay the board in the tray, push the lights into their holes until they stop, and solder them now.
6. Measure between 5V and GND before you connect a charger: it must not be a short.
7. Screw on the base with six M3 x 8 screws.

![The board in the base](../pictures/dock_inside.png)

## First test

1. Connect a charger without candles. All lights must be green.
2. Hold a 100 Ω resistor between the two pins of a place (50 mA, 1/4 W or more). Its light must turn red. With 470 Ω (11 mA) it must stay green.
3. Put in one candle. Its flame goes out and the light turns red.

## Checked

- KiCad 9.0.2: ERC 0 findings, DRC 0 findings, no unconnected pads, board and schematic match.
- Copper, by calculation: the ground error is at most 0.33 mV of the 15 mV threshold, and at most 24 mV is lost on the way to a candle and back.
- Fit, by script: tray, base, board and USB plug, and candles of all three shapes in all 12 places. In any wrong position a candle stays up at least 2.9 mm.

## Not checked

- Nothing has been built. Print the board 1:1 and lay the parts on it before ordering.
- How hot a full dock gets, and how the fuses behave when warm.
- The length of the LED legs. The data sheet suggests 28 mm; measure them when they arrive.
- Candles have a little play and can lean about 1 degree, so the tops of two neighbours may touch.

## Files

| Folder | Contents |
|---|---|
| `kicad/` | The board, made by the scripts |
| `generator/` | `make.sh` makes the board, the parts list and `board.scad`, and runs ERC and DRC. `make.sh route` also searches new tracks |
| `dinner_dock.scad` | The housing. Choose what to show with `part` |
| `calc/copper.py` | Copper and ground error |

`make.sh` overwrites `kicad/`. Don't run it after changing the board by hand.

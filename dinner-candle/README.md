# Dinner candle

A tall candle for a normal candlestick, in three shapes: straight, tapered and twisted. It has the same light, firmware and control over Bluetooth Low Energy (BLE) as the [tealight](../tealight/README.md), runs 8 to 11 weeks at 4 hours a day (estimate) and charges on its own dock for up to 12.

![The three shapes in a candlestick](pictures/looks.png)

> **Designed and checked on the computer only.** Nothing has been ordered, printed or built yet, see [Not checked](#not-checked).

| | Straight | Tapered | Twisted |
|---|---|---|---|
| Height without the flame | 190 mm | 208 mm | 208 mm |
| Thickness | 21.6 mm | 22.8 mm, 14 mm at the top | 22.6 mm, 10.8 mm at the top |
| Height to print | 188 mm | 206 mm | 206 mm |
| Weight (calculated) | 75 g | 78 g | 72 g |

The foot is 21.6 mm thick and 19 mm high, for a candlestick with a hole of 22 mm. With the flame, each candle is 28 mm higher. The shapes follow the candles IKEA sells: [JUBLA](https://www.ikea.com/ee/en/p/jubla-unscented-chandelier-candle-white-60191916/) (straight), KLOKHET (tapered) and [CONTORTATALL](https://www.ikea.com/be/en/p/contortatall-unscented-chandelier-candle-twisted-pink-10637199/) (twisted). Those are about 22 mm thick too. Parts cost €6.43 per candle, without filament, shipping and VAT.

## What is inside

![Dinner candle, cut open](pictures/section.png)

The narrow [board](hardware/README.md) sits at the top with its antenna up, clear of a metal candlestick. Below it is a protected 14500 cell (AA size). The board for the contacts in the foot is a snap-off part of the candle board.

## Why a wax-look filament

| Way to get the look | Realistic | Work per candle |
|---|---|---|
| **Printed in a filament that looks like wax (chosen)** | Good, depends on the filament and thin layers | Print it |
| Printed shell dipped in wax | Very good, but only for a straight candle: wax fills the twist | A deep pot of hot wax, several dips |
| Wax cast around a core | Best, it is real wax | A mould per shape, then pouring, cooling and cleaning |

- **Filament:** start with ivory or white silk PLA, which makers of LED candles use for a wax look. Matte PLA is the other one to try. We have not compared them ourselves.
- **Try before you print a whole candle:** print `sample`, a slice of 35 mm, in each filament and hold it next to a real candle.
- PLA gets soft at about 55 to 65 °C. Don't leave the candle in a hot car or next to a real flame. PETG takes more heat.

## Printing

Nothing needs supports. The STL files are in the [latest release](https://github.com/jelmer1010/tealight/releases).

| Part | Filament | How |
|---|---|---|
| `shell` | Wax look | Upright, 0.12 to 0.16 mm layers, 3 walls, **brim of 8 mm**, slow. It stands on a ring of only 18.6 mm |
| `foot`, `wick_ring` | Wax look | 0.12 to 0.16 mm layers |
| `seat`, `cradle` | Any | 0.2 mm layers |
| `flame`, `flame_plug` | Translucent or natural | The same parts as the tealight's |

Put the seam of the twisted shell in a groove and that of the others at the back. If your printer is less than 210 mm high, print the straight one, or set `candle_h` in [`housing/dinner_candle.scad`](housing/dinner_candle.scad) to 180 or more.

## Building it

You also need two M2 x 5 countersunk self-tapping screws, thin wire (0.8 mm over the insulation), black heat-shrink tube of 2 mm for the wick, and a piece of soft foam 4 mm thick.

**The cell needs solder tabs.** Protected 14500 cells, such as the Keeppower P1450C2, are sold with a button top and without tabs. Weld two nickel strips on it with a spot welder, or let a battery shop do it. Never solder on the cell itself: heat damages it.

1. **Solder the board** and snap off the contact board: [`hardware/README.md`](hardware/README.md#assembly).
2. **Program it** with the same clamp and firmware as the tealight: [`firmware/README.md`](../firmware/README.md). Do this before you solder any wire.
3. **LED:** put the heat-shrink tube and `flame_plug` over the LED wires, and solder them to `LED` on the board.
4. **Dock wires:** solder two wires of about 15 cm from `DOCK` + and - to 5V and GND on the contact board. Put `seat` around the short piece between the contact board and the cell.
5. **Lay the board in the cradle,** antenna at the end with the two lips. One turn of tape holds it. The LED wires go to the front, away from the antenna.
6. **Cell, last:** plus to `BAT` +, minus to GND on the contact board, both on the tabs. Cover the tabs with tape.
7. **Slide the string in from below,** LED first, with the dock wires in the groove at the front. The LED and its plug come out through the hole at the top. The foam goes between cell and cradle.
8. **Push the foot on.** Its groove is at the front too, and the contact board fits one way only. Fasten it with the two screws.
9. Slide `wick_ring` around the wick, press it in, and push the flame over the LED. A tiny drop of glue holds it.

To open it again: take off the flame and the ring, remove the two screws and pull everything out from below.

## The dock

Up to 12 candles, in a block of 117 x 89 mm. The light next to each candle is red while it charges and green when it is full. Charging takes 4 to 5 hours. More in [`dock/README.md`](dock/README.md).

![Dock with nine candles](pictures/dock.png)

## Checked

- Fit of all three shapes, by script: no part hits another one, board, cradle and cell slide in from below, the LED passes the hole, and the walls are at least 0.75 mm thick.
- Every flat underside is small enough to print without supports.
- A candle fits the dock one way only, and 5 V and ground meet the right pins.
- The boards: see [`hardware/README.md`](hardware/README.md) and [`dock/README.md`](dock/README.md).

## Not checked

- Nothing has been built, printed or measured. Build one candle first.
- How much a printed candle really looks like wax.
- Printing something this tall and narrow. If it comes loose, use a wider brim.
- Radio range. The antenna is a different one from the tealight's, and the LED wires pass it.
- Cells differ. Measure yours: up to 14.6 mm thick and 53.5 mm long fits. Use thicker foam for a shorter one.

## Files

| Folder | Contents |
|---|---|
| [`hardware/`](hardware/README.md) | Board: KiCad project, parts list and the scripts that make it |
| `housing/dinner_candle.scad` | All printed parts. Choose with `part` and `look` |
| [`dock/`](dock/README.md) | Charging dock: board, housing, parts list and calculation |
| `tools/` | `export.sh` makes the STL files, `check.py` checks the fit, `pictures.sh` makes the pictures |
| `pictures/` | Pictures for these pages |

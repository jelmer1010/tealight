# Dinner candle, draft

A narrow version of the tealight board for a dinner candle with a 14500 cell. **This is a first draft: only the board layout exists, checked on the computer. Don't order it yet.**

![Top of the board](pictures/board_top.png)
![Bottom of the board](pictures/board_bottom.png)

| | |
|---|---|
| Board | 14 x 44 mm, 2 layers, 0.8 mm, all parts on one side |
| Cell | Protected 14500 (AA size). These are 14.2 to 14.6 mm thick and 52 to 53.5 mm long |
| Circuit | The same as the [tealight](../hardware/README.md), read from the same file. The same firmware should run on it |
| Antenna | Printed, 7 x 11 mm, from Infineon AN91445. The tealight's antenna is 15 mm wide and doesn't fit |
| Programming | The tealight's 6-pin clamp. The board has 5 contacts: the empty sixth pin hangs beside the board |

**Why 14 mm?** The cell sets the width of the tube. The board with its parts fits a round hole of just over 14 mm. A protected cell needs 14.2 to 14.6 mm, so a narrower board would not make the candle thinner.

## In the candle

From top to bottom: flame, LED wires, board with the antenna up, cell, dock contacts in the foot.

- Keep the antenna in the upper half: a metal candlestick around the foot blocks the radio.
- The LED wires have to pass the antenna. Lead them along the wall of the tube, as far from the antenna as possible.
- The two dock wires pass the cell, so the tube needs a groove for them.
- With a hole of 15 mm, a wall of 1.2 mm and 2 mm of wax, the candle becomes about 21.5 mm thick.
- Pour the wax before the cell goes in. A lithium cell must not get hot.

## Estimates

- Runtime: with 800 to 1000 mAh about 1.6 to 2 times that of the tealight (35 to 39 days), so 8 to 11 weeks at 4 hours a day.
- Charging takes 4 to 5 hours, because the current stays 213 mA. That keeps the dock's lights and power supply usable.

## Not checked

- Nothing has been built or measured.
- The antenna in this narrow shape, next to a cell and wires and inside ABS and wax. C17 is the spare spot to tune it.
- There is no shell, no foot with contacts and no dock that fits a dinner candle.
- The clamp can be put on one place too far to the side, since the board is narrower than the clamp. Watch the 5V mark.
- C8, C11, C14, C15, C16, C17, L3, FB2 and U1 have no printed label, there is no room. KiCad shows them on the F.Fab layer.

`generator/make.sh` builds the board and the pictures again. It overwrites `kicad/`.

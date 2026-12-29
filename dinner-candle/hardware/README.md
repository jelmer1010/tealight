# Dinner candle board v1.0

The circuit of the [tealight](../../tealight/hardware/README.md) on a board of 14 x 44 mm, with the round contact board for the foot attached to it. Open `kicad/dinner_candle.kicad_pro` in KiCad 9. The order files are in the [releases](https://github.com/jelmer1010/tealight/releases).

| Top | Bottom |
|---|---|
| ![Top of the board](../pictures/board_top.png) | ![Bottom of the board](../pictures/board_bottom.png) |

| | |
|---|---|
| Size | 14 x 44 mm. With the contact board 18.6 x 63.9 mm |
| Order as | 2 layers, **0.8 mm thick** (the antenna depends on it), ENIG |
| Circuit and firmware | The same as the tealight's, read from the same file |
| Antenna | Printed, 7 x 11 mm, from Infineon AN91445. The tealight's is 15 mm wide and doesn't fit |
| Programming | The tealight's 6-pin clamp. The board has 5 contacts, and the empty sixth pin hangs beside it |
| Parts | [`dinner_candle_v1.0_BOM.csv`](dinner_candle_v1.0_BOM.csv), €6.43 per candle. The cell is €2.85 of that |

**Why 14 mm?** The cell sets the width of the tube. The board with its parts fits a round hole of just over 14 mm, so a narrower one would not make the candle thinner.

## The snap-off contact board

It saves a second order, and there is always one for every candle. The tab sits in a flat side of the round board, so what is left of it stays inside the circle.

JLCPCB counts it as a second design and charges for that. Prices on 29 December 2026 for boards with gold (ENIG), without shipping:

| Boards | Snap-off | Two separate orders |
|---|---|---|
| 5 | $25.46 | $37.60 |
| 30 | $29.76 | $46.80 |

Choose **2** at "Different Design" and "Panel by Customer" when you order there.

## Assembly

1. Print paste through a 0.1 mm stencil, place the parts and reflow the board on the heater. Leave C17 empty.
2. Let it cool. Hold the candle board close to the holes and bend the round board until it breaks off. File the edges if a rough bit sticks out.
3. Program the board now, with the clamp on the bare end. Look at the mark `5V`: the board is narrower than the clamp, so the clamp also fits one place too far to the side.
4. Then solder the wires, as in the [building steps](../README.md#building-it).

C8, C11, C14, C15, C16, C17, L3, FB2 and U1 have no printed label, there is no room. KiCad shows them on the F.Fab layer.

## Checked

- KiCad 9.0.2, 29 December 2026: no unconnected pads and no clearance errors. As on the tealight, 6 overlapping courtyards remain around the radio parts, on purpose.
- All 140 pads that both boards have in common are on the same nets as on the tealight.
- The contacts in the foot against the pins of the dock: 5 V at the back and ground at the front on both.

## Not checked

- Nothing has been built or measured. Print the board 1:1 and lay the parts on it before ordering.
- The antenna in this narrow shape, next to a cell and wires and inside plastic. C17 is the spare spot to tune it.
- Runtime. With 800 to 1000 mAh it is about 1.6 to 2 times that of the tealight by calculation.
- How cleanly the contact board breaks off.

`generator/make.sh` makes the board, the parts list and the pictures again, and checks them. It overwrites `kicad/`. `make.sh route` also searches new tracks.

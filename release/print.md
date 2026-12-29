# Parts to print

Every STL file lies the way it prints best. Units are mm. No supports are needed anywhere. Nothing has been printed yet: print one candle first and try your board and battery in it.

## Tealight (`tealight/`)

| File | Material | Settings |
|---|---|---|
| `shell.stl` | White PLA or PETG | 0.2 mm layers, 3 walls, 15% infill. Prints upside down |
| `flame.stl` | Translucent or natural PLA or PETG | 0.12 to 0.16 mm layers, 2 walls, 15% infill, brim of 4 mm, slow. Print several at once, so each layer can cool |
| `flame_plug.stl` | The same as the flame | Nothing special, it is 3.7 x 3 mm |
| `dock-…/tray.stl` | Any, white hides the LEDs least | 0.2 mm layers, 3 walls, 15% infill |
| `dock-…/base.stl` | Any | The same |

Choose **one** dock: for 12, 6 or 3 candles.

| Dock | Size | Print bed at least |
|---|---|---|
| 12 candles | 164 x 124 mm | 180 mm |
| 6 candles | 83 x 124 mm | 130 mm |
| 3 candles | 43 x 124 mm | 130 mm |

Batteries of the type 902030 differ: the shell takes up to about 30.4 mm in length.

## Dinner candle (`dinner-candle/`)

Choose **one** shell: straight, tapered or twisted. The other parts are the same for all three.

| File | Material | Settings |
|---|---|---|
| `sample.stl` | Every filament you want to try | A slice of the candle. Print it first and hold it next to a real candle |
| `shell-straight.stl` (188 mm high), `shell-tapered.stl`, `shell-twisted.stl` (206 mm high) | Looks like wax: start with ivory or white silk PLA | 0.12 to 0.16 mm layers, 3 walls, **brim of 8 mm**, slow. Put the seam in a groove of the twist, or at the back |
| `foot.stl`, `wick_ring.stl` | The same as the shell | 0.12 to 0.16 mm layers |
| `seat.stl`, `cradle.stl` | Any | 0.2 mm layers, 3 walls |
| `flame.stl`, `flame_plug.stl` | Translucent or natural | As for the tealight, it is the same flame |
| `dock-12-candles/tray.stl`, `base.stl` | Any | 0.2 mm layers, 3 walls, 15% infill. 117 x 89 mm |

It takes protected 14500 cells up to 14.6 mm thick and 53.5 mm long. Measure yours.

## If something doesn't fit

Change the sizes at the top of `tealight_housing.scad`, `tealight_dock.scad`, `dinner_candle.scad` or `dinner_dock.scad` in the project and export again.

# Parts to print

Every STL file lies the way it prints best. Units are mm. No supports are needed anywhere.

| File | Material | Settings |
|---|---|---|
| `candle/shell.stl` | White PLA or PETG | 0.2 mm layers, 3 walls, 15% infill. Prints upside down |
| `candle/flame.stl` | Translucent or natural PLA or PETG | 0.12 to 0.16 mm layers, 2 walls, 15% infill, brim of 4 mm, slow. Print several at once, so each layer can cool |
| `candle/flame_plug.stl` | The same as the flame | Nothing special, it is 3.7 x 3 mm |
| `dock-…/tray.stl` | Any, white hides the LEDs least | 0.2 mm layers, 3 walls, 15% infill |
| `dock-…/base.stl` | Any | The same |

Choose **one** dock: for 12, 6 or 3 candles.

| Dock | Size | Print bed at least |
|---|---|---|
| 12 candles | 164 x 124 mm | 180 mm |
| 6 candles | 83 x 124 mm | 130 mm |
| 3 candles | 43 x 124 mm | 130 mm |

Print one shell first and try your board and battery in it. Batteries of the type 902030 differ: the shell takes up to about 30.4 mm in length.

Nothing has been printed yet. If something doesn't fit, change the sizes at the top of `housing/tealight_housing.scad` or `dock/tealight_dock.scad` and export again.

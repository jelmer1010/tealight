# Order the boards

Upload the `gerbers-….zip` of a board to the board maker as it is.

| | `candle-board` | `dock-board` |
|---|---|---|
| Size | 36 mm round | 28 x 96.8 mm |
| Layers | 2 | 2 |
| **Thickness** | **0.8 mm**, the antenna depends on it | 1.6 mm |
| Finish | ENIG (gold), for the contacts | Any |
| Copper | 1 oz | 1 oz |
| Needed | One per candle | One per 3 candles |
| Stencil | Top, 0.1 mm | Bottom, optional |

- `parts.csv` has the parts with their order numbers.
- `placement.csv` has the place of every part in mm. If you let a factory place the parts, check the direction of every chip and LED in its preview: each factory counts angles differently.
- In a dock only one board gets the USB socket, with R9, R10 and C2.

**Order the smallest number first.** Neither board has ever been made. Print the board 1:1 on paper and lay the parts on it before you order. How to solder them is in `hardware/README.md` and `dock/README.md` of the project.

# Order the boards

Choose your candle and order its board and the board of its dock. Upload the `gerbers-….zip` of a board to the board maker as it is.

| | `tealight-board` | `tealight-dock-board` | `dinner-candle-board` | `dinner-candle-dock-board` |
|---|---|---|---|---|
| Size | 36 mm round | 28 x 96.8 mm | 18.6 x 63.9 mm | 100 x 83.8 mm |
| Layers | 2 | 2 | 2 | 2 |
| **Thickness** | **0.8 mm**, the antenna depends on it | 1.6 mm | **0.8 mm**, the antenna depends on it | 1.6 mm |
| Finish | ENIG (gold), for the contacts | Any | ENIG (gold), for the contacts | Any |
| Copper | 1 oz | 1 oz | 1 oz | 1 oz |
| Needed | One per candle | One per 3 candles | One per candle | One per 12 candles |
| Stencil | Top, 0.1 mm | Bottom, optional | Top, 0.1 mm | Bottom, optional |

- `parts.csv` has the parts with their order numbers.
- `placement.csv` has the place of every part in mm. If you let a factory place the parts, check the direction of every chip and LED in its preview: each factory counts angles differently.
- **Dinner candle:** the round part at the end of the board is the contact board for the foot. It snaps off. JLCPCB counts that as two designs: choose 2 at "Different Design" and "Panel by Customer".
- **Tealight dock:** only one board gets the USB socket, with R9, R10 and C2.

**Order the smallest number first.** None of these boards has ever been made. Print the board 1:1 on paper and lay the parts on it before you order. How to solder them is in the `README.md` files in `hardware/` and `dock/` of each candle in the project.

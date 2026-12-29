# LED tealight: working notes

Rechargeable, remote-controlled LED tealight. Read `docs/decisions.md` for the choices and reasons.
Current work is v3.0. `archive/` is finished: leave it unchanged unless asked.

## Next steps (ask the owner which comes first)
1. ERC and DRC are done (KiCad 9.0.2): only 6 known courtyard overlaps in the radio match remain. Rerun both after every board change. The ANT to GND connection is intended (antenna).
2. Open `housing/tealight_housing.scad` in OpenSCAD, render it (F6), print `dock_test` and one shell.
3. Write test firmware for the BGM220 Explorer Kit before ordering boards.
4. Design the charging dock. It shows the charge state from its own output current.
5. Move the ESPHome controller (ESP32-C3) from 433 MHz to BLE.
6. Make Gerbers, BOM and placement files for ordering.

## Rules
- Goals: long runtime first, parts under €8 per candle, 1800 K and CRI 90 or higher.
- Parts come from LCSC or a European distributor, whichever is cheaper per part.
- Write plainly, and say clearly what was not tested.
- Never commit `secrets.yaml`.

## Board scripts (`hardware/generator/`)
- Run them from that folder. They need Python 3 with numpy, scipy, matplotlib and Pillow, plus `rsvg-convert`.
- Order: `render.py`, `kicad.py`, `verify.py`, `draw_sch.py`, `bom.py`, `check.py`.
- **`kicad.py` deletes and rewrites `hardware/kicad/`.** Once the board has been edited by hand in KiCad, don't run it again.
- `design.py` has the parts and nets, `pos.py` the placement, `rt.json` the finished routing.
- `kicad.py` calls `fill.py`, which needs KiCad's Python module (`/usr/bin/python3`, `pcbnew`) for the ground fill. Without it, press B in KiCad.
- KiCad joins wires only at their ends. `split()` in `sch.py` cuts them where parts connect; keep it after all drawing calls.
- Keep via holes out of the dock contacts and programming pads: DRC doesn't check this, and solder can run through.
- `route.py` and `finish.py` make a new routing. `finish.py <file>` overwrites `rt.json`.

## Housing scripts (`housing/tools/`)
- Run them from that folder. `scad.py` is a small OpenSCAD reader made for this project, because OpenSCAD was not available. With OpenSCAD installed, use that for rendering and STL export.
- `check.py` tests collisions, thin walls and overhangs and writes `shell.npy` and `flame.npy`. Add `dock` to test the index key. It takes several minutes.
- Then: `check_insertion.py`, `render.py`, `label_pictures.py`.

## Coordinates
- Housing: seen from above, x to the right, y up, antenna at +y, board notch at -y, z = 0 is the table.
- Board (KiCad): the same, but y points down.
- Contacts, seen from above in housing coordinates: 5 V at (-7.5, -4.6), ground at (7.5, -4.6), both 6 mm.
- Programming pads at y = -12: VDD, DIO, GND, CLK, RST at x = -5.08, -2.54, 0, 2.54, 5.08.
- Seen from below, left and right are swapped.

## Known limits
- 902030 cells vary. The shell takes up to about 30.4 mm length at 20 mm width.
- Antenna matching assumes a 0.8 mm board and has not been measured.
- Runtime figures are estimates.

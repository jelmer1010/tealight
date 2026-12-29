# LED candles: working notes

Two rechargeable LED candles, controlled over Bluetooth Low Energy (BLE) from Home Assistant: `tealight/` (v3.0) and `dinner-candle/` (v1.0). Each folder has `hardware/`, `housing/` and `dock/`. `firmware/` and `home-assistant/` are shared. Read `docs/decisions.md` for the choices and reasons. `archive/` is finished: leave it unchanged unless asked.

## Next steps (ask the owner which comes first)
1. ERC and DRC are done (KiCad 9.0.2): only 6 known courtyard overlaps around the radio parts remain. Rerun both after every board change. The ANT to GND connection is intended (antenna).
2. Open `tealight/housing/tealight_housing.scad` in OpenSCAD, render it (F6), print `dock_test` and one shell.
3. Before ordering: measure the LED voltage at 5 mA (`tealight/hardware/README.md`, "Not checked"). The firmware is written and goes straight onto the board, without an Explorer Kit. It has never run on hardware.
4. The tealight's dock has a first design in `tealight/dock/`, never built. Before ordering: print the board 1:1, and the tray for 3 candles to try the pins and the lights. A candle rests on the pins with only 8 g each (owner's choice, no magnets).
5. Try the Home Assistant link with real candles: `home-assistant/README.md`. It has only run against emulated ones.
6. Order files, STL files, firmware and the integration for both candles are in the GitHub release v3.1.0. Make a new release after changes, see "Release".
7. Dinner candle: print `sample` in two filaments and one shell, and measure a 14500 cell, before ordering boards.
8. Later (owner's wish): direct control over BLE without Home Assistant. Keep the characteristics in `firmware/README.md` open and documented, and don't build anything that only works through Home Assistant.

## Rules
- Goals: long runtime first, parts under €8 per candle, 1800 K and CRI 90 or higher.
- Parts come from LCSC or a European distributor, whichever is cheaper per part.
- Write plainly, and say clearly what was not tested.
- Never commit `secrets.yaml`.

## Tealight board scripts (`tealight/hardware/generator/`)
- Run them from that folder. They need Python 3 with numpy, scipy, matplotlib and Pillow, plus `rsvg-convert`.
- Order: `render.py`, `kicad.py`, `verify.py`, `draw_sch.py`, `bom.py`, `check.py`.
- **`kicad.py` deletes and rewrites `tealight/hardware/kicad/`.** Once the board has been edited by hand in KiCad, don't run it again.
- `design.py` has the parts and nets, `pos.py` the placement, `rt.json` the finished routing.
- `kicad.py` calls `fill.py`, which needs KiCad's Python module (`/usr/bin/python3`, `pcbnew`) for the ground fill. Without it, press B in KiCad.
- KiCad joins wires only at their ends. `split()` in `sch.py` cuts them where parts connect; keep it after all drawing calls.
- Keep via holes out of the dock and programming contacts: DRC doesn't check this, and solder can run through.
- `route.py` and `finish.py` make a new routing. `finish.py <file>` overwrites `rt.json`. After a small change use `reroute.py <seed> <seconds> <nets>`: it keeps the other tracks.

## Firmware (`firmware/`)
- `setup.sh` installs the tools in `~/.local/share/tealight-tools`, `build.sh` builds, `flash.sh` writes it to the board, `tests/run.sh` runs all tests. Run the tests after every change, also after a change in `tealight/hardware/generator/design.py`.
- All decisions are made on the system work queue (`src/main.c`). There is no room for another stack: 98% of the memory is used.
- The radio library takes 6.6 KB with malloc while it runs. `tests/check_radio_memory.py` guards that.
- `bt_le_adv_stop()` leads to the `recycled` callback. Never start advertising from there without a real disconnect: it once looped forever and the chip never slept.
- Only pins on ports A and B work with timers and interrupts in deep sleep. Ports C and D just keep their state.
- Programmer: a Raspberry Pi Pico (about €2 to €4) or DAPLink on a 6-pin PCB clamp, and `flash.sh`. Not a J-Link, that is too expensive. R10, R11 and D1 on the board make its 3.3 V safe for the 2.6 V chip. Don't replace them with resistors to ground: the pull-up in the chip would drain the battery.
- The Silicon Labs start-up code keeps SWD on in deep sleep (EM2DBGEN, 0.5 µA). Keep it: `tests/check_pins.py` checks it. RST is then only a spare way in.
- Data sheets: use the one of the EFR32BG22**C112**, not the family sheet. The Silicon Labs site refuses automatic downloads, so ask the owner.

## Home Assistant (`home-assistant/`)
- `tests/run.sh` runs all tests (about three minutes), also after a change of the broadcast in `firmware/src/ble.c`. The layout is in `firmware/README.md` and in `custom_components/tealight/protocol.py`.
- Never let the candles broadcast more often than once per second: the owner worries about disturbance with 20 to 50 candles.
- Run one scenario with 20 candles at a time, and look at `uptime`. On an overloaded PC the times mean nothing. `COUNT=50` tests 50 candles.
- Look up `bleak_retry_connector.BleakClientWithServiceCache` when connecting, not at import: Home Assistant replaces it.
- The folder is not called `homeassistant`, because Python would confuse it with Home Assistant itself.

## Tealight housing scripts (`tealight/housing/tools/`)
- Run them from that folder. `scad.py` is a small OpenSCAD reader made for this project, and it runs these checks. For rendering and STL export use OpenSCAD: `~/.local/share/tealight-tools/openscad/openscad` on the owner's PC.
- `check.py` tests collisions, thin walls and overhangs and writes `shell.npy` and `flame.npy`. Add `dock` to test the index key too. It takes two to three minutes: run it in the background.
- Then: `check_insertion.py`, `render.py`, `label_pictures.py`.

## Tealight dock (`tealight/dock/`)
- `generator/make.sh` makes the board from `design.py`, plus the parts list and `board.scad`, and runs ERC and DRC (both must be 0). It overwrites `tealight/dock/kicad/`. `make.sh route` also searches new tracks.
- After a change of the tracks: `/usr/bin/python3 calc/copper.py export`, then `python3 calc/copper.py`. The ground error must stay far below 15 mV. R1, R2, R3 and R8 must share one ground point.
- The dinner candle's board and dock use the scripts and designs of the tealight's: after a change there, run its two `make.sh` too.
- After a change of the housing: `tools/export.sh <folder>`, then `tools/check.py <folder>`, then `tools/pictures.sh <folder>`. Python needs numpy, scipy, trimesh, manifold3d, vtk and Pillow.
- `cols` in `tealight_dock.scad` is the number of boards: 4, 2 or 1. The scripts always handle all three sizes.
- `tealight_dock.scad` includes the candle's model, so a change of the candle also changes the dock.
- Boards must stay within 100 x 100 mm: above that the price more than doubles.

## Dinner candle (`dinner-candle/`)
- `hardware/generator/make.sh` makes the board, the parts list, `housing/board.scad` and the pictures of the board, and checks them. Parts and nets come from the tealight's `design.py`, only the places are its own. 6 courtyard overlaps are normal.
- The round contact board for the foot is part of the candle board (`FOOT…` in `design.py`), with its own nets `FOOT_5V` and `FOOT_GND`. They don't touch the nets of the candle board on purpose: wires join them.
- `compare.py` checks the nets against the tealight and the contacts against the pins of the dock.
- `dock/generator/make.sh` makes the dock's board (ERC and DRC must be 0). It draws one column and repeats it four times.
- After a change of a model: `tools/export.sh <folder>`, `tools/check.py <folder>`, `tools/pictures.sh <folder>`. The checks take about a minute.
- The inside is the same for all three looks. The shell must stay 9.3 mm in radius up to z = 172, because the board is 14 mm wide.
- Never let a dinner candle into the tealight's dock: both pins can hit the same contact.

## Release (`release/`)
- `make.sh <version>` makes the four packages for both candles in `release/out` from the last commit and checks them. `print.md`, `firmware.md`, `boards.md` and `home-assistant.md` are the guides inside, `notes.md` is the text on GitHub.
- Also set the version in `home-assistant/custom_components/tealight/manifest.json`. Mark a release as "pre-release" until a real candle has worked.
- `firmware/flash.sh` and `home-assistant/flash-proxy.sh` must work on their own, outside the project: they are in the packages.
- `gh` is in `~/.local/bin` on the owner's PC.

## Coordinates
- Tealight housing: seen from above, x to the right, y up, antenna at +y, board notch at -y, z = 0 is the table.
- Board (KiCad): the same, but y points down.
- Contacts, seen from above in housing coordinates: 5 V at (-7.5, -4.6), ground at (7.5, -4.6), both 6 mm.
- Programming contacts at y = -13.5: 5V, GND, DIO, CLK, RST, empty at x = -6.35, -3.81, -1.27, 1.27, 3.81, 6.35. Each 1.9 x 3 mm.
- Seen from below, left and right are swapped.
- Tealight dock: the front left candle is at 0,0 and the USB socket at -y.
- Dinner candle: z = 0 is the bottom of the foot, the front (groove, parts of the board) at -y. Contacts: 5 V at y = 7.5, ground at y = -7.5.
- Dinner candle dock: the front left candle is at 0,0 and the USB socket at +y, the back.

## Known limits
- 902030 cells vary. The shell takes up to about 30.4 mm length at 20 mm width.
- The dinner candle takes 14500 cells up to 14.6 x 53.5 mm. Protected ones are sold without solder tabs: nickel strips have to be welded on.
- Antenna matching is the circuit of the EFR32BG22C112 data sheet on a 0.8 mm board. It has not been measured.
- Runtime figures are estimates.

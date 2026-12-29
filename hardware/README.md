# LED tealight candle v3.0 (preview of schematic and layout)

Open `kicad/tealight.kicad_pro` in KiCad 8 or newer.

## Board
- 36 mm round, 2 layers, **0.8 mm thick** (the radio matching expects this), ENIG finish.
- All parts are on the top. The bottom has only contact pads, so it sits flat on a heater.
- Smallest gap between nets: 0.15 mm. Smallest track: 0.2 mm. Vias: 0.5 mm with a 0.3 mm hole.
- Notch at the bottom edge: 2 mm wide, 1.5 mm deep.
- Antenna matching as in the EFR32BG22C112 data sheet (figure 5.4, table 5.1), from the chip: C15 1.2 pF to ground, L3 2.6 nH in series, C19 1.3 pF to ground, C16 18 pF in series. Order these exact parts from the BOM: a looser tolerance shifts the matching.

## Contacts, seen from below
- Left 6 mm pad: ground. Right 6 mm pad: 5 V from the dock.
- Small row, left to right: empty, RST, CLK, DIO, GND, 5V (2.54 mm apart, each 1.9 x 3 mm). It fits a 6-pin PCB clamp with spring pins. A Raspberry Pi Pico or DAPLink connects directly, see `../firmware/README.md`.
- The empty contact is there on purpose: with the clamp on backwards, the 5 V lands on it.
- To measure the supply (VDD), use the + pad of the LED.
- The printed ring is the place for a steel washer, M3 wide (DIN 9021, 9 x 0.8 mm). The magnet in the dock pulls on it.

## Programming circuit
The programmer gives 3.3 V, but the chip runs at 2.6 V at first and its pins may get at most 0.3 V more. R10 and R11 (4.7 kΩ) limit the current to about 0.12 mA and D1 passes that on to the supply. At that current D1 drops at most 0.24 V according to its data sheet. Plain resistors to ground would also work, but they would drain the battery: the chip holds DIO high all the time.

## Assembly
1. Print paste through a 0.1 mm stencil, place the parts, reflow on the heater. Leave C17 empty.
   C15 has no printed label, there is no room. It is the middle one of the three small capacitors right above the chip, between C14 and C12.
2. Program the board now, with the clamp on the bare edge.
3. Solder the LED wires, then the battery wires last. Mind + and -.
4. Glue the steel washer in the printed ring on the bottom. Stainless ones are often not magnetic. The board under it has only the green solder mask as insulation, so use a glue or tape that covers the whole ring.
5. Insulate the battery from the parts. Keep the battery and wires out of the antenna strip.

## Checked
- 142 schematic pins against 142 board pads: no differences. No open nets and no unwanted shorts.
- The antenna is connected to ground at one end on purpose.
- KiCad 9.0.2, 29 December 2026: ERC 0 findings. DRC no unconnected pads, no clearance errors, and the net names match the schematic.
- DRC still reports 6 overlapping courtyards around L3, C12, C14 to C17 and C19. The radio parts are close together on purpose; the pads don't overlap. Place them carefully.
- No via hole comes out inside a dock or programming contact.
- All 32 pins of U3 against table 6.1 of the EFR32BG22C112 data sheet, revision 1.2: no differences. The supply voltages, crystal, coil and capacitors of the chip are within its limits too. It needs no 32 kHz crystal.

## Not checked
- Footprints against the real parts: print the board 1:1 and lay the parts on it before ordering.
- The programming circuit and the fit of the clamp: shops don't state how far its pins reach.
- Antenna tuning and range: only a real board can show these. The matching values are for a 50 ohm antenna; C17 is the spare spot to correct the antenna.
- The firmware in `../firmware/` has never run on a board. Assemble one board first and follow its first power-up steps.
- The LED voltage. The LED gets at most 2.9 V, minus 0.11 V over R9 at 5 mA. Measure one LED at 5 mA before ordering boards: above about 2.77 V it is dimmer than planned.
- No Gerber files yet: this version is for review.

Antenna dimensions: Texas Instruments AN043 (SWRA117D), through the KiCad footprint library.

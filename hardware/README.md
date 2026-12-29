# LED tealight candle v3.0 (preview of schematic and layout)

Open `kicad/tealight.kicad_pro` in KiCad 8 or newer.

## Board
- 36 mm round, 2 layers, **0.8 mm thick** (the radio matching expects this), ENIG finish.
- All parts are on the top. The bottom has only contact pads, so it sits flat on a heater.
- Smallest gap between nets: 0.148 mm. Smallest track: 0.2 mm. Vias: 0.5 mm with a 0.3 mm hole.
- Notch at the bottom edge: 2 mm wide, 1.5 mm deep.

## Contacts, seen from below
- Left 6 mm pad: ground. Right 6 mm pad: 5 V from the dock.
- Small row, left to right: RST, CLK, GND, DIO, VDD (2.54 mm apart).

## Assembly
1. Print paste through a 0.1 mm stencil, place the parts, reflow on the heater. Leave C17 empty.
2. Solder the LED wires, then the battery wires last. Mind + and -.
3. Insulate the battery from the parts. Keep the battery and wires out of the antenna strip.

## Checked
- 134 schematic pins against 134 board pads: no differences. No open nets and no unwanted shorts.
- The antenna is connected to ground at one end on purpose. KiCad may mention this.

## Not checked
- KiCad was not available, so run ERC and DRC yourself before ordering.
- Antenna tuning and range: only a real board can show these.
- Firmware does not exist yet. Test it on a BGM220 Explorer Kit first.
- No Gerber files yet: this version is for review.

Antenna dimensions: Texas Instruments AN043 (SWRA117D), through the KiCad footprint library.

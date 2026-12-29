# LED tealight: design v2.5
28 December 2026. Replaces v2.4. Covers the candle. The beta controller is in `controller/`; the charging base has no schematic yet.

## What changed from v2.4
| Change | Result |
|---|---|
| U2: TPS62120 buck to XC6206P332MR (3.3 V, SOT-23) | Easy to solder, about EUR 0.75 cheaper, no switching noise near the receiver |
| L1, R9, R10, C3, C6, C14 removed | 33 fitted parts became 27 |
| C4: 4.7 uF to 10 uF 0805 | Same part as C1 and C2, so one less type to buy |
| R5/R6: 100k/150k to 10k/15k | Leakage through D1 can no longer look like a docked candle. Only draws current while docked |
| R11: 75 to 100 ohm | About 5 mA peak at 3.3 V |
| Third copper layer is now a second ground plane | All signals fit on the top layer |
| More space between parts | Easier hand soldering |

## Circuit in short
- D1, U1 (TP4057) charge the battery with about 233 mA. DS1: red = charging, green = full.
- U2 gives 3.3 V to the ATtiny412 and uses about 1 uA itself.
- PA2 switches the CMT2210LB receiver on for 11 ms per second. PA1 reads its data.
- PA3 drives the flame LED through R11 with PWM. PA6 sees the charger.
- Pogo rings, inside to outside: GND, VCHG, UPDI, VTG (3.3 V through 10k).

## PCB
- 36 mm round, 4 layers: parts and ground, ground, ground, contact rings.
- Rings by radius: GND 0-2.5 mm, VCHG 3.9-5.7, UPDI 7.0-8.8, VTG 10.1-11.9.
- Smallest clearance 0.155 mm, tracks 0.2 mm or wider, 24 vias of 0.5/0.3 mm, none in a pad.
- Antenna: 151 mm meander on the edge, not tuned yet.
- LED1 and BT1 are wire pads. The + is printed next to them.
- L2 has no printed label. It sits between C12/L3 and the antenna, next to TP1.

## Checked automatically
- Schematic against netlist: 86 pins, no differences. Board against netlist: no differences.
- 425 copper items: no clearance violations, no open connections.
- The zipped Gerber files were read back, drawn and traced: 26 nets, no opens, no shorts, no loose copper.
- Every solder mask opening exposes exactly one net. No print on pads.

These checks are own scripts. **The files were never opened in KiCad.** In KiCad 8 or later, press B to fill the zones, then run ERC and DRC. The Gerbers already contain the filled copper.

## Check before ordering
1. **DS1 polarity.** The maker's drawing was not readable. The board assumes both cathodes are pins 1 and 2 on one short side. A reversed part stays dark but is not damaged.
2. **Battery size.** A 30 x 20 mm cell has a 36.1 mm diagonal and just fits a 36.6 mm inner diameter. A 32 mm cell does not.
3. Print the board 1:1 and lay the real parts on it. Footprints were drawn from standard package sizes.
4. Y1 has 20 pF load capacitance, the receiver asks for 15 pF. Expect a small frequency offset inside its 330 kHz bandwidth.
5. RF parts L2, L3, C12 and C13 are start values. Tune them with battery, wires and shell in place.
6. **Do not use the UMW TP4057 (C725791).** It charges to 4.24 V.
7. Let the shell rim stand 0.3-0.5 mm below the rings. If metal connects UPDI to GND, the battery slowly drains.

## Runtime
Timing from the simulated firmware, currents from datasheets, 4 hours a day, 400-450 mAh usable.

| Brightness | Days per charge |
|---|---|
| 100 % | 22-25 |
| 90 % (default) | 27-30 |
| 80 % | 33-37 |
| 50 % | 67-76 |

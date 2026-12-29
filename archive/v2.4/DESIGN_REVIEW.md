# LED tealight: design v2.4
28 December 2026. Replaces v2.3. Covers the candle only; the remote and charging base have no schematic yet.

## What changed from v2.3
| Change | Result |
|---|---|
| Receiver: SYN480R to CMT2210LB, powered from PA2 | High = on, low = fully off. 3225 crystal replaces the 13 mm HC-49S. |
| Charger: TP4056 to TP4057 (TPOWER) | SOT-23-6, no heat pad. About 233 mA, below the cell's 0.5C limit. |
| Dock logic: Q1, D2, R7, R8, R14 removed | R5/R6 tell the MCU on PA6 that it is docked. The buck always runs, so programming works docked or not. |
| Outer ring: PROG_EN to VTG | Programmer can read target voltage through 10k, which also limits a short on a metal surface to about 0.3 mA. |
| Flame LED switch: Q2, R12, R13 removed | PA3 drives the LED through R11 (75 ohm). |
| DS1 | One red/green 1210 LED at the board edge replaces two 0603 LEDs. |
| L1: 22 uH, 3 x 3 x 1.5 mm | The value TI optimised for, smaller and lower. |
| R9/R10: 510k/180k | TI's published 3.06 V combination, with 15 pF. |
| Silkscreen | Part labels and + marks added. L2 has no label; it sits between C12 and the antenna feed. |

40 fitted parts became 33.

## Firmware must do this
1. DOCK (PA6) high: flame LED and receiver off, then sleep. PA6 can wake the MCU from any sleep mode.
2. DOCK falling: start the 15 s pairing window and leave storage mode. Docking no longer resets the MCU, so keep the watchdog on.
3. Receiver: PA2 high, wait 3 ms, listen about 25 ms, PA2 low, once per second. Keep the PA1 pull-up off. The remote repeats each command for more than 1 second.
4. Low battery: the buck passes the cell voltage straight through once it nears 3 V. Measure VDD against the internal reference and shut down below about 2.9 V.

## Estimated runtime
4 hours a day, 25 ms listening per second, 3.7 V average cell voltage, 92% buck efficiency, 0.4 mA MCU while lit.

| LED average | Estimated light | 400 mAh usable | 450 mAh usable |
|---|---|---|---|
| 2.5 mA | 0.7 lm | 31 days | 35 days |
| 3.0 mA | 0.9 lm | 27 days | 31 days |
| 4.2 mA (about SKATGAS level) | 1.2 lm | 21 days | 24 days |

## PCB
- 36 mm round, 4 layers: parts + GND pour, GND plane, signals, pogo rings.
- Rings by radius: GND 0-2.5 mm, VCHG 3.9-5.7, UPDI 7.0-8.8, VTG 10.1-11.9.
- Antenna: 151 mm meander, untuned.
- LED1 and BT1 are wire pads. Square pad = LED cathode / battery plus.

## Check before ordering
1. In KiCad 8 or later, press **B** to fill both GND zones, then run ERC and DRC. The files were checked with separate scripts, never in KiCad. The JLCPCB Gerbers already contain the filled copper.
2. **DS1 polarity.** The Lite-On drawing was not readable. The board assumes both cathodes are pins 1 and 2 on one short side, both anodes on the other. Check the drawing or use a multimeter. If reversed, turn the LED 180 degrees; red and green may then swap.
3. **Battery size.** A true 30 x 20 mm cell has a 36.1 mm diagonal and just fits a 36.6 mm inner diameter. A 32 mm long protected cell does not.
4. Print the board 1:1 and lay the real parts on it. Footprints were drawn from standard package sizes.
5. **R11.** 75 ohm is calculated for about 5 mA at full PWM, but only about 0.4 V is across it, so LED tolerance matters. Measure and adjust.
6. **RF values.** L3 = 39 nH and C12 = 10 pF are calculated from the receiver's input impedance (487 ohm // 3.6 pF) for roughly 50 ohm. The meander is not 50 ohm. Tune L2, L3, C12, C13 with battery, wires and shell fitted.
7. Y1 has 20 pF load capacitance; the datasheet asks for 15 pF. Expect a small frequency offset inside the 330 kHz bandwidth.
8. U1 dissipates up to about 0.3 W and lowers its current when hot. Check its temperature next to the battery on the first charge.

## Sourcing
Prices were collected on 28 December 2026, some from older listings. "Estimate" means no small-quantity price was found. **Do not substitute the cheaper UMW TP4057 (C725791):** it charges to 4.24 V.

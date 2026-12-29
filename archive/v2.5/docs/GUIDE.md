# LED tealight v2.5: build and programming guide

28 December 2026

## Order the boards

Upload `jlcpcb/tealight_v2.5_gerbers.zip` to JLCPCB. The site should detect a 4-layer board of 36 × 36 mm.

| Setting | Choose |
| --- | --- |
| Layers | 4, in the order F_Cu, In1_Cu, In2_Cu, B_Cu |
| Thickness | 1.6 mm |
| Surface finish | ENIG (gold), because the contact rings wear |
| Mark on PCB | Remove mark, so no order number lands on the board |

For assembly, also upload `tealight_BOM_JLCPCB.csv` and `tealight_CPL_JLCPCB.csv`, and choose the top side. That covers 25 of the 27 parts. The flame LED and the battery are soldered on with wires.

Check these in the JLCPCB preview before paying:

- [ ] The dots at U1, U3, U4 and Y1 sit at pin 1
- [ ] The band of D1 sits at the white line
- [ ] DS1: its polarity could not be confirmed, see the last section
- [ ] Parts without JLCPCB stock are left out and soldered by hand

## Program the ATtiny412

The chip is programmed over one data wire (UPDI) with a USB-serial adapter of a few euros. The candle can stay closed, because all contacts are on the bottom of the board.

### What you need

- A USB-serial adapter with a **CH340** chip, switched to **3.3 V** signals
- One 470 Ω resistor and one Schottky diode (BAT43 or BAT54)
- A pogo-pin jig, or three thin wires soldered temporarily to the rings
- [avrdude](https://github.com/avrdudes/avrdude/releases) 7 or newer

### Wiring

![Programming schematic](programming_schematic.png)

| Adapter | Goes to | Remark |
| --- | --- | --- |
| 5V | VCHG, ring 2 | Powers the board, also without a battery |
| GND | GND, centre disc | |
| RXD | UPDI, ring 3 | Direct |
| TXD | UPDI, ring 3 | Through the 470 Ω resistor and the diode, band towards TXD |
| not connected | VTG, outer ring | Optional: a multimeter reads about 3.3 V here |

For a jig, place the four spring pins like this. The rings are round, so the candle fits in any rotation.

![Pogo pin positions](pogo_positions.png)

### Steps

Replace `COM5` with your own port, for example `/dev/ttyUSB0` on Linux.

1. Check the connection. The answer must contain signature `1e9223`.

   ```
   avrdude -c serialupdi -p t412 -P COM5 -b 57600 -v
   ```
2. Set the fuses, once per chip.

   ```
   avrdude -c serialupdi -p t412 -P COM5 -b 57600 -U fuse1:w:0x08:m -U fuse2:w:0x02:m -U fuse5:w:0xC5:m
   ```
3. Write the firmware.

   ```
   avrdude -c serialupdi -p t412 -P COM5 -b 57600 -U flash:w:tealight_candle_1.0.hex:i
   ```
4. Remove the 5 V. With a battery connected, the flame LED now slowly breathes: the candle runs and is waiting to be paired.

**Only write `0xC5` to fuse 5.** Another value can switch off the UPDI pin, and then only a special 12 V programmer can reach the chip. This setting also keeps the pairing when you update the firmware later.

### If it does not connect

| Symptom | Likely cause |
| --- | --- |
| No answer at all | Diode reversed, RXD and TXD swapped, or no 3.3 V on VTG |
| Works now and then | Dirty rings or loose pins. Clean with alcohol, or use `-b 19200` |
| Very slow with an FT232 adapter | Set its latency timer to 1 ms |
| Never works with an MCP2221 or PL2303 | Use a CH340 instead |

The wiring and adapter advice follow the [AVR-Guidance UPDI notes](https://github.com/SpenceKonde/AVR-Guidance/blob/master/UPDI/jtag2updi.md).

## First power-up

Test the first board step by step, without the battery at first.

1. Measure the resistance from GND to the + pad of BT1, and from GND to VTG. Neither may be a short circuit.
2. Put 5 V on VCHG, limited to 100 mA if you have a lab supply. VTG must read 3.2–3.4 V.
3. Program the chip as described above.
4. Remove the 5 V. Solder the battery: **+ to the pad marked +**. A reversed battery destroys the board.
5. Solder the flame LED: anode to the pad marked +.
6. Pair the candle with the controller and set brightness to 100 % and flicker to 0 %. Measure the DC voltage across R11.

| Voltage across R11 | Meaning |
| --- | --- |
| about 0.45 V | As calculated: 5 mA peak, 4.4 mA average |
| below 0.3 V | Dim. Use 68–82 Ω for R11 |
| above 0.8 V | Too much for the chip's pin. Use 150 Ω or more |

7. Put the candle on 5 V again: DS1 lights red. On the first full charge, feel whether U1 stays below about 60 °C, because it sits under the battery.

While you have no jig, use these points instead of the rings: TP1 for GND, and the pad of R1 nearest to R8 for UPDI.

## The ESP32-C3 controller

The beta controller is an ESP32-C3 board and a CC1101 radio module, joined by seven wires. The CC1101 has a crystal, runs on 3.3 V, and its power can be set to the legal limit. [ESPHome supports it directly](https://esphome.io/components/cc1101/).

### Wiring

![Controller schematic](controller_schematic.png)

| ESP32-C3 | CC1101 module | Pin on module |
| --- | --- | --- |
| 3V3 | VCC | 2 |
| GND | GND | 1 |
| GPIO3 | GDO0 (transmit data) | 3 |
| GPIO7 | CSN | 4 |
| GPIO4 | SCK | 5 |
| GPIO6 | MOSI | 6 |
| GPIO5 | MISO | 7 |

- Put 100 nF and 10 µF between VCC and GND, close to the module.
- Never connect the module to 5 V: it is rated for 3.6 V at most ([module manual](https://manuals.plus/ebyte/e07-m1101d-sma-cc1101-433mhz-dip-wireless-module-manual)).
- Fit a 433 MHz antenna before sending.
- The pin numbers are for the Ebyte E07-M1101D. Other CC1101 modules can have another order, so go by the pin names.

### Install

1. Copy the files from `controller/` to your ESPHome folder.
2. Rename `secrets.example.yaml` to `secrets.yaml` and fill it in.
3. Change `house` in `tealight-controller.yaml` to your own number between 0x00 and 0xFF. It keeps your candles apart from a neighbour's.
4. Install `tealight-controller.yaml` over USB the first time.
5. Add the device in Home Assistant.

Home Assistant then shows a light and a flicker slider for each of the seven channels, the same for all candles together, and buttons to pair, store and resend.

### How it sends

- Each command is repeated for 1.3 seconds, because a candle listens once per second. It is sent again 8 seconds later in case the first was missed. Pairing is sent only once.
- While you drag a slider, only the newest value is sent.
- The controller limits itself to 10 % air time per hour and 10 dBm, the limits for this band in the EU.
- Do not add `gdo0_pin` to the `cc1101` block. Sharing that pin with the transmitter is a [known cause of a CC1101 that receives but does not send](https://community.home-assistant.io/t/esp-cc1101-rf-433mhz-received-ok-sent-ko/1015325).

## Pairing and daily use

To pair, lift **one** candle off the charger and press the pair button of a channel within 15 seconds. The candle blinks its channel number. Pair the next candle after that, because every candle inside its 15 seconds accepts the command.

| What happens | What the candle does |
| --- | --- |
| Lifted off the charger, not paired | Breathes for 15 seconds, then burns with the default setting |
| Lifted off the charger, paired | Blinks its channel number, then resumes the last setting |
| Command received | Fades to the new setting, on average after half a second |
| Placed on the charger | Goes out. It keeps listening, so later changes are not lost |
| Store button | Switches off completely until it is charged again |
| Battery nearly empty | Switches off within a minute to protect the cell, until it is charged |

The radio is one-way, so Home Assistant shows what was sent, not what the candle received. If a candle missed something, press **Send all settings again**.

## Runtime and radio range

At the default brightness of 90 % the candle burns about 27–30 days per charge, at 4 hours a day. These figures combine timing from the simulated firmware with typical datasheet currents and 400–450 mAh of usable battery.

| Brightness | LED average | Days per charge |
| --- | --- | --- |
| 100 % | 4.2 mA | 22–25 |
| 90 % (default) | 3.5 mA | 27–30 |
| 80 % | 2.8 mA | 33–37 |
| 70 % | 2.2 mA | 41–46 |
| 50 % | 1.2 mA | 67–76 |

With the flame off, the candle uses about 45 µA. In storage it uses about 1 µA.

### If the range is too short

The antenna on the board has not been tuned, because that needs a real board with battery and shell. Test the range in the finished candle first. Then try these in order:

1. Turn or move the controller, and check that its antenna is for 433 MHz.
2. Remove L2 and solder a 17.3 cm wire to its pad nearest to L3. If that works much better, the board antenna needs tuning.
3. Tune L2, L3, C12 and C13 with an antenna analyser such as a NanoVNA, with battery and shell in place.

## What was checked, and what was not

All automated checks pass, but no real board, chip or radio has been tested yet. Order a small first batch.

| Part | Checked | Not checked |
| --- | --- | --- |
| Board | Schematic against layout, clearances, and the finished Gerber files traced back to the netlist | Never opened in KiCad. Run its ERC and DRC before you change the design |
| Candle firmware | 58 scenarios on a simulated ATtiny412 running the real machine code, 99 % of the code executed | Built with clang, not yet with avr-gcc. The supplied hex file is the tested one |
| Controller | Send queue and radio code (1,189 checks), all C++ in the YAML compiled, its signal decoded by the simulated candle | Not compiled by ESPHome itself, which was not available |

### Check before you order

- [ ] **DS1 polarity.** The board assumes both cathodes are pins 1 and 2. The maker's drawing was not readable, so compare it or use a multimeter. A reversed part does no harm, it just stays dark.
- [ ] **Battery size.** A 30 × 20 mm cell is 36.1 mm corner to corner and just fits a 36.6 mm inner diameter. A 32 mm long cell does not.
- [ ] **Footprints.** Print the board at 1:1 and lay the real parts on it.
- [ ] **Shell.** Let the rim stand 0.3–0.5 mm below the rings, so they never touch a metal surface.

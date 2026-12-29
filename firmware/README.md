# Candle firmware

Bluetooth Low Energy (BLE) firmware for the EFR32BG22C112F352GM32, built with Zephyr 4.5.1. **The same file goes into both candles**, the [tealight](../tealight/README.md) and the [dinner candle](../dinner-candle/README.md): their boards have the same circuit.

**It has never run on real hardware.** It is tested on a PC only, see [Tests](#tests).

## What the candle does

| Situation | Behaviour |
|---|---|
| Lifted off the dock | Always lights up, also when it was switched off before |
| On the dock | Flame out, battery charges, BLE stays on |
| Connected | Home Assistant or a phone sets on/off, brightness and flicker |
| Connection lost | Keeps burning with the last setting |
| Battery at 3.0 V, or the store command | Flame off. It broadcasts this for 2 seconds, then the radio goes off too, until it is put on the dock |
| Restart after a crash or a power loss | Continues with the saved setting |

Settings are saved 20 seconds after the last change.
v2.5 remembered on/off when it left the dock. v3.0 doesn't, because lifting it is the only switch it has.

## BLE

The name is `Tealight XXXX`, the last four digits of its address. A dinner candle uses the same name.

The candle broadcasts its state once per second. Home Assistant reads that, and connects only for a moment to change something. This way one ESP32 can handle dozens of candles, although it has room for about five connections. [`home-assistant/`](../home-assistant/README.md) has that side.

- The pace never goes up, so that many candles don't disturb each other or other BLE devices. With 50 candles each broadcast channel is in use 2% of the time.
- After a connection the candle waits a random time, up to a second, before it broadcasts again. Otherwise all candles would go on in step after "all off".
- A connection that is not used for 2 minutes is ended. There is only one, so a forgotten phone would shut out Home Assistant.

The pace and the 2 minutes are settings in `Kconfig`.

There is no pairing: anyone within range can control the candle. There is no update over BLE, new firmware goes in through the programming contacts.

The broadcast carries this as service data of `7ea11e00-5c3b-4f6a-9d0e-3b1c5a9f2d4e`, low byte first:

| Byte | Content |
|---|---|
| 0 | version, now 1 |
| 1 | sum of: 1 docked, 2 battery low, 4 LED fault, 8 stored, 16 on |
| 2, 3 | brightness, flicker |
| 4 | battery in percent |
| 5–6 | battery in mV, in steps of 10 |
| 7–8 | LED current while it is on in µA, in steps of 100 |
| 9 | last restart, the same numbers as below |

With a connection there is more. Service `7ea11e00-5c3b-4f6a-9d0e-3b1c5a9f2d4e`. The others differ only in the first group:

| Characteristic | Use | Content |
|---|---|---|
| `7ea11e01-…` | read, write, notify | on (0 or 1), brightness 1 to 255, flicker 0 to 255. One byte each, the last two may be left out. Brightness 0 keeps the old value |
| `7ea11e02-…` | write | 1 = three flashes to find it, 2 = store until docked |
| `7ea11e03-…` | read, notify | status, 14 bytes, see below |
| `2A19` in service `180F` | read, notify | battery in percent |

Status, low byte first:

| Byte | Content |
|---|---|
| 0 | version, now 1 |
| 1 | sum of: 1 docked, 2 battery low, 4 LED fault, 8 stored |
| 2–3 | battery in mV |
| 4–5 | LED current while it is on, in µA |
| 6–7 | supply voltage in mV, 2600 to 2900 |
| 8 | last restart: 0 unknown, 1 power, 2 reset pin, 3 voltage drop, 4 watchdog, 5 software, 6 crash |
| 9 | failed measurements |
| 10–13 | seconds since the last restart |

### Direct control without Home Assistant

An app or web page of our own is planned. Until then a general BLE app that can write bytes, such as nRF Connect, can do the same. Connect to a candle and write to `7ea11e01-5c3b-4f6a-9d0e-3b1c5a9f2d4e`:

| Bytes (hex) | Result |
|---|---|
| `01 FF 80` | On, full brightness, half flicker |
| `01 40` | On, a quarter of the brightness, same flicker |
| `00` | Off |

This is tested with a simulated phone only. On the dock the flame stays out.

What an app has to take into account:

- **One connection per candle.** Connect, write and disconnect again, like Home Assistant does. While a phone is connected, Home Assistant can't reach that candle.
- **The state is in the broadcast,** so showing all candles needs no connection.
- **Home Assistant follows.** After the phone disconnects it reads the new state from the next broadcast, so both can be used next to each other.
- **No pairing,** so nothing has to be set up, but anyone within range can do this.

## Build

```bash
./setup.sh
```

This installs the tools once, about 1.6 GB plus the Zephyr SDK of 2 GB, without root. Then:

```bash
./build.sh
```

The result is `build/candle/zephyr/zephyr.hex`. It uses 60% of the flash and 98% of the memory. The radio library also takes memory while it runs; that is reserved and tested.

## Flash

### The programmer: a Raspberry Pi Pico, about €2 to €4

A Pico or a clone with the RP2040 chip becomes a programmer with free firmware from Raspberry Pi. AliExpress had clones for $1 to $4 on 29 December 2026.

Make the programmer once:

1. Download `debugprobe_on_pico.uf2` from the [Raspberry Pi releases](https://github.com/raspberrypi/debugprobe/releases/latest). For a Pico 2 take `debugprobe_on_pico2.uf2`.
2. Hold BOOTSEL on the Pico while plugging it into USB. It shows up as a USB drive.
3. Copy the file to that drive. The Pico restarts as a programmer.
4. On Linux, allow your user to use it, once:

```bash
echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="2e8a", ATTR{idProduct}=="000c", MODE="0660", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/69-tealight.rules && sudo udevadm control --reload && sudo udevadm trigger
```

### The clamp and the wires

The board has six contacts in one row on the bottom, 2.54 mm apart. They fit a PCB clamp with spring pins from AliExpress: **2.54 mm, 6P, single row**. Seen from below, with the row at the bottom, from left to right:

| Contact | Pico | Pin on the Pico |
|---|---|---|
| (empty) | nothing | |
| RST | GP1 | 2 |
| CLK | GP2 | 4 |
| DIO | GP3 | 5 |
| GND | GND | 38 |
| 5V | VBUS | 40 |

- **No loose resistors.** They are on the board now: R10, R11 and D1 bring the 3.3 V of the Pico down to what the 2.6 V chip may get.
- **No battery needed.** The 5 V of the Pico powers a bare board through its charger. If a battery is connected, it charges.
- **Clamp on backwards?** That does no harm: the 5 V then lands on the empty contact.
- **Put the clamp on before you solder the battery and LED wires.** Their pads lie right above the row, on the other side of the board. Later it still works, but the wires are in the way.
- The parts behind the row are up to 1.3 mm high. If the clamp tilts on them, stick a strip of foam to its flat side.
- Some guides for this chip use GP4 for reset. That is wrong for this Pico firmware: its source code says GP1.

Shop pages don't say how far the pins of a clamp are from its edge. The contacts are 3 mm long, so pins between 3 and 6 mm from the edge of the board will hit them. The circuit, the clamp and running on 5 V without a battery have not been tried yet.

### The command

```bash
./flash.sh
```

It writes, reads back and starts the firmware. The first time it downloads `probe-rs`, the program that does this. If it can't connect, try slower:

```bash
SPEED=100 ./flash.sh
```

RST is a spare way in. The candle can be programmed while it sleeps, because the firmware keeps the programming connection on. That costs about 0.5 µA according to the chip manual.

### Other programmers

| Programmer | For this chip |
|---|---|
| DAPLink or other CMSIS-DAP stick | Should work with the same `flash.sh` and the same wires, without extra parts. Its signals may be up to 3.3 V |
| ESP32-S3 with CMSIS-DAP firmware | [One person did it](https://github.com/OpenDisplay/Firmware_Unified/issues/561) with this chip family, at 10 kHz and without RST. An ESP32-C3 can only do it over Wi-Fi |
| ST-Link V2 clone | No report found for this chip. Made for STM32, and RST on most clones is not a usable reset. Take a Pico |
| J-Link | Should work too, but expensive and not needed |

**Not tried on our board yet.** Others have written this chip family [with a Pico 2 and OpenOCD](https://github.com/OpenEPaperLink/Tag_FW_EFR32xG22/issues/22), and `probe-rs` was [tested on an EFR32BG22C224](https://github.com/probe-rs/probe-rs/pull/1556). If `probe-rs` fails, OpenOCD is the second choice. It must be a version from after February 2026.

## First power-up

Do this with one board, before the others are assembled.

1. **Without battery or LED:** measure the resistance from battery + to ground, and from VDD (the LED + pad) to ground. Neither may be a short.
2. **Use a lab supply instead of the battery:** 3.7 V, limited to 50 mA. VDD must read 2.6 V. If it doesn't, stop.
3. **Solder the LED**, mind + and -.
4. **Flash the firmware**, take the clamp off and restart the board. The clamp's 5 V counts as the dock, and there the flame stays out. Watch the LED:

| LED | Meaning |
|---|---|
| Short flash, half a second dark, then a flame | Good |
| Nothing at all | The chip doesn't run: check VDD, the soldering of the chip, and the LED |
| Only one short flash | The chip runs but the start hangs: look at the crystal Y1 first |
| A short flash that repeats | It keeps restarting: look at the supply |
| Short flash, then 5 flashes | Pins, timer or converter failed to start |
| Short flash, then 7 flashes | The radio failed to start |

5. **Measure VDCDC** (at L2 or C5): 1.8 V once the firmware runs.
6. **Look for the candle** with a Bluetooth app that shows characteristics, such as nRF Connect. Read the status and compare battery and supply voltage with a multimeter.
7. **Read the LED current** in the status at full brightness. Under 5.6 mA at 2.9 V supply, this LED needs more voltage than the board can give and the flame is dimmer than planned. Under 1 mA it reports an LED fault.
8. **Put 5 V on the dock contacts:** the flame goes out and the status says docked.
9. **Measure the sleep current** after 40 seconds without a connection, flame off. Disconnect the programmer and reconnect the battery first: a programmer can leave the chip in a mode that uses much more. Expect an average of tens of µA at most. Milliamps mean that it doesn't sleep.
10. **Tune the crystal** if connections drop or fail: `ctune` in `boards/tealight/candle/tealight_candle.dts`. It has the value of the Silicon Labs kit now. The radio needs the frequency within 50 ppm, and measuring that takes a spectrum analyser or frequency counter.

## Tests

```bash
tests/run.sh
```

| Test | What it does |
|---|---|
| logic | Flicker, dimming, supply steps and battery sums |
| pins | Runs the setup from the finished firmware in a processor emulator and compares the registers with the nets of the board |
| memory | Runs the start of the real radio library and checks that its memory fits |
| emulator | Runs the whole program in QEMU with a simulated phone: settings, dock, store, empty battery, restarts, LEDs that need more voltage, and whether the radio rests when nobody connects |

**What this can't show:** radio range and antenna, the crystal, real current use, the LED voltage, the measurements themselves, and whether the chip wakes and sleeps as the manual says.

## Files

| File | Content |
|---|---|
| `src/main.c` | All decisions |
| `src/light.c`, `flame.c`, `pwm.c` | From brightness to LED: fades, flicker, on-time and supply voltage |
| `src/ble.c` | Advertising and the characteristics |
| `src/battery.c` | Percentage and limits |
| `src/board_v3.c`, `early.c` | Everything that touches the pins |
| `boards/tealight/candle/` | Pins, clocks, voltages and flash layout |
| `soc/`, `dts/` | The C112 chip, which Zephyr doesn't include |

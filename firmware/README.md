# Candle firmware for board v3.0

Bluetooth LE firmware for the EFR32BG22C112F352GM32 on the 36 mm board, built with Zephyr 4.5.1.

**It has never run on real hardware.** It is tested on a PC only, see [Tests](#tests).

## What the candle does

| Situation | Behaviour |
|---|---|
| Lifted off the dock | Always lights up, also when it was switched off before |
| On the dock | Flame out, battery charges, Bluetooth stays on |
| Connected | Home Assistant or a phone sets on/off, brightness and flicker |
| Connection lost | Keeps burning with the last setting |
| Battery at 3.0 V, or the store command | Flame and radio off until it is put on the dock |
| Restart after a crash or a power loss | Continues with the saved setting |

Settings are saved 20 seconds after the last change.
v2.5 remembered on/off when it left the dock. v3.0 doesn't, because lifting it is the only switch it has.

## Bluetooth

The name is `Tealight XXXX`, the last four digits of its address. It is easy to find for 30 seconds after a start, after leaving the dock and after a lost connection. After that it advertises once per second.

There is no pairing: anyone within range can control the candle. There is no update over Bluetooth, new firmware goes in through the programming pads.

Service `7ea11e00-5c3b-4f6a-9d0e-3b1c5a9f2d4e`. The others differ only in the first group:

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

### The programmer

- It must speak SWD and **follow the voltage of the board**. The chip runs at 2.6 to 2.9 V and its pins may get at most 0.3 V more than that (data sheet, table 4.1). A programmer with fixed 3.3 V signals goes over that limit.
- A J-Link with a VTref input is the safe choice. `probe-rs` also knows this exact chip and works with cheaper CMSIS-DAP programmers, but check their signal voltage first.
- The board needs its battery while programming. **Never feed the VDD pad.** It only tells the programmer the voltage.

### The pads

Seen from below, with the row at the bottom, left to right:

| RST | CLK | GND | DIO | VDD |
|---|---|---|---|---|
| reset | SWCLK | ground | SWDIO | to VTref only |

**Connect RST as well.** Once the firmware runs, the chip sleeps nearly always and the programming connection is off in sleep. The programmer then only gets in while it holds the chip in reset.

### The command

With [probe-rs](https://probe.rs/docs/getting-started/installation/):

```bash
probe-rs download --chip EFR32BG22C112F352 --connect-under-reset --binary-format hex build/candle/zephyr/zephyr.hex
```

```bash
probe-rs reset --chip EFR32BG22C112F352 --connect-under-reset
```

With a J-Link, choose the device `EFR32BG22C112F352GM32` in J-Flash Lite and open the same hex file. None of this has been tried on a board yet.

## First power-up

Do this with one board, before the others are assembled.

1. **Without battery or LED:** measure the resistance from battery + to ground, and from VDD to ground. Neither may be a short.
2. **Use a lab supply instead of the battery:** 3.7 V, limited to 50 mA. VDD must read 2.6 V. If it doesn't, stop.
3. **Solder the LED**, mind + and -.
4. **Flash the firmware** and watch the LED:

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
9. **Measure the sleep current** after 40 seconds without a connection, flame off, programmer disconnected. Expect an average of tens of µA at most. Milliamps mean that it doesn't sleep.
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

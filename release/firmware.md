# Flash the candle

The firmware is the same for the tealight and the dinner candle.

You need a Raspberry Pi Pico (about €4) and a PCB clamp with 6 pins in one row, 2.54 mm apart.

**Once: make the programmer.** Download `debugprobe_on_pico.uf2` from the [Raspberry Pi releases](https://github.com/raspberrypi/debugprobe/releases/latest). Hold BOOTSEL on the Pico while you plug it in, and copy the file to the drive that appears.

**Wires.** The contacts are on the bottom of the board. Seen from below, with the row at the bottom, from left to right:

| Contact | Pico | Pin on the Pico |
|---|---|---|
| (empty) | nothing | |
| RST | GP1 | 2 |
| CLK | GP2 | 4 |
| DIO | GP3 | 5 |
| GND | GND | 38 |
| 5V | VBUS | 40 |

**Dinner candle:** snap off the round contact board first. The board has five contacts, RST to 5V. The empty pin of the clamp hangs beside it, next to RST: check that the 5 V wire is on `5V`.

**Flash.** Put the clamp on the board, plug in the Pico, and run this in this folder, on Linux or macOS:

```bash
./flash.sh
```

The first time it downloads probe-rs, the program that does the writing. If Linux doesn't find the Pico, the script shows the command that gives you access. Run that once and plug the Pico in again.

On Windows: install [probe-rs](https://probe.rs/docs/getting-started/installation/), then run `probe-rs download --chip EFR32BG22C112F352 --protocol swd --speed 500 --binary-format hex --verify tealight-firmware-….hex` with the name of the file in this folder. This has not been tried.

**Then** take the clamp off. The LED flashes once and the flame comes on. If it does something else, or for your very first board, follow "First power-up" in `firmware/README.md` of the project.

This firmware has never run on a real board. It is tested in an emulator.

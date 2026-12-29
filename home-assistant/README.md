# Home Assistant

Home Assistant controls both kinds of candle, tealights and dinner candles, over Bluetooth Low Energy (BLE). An ESP32 passes the BLE messages on, so the candles don't have to be near the computer that runs Home Assistant.

```
candles  ~~BLE~~  ESP32-C3 with ESPHome  ~~Wi-Fi~~  Home Assistant with the Tealight integration
```

**It has never run with real candles or a real ESP32.** It is tested on a PC, see [Tests](#tests).

Direct control without Home Assistant is planned, see [`firmware/README.md`](../firmware/README.md#direct-control-without-home-assistant).

## 1. Make the BLE proxy

An ESP32-C3 board is enough. It knows nothing about candles, so it needs no change when you add more.

1. Connect the ESP32 with USB and run in this folder, on Linux or macOS:

```bash
./flash-proxy.sh
```

It asks for your Wi-Fi, installs ESPHome if you don't have it, builds and writes. The first time takes longer: it downloads about 4 GB. Your Wi-Fi password and the passwords of the proxy go into `secrets.yaml`, which Git ignores. If you use ESPHome already: copy `secrets.example.yaml` to `secrets.yaml`, fill it in and run `esphome run tealight-proxy.yaml`.

2. Home Assistant finds the new ESPHome device. Add it, with the key that the script shows. It is also in `secrets.yaml` as `api_key`.

For a second one, change `name` and `friendly_name` at the top of the file first. If you already have an ESPHome Bluetooth proxy with `active: true`, that works too. Add the `build_flags` from our file to it, otherwise it hears only half of the broadcasts while it connects.

## 2. Install the integration

1. Copy the folder `custom_components/tealight` into the `custom_components` folder of Home Assistant, next to `configuration.yaml`.
2. Restart Home Assistant.

It is made for Home Assistant 2026.10.

## 3. Add the candles

Lift them off the dock, near a proxy. Then go to **Settings > Devices & services > Add integration > Tealight**. It shows all new candles it hears, already ticked, and adds them in one go. Home Assistant also reports each new candle by itself.

They are called `Tealight XXXX`, dinner candles too: Home Assistant sees no difference. Press **Find** and the candle flashes three times, so you know which one to rename.

| Per candle | What it does |
|---|---|
| Light | On, off and brightness |
| Flicker | 0 to 100% |
| Battery, battery voltage | From the broadcast, so they are always up to date |
| Dock | Whether it is on the dock |
| LED | Reports a problem when no current runs through the LED |
| Find | Three flashes |
| Store until docked | Flame and radio off, for storing it in a cupboard. Only the dock wakes it |
| LED current | Hidden at first, for finding faults |

To switch many candles at once, make a light group or use an area.

## Good to know

- **On the dock** the light shows as off and can't be switched on. Lifted off the dock, a candle always lights up.
- **Out of reach:** a new setting waits for 10 minutes and is sent when the candle is heard again. After that Home Assistant drops it, with a warning in the log.
- **A phone that is connected** to a candle shuts out Home Assistant. The candle ends that connection after 2 minutes without use.
- **An empty battery** switches off the flame and the radio. The candle then shows as unavailable until it is charged.
- **No pairing:** anyone within BLE range can control the candles.

## How long does switching take?

Home Assistant connects to the candles one after another, because an ESP32 can only do one at a time.

| | 1 candle | 20 candles | 50 candles |
|---|---|---|---|
| One ESP32 | about 1 s | 10 s | 22 s |
| First time after Home Assistant starts | about 2 s | 28 s | 76 s |

The first time, it also asks each candle what it can do. With two ESP32s that each hear half of 20 candles, the first time took 15 s.

These times come from the simulation. The time on the air of a real ESP32 is estimated in it, so expect differences. If it is too slow, add an ESP32 rather than faster broadcasts: those cost battery and disturb each other.

## Tests

```bash
tests/run.sh
```

This needs the tools from `firmware/setup.sh` and installs the rest itself.

| Test | What it does |
|---|---|
| proxy | ESPHome checks `tealight-proxy.yaml` |
| integration | Runs the integration in a real Home Assistant with made-up broadcasts and failing connections |
| candles | Runs 20 candles with the real firmware in emulators, a simulated ESP32 with the limits of a real one, and Home Assistant's own code for Bluetooth proxies |

**What this can't show:** Bluetooth range, disturbance by Wi-Fi and neighbours, and how fast a real ESP32 connects.

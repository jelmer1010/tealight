# Connect Home Assistant

This works for tealights and dinner candles. Both appear as `Tealight XXXX`.

You need Home Assistant 2026.10 or newer and an ESP32-C3 board with USB. The ESP32 passes Bluetooth on to Home Assistant over Wi-Fi.

**1. Flash the ESP32-C3.** Connect it with USB and run this in this folder, on Linux or macOS:

```bash
./flash-proxy.sh
```

It asks for the name and password of your Wi-Fi. The first time takes longer: it installs ESPHome and downloads about 4 GB. At the end it shows a key.

**2. Add the proxy.** Home Assistant finds it by itself, under Settings > Devices & services. Enter the key.

**3. Install the integration.** Copy the folder `custom_components/tealight` to the `custom_components` folder of Home Assistant, next to `configuration.yaml`, and restart Home Assistant.

**4. Add the candles.** Lift them off the dock. Then choose Settings > Devices & services > Add integration > Tealight.

If you already have an ESPHome Bluetooth proxy with `active: true`, you can skip steps 1 and 2.

This has been tested with emulated candles only.

#!/bin/bash
# Tests of the Home Assistant side. No hardware, no Home Assistant installation needed.
#   integration   the integration in a real Home Assistant, with made-up broadcasts
#   candles       20 emulated candles with the real firmware, an ESP32 with its real limits
#                 and Home Assistant's own code for ESPHome proxies
#   proxy         ESPHome accepts tealight-proxy.yaml
# Takes about three minutes. First run firmware/setup.sh; the rest is installed here once.
HERE=$(cd "$(dirname "$0")/.." && pwd)
. "$HERE/../firmware/tools.sh"
HA=$TOOLS/homeassistant
ESPHOME=$TOOLS/esphome

if ! [ -x "$HA/bin/pytest" ] || ! [ -x "$ESPHOME/bin/esphome" ]; then
	python -m pip install -q uv || exit 1
fi
if ! [ -x "$HA/bin/pytest" ]; then
	echo "Installing Home Assistant's test kit in $HA"
	uv venv -q --clear --python 3.14 "$HA" || exit 1
	uv pip install -q --python "$HA/bin/python" pytest-homeassistant-custom-component bumble || exit 1
	# what the parts of Home Assistant that we use need
	uv pip install -q --python "$HA/bin/python" $("$HA/bin/python" - <<-'PY'
		import json, pathlib, homeassistant
		root = pathlib.Path(homeassistant.__file__).parent / "components"
		parts = "bluetooth", "bluetooth_adapters", "esphome", "http", "network", "recorder", "usb"
		print(*sorted({r for p in parts for r in
		               json.loads((root / p / "manifest.json").read_text()).get("requirements", [])}))
	PY
	) || exit 1
fi
if ! [ -x "$ESPHOME/bin/esphome" ]; then
	echo "Installing ESPHome in $ESPHOME"
	uv venv -q --clear --python 3.14 "$ESPHOME" || exit 1
	uv pip install -q --python "$ESPHOME/bin/python" esphome pip || exit 1
fi

build mps2/an521/cpu0 emulator || exit 1
cd "$HERE" || exit 1
bad=0
TMP=$(mktemp -d)
cp tealight-proxy.yaml "$TMP"
sed "s|^api_key.*|api_key: \"$(openssl rand -base64 32)\"|" secrets.example.yaml > "$TMP/secrets.yaml"
"$ESPHOME/bin/esphome" config "$TMP/tealight-proxy.yaml" > "$TMP/log" 2>&1 \
	&& echo "  ok   proxy: ESPHome accepts the file" || { cat "$TMP/log"; bad=1; }
rm -r "$TMP"
"$HA/bin/python" -m pytest -q -rN --show-capture=no "$@" || bad=1
[ $bad = 0 ] && echo "ALL TESTS PASSED" || echo "TESTS FAILED"
exit $bad

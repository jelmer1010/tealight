#!/bin/bash
# Makes the Bluetooth proxy: builds tealight-proxy.yaml and writes it to an ESP32-C3 on USB. For Linux and macOS.
#   ./flash-proxy.sh            asks for your Wi-Fi the first time, then builds and writes
#   ./flash-proxy.sh compile    only builds
# The first time it installs ESPHome and downloads about 4 GB. Needs Python 3.12 or newer.
cd "$(dirname "$0")" || exit 1
TOOLS=${TEALIGHT_TOOLS:-$HOME/.local/share/tealight-tools}
if [ ! -f secrets.yaml ]; then
	read -rp "Name of your Wi-Fi: " ssid
	read -rsp "Password of your Wi-Fi: " pass; echo
	random() { head -c "$1" /dev/urandom | base64 | tr -d '\n'; }
	quote() { printf "'%s'" "${1//\'/\'\'}"; } # as text in YAML
	(umask 077; cat > secrets.yaml) <<EOF
wifi_ssid: $(quote "$ssid")
wifi_password: $(quote "$pass")
fallback_password: "$(random 9)"
ota_password: "$(random 12)"
api_key: "$(random 32)"
EOF
	echo "Saved in secrets.yaml, with new passwords for the proxy itself."
fi
ESPHOME=$(command -v "$TOOLS/esphome/bin/esphome" esphome | head -1)
if [ -z "$ESPHOME" ]; then
	echo "Installing ESPHome in $TOOLS/esphome"
	mkdir -p "$TOOLS"
	# Debian leaves pip out of new environments, then fetch it
	python3 -m venv --clear "$TOOLS/esphome" 2> /dev/null || {
		python3 -m venv --clear --without-pip "$TOOLS/esphome" &&
			curl -sSf https://bootstrap.pypa.io/get-pip.py | "$TOOLS/esphome/bin/python" -
	} || exit 1
	"$TOOLS/esphome/bin/python" -m pip install -q esphome==2026.12.3 || exit 1
	ESPHOME=$TOOLS/esphome/bin/esphome
fi
if [ "${1:-run}" = run ]; then set -- run --no-logs; fi # with logs it would never get to the last line
"$ESPHOME" "$1" tealight-proxy.yaml "${@:2}" || exit 1
[ "$1" != run ] || echo "Home Assistant finds the proxy by itself. It asks for this key: $(sed -n 's/^api_key: "\(.*\)"/\1/p' secrets.yaml)"

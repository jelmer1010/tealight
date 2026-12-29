#!/bin/bash
# Writes the firmware to the board and starts it. Usage: flash.sh [file.hex]
# Put the clamp on the board first, then plug in the programmer. See README.md, "Flash".
. "$(dirname "$0")/tools.sh"
HEX=${1:-$FW/build/candle/zephyr/zephyr.hex}
CHIP="--chip EFR32BG22C112F352 --protocol swd --speed ${SPEED:-500} --non-interactive"
PROBE_RS=$(command -v "$TOOLS/probe-rs" probe-rs | head -1)
[ -n "$PROBE_RS" ] || { echo "probe-rs is missing. Run firmware/setup.sh first." >&2; exit 1; }
[ -f "$HEX" ] || { echo "No $HEX. Run firmware/build.sh first." >&2; exit 1; }

if ! "$PROBE_RS" download $CHIP --binary-format hex --verify "$HEX" ||
	! "$PROBE_RS" reset $CHIP; then
	echo "NOT WRITTEN. Check the clamp and the wires, or try slower: SPEED=100 $0" >&2
	exit 1
fi
echo "Written, checked and started."

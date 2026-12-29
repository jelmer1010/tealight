#!/bin/bash
# Writes the firmware to the candle's board, checks it and starts it. For Linux and macOS.
#   ./flash.sh              the firmware next to this script, or else the one from build.sh
#   ./flash.sh other.hex    another file
# Put the clamp on the board first, then plug in the programmer. See README.md, "Flash".
# The first time it downloads probe-rs, the program that does the writing.
HERE=$(cd "$(dirname "$0")" && pwd)
TOOLS=${TEALIGHT_TOOLS:-$HOME/.local/share/tealight-tools}
HEX=${1:-$(ls "$HERE"/tealight-firmware-*.hex "$HERE/build/candle/zephyr/zephyr.hex" 2> /dev/null | head -1)}
[ -f "$HEX" ] || { echo "No firmware found. Run build.sh first, or name a .hex file." >&2; exit 1; }

PROBE_RS=$(command -v "$TOOLS/probe-rs" probe-rs | head -1)
if [ -z "$PROBE_RS" ]; then
	case "$(uname -s) $(uname -m)" in
	"Linux x86_64") name=x86_64-unknown-linux-gnu sum=c2ccc46049e52a5d403ef212078cd637ecda55b662708327960558f83e851ff5 ;;
	"Linux aarch64") name=aarch64-unknown-linux-gnu sum=7c818cfd77808e806bf8f4d108c9137910b4fb28e0fe5c464d39782dbbc8af31 ;;
	"Darwin x86_64") name=x86_64-apple-darwin sum=e23d117a29909a389c92234ac3ebafcc5ec24d8969d1ec5d70eece622827f778 ;;
	"Darwin arm64") name=aarch64-apple-darwin sum=c39631679b83d0c94dc442d05cc4ca974a87c02907a6ddbfce46746ed503152c ;;
	*) echo "Install probe-rs yourself on this computer: https://probe.rs" >&2; exit 1 ;;
	esac
	name=probe-rs-tools-$name
	echo "Downloading probe-rs 0.32.0 to $TOOLS"
	tmp=$(mktemp -d)
	trap 'rm -rf "$tmp"' EXIT
	curl -#SfL -o "$tmp/$name.tar.xz" "https://github.com/probe-rs/probe-rs/releases/download/v0.32.0/$name.tar.xz" || exit 1
	if command -v sha256sum > /dev/null; then check="sha256sum -c"; else check="shasum -a 256 -c"; fi
	(cd "$tmp" && echo "$sum  $name.tar.xz" | $check > /dev/null) || { echo "The download is damaged. Try again." >&2; exit 1; }
	mkdir -p "$TOOLS" && tar xf "$tmp/$name.tar.xz" -C "$tmp" && mv "$tmp/$name/probe-rs" "$TOOLS/" || exit 1
	PROBE_RS=$TOOLS/probe-rs
fi

CHIP="--chip EFR32BG22C112F352 --protocol swd --speed ${SPEED:-500} --non-interactive"
echo "Writing $(basename "$HEX")"
if ! "$PROBE_RS" download $CHIP --binary-format hex --verify "$HEX" || ! "$PROBE_RS" reset $CHIP; then
	echo "NOT WRITTEN. Check the clamp and the wires, or try slower: SPEED=100 $0" >&2
	if [ "$(uname -s)" = Linux ] && ! ls /etc/udev/rules.d/ 2> /dev/null | grep -qE "tealight|probe-rs"; then
		echo "If no programmer was found: allow your user to use it, once, and plug it in again:" >&2
		echo "  echo 'SUBSYSTEM==\"usb\", ATTR{idVendor}==\"2e8a\", ATTR{idProduct}==\"000c\", MODE=\"0660\", TAG+=\"uaccess\"' | sudo tee /etc/udev/rules.d/69-tealight.rules && sudo udevadm control --reload && sudo udevadm trigger" >&2
	fi
	exit 1
fi
echo "Written, checked and started."

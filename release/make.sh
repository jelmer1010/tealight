#!/bin/bash
# Makes the files of a GitHub release in release/out, for both candles. Usage: make.sh 3.1.0   (about three minutes)
# Needs the tools of firmware/setup.sh, KiCad 9 (kicad-cli), OpenSCAD (or its path in $OPENSCAD),
# and for the check a Python with trimesh, manifold3d and gerbonara in $PY.
V=$1; [ -n "$V" ] || { echo "Which version?" >&2; exit 1; }
cd "$(dirname "$0")/.." || exit 1
R=$PWD; O=$R/release/out; PY=${PY:-python3}
rm -rf "$O"; mkdir -p "$O"; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT

pack() { python3 -c 'import sys, shutil; shutil.make_archive(sys.argv[1][:-4], "zip", *sys.argv[2:])' "$@"; } # <zip> <in this folder> <what>
# 1. housings, in the position in which they print
print_files() {
	tealight/dock/tools/export.sh "$W/stl"; dinner-candle/tools/export.sh "$W/stl2"
	d=$W/tealight-$V-print; t=$d/tealight; c=$d/dinner-candle; mkdir -p "$t" "$c/dock-12-candles"
	for p in shell flame flame_plug; do cp "$W/stl/$p.stl" "$t/"; done
	for n in 12 6 3; do mkdir "$t/dock-$n-candles"; for p in tray base; do cp "$W/stl/${p}_$n.stl" "$t/dock-$n-candles/$p.stl"; done; done
	for p in foot seat cradle wick_ring flame flame_plug sample; do cp "$W/stl2/$p.stl" "$c/"; done
	for p in tray base; do cp "$W/stl2/$p.stl" "$c/dock-12-candles/"; done
	cp "$W/stl2/shell_straight.stl" "$c/shell-straight.stl"; cp "$W/stl2/shell_taper.stl" "$c/shell-tapered.stl"; cp "$W/stl2/shell_twist.stl" "$c/shell-twisted.stl"
	cp release/print.md "$d/README.md"
}
# 2. firmware with its flash script
firmware_files() {
	d=$W/tealight-$V-firmware; mkdir -p "$d"
	firmware/build.sh > "$W/build.txt" || { cat "$W/build.txt"; return 1; }
	cp firmware/build/candle/zephyr/zephyr.hex "$d/tealight-firmware-$V.hex"; cp firmware/flash.sh "$d/"; cp release/firmware.md "$d/README.md"
}
# 3. boards: Gerbers and holes in one zip for the board maker, parts list, places of the parts
board_files() { # <folder> <board file> <parts list> <paste layers> <pads for wires, not parts>
	d=$W/tealight-$V-boards/$1; g=$W/g-$1; mkdir -p "$d" "$g"
	kicad-cli pcb export gerbers --subtract-soldermask -l "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,$4,Edge.Cuts" -o "$g/" "$2" > /dev/null &&
		kicad-cli pcb export drill --excellon-separate-th -u mm -o "$g/" "$2" > /dev/null &&
		kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin -o "$g/all.csv" "$2" > /dev/null || return 1
	grep -vE "^\"?($5)\"?," "$g/all.csv" > "$d/placement.csv"; rm "$g/all.csv"
	rm -f "$g"/*.gbrjob
	pack "$d/gerbers-$1.zip" "$g" .; cp "$3" "$d/parts.csv"
}
# 4. Home Assistant: the integration and the Bluetooth proxy
home_assistant_files() {
	d=$W/tealight-$V-home-assistant; mkdir -p "$d/custom_components"
	git archive HEAD:home-assistant custom_components tealight-proxy.yaml secrets.example.yaml flash-proxy.sh | tar x -C "$d"; cp release/home-assistant.md "$d/README.md"
}
bad=0
print_files & a=$!; firmware_files & b=$!
board_files tealight-board tealight/hardware/kicad/tealight.kicad_pcb tealight/hardware/tealight_v3.0_BOM.csv F.Paste "BT1|LED1" || bad=1
board_files tealight-dock-board tealight/dock/kicad/dock.kicad_pcb tealight/dock/dock_parts.csv F.Paste,B.Paste "J7|J8|J9|J10" || bad=1
board_files dinner-candle-board dinner-candle/hardware/kicad/dinner_candle.kicad_pcb dinner-candle/hardware/dinner_candle_v1.0_BOM.csv F.Paste "BT1|LED1|J1" || bad=1
board_files dinner-candle-dock-board dinner-candle/dock/kicad/dock.kicad_pcb dinner-candle/dock/dock_parts.csv F.Paste,B.Paste "none" || bad=1
cp release/boards.md "$W/tealight-$V-boards/README.md"
home_assistant_files || bad=1
wait $a || bad=1; wait $b || bad=1
[ $bad = 0 ] || { echo "Something failed, no release made." >&2; exit 1; }
for z in print firmware boards home-assistant; do pack "$O/tealight-$V-$z.zip" "$W" "tealight-$V-$z"; done
cd "$O" && sha256sum *.zip > SHA256SUMS.txt && ls -l
$PY "$R/release/check.py" "$O"

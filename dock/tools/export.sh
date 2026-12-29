#!/bin/bash
# Renders all parts of the candle and of the docks for 12, 6 and 3 candles to STL files in the folder $1 (about two minutes).
# Needs OpenSCAD, or its path in $OPENSCAD.
cd "$(dirname "$0")/.."; mkdir -p "$1"; D=$(realpath "$1"); export D O=${OPENSCAD:-openscad}
one() { $O -o "$D/$1.stl" -D "part=\"$2\"" -D "$3" "$4" > "$D/$1.txt" 2>&1; }; export -f one
printf '%s\n' "tray_12 tray cols=4" "tray_6 tray cols=2" "base_12 base cols=4" "tray_3 tray cols=1" "base_6 base cols=2" "base_3 base cols=1" "strip strip cols=1" "candle_inside candle_inside cols=1" \
	"shell shell \$fn=144" "flame flame \$fn=96" "flame_plug flame_plug \$fn=96" |
	while read -r n p v; do f=tealight_dock.scad; [[ $v == cols* ]] || f=../housing/tealight_housing.scad; printf '%s\0' "$n" "$p" "$v" "$f"; done |
	xargs -0 -n 4 -P 6 bash -c 'one "$@"' _
grep -L "Simple: *yes" "$D"/*.txt | sed 's/$/ is not a closed shape/'

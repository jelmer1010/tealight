#!/bin/bash
# Renders all parts of the dinner candle, in its three looks, and of its dock to STL files in the folder $1 (about two minutes).
# Needs OpenSCAD, or its path in $OPENSCAD.
cd "$(dirname "$0")/.."; mkdir -p "$1"; D=$(realpath "$1"); export D O=${OPENSCAD:-openscad}
one() { $O -o "$D/$1.stl" -D "part=\"$2\"" -D "look=\"$3\"" "$4" > "$D/$1.txt" 2>&1; }; export -f one
C=housing/dinner_candle.scad; K=dock/dinner_dock.scad
printf '%s\n' "shell_taper shell taper $C" "shell_twist shell twist $C" "sample sample twist $C" "board board twist $K" "tray tray twist $K" "base base twist $K" "shell_straight shell straight $C" \
	"fit_wires_208 fit_wires twist $C" "fit_wires_190 fit_wires straight $C" "fit_led_208 fit_led twist $C" "fit_led_190 fit_led straight $C" "fit_board fit_board twist $C" "contact_board contact_board twist $C" \
	"foot foot twist $C" "seat seat twist $C" "cradle cradle twist $C" "wick_ring wick_ring twist $C" "flame flame twist $C" "flame_plug flame_plug twist $C" | xargs -P 6 -L 1 bash -c 'one "$@"' _
grep -L "Simple: *yes" "$D"/*.txt | grep -v fit_led | sed 's/$/ is not a closed shape/'; grep -H "WARNING\|ERROR" "$D"/*.txt

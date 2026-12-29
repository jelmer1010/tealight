#!/bin/bash
# Makes the board and its pictures. Usage: make.sh [route]   "route" searches new tracks first (about a minute, five at once).
# Needs KiCad 9, rsvg-convert and a Python with numpy, numba and matplotlib in $PY.
cd "$(dirname "$0")"; PY=${PY:-python3}; export OMP_NUM_THREADS=1
$PY design.py && $PY scad.py && $PY bom.py || exit 1
if [ "$1" = route ]; then
	rm -f route_*.json; for i in 1 2 3 4 5; do $PY route.py ${T:-50} $((i+${SEED:-20})) & done; wait
	$PY pick.py || { echo "No routing passes KiCad's check. Try another SEED."; exit 1; }
	rm -f route_*.json
else
	/usr/bin/python3 board.py 2>&1 | grep saved
fi
$PY islands.py; $PY picture.py
R=$(mktemp); kicad-cli pcb drc --severity-all -o $R ../kicad/dinner_candle.kicad_pcb | grep Found; grep -h "^\[" $R | sort | uniq -c; rm $R
/usr/bin/python3 compare.py 2>&1 | grep 'pad\|contact'

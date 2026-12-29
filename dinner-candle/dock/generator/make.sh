#!/bin/bash
# Makes the board of the dinner candle's dock from design.py. Usage: make.sh [route]   "route" searches new tracks first (about a minute, six at once).
# Needs KiCad 9 (kicad-cli and /usr/bin/python3 with pcbnew) and a Python with numpy and numba in $PY.
cd "$(dirname "$0")"; PY=${PY:-python3}; export OMP_NUM_THREADS=1
$PY sch.py && $PY scad.py && $PY bom.py || exit 1
/usr/bin/python3 board.py place 2>&1 | grep saved
if [ "$1" = route ]; then
	rm -f route_?.json; for i in 0 1 2 3 4 5; do $PY route.py ${T:-10} $i > /dev/null & done; wait
	$PY pick.py || { echo "No routing passes KiCad's check. Try again with more time in T."; exit 1; }
	rm -f route_?.json
fi
/usr/bin/python3 board.py finish 2>&1 | grep -E "saved|ground"
cd ../kicad; R=$(mktemp -d)
kicad-cli sch erc --severity-all -o $R/erc.txt dock.kicad_sch | grep Found
kicad-cli pcb drc --severity-all --schematic-parity -o $R/drc.txt dock.kicad_pcb | grep Found
grep -hA4 "^\[" $R/erc.txt $R/drc.txt; rm -r $R

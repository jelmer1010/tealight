#!/bin/bash
# Renders all parts to STL files in the folder $1 (one to two minutes). Needs OpenSCAD, or its path in $OPENSCAD.
cd "$(dirname "$0")/.."; O=${OPENSCAD:-openscad}; mkdir -p "$1"; D=$(realpath "$1")
for p in tray base strip candle_inside; do $O -o "$D/$p.stl" -D "part=\"$p\"" tealight_dock.scad > "$D/$p.txt" 2>&1 & done
for p in shell flame; do $O -o "$D/$p.stl" -D "part=\"$p\"" -D '$fn=96' ../housing/tealight_housing.scad > "$D/$p.txt" 2>&1 & done
wait; grep -L "Simple: *yes" "$D"/*.txt | sed 's/$/ is not a closed shape/'

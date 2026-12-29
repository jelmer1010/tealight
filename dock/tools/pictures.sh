#!/bin/bash
# Makes all pictures in ../pictures. usage: pictures.sh <folder made by export.sh>
# Needs KiCad 9, rsvg-convert and a Python with vtk and Pillow in $PY. On a computer without a screen: VTK_DEFAULT_OPENGL_WINDOW=vtkEGLRenderWindow
cd "$(dirname "$0")/.."; D=$1; T=$(mktemp -d); PY=${PY:-python3}
for n in "dock inside" "exploded" "section"; do $PY tools/render.py "$D" $(for q in $n; do echo $T/$q.png; done) > /dev/null 2>&1 & done
for s in top bottom; do kicad-cli pcb render --side $s -w 1000 --height 2700 --zoom 0.95 -o $T/b_$s.png kicad/dock.kicad_pcb > /dev/null 2>&1 & done
kicad-cli sch export svg -n -e -o $T kicad/dock.kicad_sch > /dev/null; rsvg-convert -w 2600 -b white $T/dock.svg -o $T/schematic.png; wait
$PY - $T <<'P'
import sys, glob, os
from PIL import Image, ImageChops
T = sys.argv[1]
def crop(i, m=24): b = ImageChops.difference(i, Image.new('RGB', i.size, i.getpixel((2, 2)))).point(lambda v: 255 if v > 6 else 0).getbbox(); return i.crop((max(0, b[0]-m), max(0, b[1]-m), min(i.width, b[2]+m), min(i.height, b[3]+m)))
def white(f): i = Image.open(f).convert('RGBA'); o = Image.new('RGBA', i.size, 'white'); o.alpha_composite(i); return o.convert('RGB')
a = [crop(white(f'{T}/b_{s}.png').rotate(90, expand=True), 10) for s in ('top', 'bottom')]
o = Image.new('RGB', (max(i.width for i in a), sum(i.height for i in a)+30), 'white'); o.paste(a[0], (0, 0)); o.paste(a[1], (0, a[0].height+30)); o.thumbnail((1800, 1800)); o.save('pictures/board.png', optimize=True)
for n in ('dock', 'inside', 'exploded', 'section', 'schematic'): i = crop(white(f'{T}/{n}.png')); i.quantize(200, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(f'pictures/{n}.png', optimize=True) if n == 'schematic' else i.save(f'pictures/{n}.png', optimize=True)
P
rm -r $T

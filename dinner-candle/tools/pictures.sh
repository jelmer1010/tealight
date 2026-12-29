#!/bin/bash
# Makes the pictures of the dinner candle and its dock in ../pictures. usage: pictures.sh <folder made by export.sh>   (the pictures of the candle's board come from hardware/generator/make.sh)
# Needs KiCad 9, rsvg-convert and a Python with vtk and Pillow in $PY. On a computer without a screen: VTK_DEFAULT_OPENGL_WINDOW=vtkEGLRenderWindow
cd "$(dirname "$0")/.."; D=$1; T=$(mktemp -d); PY=${PY:-python3}
for n in looks dock "section inside"; do $PY tools/render.py "$D" $(for q in $n; do echo $T/$q.png; done) > /dev/null 2>&1 & done
for s in top bottom; do kicad-cli pcb render --side $s -w 1400 --height 1200 --zoom 0.95 -o $T/b_$s.png dock/kicad/dock.kicad_pcb > /dev/null 2>&1 & done
kicad-cli sch export svg -n -e -o $T dock/kicad/dock.kicad_sch > /dev/null; rsvg-convert -w 2800 -b white $T/dock.svg -o $T/schematic.png; wait
$PY - $T <<'P'
import sys
from PIL import Image, ImageChops
T = sys.argv[1]
def crop(i, m=24): b = ImageChops.difference(i, Image.new('RGB', i.size, i.getpixel((2, 2)))).point(lambda v: 255 if v > 6 else 0).getbbox(); return i.crop((max(0, b[0]-m), max(0, b[1]-m), min(i.width, b[2]+m), min(i.height, b[3]+m)))
def white(f): i = Image.open(f).convert('RGBA'); o = Image.new('RGBA', i.size, 'white'); o.alpha_composite(i); return o.convert('RGB')
a = [crop(white(f'{T}/b_{s}.png'), 10) for s in ('top', 'bottom')]; o = Image.new('RGB', (sum(i.width for i in a)+30, max(i.height for i in a)), 'white'); o.paste(a[0], (0, 0)); o.paste(a[1], (a[0].width+30, 0)); o.thumbnail((2000, 1200)); o.save('pictures/dock_board.png', optimize=True)
for n, q in (('looks', 'looks'), ('section', 'section'), ('dock', 'dock'), ('inside', 'dock_inside'), ('schematic', 'dock_schematic')): i = crop(white(f'{T}/{n}.png')); (i.quantize(200, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) if n == 'schematic' else i).save(f'pictures/{q}.png', optimize=True)
P
rm -r $T

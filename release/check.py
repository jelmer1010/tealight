"""Unpacks the files of a release and checks every one. usage: check.py <folder>  (needs trimesh and gerbonara)"""
import sys, os, re, csv, glob, json, zipfile, tempfile, subprocess, struct, warnings, trimesh
warnings.filterwarnings('ignore'); O = sys.argv[1]; T = tempfile.mkdtemp(); bad = 0
def say(ok, *t): global bad; bad += not ok; print('ok    ' if ok else 'WRONG ', *t)
for z in glob.glob(O+'/*.zip'): subprocess.run([sys.executable, '-c', 'import sys,shutil;shutil.unpack_archive(sys.argv[1],sys.argv[2])', z, T], check=True)
files = [os.path.relpath(os.path.join(d, f), T) for d, _, fs in os.walk(T) for f in fs]
one = lambda p: (glob.glob(f'{T}/{p}') or [''])[0]
# housings: closed, on the bed, right size
T3, F = 'tealight/', {'flame': (8.9, 8.9, 25), 'flame_plug': (3.7, 3, 1.2)}; DC = 'dinner-candle/'
SIZE = {T3+'shell': (39, 39, 15.3), **{T3+n: v for n, v in F.items()}, T3+'dock-12-candles/tray': (164.1, 123.6, 6.6), T3+'dock-12-candles/base': (164.1, 123.6, 6.8), T3+'dock-6-candles/tray': (83.1, 123.6, 6.6),
        T3+'dock-6-candles/base': (83.1, 123.6, 6.8), T3+'dock-3-candles/tray': (42.6, 123.6, 6.6), T3+'dock-3-candles/base': (42.6, 123.6, 6.8),
        DC+'shell-straight': (21.6, 21.6, 188.1), DC+'shell-tapered': (22.8, 22.8, 206.1), DC+'shell-twisted': (22.6, 22.6, 206.1), **{DC+n: v for n, v in F.items()}, DC+'foot': (21.6, 21.6, 18.8), DC+'seat': (14.9, 14.9, 7),
        DC+'cradle': (14.7, 108.1, 6.9), DC+'wick_ring': (6.5, 6.5, 3), DC+'sample': (22.6, 22.6, 35), DC+'dock-12-candles/tray': (117, 89, 19.6), DC+'dock-12-candles/base': (117, 89, 6.8)}
for n, want in SIZE.items():
    f = one(f'*-print/{n}.stl'); m = trimesh.load(f); e = m.extents; low = m.bounds[0][2]
    first = sum(a for a, c in zip(m.area_faces, m.triangles_center) if abs(c[2]-low) < .01)  # what touches the bed
    say(m.is_watertight and m.is_winding_consistent and m.body_count == 1 and abs(low) < .01 and all(abs(a-b) < .3 for a, b in zip(e, want)), f'{n}.stl: closed, one piece, {e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm, lies on the bed with {first:.0f} mm2')
# firmware: starts at 0 with a stack in memory and a start address in flash
hexf = one('*-firmware/*.hex'); mem = {}; base = 0
for l in open(hexf):
    b = bytes.fromhex(l[1:].strip()); assert sum(b) % 256 == 0, 'damaged line'
    if b[3] == 4: base = int.from_bytes(b[4:6], 'big') << 16
    elif b[3] == 2: base = int.from_bytes(b[4:6], 'big') << 4
    elif b[3] == 0:
        for i, v in enumerate(b[4:-1]): mem[base+int.from_bytes(b[1:3], 'big')+i] = v
sp, pc = struct.unpack('<II', bytes(mem[i] for i in range(8))); say(0x20000000 < sp <= 0x20008000 and pc & 1 and pc < len(mem)+0x100 and max(mem) < 352*1024, f'{os.path.basename(hexf)}: {len(mem)/1024:.0f} KB of 352 KB, stack {sp:#x}, start {pc:#x}')
for f in ('*-firmware/flash.sh', '*-home-assistant/flash-proxy.sh'): say(os.path.exists(one(f)) and subprocess.run(['bash', '-n', one(f)]).returncode == 0, os.path.basename(f), 'is there and readable by bash')
for z in glob.glob(O+'/*.zip'):
    for i in zipfile.ZipFile(z).infolist():
        if i.filename.endswith('.sh'): say(i.external_attr >> 16 & 0o111, i.filename, 'can be started after unpacking')
# boards: all layers, outline, holes
from gerbonara import LayerStack
for n, w, h in (('tealight-board', 36, 36), ('tealight-dock-board', 28, 96.8), ('dinner-candle-board', 18.6, 63.85), ('dinner-candle-dock-board', 100, 83.8)):
    s = LayerStack.open(one(f'*-boards/{n}/gerbers-{n}.zip')); (x0, y0), (x1, y1) = s.outline.bounding_box('mm') if s.outline else s.board_bounds('mm')
    need = [('top', 'copper'), ('bottom', 'copper'), ('top', 'mask'), ('bottom', 'mask'), ('top', 'silk'), ('bottom', 'silk'), ('top', 'paste')]; miss = [k for k in need if k not in s.graphic_layers or not s.graphic_layers[k].objects]
    holes = sum(len(d.objects) for d in s.drill_layers); say(not miss and abs(x1-x0-w) < .3 and abs(y1-y0-h) < .3 and holes > 20, f'{n}: {x1-x0:.1f} x {y1-y0:.1f} mm, {holes} holes, missing layers {miss}')
    open(f'{O}/preview-{n}.svg', 'w').write(str(s.to_pretty_svg()))
    p = list(csv.DictReader(open(one(f'*-boards/{n}/placement.csv')))); got = {r['Ref'] for r in p}
    listed = {x for r in csv.DictReader(open(one(f'*-boards/{n}/parts.csv'))) for x in r['References'].split()}-{'BT1', 'LED1', 'PCB'}
    say(got == listed, f'{n}: {len(got)} parts have a place, the same ones as in the parts list', *(got ^ listed))
# Home Assistant
m = json.load(open(one('*-home-assistant/custom_components/tealight/manifest.json'))); say(m['domain'] == 'tealight', 'integration', m['version'], 'with', sum('custom_components' in f for f in files), 'files')
secret = [f for f in files if os.path.basename(f) in ('secrets.yaml', '.env')]+[f for f in files if not f.endswith(('.stl', '.zip')) and re.search(r'/home/\w+|@gmail|gh[op]_\w{20}', open(T+'/'+f, errors='ignore').read())]
say(not secret, 'no passwords or private paths', *secret); print('ALL GOOD' if not bad else f'{bad} PROBLEMS'); sys.exit(bool(bad))

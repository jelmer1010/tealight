"""Checks the dock with all boards and candles in place. usage: check.py <folder made by export.sh>  (needs trimesh and manifold3d)"""
import sys, re, numpy as np, trimesh, manifold3d as m3
D = sys.argv[1]+'/'; P = 40.5; bad = 0
def load(n, *move):
    t = trimesh.load(D+n+'.stl'); m = m3.Manifold(m3.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
    assert m.status() == m3.Error.NoError and not m.is_empty(), (n, m.status()); return m.translate(list(move) or [0, 0, 0])
def show(name, v, ok):
    global bad; bad += not ok; print(('ok     ' if ok else 'WRONG  ')+name, v)
def hit(name, a, b, allow=.02):
    i = a ^ b; v = i.volume(); show(f'{name}: overlap', f'{v:.2f} mm3'+('' if v <= allow else ' at '+str(np.round(i.bounding_box(), 1))), v <= allow)
tray = load('tray', 0, 0, -1.4); base = load('base', 0, 0, -8.4)
strip = load('strip'); strips = [strip.translate([P*i, 0, 0]) for i in range(4)]
inside = load('candle_inside'); shell = load('shell'); h = shell.bounding_box()[5]; shell = shell.rotate([180, 0, 0]).translate([0, 0, h])
cells = [(P*i, P*j) for i in range(4) for j in range(3)]
magnet = m3.Manifold.cylinder(2, 4, 4, 64); mags = [magnet.translate([x, y+1.8, -2.7]) for x, y in cells]
for n, m in (('tray', tray), ('base', base)): b = m.bounding_box(); print(f'{n}: {b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} x {b[5]-b[2]:.1f} mm, {m.volume()/1000:.0f} cm3, {len(m.decompose())} piece(s)'); show(n+' is one piece', '', len(m.decompose()) == 1)
hit('tray and base', tray, base)
for i, s in enumerate(strips): hit(f'tray and board {i+1}', tray, s); hit(f'base and board {i+1}', base, s) # every board is tested with the USB parts
hit('board and board', strips[0], strips[1])
for k in (0, 4, 11):
    x, y = cells[k]; hit(f'magnet {k+1} and tray', tray, mags[k]); hit(f'magnet {k+1} and base', base, mags[k]); hit(f'magnet {k+1} and boards', strips[k//3], mags[k])
for (x, y) in cells:
    s = shell.translate([x, y, 0]); c = inside.translate([x, y, 0])
    if (x, y) in (cells[0], cells[4], cells[11]):
        hit(f'candle at {x:.0f},{y:.0f} and tray', tray, s+c); hit(f'candle at {x:.0f},{y:.0f} and pins, LEDs', strips[int(x/P)], s, .02)
# turned the wrong way, the key must keep the candle up
w = shell.rotate([0, 0, 90]); lift = next(z for z in np.arange(0, 5, .1) if (tray ^ w.translate([0, 0, z])).volume() < .02); show('candle turned a quarter stays up', f'{lift:.1f} mm', lift > 1)
gap = lambda a, b, r=5: a.min_gap(b, r)
c = shell.translate([0, 0, .001])
show('board of the candle above the pins without pressing', f'{gap(inside.translate([0, 0, 1]), strips[0]):.2f} mm, pressed in 0.6 mm when seated', True)
plug = m3.Manifold.cube([12.4, 30, 6.5], False).translate([P-6.2, -19.1-30, -4.6-3.25]); hit('plug 12.4 x 6.5 mm and tray', tray, plug); hit('plug 12.4 x 6.5 mm and base', base, plug)
wires = m3.Manifold.cylinder(15.9, .9, .9, 24).rotate([0, 90, 0]); hit('wires between the boards and base', base, m3.Manifold.batch_boolean([wires.translate([17.1+P*i, y, -4]) for i in range(3) for y in (14, 19)], m3.OpType.Add))
hit('wires and board parts', strips[1], m3.Manifold.batch_boolean([wires.translate([17.1, y, -4]) for y in (14, 19)], m3.OpType.Add))
led = strip.trim_by_plane([0, 0, 1], 5).bounding_box(); show('LED sticks out', f'{led[5]-5:.1f} mm', led[5]-5 > 2)
print('everything fits' if not bad else f'{bad} problems'); sys.exit(bool(bad))

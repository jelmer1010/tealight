"""Checks the docks for 12, 6 and 3 candles with all boards and candles in place. usage: check.py <folder made by export.sh>  (needs trimesh and manifold3d)"""
import sys, re, numpy as np, trimesh, manifold3d as m3
D = sys.argv[1]+'/'; P = 40.5; bad = 0
def load(n, *move):
    t = trimesh.load(D+n+'.stl'); m = m3.Manifold(m3.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
    assert m.status() == m3.Error.NoError and not m.is_empty(), (n, m.status()); return m.translate(list(move) or [0, 0, 0])
def show(name, v, ok):
    global bad; bad += not ok; print(('ok     ' if ok else 'WRONG  ')+name, v)
def hit(name, a, b, allow=.02):
    i = a ^ b; v = i.volume(); show(f'{name}: overlap', f'{v:.2f} mm3'+('' if v <= allow else ' at '+str(np.round(i.bounding_box(), 1))), v <= allow)
join = lambda l: m3.Manifold.batch_boolean(l, m3.OpType.Add)
strip = load('strip'); inside = load('candle_inside'); shell = load('shell'); h = shell.bounding_box()[5]; shell = shell.rotate([180, 0, 0]).translate([0, 0, h])
SKIN, DEEP, PRESS, LEAN = 1.6, 8.4, .4, .963     # floor of the tray, depth of the base, extra height of the pins, angle of a candle that rests on them (calc/contact.py)
wire = m3.Manifold.cylinder(15.9, .9, .9, 24).rotate([0, 90, 0])
def rest(m): return m.translate([0, -19.2, 0]).rotate([-LEAN, 0, 0]).translate([0, 19.2, 0])  # lifted at the front by the pins, the back of the rim on the floor
for B in (4, 2, 1):
    print(f'--- dock for {3*B} candles'); U = (B-1)//2
    tray = load(f'tray_{3*B}', 0, 0, -SKIN); base = load(f'base_{3*B}', 0, 0, -DEEP); strips = [strip.translate([P*i, 0, 0]) for i in range(B)]
    for n, m in (('tray', tray), ('base', base)): b = m.bounding_box(); print(f'{n}: {b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} x {b[5]-b[2]:.1f} mm, {m.volume()/1000:.0f} cm3'); show(n+' in one piece', '', len(m.decompose()) == 1)
    hit('tray and base', tray, base)
    for i, s in enumerate(strips): hit(f'tray and board {i+1}', tray, s); hit(f'base and board {i+1}', base, s)  # every board is tested with the USB parts
    if B > 1: hit('board and board', strips[0], strips[1])
    for i in range(B):
        for j in range(3):
            if j not in (0, 2) and i: continue
            c = (shell+inside).translate([0, 0, .001]); r = rest(shell+inside); q = [P*i, P*j, 0]
            hit(f'candle {i+1},{j+1} flat on the floor and tray', tray, c.translate(q)); hit(f'candle {i+1},{j+1} resting on the pins and tray', tray, r.translate(q)); hit(f'candle {i+1},{j+1} resting on the pins and board', strips[i], r.translate(q))
    down = next(z for z in np.arange(0, 1, .01) if (rest(inside).translate([0, 0, -z]) ^ strips[0]).volume() > 1e-4); show('a resting candle touches the pins, distance', f'{down:.2f} mm', down < .05)
    w = shell.rotate([0, 0, 90]); lift = next(z for z in np.arange(0, 5, .1) if (tray ^ w.translate([0, 0, z])).volume() < .02); show('candle turned a quarter stays up', f'{lift:.1f} mm', lift > 1)
    plug = m3.Manifold.cube([12.4, 30, 6.5], False).translate([P*U-6.2, -19.1-30, -SKIN-1.6-1.6-3.25]); hit('plug 12.4 x 6.5 mm and tray', tray, plug); hit('plug 12.4 x 6.5 mm and base', base, plug)
    if B > 1:
        ws = join([wire.translate([17.1+P*i, y, -SKIN-2.6]) for i in range(B-1) for y in (14, 19)]); hit('wires between the boards and base', base, ws); hit('wires and board parts', join(strips), ws)
led = strip.trim_by_plane([0, 0, 1], 5).bounding_box(); show('LED sticks out', f'{led[5]-5:.1f} mm', led[5]-5 > 2)
print('everything fits' if not bad else f'{bad} problems'); sys.exit(bool(bad))

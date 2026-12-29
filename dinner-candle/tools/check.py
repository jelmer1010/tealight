"""Checks the dinner candle in its three looks and its dock. usage: check.py <folder made by export.sh>  (needs trimesh, manifold3d and scipy)"""
import sys, re, os, math, subprocess, numpy as np, trimesh, manifold3d as m3
from scipy.spatial import cKDTree
if len(sys.argv) == 2:  # all parts of the check at the same time
    jobs = [subprocess.Popen([sys.executable, __file__, sys.argv[1], k], stdout=subprocess.PIPE, text=True) for k in ('parts', 'straight', 'taper', 'twist', 'dock')]
    out = [j.communicate()[0] for j in jobs]; print(''.join(out), end=''); n = sum(o.count('WRONG') for o in out)+sum(j.returncode not in (0, 1) for j in jobs); print(f'{n} problems' if n else 'everything fits'); sys.exit(bool(n))
JOB = sys.argv[2]
D = sys.argv[1]+'/'; HERE = os.path.dirname(os.path.abspath(__file__)); bad = 0
def sizes(n): return dict((k, float(v)) for k, v in re.findall(r'\["(\w+)", ([-\d.]+)\]', open(D+n+'.txt').read()))
def mesh(n): return trimesh.load(D+n+'.stl')
def load(n, *move):
    t = mesh(n); m = m3.Manifold(m3.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
    assert m.status() == m3.Error.NoError and not m.is_empty(), (n, m.status()); return m.translate(list(move) or [0, 0, 0])
def show(name, v, ok):
    global bad; bad += not ok; print(('ok     ' if ok else 'WRONG  ')+name, v)
def hit(name, a, b, allow=.02):
    i = a ^ b; v = i.volume(); show(f'{name}: overlap', f'{v:.2f} mm3'+('' if v <= allow else ' at '+str(np.round(i.bounding_box(), 1))), v <= allow)
join = lambda l: m3.Manifold.batch_boolean(l, m3.OpType.Add)
cyl = lambda z, h, d, n=96: m3.Manifold.cylinder(h, d/2, d/2, n).translate([0, 0, z])
def wall(m, step=1.):
    """thinnest wall between the inside and the outside, over the whole height"""
    b = m.bounding_box(); best = (9, 0)
    for z in np.arange(b[2]+.5, b[5]-.3, step):
        if 3.9 < z < 6.7: continue  # the screw holes
        c = m.slice(z).to_polygons()
        if len(c) < 2: continue
        c = sorted(c, key=lambda p: -np.abs(p).max()); dense = lambda p: np.concatenate([p+(np.roll(p, -1, 0)-p)*k for k in np.linspace(0, 1, 40, endpoint=False)])
        d = cKDTree(dense(c[0])).query(dense(np.concatenate(c[1:]) if len(c) == 2 else c[1]))[0].min(); best = min(best, (d, z))
    return best
def hanging(n, span):
    """flat or almost flat undersides in the air, in the way the part is printed: they must be small enough to bridge"""
    t = mesh(n); f = np.where((t.face_normals[:, 2] < -.72) & (t.triangles_center[:, 2] > t.bounds[0, 2]+.05))[0]; a = t.face_adjacency; keep = np.isin(a, f).all(1)
    w = [(0, 0)]
    for g in trimesh.graph.connected_components(a[keep], nodes=f):
        if t.area_faces[g].sum() < .5: continue
        e = np.ptp(t.vertices[t.faces[g]].reshape(-1, 3), 0); k = np.sort(t.faces[g][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); u, c = np.unique(k, axis=0, return_counts=True); rim = u[c == 1]
        around = np.linalg.norm(t.vertices[rim[:, 0]]-t.vertices[rim[:, 1]], axis=1).sum(); w.append((min(e[0], e[1], 4*t.area_faces[g].sum()/around), t.vertices[t.faces[g]].reshape(-1, 3)[:, 2].min()))  # a narrow ring counts by its width
    show(f'{n}: widest flat underside in the air', f'{max(w)[0]:.1f} mm at a height of {max(w)[1]:.1f} mm', max(w)[0] <= span)

PLA = 1.24
foot = load('foot'); contact = load('contact_board'); board = load('fit_board'); z = sizes('shell_twist')
seat = load('seat', 0, 0, z['z_seat']); cradle = load('cradle', 0, 0, -z['cr_flat']).rotate([90, 0, 0]).translate([0, 0, z['cr_bot']]); cell = cyl(z['z_cell'], z['cell_l'], z['cell_d'])
screw = join([m3.Manifold.cylinder(5, 1, 1, 24).rotate([0, 90, 0]).translate([5.8, 0, 5.3])]); screws = join([screw, screw.rotate([0, 0, 180])])
if JOB == 'parts':
    print('--- candle')
    hit('foot and contact board', foot, contact); hit('foot and seat', foot, seat); hit('seat and contact board', seat, contact); hit('seat and cell', seat, cell); hit('cell and cradle', cell, cradle); hit('board and cradle', board, cradle)
    hit('screws and cell', screws, cell); show('foot in a candlestick of 22 mm, room', f"{22-2*z['Rf']:.1f} mm", 22-2*z['Rf'] >= .3)
    wires = load('fit_wires_208'); hit('dock wires and screws', wires, screws); hit('wires and cell', wires, cell, .3); hit('wires and seat', wires, seat, .3); hit('wires and cradle', wires, cradle, .3)
for look in [JOB] if JOB in ('straight', 'taper', 'twist') else []:
    q = sizes('shell_'+look); s = load('shell_'+look, 0, 0, q['z_shell']); H = int(q['candle_h']); w = load(f'fit_wires_{H}'); ring = load('wick_ring').rotate([180, 0, 0]).translate([0, 0, q['z_pool']+1.4])
    print(f'- {look}, {H} mm'); b = s.bounding_box(); show('one piece, size', f'{b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} x {b[5]-b[2]:.1f} mm', len(s.decompose()) == 1)
    for n, m in (('foot', foot), ('seat', seat), ('cell', cell), ('cradle', cradle), ('board', board), ('contact board', contact), ('wires', w), ('wick ring', ring)): hit(f'shell and {n}', s, m, .3 if n == 'wires' else .02)  # wires bend
    hit('wick ring and wires', ring, w, 1.2)
    string = join([board, cradle, cell]); worst = max((s ^ string.translate([0, 0, -d])).volume() for d in np.arange(0, 175, 5.)); show('board, cradle and cell slide in from below: overlap', f'{worst:.2f} mm3', worst < .02)
    d, h = wall(s); show('thinnest wall of the shell', f'{d:.2f} mm at a height of {h:.0f} mm', d >= .75)
    g = [('shell', s, PLA), ('foot', foot, PLA), ('seat', seat, PLA), ('cradle', cradle, PLA)]; m = [(v.volume()/1000*r, v) for _, v, r in g]
    parts = [(k, np.mean(np.array(v.bounding_box())[[2, 5]]) if v is not s else 95) for k, v in m]+[(21, z['z_cell']+z['cell_l']/2), (2.2, 148), (1.3, H+14), (.8, 90)]  # cell, board, flame, wires and contact board
    W = sum(k for k, _ in parts); c = sum(k*v for k, v in parts)/W; show('stands on the floor of the dock, not on the pins (15 to 45 g each)', f'{W:.0f} g', W > 2*20)
    print(f'       weight about {W:.0f} g (shell {m[0][0]:.0f} g), middle of the weight at {c:.0f} mm; standing alone on a table it falls over at {math.degrees(math.atan(z["Rf"]/c)):.0f} degrees')
    hanging('shell_'+look, 2.5)
if JOB == 'parts':
    led = np.array(load('fit_led_208').bounding_box()); plug = np.array(load('flame_plug').bounding_box())
    for n, b in (('LED', led), ('plug of the flame', plug)): v = math.hypot(b[3]-b[0], b[4]-b[1]); print(f'       {n}: {b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} mm'); (show('LED goes through the hole', f"{v:.1f} of {z['hole']:.1f} mm", v < z['hole']-.2) if n == 'LED' else None)
    for n, sp in (('foot', 3), ('seat', 2), ('cradle', 12), ('wick_ring', 2), ('sample', 2.5)): hanging(n, sp)

if JOB == 'dock':
    print('--- dock'); SKIN, DEEP = 1.6, 8.4
    tray = load('tray', 0, 0, -SKIN); base = load('base', 0, 0, -DEEP); pcb = load('board'); B = {k: eval(v) for k, v in re.findall(r'(\w+) = ([^;]+);', open(HERE+'/../dock/board.scad').read())}
    for n, m in (('tray', tray), ('base', base)): b = m.bounding_box(); print(f'{n}: {b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} x {b[5]-b[2]:.1f} mm, {m.volume()/1000:.0f} cm3'); show(n+' in one piece', '', len(m.decompose()) == 1)
    hit('tray and base', tray, base); hit('tray and board', tray, pcb); hit('base and board', base, pcb)
    ux, uy = B['pcb_usb']; edge = B['pcb_y'][1]; mid = -SKIN-1.6-1.6
    plugm = m3.Manifold.cube([12.4, 30, 6.5], False).translate([ux-6.2, edge+.6, mid-3.25]); hit('plug 12.4 x 6.5 mm and tray', tray, plugm); hit('plug 12.4 x 6.5 mm and base', base, plugm)
    for look in ('straight', 'taper', 'twist'):
        s = load('shell_'+look, 0, 0, z['z_shell'])
        c = join([s, foot, contact, seat, cell]).translate([0, 0, .001])
        all12 = [c.translate([28*i, 28*j, 0]) for i in range(4) for j in range(3)]
        show(f'{look}: 12 candles and tray: overlap', f'{max((tray ^ q).volume() for q in all12):.2f} mm3', max((tray ^ q).volume() for q in all12) < .02); hit(f'{look}: neighbours', all12[0], all12[3]); hit(f'{look}: neighbours, front and back', all12[0], all12[1])
        f = join([s, foot]); show(f'{look}: pins touch only the contacts: overlap with plastic', '', (pcb ^ f.translate([28, 28, 0])).volume() < .001)
    low = next(d for d in np.arange(0, 1, .01) if (pcb ^ contact.translate([0, 0, d])).volume() < 1e-4); show('pins are pressed down', f'{low:.2f} mm', .3 < low < .5)
    bottom = foot.trim_by_plane([0, 0, -1], -6)
    def lift(a): w = bottom.rotate([0, 0, a]); return next(d for d in np.arange(0, 5, .1) if (tray ^ w.translate([0, 0, d])).volume() < .02)
    l = {a: lift(a) for a in range(0, 360, 5)}; show('candle in the right position goes down', f'{l[0]:.1f} mm', l[0] < .05); v = min(l[a] for a in l if a); show('candle in any other position stays up (0.4 mm is enough to break contact)', f'{v:.1f} mm', v > 1)
    lean = math.degrees(math.atan(.4/18)); print(f'       play of a candle in the dock: {lean:.1f} degrees, {208*math.tan(math.radians(lean)):.1f} mm at the top')
    b = pcb.trim_by_plane([0, 0, 1], 18).bounding_box(); show('LED sticks out', f'{b[5]-18:.1f} mm', b[5]-18 > 2); hanging('tray', 8.5); hanging('base', 8.5)
sys.exit(bool(bad))

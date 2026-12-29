"""Resistance of the wide copper on the charging strip, from the finished board. Two steps:
/usr/bin/python3 copper.py export     writes copper.json with KiCad's module
python3 copper.py                     solves the current flow on a 0.1 mm grid (numpy, scipy, matplotlib)"""
import sys, json
if sys.argv[1:] == ['export']:
    import pcbnew
    b = pcbnew.LoadBoard('../kicad/dock.kicad_pcb'); o = {}
    for n in ('GND', 'VBUS', '5V', 'S1', 'S2', 'S3'):
        L = []
        for l in (pcbnew.F_Cu, pcbnew.B_Cu):
            s = pcbnew.SHAPE_POLY_SET()
            for z in b.Zones():
                if z.GetNetname() == n and z.IsOnLayer(l): s.BooleanAdd(z.GetFilledPolysList(l))
            for t in list(b.GetTracks())+list(b.GetPads()):
                if t.GetNetname() == n and t.IsOnLayer(l): t.TransformShapeToPolygon(s, l, 0, 5000, pcbnew.ERROR_INSIDE)
            s.Simplify(); g = lambda c: [[c.CPoint(i).x/1e6-150, c.CPoint(i).y/1e6-100] for i in range(c.PointCount())]
            L.append([[g(s.Outline(i))]+[g(s.Hole(i, h)) for h in range(s.HoleCount(i))] for i in range(s.OutlineCount())])
        o[n] = {'layers': L, 'vias': [[t.GetPosition().x/1e6-150, t.GetPosition().y/1e6-100, 1] for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == n] +
                [[p.GetPosition().x/1e6-150, p.GetPosition().y/1e6-100, 6] for p in b.GetPads() if p.GetNetname() == n and p.IsOnLayer(pcbnew.F_Cu) and p.IsOnLayer(pcbnew.B_Cu)]}
        for p in b.GetPads():
            if p.GetNetname() == n: o[n].setdefault('pads', []).append([p.GetParentFootprint().GetReference()+'.'+p.GetNumber(), p.GetPosition().x/1e6-150, p.GetPosition().y/1e6-100, 0 if p.IsOnLayer(pcbnew.F_Cu) else 1])
    json.dump(o, open('copper.json', 'w')); sys.exit()
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as la
from matplotlib.path import Path
D = json.load(open('copper.json')); h = .1; x = np.arange(-9.2+h/2, 18.8, h); y = np.arange(-37.6+h/2, 59.2, h); X, Y = np.meshgrid(x, y, indexing='ij'); P = np.c_[X.ravel(), Y.ravel()]; N = len(P)
RS, RV = .0172/35*1.1, .0011  # ohm per square of 35 um copper (warm), ohm per hole
def solve(net, src, dst):
    """src, dst: pads with their share of 1 A. Returns the voltage at each pad for 1 A"""
    d = D[net]; M = []
    for polys in d['layers']:
        m = np.zeros(N, bool)
        for p in polys:
            q = Path(p[0]).contains_points(P)
            for hole in p[1:]: q &= ~Path(hole).contains_points(P)
            m |= q
        M.append(m.reshape(X.shape))
    I = np.arange(2*N).reshape(2, *X.shape); a, b, g = [], [], []
    for l in (0, 1):
        for A, B in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])):
            ok = M[l][A] & M[l][B]; a.append(I[l][A][ok]); b.append(I[l][B][ok]); g.append(np.full(ok.sum(), 1/RS))
    ix = lambda px, py: (int(np.clip((px+9.2)/h, 0, len(x)-1)), int(np.clip((py+37.6)/h, 0, len(y)-1)))
    for px, py, k in d['vias']: i = ix(px, py); a.append([I[0][i]]); b.append([I[1][i]]); g.append([k/RV])
    a, b, g = map(np.concatenate, (a, b, g)); pad = {p[0]: p for p in d['pads']}; f = np.zeros(2*N)
    def cells(n): r = n.split('@')[0]; _, px, py, l = pad[r]; m = M[l] & (np.hypot(X-px, Y-py) < .5); return I[l][m]
    for n, w in src: c = cells(n); f[c] += w/len(c)
    for n, w in dst: c = cells(n); f[c] -= w/len(c)
    G = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=(2*N, 2*N)).tocsr(); G += sp.diags(np.where(G.diagonal() == 0, 1., 1e-9)); v = la.spsolve(G.tocsc(), f)
    return {n: v[cells(n)].mean() for n, _ in src+dst}
usb = [('J11.A9', .5), ('J11.B9', .5)]; ug = [('J11.A12', .3), ('J11.B12', .3), ('J11.S1', .4)]
for net, s, d in (('VBUS', usb, [('J7.1', 1)]), ('VBUS', usb, [('F1.1', 1)]), ('VBUS', usb, [('J9.1', 1)]), ('VBUS', [('J7.1', 1)], [('F1.1', 1)]), ('VBUS', [('J7.1', 1)], [('J9.1', 1)]), ('GND', [('J10.1', 1)], ug), ('GND', [('J8.1', 1)], [('J10.1', 1)]), ('GND', [('J8.1', 1)], ug), ('GND', [('R8.2', 1)], ug), ('GND', [('R8.2', 1)], [('J8.1', 1)]),
                  ('5V', [('F1.2', 1)], [('J1.1', 1)]), ('5V', [('F1.2', 1)], [('J3.1', 1)]), ('5V', [('F1.2', 1)], [('J5.1', 1)]), ('S1', [('J2.1', 1)], [('R1.1', 1)]), ('S2', [('J4.1', 1)], [('R2.1', 1)]), ('S3', [('J6.1', 1)], [('R3.1', 1)])):
    v = solve(net, s, d); print(f'{net:5}{s[0][0]:>8} to {d[0][0]:8} {1e3*(np.mean([v[n] for n, _ in s])-np.mean([v[n] for n, _ in d])):6.1f} milliohm')
# the comparator looks at 15 mV, so the ground of the measuring resistors must not shift against that of R8
s = [(f'R{i}.2', .213) for i in (1, 2, 3)]
for name, a, d in (('board with USB, 1 board on the left, 2 on the right', s+[('J8.1', .64), ('J10.1', 1.28)], [('J11.A12', .77), ('J11.B12', .77), ('J11.S1', 1.02)]), ('third board, current of the fourth passes', s+[('J10.1', .64)], [('J8.1', 1.28)])):
    v = solve('GND', a+[('R8.2', 0)], d); print(name+': ground of R1, R2, R3 against R8:', *[f"{1e3*(v[f'R{i}.2']-v['R8.2']):.2f}" for i in (1, 2, 3)], 'mV')

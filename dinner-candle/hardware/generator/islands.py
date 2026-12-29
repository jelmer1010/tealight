"""Which ground areas belong together? Lists the ones that hang loose from the main ground. Reads fill.json"""
import json
from matplotlib.path import Path
from design import *
J = json.load(open('fill.json')); A = [(l, a) for l in (0, 1) for a in J['fill'][l]]; K = [([Path(c) for c in a][0], [Path(c) for c in a][1:]) for l, a in A]
par = list(range(len(A)+1))
def f(i):
    while par[i] != i: i = par[i]
    return i
size = lambda c: abs(sum(x*v-u*y for (x, y), (u, v) in zip(c, c[1:]+c[:1]))/2); inside = lambda i, p: K[i][0].contains_point(p, radius=.02) or K[i][0].contains_point(p, radius=-.02)
def where(l, p): return [i for i, (m, a) in enumerate(A) if m == l and inside(i, p) and not any(h.contains_point(p) for h in K[i][1])]
G_ = [(v[1], v[2]) for v in J['vias'] if v[0] == G]+[ANTVIA]
for p in G_:
    w = [i for l in (0, 1) for i in where(l, p)]
    for i in w[1:]: par[f(i)] = f(w[0])
for n, l, x, y, u, v, w_ in J['tracks']:
    if n == G:
        w = where(l, (x, y))+where(l, (u, v))
        for i in w[1:]: par[f(i)] = f(w[0])
big = f(max(range(len(A)), key=lambda i: size(A[i][1][0])))
for i, (l, a) in enumerate(A):
    if f(i) != big:
        c = a[0]; xs, ys = [p[0] for p in c], [p[1] for p in c]
        print(('top', 'back')[l], f'{size(c):.2f} mm2', 'x %.1f..%.1f y %.1f..%.1f' % (min(xs), max(xs), min(ys), max(ys)), 'holes', sum(inside(i, p) for p in G_), 'pads', [(r, n) for r in P for n, x, y, w, h, v in pads(r) if l == 0 and v == G and inside(i, (x, y))])

"""Quick drawing of the placement and, if route.json exists, the tracks: red = top, blue = bottom"""
import json, os, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p; from matplotlib.patches import Rectangle as Re, Circle as C, Polygon as Po
from design import *
F = sys.argv[2] if len(sys.argv) > 2 else 'route.json'; D = json.load(open(F)) if os.path.exists(F) else {'tracks': [], 'vias': []}
f, a = p.subplots(figsize=(27, 9.6) if len(sys.argv) < 4 else (22, 16)); a.add_patch(Re((Y0, -X1), Y1-Y0, 2*X1, fc='#f4f4ee', ec='k')); k = 27/42*72*(42/(float(sys.argv[3].split(",")[1])-float(sys.argv[3].split(",")[0])) if len(sys.argv) > 3 else 1)
a.add_patch(Po([(y, x) for x, y in ANT], fc='#d08080'))
for r in P:
    w, h = ext(r); a.add_patch(Re((pos[r][1]-h/2, pos[r][0]-w/2), h, w, fc='none', ec='#999', lw=.6))
    for n, x, y, w, h, v in pads(r): a.add_patch(Re((y-h/2, x-w/2), h, w, fc='#e8a0a0', ec='k', lw=.4)); a.text(y, x, (v or 'nc')[:7], fontsize=6.5, ha='center', va='center')
    a.text(pos[r][1], pos[r][0], r, fontsize=10, weight='bold', color='#060', ha='center', va='center')
for j, (n, x, y, t) in CON.items(): a.add_patch(Re((y-CH/2, x-CW/2), CH, CW, fc='none', ec='#33f', lw=1.5))
for n, l, x, y, u, v, w in D['tracks']: a.plot([y, v], [x, u], color='#d02020' if l == 0 else '#2040d0', lw=w*k*.95, alpha=.5, solid_capstyle='round')
import math
seen = set()
for n, l, x, y, u, v, w in sorted(D['tracks'], key=lambda t: -math.dist(t[2:4], t[4:6])):
    if n != G and (n, l) not in seen: seen.add((n, l)); a.text((y+v)/2, (x+u)/2, n, fontsize=8, color='#900' if l == 0 else '#009', weight='bold', ha='center')
for n, x, y in D['vias']: a.add_patch(C((y, x), .25, fc='#444' if n != G else '#9c9', ec='k', lw=.4))
z = [float(q) for q in sys.argv[3].split(',')] if len(sys.argv) > 3 else (Y0-.3, Y1+.3)
a.set_xlim(*z); a.set_ylim(-X1-.3, X1+.3); a.set_aspect('equal'); p.tight_layout(); p.savefig(sys.argv[1], dpi=66)

"""Picture of board.json with the tracks of route.json: red = top, blue = bottom. The front of the dock is on the right"""
import json, os, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p; from matplotlib.patches import Rectangle as Re, Circle as C, Polygon as Po
from design import *
D = json.load(open('board.json')); T = json.load(open('route.json')) if os.path.exists('route.json') else {'tracks': [], 'vias': []}
fig, a = p.subplots(figsize=(27, 8.2)); a.add_patch(Re((Y0, X0), Y1-Y0, X1-X0, fc='#f4f4ee', ec='k')); k = 27/99*72
for x, y, r in HOLES: a.add_patch(C((y, x), r, fc='w', ec='k'))
for n, y, z in D['zones']: a.add_patch(Po([(q, w) for w, q in z], fc='#ffb0b0' if y == 0 else '#b0b0ff', alpha=.4))
for n, y, x, Y, X2, Y2, w in D['tracks']+T['tracks']: a.plot([Y, Y2], [x, X2], color='#d02020' if y == 0 else '#2040d0', lw=w*k*.95, alpha=.55, solid_capstyle='round')
for f, n, net, x, y, w, h, ls, c in D['pads']:
    q = dict(fc='#d9a520' if 0 in ls and 1 in ls else '#e88' if 0 in ls else '#88e', ec='k', lw=.5); a.add_patch(C((y, x), w/2, **q) if c else Re((y-h/2, x-w/2), h, w, **q)); a.text(y, x, f'{f}.{n}\n{net[:6]}', fontsize=7, ha='center', va='center')
for n, x, y in D['vias']+T['vias']: a.add_patch(C((y, x), .3, fc='#444' if n != 'GND' else '#9c9', ec='k', lw=.4))
a.set_xlim(Y0-.4, Y1+.4); a.set_ylim(X0-.4, X1+.4); a.set_aspect('equal'); p.tight_layout(); p.savefig(os.environ.get('OUT', 'view.png'), dpi=70)

"""Routes the thin tracks of one column on a 0.1 mm grid and adds ground holes; board.py repeats them. From route.py of the tealight's dock. Reads cell.json, writes route.json.
usage: route.py <seconds> [seed]"""
import sys, json, heapq, random, time, math, numpy as np
from design import CX0 as X0, CX1 as X1, Y0, Y1, PITCH, UX
D = json.load(open('cell.json')); g = .1; x0 = X0; NX, NY = int(round((X1-X0)/g))+1, int(round((Y1-Y0)/g))+1
X, Y = np.meshgrid(x0+np.arange(NX)*g, Y0+np.arange(NY)*g, indexing='ij'); CL, WT, VR = .17, .2, .3
def seg(x, y, X2, Y2, w):
    dx, dy = X2-x, Y2-y; L = dx*dx+dy*dy; t = np.clip(((X-x)*dx+(Y-y)*dy)/L, 0, 1) if L else 0
    return (np.hypot(X-x-t*dx, Y-y-t*dy)-w/2).astype(np.float32)
def rect(x, y, w, h): return np.hypot(np.maximum(abs(X-x)-w/2, 0), np.maximum(abs(Y-y)-h/2, 0)).astype(np.float32)
def poly(p):  # distance to an axis-parallel polygon: inside = 0
    c = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(p, p[1:]+p[:1]):
        if ay != by: c ^= ((ay > Y) != (by > Y)) & (X < ax)
    d = np.min([seg(*a, *b, 0) for a, b in zip(p, p[1:]+p[:1])], axis=0); d[c] = 0; return d
IT = []  # net, layers, distance, fixed copper
for r, n, net, x, y, w, h, l, c in D['pads']: IT.append((net, l, seg(x, y, x, y, w) if c else rect(x, y, w, h)))
for net, l, *a in D['tracks']: IT.append((net, [l], seg(*a)))
for net, x, y in D['vias']: IT.append((net, [0, 1], seg(x, y, x, y, .6)))
for net, l, p in D['zones']: IT.append((net, [l], poly(p)-.05))
shell = rect(UX-PITCH, Y0+2.5, 9.2, 5.4)  # metal of the USB socket: only ground below it
edge = np.minimum.reduce([X-X0, X1-X, Y-Y0, Y1-Y])
nets = sorted({p[2] for p in D['pads']}-{'GND', 'VBUS', '/CC1', '/CC2'}); nets = [n for n in nets if not n.startswith('unconnected')]
def terminals(n):
    t = [[(l, i, j) for l in p[7] for i, j in np.argwhere((rect(*p[3:7]) if not p[8] else seg(p[3], p[4], p[3], p[4], p[5])) <= -.0 + 1e-6)] for p in D['pads'] if p[2] == n]
    # pads that thick tracks already join count as one
    tr = [(l, seg(*a)) for m, l, *a in D['tracks'] if m == n]
    vi = [(l, seg(x, y, x, y, .6)) for m, x, y in D['vias'] if m == n for l in (0, 1)]
    cells = [set(c) for c in t]+[{(l, i, j) for i, j in np.argwhere(d <= 0)} for l, d in tr]
    for a in range(0, len(vi), 2): cells.append({(l, i, j) for l, d in vi[a:a+2] for i, j in np.argwhere(d <= 0)})
    out = []
    for c in cells:
        hit = [o for o in out if o & c]; out = [o for o in out if not o & c]
        for o in hit: c = c | o
        out.append(c)
    return out
TERM = {n: terminals(n) for n in nets}
BASE = {}
for n in nets:
    m = [edge < .3+WT/2, (edge < .3+WT/2) | (shell < .1)]; v = (edge < .3+VR) | (shell < VR)
    for net, ls, d in IT:
        if net != n:
            for l in ls: m[l] = m[l] | (d < CL+WT/2-1e-6)
            v = v | (d < CL+VR-1e-6)
        elif len(ls) == 1: v = v | False
    BASE[n] = (m, v)
PADV = np.min([d for (net, l, d), p in zip(IT, D['pads'])], axis=0) < VR+.05  # no holes in pads
class Fail(Exception): pass
def attempt(order):
    new = []; T, V = [], []
    for n in order:
        m = [BASE[n][0][0].copy(), BASE[n][0][1].copy()]; v = BASE[n][1] | PADV
        for net, ls, d in new:
            if net != n:
                for l in ls: m[l] |= d < CL+WT/2-1e-6
                v |= d < CL+VR-1e-6
            elif len(ls) == 2: v |= d < .25
        parts = [set(p) for p in TERM[n]]; parts.sort(key=len)
        while len(parts) > 1:
            src = parts.pop(0); goal = {}
            for k, p in enumerate(parts):
                for c in p: goal[c] = k
            gi = np.array([(c[1], c[2]) for c in goal]); lo, hi = gi.min(0), gi.max(0)
            h = lambda i, j: max(lo[0]-i, i-hi[0], 0)+max(lo[1]-j, j-hi[1], 0)*.4
            dist = {s: 0 for s in src}; par = {}; q = [(h(s[1], s[2]), s) for s in src]; heapq.heapify(q); end = None
            while q:
                f, s = heapq.heappop(q)
                if s in goal: end = s; break
                d = dist[s]; l, i, j = s
                if f > d+h(i, j)+1e-6: continue
                for di, dj, c in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                    a, b = i+di, j+dj; t = (l, a, b)
                    if 0 <= a < NX and 0 <= b < NY and (not m[l][a, b] or t in goal or t in src):
                        p = par.get(s); nd = d+c+(.4 if p and p[0] == l and (i-p[1], j-p[2]) != (di, dj) else 0)
                        if nd < dist.get(t, 1e9): dist[t] = nd; par[t] = s; heapq.heappush(q, (nd+h(a, b), t))
                if not v[i, j] and not m[1-l][i, j]:
                    t = (1-l, i, j); nd = d+12
                    if nd < dist.get(t, 1e9): dist[t] = nd; par[t] = s; heapq.heappush(q, (nd+h(i, j), t))
            if end is None: raise Fail(n)
            path = [end]
            while path[-1] in par and path[-1] not in src: path.append(par[path[-1]])
            k = goal[end]; parts[k] = parts[k] | src | set(path)
            a = 0
            for b in range(1, len(path)):  # join straight pieces
                if path[b][0] != path[b-1][0]:
                    x, y = X[path[b][1], 0], Y[0, path[b][2]]; V.append((n, x, y)); new.append((n, [0, 1], seg(x, y, x, y, .6))); v |= seg(x, y, x, y, .6) < .25; a = b
                    continue
                e = b+1 == len(path) or path[b+1][0] != path[b][0] or (path[b+1][1]-path[b][1], path[b+1][2]-path[b][2]) != (path[b][1]-path[b-1][1], path[b][2]-path[b-1][2])
                if e: p, r = path[a], path[b]; w = (X[p[1], 0], Y[0, p[2]], X[r[1], 0], Y[0, r[2]], WT); T.append((n, p[0], *w)); new.append((n, [p[0]], seg(*w))); a = b
            parts.sort(key=len)
    return T, V, new
def ground(new):
    """Ground holes wherever both sides are free, 2.5 mm apart at most"""
    f = (edge < .3+VR) | PADV
    for net, ls, d in IT+new:
        if net != 'GND': f = f | (d < CL+VR+.02)
        elif len(ls) == 2: f = f | (d < .5)
    f |= shell < VR; out = []; near = np.full(X.shape, 9.)
    pads = [p for p in D['pads'] if p[2] == 'GND' and p[7] == [1]]
    for _, _, _, x, y, w, h, _, _ in pads:  # one next to every ground pad first
        for _ in range(2 if w > 1.5 else 1):
            c = np.where(f | (near < .7), 9e9, np.hypot(X-x, Y-y)); i = np.unravel_index(c.argmin(), c.shape)
            if c[i] < 3: out.append((X[i], Y[i])); near = np.minimum(near, np.hypot(X-X[i], Y-Y[i]))
    c = [(i, j) for i in range(4, NX, 5) for j in range(4, NY, 5) if not f[i, j]]; random.Random(1).shuffle(c)
    for i, j in c:
        if near[i, j] > 2.5: out.append((X[i, j], Y[i, j])); near = np.minimum(near, np.hypot(X-X[i, j], Y-Y[i, j]))
    return out
if __name__ == '__main__':
    OUT = f'route_{sys.argv[2]}.json' if len(sys.argv) > 2 else 'route.json'; lim = float(sys.argv[1]); random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 0); t0 = time.time(); best = None; n = 0
    keep = ['/REF2', 'L21', 'S21', '/A21', '/A22', '/A23', 'S22', 'L22', 'S23', 'L23', '5V2']
    if random.getstate() and len(sys.argv) > 2 and int(sys.argv[2]): random.shuffle(keep)
    while time.time()-t0 < lim:
        o = keep[:]
        if n: x = o.pop(random.randrange(len(o))); o.insert(random.randrange(len(o)+1), x)
        for _ in range(12):
            if time.time()-t0 > lim: break
            try: T, V, new = attempt(o)
            except Fail as e: f = str(e); o.remove(f); o.insert(0, f); (best is None) and print('no way for', f, flush=True); continue
            s = sum(math.dist(t[2:4], t[4:6]) for t in T)+4*len(V)
            if best is None or s < best: best = s; keep = o[:]; gv = ground(new); json.dump({'score': s, 'tracks': T, 'vias': V+[('GND', *p) for p in gv]}, open(OUT, 'w')); print(f'{time.time()-t0:.0f} s: length and holes {s:.0f}, holes {len(V)}, ground holes {len(gv)}', flush=True)
            break
        n += 1
    sys.exit(best is None)

"""Finds the tracks on a 0.1 mm grid. usage: route.py <seconds> <seed>   writes route_<seed>_<number>.json
All tracks may overlap at first. Every round makes overlapping dearer, until each net has its own way. Needs numpy and numba."""
import sys, json, heapq, random, time, math, numpy as np, numba
from design import *
g = .1; NX, NY = int(round(2*X1/g))+1, int(round((Y1-Y0)/g))+1
ax = np.round(-X1+np.arange(NX)*g, 3); ay = np.round(Y0+np.arange(NY)*g, 3); X, Y = np.meshgrid(ax, ay, indexing='ij'); CL, VR = .15, .25
rect = lambda x, y, w, h: np.hypot(np.maximum(abs(X-x)-w/2, 0), np.maximum(abs(Y-y)-h/2, 0))
def seg(x, y, u, v):
    dx, dy = u-x, v-y; L = dx*dx+dy*dy; t = np.clip(((X-x)*dx+(Y-y)*dy)/L, 0, 1) if L else 0
    return np.hypot(X-x-t*dx, Y-y-t*dy)
PAD = [(net or f'NC_{r}_{n}', x, y, w, h, r, 0) for r in P for n, x, y, w, h, net in pads(r)]+[(n, x, y, CW, CH, j, 1) for j, (n, x, y, t) in CON.items()]
PD = [rect(*p[1:5]) for p in PAD]; anypad = np.min(PD, axis=0)
EDGE = np.minimum.reduce([X+X1, X1-X, Y1-Y]) < .3; ux, uy = pos['U3'][:2]
EDGE |= Y < .3
# back side: solid ground below the radio parts, the chip and the crystal
QUIET = ((X > -5) & (X < .3) & (Y < 5.2)) | ((X > ux-2.0) & (X < ux+2.0) & (Y < uy+1.6)) | ((X > 1.5) & (X < 5.2) & (Y > 4.6) & (Y < 8.0))
UNDER = rect(ux, uy, 4.0, 4.0) <= 0
W = {'VBAT': .4, 'VCHG': .4, 'VDD': .4, 'SW1': .4, 'SW2': .3, 'VDCDC': .3, 'LED_K': .3, 'RFVDD': .3, 'PAVDD': .3, 'DEC': .3}
sx, sy = pos['U2'][:2]
FT = [('RF_IC', 0, -2.15, 5.8, -2.15, 5.2, .24), ('RF_IC', 0, -2.15, 5.2, -2.43, 4.54, .24), ('RF_IC', 0, -2.43, 4.54, -2.43, 3.72, .5),
      ('RF_50', 0, -2.43, 2.76, -2.43, 2.34, .5), ('RF_50', 0, -2.43, 2.34, -3.17, 1.6, .5), ('RF_50', 0, -2.43, 2.76, -3.22, 2.76, .4),
      ('ANT', 0, -4.15, 1.6, -4.15, 0, .5), ('ANT', 0, -4.15, .7, -3.38, .7, .4),
      (G, 0, -1.75, 5.8, -1.75, 5.1, .2), (G, 0, -1.75, 5.1, -1.55, 4.7, .2), (G, 0, -1.75, 5.8, -1.75, 6.6, .2), (G, 0, -2.95, 9.8, -2.95, 9.0, .2),
      ('SW2', 0, -3.75, 9.8, -3.75, 10.3, .2), ('SW2', 0, -3.75, 10.3, -4.15, 10.9, .3), ('SW2', 0, -4.15, 10.9, -4.4, 11.4, .3),
      (G, 0, sx+.95, sy+.25, sx, sy+.25, .2), (G, 0, sx+.95, sy-.25, sx, sy-.25, .2), (G, 0, sx-.95, sy-.25, sx, sy-.25, .2)]
FV = [(G, ux+a, uy+b) for a, b in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))]+[(G, sx, sy+b) for b in (0, 1, -1)]
BASE = {}
def base(net, w):
    """where this net may never go: places for tracks on both sides, places for holes"""
    if (net, w) in BASE: return BASE[net, w]
    rim = np.minimum.reduce([X+X1, X1-X, Y1-Y]); M = [EDGE | (rim < .3+w/2), EDGE | (rim < .3+w/2)]; V = (rim < .3+VR) | (Y < .3+VR) | (anypad < VR+.05) | UNDER
    for p, d in zip(PAD, PD):
        if p[0] != net: M[p[6]] |= d < CL+w/2-1e-6; V |= d < VR+CL
    if net != G: M[1] |= QUIET; V |= QUIET
    for n, l, *q in FT:
        if n != net: d = seg(*q[:4]); M[l] |= d < CL+(w+q[4])/2-1e-6; V |= d < CL+VR+q[4]/2-1e-6
    for n, x, y in FV:
        d = seg(x, y, x, y)
        if n != net: M[0] |= d < CL+VR+w/2; M[1] |= d < CL+VR+w/2
        V |= d < .665
    BASE[net, w] = (np.array(M), V); return BASE[net, w]
@numba.njit(cache=True)
def search(block, cost, vblock, vcost, src, goal, anyhole):
    """cheapest way from src to goal, or to any place for a hole"""
    L, N, K = block.shape; dist = np.full((L, N, K), 1e9); par = np.full((L, N, K), -1, np.int64); q = [(0., 0)]; q.pop()
    for a in range(src.shape[0]):
        l, i, j = src[a]
        if not block[l, i, j]: dist[l, i, j] = 0; heapq.heappush(q, (0., (l*N+i)*K+j))
    D = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)); bestv, besth = -1, 1e9
    while q:
        d, s = heapq.heappop(q); j = s % K; i = s//K % N; l = s//K//N
        if d > dist[l, i, j]: continue
        if anyhole:
            if d >= besth: return bestv, par
            if not vblock[i, j] and d+vcost[i, j] < besth: besth = d+vcost[i, j]; bestv = s
        elif goal[l, i, j]: return s, par
        p = par[l, i, j]; pl = p//K//N if p >= 0 else -1; pi, pj = p//K % N, p % K
        for di, dj in D:
            a, b = i+di, j+dj
            if 0 <= a < N and 0 <= b < K and not block[l, a, b]:
                step = 1.414 if di and dj else 1.; nd = d+step*((1. if l == 0 else 1.3)+cost[l, a, b])
                if p >= 0 and pl == l and (i-pi != di or j-pj != dj): nd += .35
                if nd < dist[l, a, b]: dist[l, a, b] = nd; par[l, a, b] = s; heapq.heappush(q, (nd, (l*N+a)*K+b))
        if not anyhole and not vblock[i, j] and not block[1-l, i, j]:
            nd = d+13+vcost[i, j]
            if nd < dist[1-l, i, j]: dist[1-l, i, j] = nd; par[1-l, i, j] = s; heapq.heappush(q, (nd, ((1-l)*N+i)*K+j))
    return bestv, par
core = [np.argwhere(rect(p[1], p[2], max(p[3]-.2, .01), max(p[4]-.2, .01)) <= .051 if not p[6] else seg(p[1], p[2]-.4, p[1], p[2]+.4) <= .7) for p in PAD]  # the contacts have round ends
core = [np.c_[np.full(len(c), p[6]), c] for c, p in zip(core, PAD)]
sig = sorted({p[0] for p in PAD if p[0] != G and not p[0].startswith('NC_')}-{'RF_IC', 'RF_50', 'ANT'})
JOB = sig+[f'GND#{k}' for k, p in enumerate(PAD) if p[0] == G and p[5] not in ('U3', 'U2')]
name = lambda j: G if j[:4] == 'GND#' else j
class Space:
    """how many tracks and holes are in the way at every place, per track width"""
    def __init__(s): s.t = s.new(); s.n = {}; s.R = {}
    def new(s): return {**{w: np.zeros((2, NX, NY), np.int32) for w in (.2, .3, .4)}, 'v': np.zeros((NX, NY), np.int32), 'near': np.zeros((NX, NY), np.int32)}
    def add(s, job, route, k):
        for o in (s.t, s.n.setdefault(name(job), s.new())):
            for n, l, x, y, u, v, w_, (win, d) in route[0]:
                for w in (.2, .3, .4): o[w][l][win] += k*(d < CL+(w+w_)/2-1e-6)
                o['v'][win] += k*(d < CL+VR+w_/2-1e-6)
            for n, x, y, (win, d) in route[1]:
                for w in (.2, .3, .4): m = k*(d < CL+VR+w/2-1e-6); o[w][0][win] += m; o[w][1][win] += m
                o['v'][win] += k*(d < .665); o['near'][win] += k*(d < .6)
    def set(s, job, route):
        s.clear(job); s.R[job] = route; s.add(job, route, 1)
    def clear(s, job):
        if job in s.R: s.add(job, s.R.pop(job), -1)
    def get(s, job, w):  # without this job itself: clear it first, or accept its own holes
        n = s.n.get(name(job)); return (s.t[w], s.t['v']) if n is None else (s.t[w]-n[w], s.t['v']-n['v']+n['near'])
def near(x, y, u, v):
    """distance to a piece of track, only in the window around it"""
    a = max(0, int((min(x, u)+X1-.8)/g)); b = int((max(x, u)+X1+.8)/g)+2; c = max(0, int((min(y, v)-Y0-.8)/g)); e = int((max(y, v)-Y0+.8)/g)+2; w = np.s_[a:b, c:e]
    dx, dy = u-x, v-y; L = dx*dx+dy*dy; t = np.clip(((X[w]-x)*dx+(Y[w]-y)*dy)/L, 0, 1) if L else 0
    return w, np.hypot(X[w]-x-t*dx, Y[w]-y-t*dy)
def way(job, w, R, pen, H, HV):
    net = name(job); B, VB = base(net, w); R.clear(job); S, SV = R.get(job, w); C = S*pen+H; VC = SV*pen*4+HV; tr, vi, clash = [], [], 0
    def put(end, par, hole):
        nonlocal clash
        path = [int(end)]
        while True:
            l, r = divmod(path[-1], NX*NY); i, j = divmod(r, NY)
            if par[l, i, j] < 0: break
            path.append(int(par[l, i, j]))
        path = [(p//(NX*NY), p % (NX*NY)//NY, p % NY) for p in path[::-1]]; k = 0; xy = lambda c: (float(ax[c[1]]), float(ay[c[2]]))
        for c in path:
            if S[c] > 0: clash += 1; H[c] += .8
        def via(c):
            nonlocal clash
            x, y = xy(c); vi.append((net, x, y, near(x, y, x, y)))
            if SV[c[1:]] > 0: clash += 1; HV[c[1:]] += 3
        while k < len(path)-1:
            a, b = path[k], path[k+1]
            if a[0] != b[0]: via(a); k += 1; continue
            d = (b[1]-a[1], b[2]-a[2]); m = k+1
            while m < len(path)-1 and path[m+1][0] == a[0] and (path[m+1][1]-path[m][1], path[m+1][2]-path[m][2]) == d: m += 1
            q = (*xy(a), *xy(path[m])); tr.append((net, a[0], *q, w, near(*q))); k = m
        if hole: via(path[-1])
        return path
    none = np.zeros((2, NX, NY), bool)
    if job[:4] == 'GND#':
        e, par = search(B, C, VB, VC, core[int(job[4:])].astype(np.int64), none, True)
        if e < 0: return None
        put(e, par, True); return tr, vi, clash
    rem = [set(map(tuple, core[k].tolist())) for k, p in enumerate(PAD) if p[0] == net]; tree = rem.pop(0)
    for n, l, *q in FT:
        if n == net: tree |= {(l, int(i), int(j)) for i, j in np.argwhere(seg(*q[:4]) <= .05)}
    while rem:
        hit = [t for t in rem if t & tree]
        if hit:
            for t in hit: tree |= t; rem.remove(t)
            continue
        goal = none.copy()
        for t in rem:
            for c in t: goal[c] = True
        e, par = search(B, C, VB, VC, np.array(sorted(tree), np.int64), goal, False)
        if e < 0: return None
        tree |= set(put(e, par, False))
    return tr, vi, clash
def ground(tr, vi):
    """more ground holes: a row along the antenna, along the edges and where there is room"""
    free = np.minimum.reduce([X+X1, X1-X, Y1-Y])-.3-VR; free = np.minimum(free, Y-.3-VR); free = np.minimum(free, anypad-VR-.06)
    for p, d in zip(PAD, PD):
        if p[0] != G: free = np.minimum(free, d-VR-.2)
    for n, l, *q in FT: free = np.minimum(free, (seg(*q[:4])-q[4]/2-VR-.2) if n != G else 9)
    for n, l, x, y, u, v, w, d in tr: free = np.minimum(free, (seg(x, y, u, v)-w/2-VR-.2) if n != G else 9)
    for n, x, y, d in vi: free = np.minimum(free, seg(x, y, x, y)-(.75 if n != G else .7))
    for n, x, y in FV: free = np.minimum(free, seg(x, y, x, y)-.75)
    out = []
    def hole(x, y, r, s):
        d = np.where(free > 0, seg(x, y, x, y), 9e9); i = np.unravel_index(d.argmin(), d.shape)
        if d[i] < r and all(math.dist((ax[i[0]], ay[i[1]]), o) > s for o in out): out.append((float(ax[i[0]]), float(ay[i[1]])))
    for x in np.arange(-6.4, 6.5, 1.0): hole(x, .6, .5, .8)
    for y in np.arange(1.6, Y1, 2.0): hole(-6.4, y, .8, 1.2); hole(6.4, y, .8, 1.2)
    for y in np.arange(1.5, Y1, 1.7):
        for x in np.arange(-5, 5.1, 1.7): hole(x, y, .8, 1.5)
    return out
def score(R):
    return sum(math.dist(t[2:4], t[4:6])*((1.6 if t[1] and t[0] != G else 1)+(1.5 if W.get(t[0], 0) >= .3 and t[6] < W[t[0]]-.01 else 0)) for tr, vi in R.values() for t in tr)+sum(4 for tr, vi in R.values() for v in vi if v[0] != G)
if __name__ == '__main__':
    lim, sd = float(sys.argv[1]), int(sys.argv[2]); random.seed(sd); t0 = time.time(); best = None; found = 0
    while time.time()-t0 < lim:
        R = Space(); H = np.zeros((2, NX, NY)); HV = np.zeros((NX, NY)); wide = {j: W.get(j, .3 if j[:4] == 'GND#' else .2) for j in JOB}; stuck = dict.fromkeys(JOB, 0); jobs = JOB[:]; random.shuffle(jobs); pen = .4
        for it in range(70):
            bad = []
            for j in jobs:
                if it and j not in todo: continue
                r = None
                while r is None:
                    r = way(j, wide[j], R, pen, H, HV)
                    if r is None:
                        if wide[j] <= .2: print('IMPOSSIBLE', j, PAD[int(j[4:])][5:] if '#' in j else ''); sys.exit(1)
                        wide[j] = round(wide[j]-.1, 1)
                R.set(j, r[:2])
            # who is in the way of whom?
            for j in jobs:
                S, V = R.get(j, wide[j]); tr, vi = R.R[j]; c = 0
                for t in tr:
                    n = max(2, int(math.dist(t[2:4], t[4:6])/g)+1); i = np.rint((np.linspace(t[2], t[4], n)+X1)/g).astype(int); k = np.rint((np.linspace(t[3], t[5], n)-Y0)/g).astype(int); c += int((S[t[1]][i, k] > 0).sum())
                for v in vi: c += V[int(round((v[1]+X1)/g)), int(round((v[2]-Y0)/g))] > 1  # it counts itself once
                if c:
                    bad.append(j); stuck[j] += 1
                    if stuck[j] > 9 and wide[j] > .2: wide[j] = round(wide[j]-.1, 1); stuck[j] = 4
            if sd == 0 and it % 6 == 0: print(f'{time.time()-t0:.0f} s round {it}, in conflict: {len(bad)}', *(b if '#' not in b else PAD[int(b[4:])][5]+'-gnd' for b in bad[:14]), flush=True)
            if not bad or time.time()-t0 > lim: break
            todo = set(bad) if it % 8 else set(jobs); pen = min(pen*1.12, 12); random.shuffle(jobs)
        if bad:  # what is left over, to look at with show.py
            if sd == 0: json.dump({'bad': bad, 'tracks': [list(t[:7]) for t in FT]+[list(t[:7]) for a, b in R.R.values() for t in a], 'vias': [list(v) for v in FV]+[list(v[:3]) for a, b in R.R.values() for v in b]}, open('stuck.json', 'w'))
            continue
        R = R.R; s = score(R)
        if True:  # keep every complete one: KiCad's check decides later (pick.py)
            best = s; found += 1; tr = [t for a, b in R.values() for t in a]; vi = [v for a, b in R.values() for v in b]; gv = ground(tr, vi)
            json.dump({'score': s, 'tracks': [list(t[:7]) for t in FT]+[list(t[:7]) for t in tr], 'vias': [list(v) for v in FV]+[list(v[:3]) for v in vi]+[[G, *v] for v in gv]}, open(f'route_{sd}_{found}.json', 'w'))
            print(sd, f'{time.time()-t0:.0f} s: score {s:.0f} after {it} rounds, signal holes', sum(v[0] != G for v in vi), 'ground holes', len(gv)+sum(v[0] == G for v in vi), flush=True)
    sys.exit(best is None)

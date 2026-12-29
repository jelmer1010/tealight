"""Texts on the board: (text, x, y, angle, side, height). Finds a free place next to every part"""
import math
from design import *
W = lambda t, z: (len(t)*.92-.12)*z; LAB, used, MISS = [], [], []
hard = [(x, y, w/2+.17, h/2+.17) for r in P for n, x, y, w, h, _ in pads(r)]; body = [(*pos[r][:2], ext(r, 3)[0]/2+.05, ext(r, 3)[1]/2+.05) for r in P if P[r][1] != 'WIRE2']
dots = {'QFN32_4x4': (-2.55, -1.75), 'WSON12_2x3': (-1.45, -1.6), 'SOT-23-6': (-1.1375, -1.55), 'XTAL3225': (-2.1, 1.2)}  # mark of pin 1
def dot(r):
    d = dots.get(P[r][1]); a = rot(*d, pos[r][2]) if d else None; return (pos[r][0]+a[0], pos[r][1]+a[1]) if a else None
hard += [(*dot(r), .3, .3) for r in P if dot(r)]
def ok(x, y, w, h):
    return abs(x)+w < X1-.25 and y-h > .15 and y+h < Y1-.25 and not any(abs(x-o[0]) < w+o[2] and abs(y-o[1]) < h+o[3] for o in hard+used+body)
gap = lambda x, y, w, h, o: math.hypot(max(0, abs(x-o[0])-w-o[2]), max(0, abs(y-o[1])-h-o[3]))
def mine(r, x, y, w, h):  # a label must be nearer to its own part than to any other
    d = {q: gap(x, y, w, h, (*pos[q][:2], ext(q, 3)[0]/2, ext(q, 3)[1]/2)) for q in P}; return r not in d or d[r] <= min(v for q, v in d.items() if q != r)-.1
def place(t, cx, cy, bw, bh, z=.8, far=2.2, angs=(0, 90)):
    best = None  # where .8 mm letters don't fit, .6 mm
    for a in angs:
        w, h = W(t, z)/2+.08, z/2+.12
        if a: w, h = h, w
        for i in range(-60, 61):
            for j in range(-60, 61):
                dx, dy = i*.1, j*.1; d = math.hypot(max(0, abs(dx)-bw), max(0, abs(dy)-bh))+.12*math.hypot(dx, dy)+(.25 if a else 0)
                if d < far and (best is None or d < best[0]) and ok(cx+dx, cy+dy, w, h) and mine(t, cx+dx, cy+dy, w, h): best = (d, cx+dx, cy+dy, a, w, h)
    if not best: return place(t, cx, cy, bw, bh, .6, far, angs) if z > .6 else MISS.append(t)
    _, x, y, a, w, h = best; used.append((x, y, w+.12, h+.02)); LAB.append((t, round(x, 2), round(y, 2), a, 'F', z))
for r, t in (('LED1', 'LED'), ('BT1', 'BAT'), ('J1', 'DOCK')):
    p = pads(r); place(t, *pos[r][:2], .2, 1.4, .8, 1.6, (0,)); place('+', p[0][1], p[0][2], .9, 1.2, .8, 1.2, (0,)); place('-', p[1][1], p[1][2], .9, 1.2, .8, 1.2, (0,))
dense = ['C17', 'C13', 'C15', 'L3', 'C19', 'C16', 'C14', 'C12', 'C11', 'C8', 'C9', 'C4', 'C6', 'FB1', 'FB2']
for r in dense+[r for r in P if r not in dense and P[r][1] != 'WIRE2']: place(r, *pos[r][:2], ext(r, 3)[0]/2, ext(r, 3)[1]/2)
for j, (n, x, y, t) in CON.items(): LAB.append((t, x, round(y-CH/2-.8, 2), 0, 'B', .8))
LAB += [('DINNER CANDLE', 0, 13.0, 90, 'B', 1.4), ('v1.0', 2.4, 13.0, 90, 'B', 1.0), ('antenna up, to the flame', -2.2, 13.0, 90, 'B', .8)]
if __name__ == '__main__': print(len(LAB), 'texts, no room for', MISS)
for t, x, y in (('5V', -5.6, 0), ('GND', 6.1, 0), ('TOP', 0, -6.6), ('FRONT', 0, 6.6)): u = foot(x, y); LAB.append((t, *u, 0, 'F', .8))  # contact board: this side up, this side to the front of the candle

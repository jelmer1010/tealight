"""Draft board for a dinner candle. The parts and nets come from the tealight (hardware/generator/design.py); only the shape differs.
Coordinates in mm, seen from the parts side: x = 0 is the middle, y = 0 the edge of the ground below the antenna, y points down (KiCad)."""
import os, importlib.util
_s = importlib.util.spec_from_file_location('tealight_design', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/generator/design.py'))
T = importlib.util.module_from_spec(_s); _s.loader.exec_module(T)
FP, G, rot = T.FP, T.G, T.rot
P = dict(T.P)                         # ref: value, footprint, nets, description, part number, left empty?
P['BT1'] = ('Li-ion 14500', 'WIRE2', {'1': 'VBAT', '2': G}, 'Protected 14500 cell, wires: 1=+ 2=-', '', False)
P['J1'] = ('5 V', 'WIRE2', {'1': 'VCHG', '2': G}, 'Wires to the dock contacts in the foot: 1=5 V 2=ground', '', False)
X1 = 7.0; Y0, Y1 = -7.75, 36.4        # half the width; top and bottom edge
pos = {  # x, y, rotation. The radio part keeps the tealight's distances
 'U3': (-2.35, 7.8, 180), 'C15': (-1.95, 4.54, 0), 'L3': (-2.43, 3.24, 90), 'C19': (-3.7, 2.76, 180), 'C16': (-3.65, 1.6, 180), 'C17': (-2.9, 0.7, 0),
 'C14': (-3.7, 4.7, 180), 'C13': (-5.95, 4.4, 270), 'FB2': (-5.95, 1.9, 270), 'C12': (-0.2, 4.7, 0), 'C11': (-0.45, 3.45, 0), 'FB1': (0.1, 2.0, 180), 'Y1': (3.45, 6.4, 0),
 'C6': (-5.95, 9.7, 270), 'L2': (-5.15, 13.0, 270), 'C4': (-3.1, 12.6, 270), 'C8': (-1.85, 12.0, 270), 'C9': (-0.84, 12.0, 270), 'C5': (-2.2, 15.5, 0),
 'U2': (1.7, 16.1, 180), 'L1': (5.5, 16.1, 90), 'C3': (3.9, 11.95, 180), 'C2': (3.7, 19.8, 180), 'C18': (1.9, 29.2, 180), 'R6': (-2.6, 19.4, 180), 'R7': (-2.6, 21.0, 180),
 'LED1': (4.2, 2.2, 0), 'Q1': (5.2, 23.4, 90), 'R8': (1.9, 22.9, 180), 'R9': (4.9, 26.1, 180),
 'D1': (-4.9, 23.6, 90), 'R10': (-1.6, 22.9, 0), 'R11': (-1.6, 24.5, 0),
 'C1': (-5.9, 27.5, 90), 'U1': (-2.6, 27.3, 180), 'R1': (-2.6, 29.7, 0), 'R2': (1.9, 26.3, 0), 'R3': (1.9, 27.9, 180),
 'R4': (-5.1, 31.3, 0), 'R5': (-1.9, 31.3, 0), 'J1': (-3.6, 34.5, 0), 'BT1': (3.6, 34.5, 180)}
# programming contacts on the flat side for the tealight's clamp (6 pins, 2.54 mm). The sixth, empty one falls beside the board:
# there the 5 V lands when the clamp is put on backwards
CON = {f'J{3+i}': (n, round(-5.08+2.54*i, 2), 34.3, t) for i, (n, t) in enumerate((('VCHG', '5V'), (G, 'GND'), ('PRG_DIO', 'DIO'), ('PRG_CLK', 'CLK'), ('RESETn', 'RST')))}
CW, CH = 1.9, 3.0
# printed antenna: figure 10 of Infineon/Cypress AN91445, with the 165 mil tip that table 3 gives for a board of 31 mil (0.8 mm)
FEED = (-4.15, 0.0); mil = .0254
_l = [(-10, 0), (-10, 280), (55, 280), (55, 130), (80, 130), (80, 280), (145, 280), (145, 130), (170, 130), (170, 280), (235, 280), (235, 130), (260, 130), (260, 280), (425, 280), (425, 260),
      (280, 260), (280, 110), (215, 110), (215, 260), (190, 260), (190, 110), (125, 110), (125, 260), (100, 260), (100, 110), (35, 110), (35, 260), (10, 260), (10, 50), (283, 50), (283, 30), (10, 30), (10, 0)]
ANT = [(round(FEED[0]+x*mil, 4), round(FEED[1]-y*mil, 4)) for x, y in _l]; ANTVIA = (round(FEED[0]+272*mil, 3), round(FEED[1]-40*mil, 3))
STEP = (round(FEED[0]+45*mil, 3), -60*mil)   # right of this x the ground on the back reaches 60 mil further up
def pads(ref):
    x, y, r = pos[ref]; out = []
    for n, px, py, w, h in FP[P[ref][1]][0]:
        dx, dy = rot(px, py, r)
        if r in (90, 270): w, h = h, w
        out.append((n, round(x+dx, 4), round(y+dy, 4), w, h, P[ref][2].get(n)))
    return out
def ext(ref, k=1):  # k=1 courtyard, k=3 body
    w, h = FP[P[ref][1]][k:k+2]; return (h, w) if pos[ref][2] in (90, 270) else (w, h)
if __name__ == '__main__':
    assert set(pos) == set(P), set(pos) ^ set(P)
    A = [(r, n, x, y, w, h, v or f'{r}.{n}') for r in P for n, x, y, w, h, v in pads(r)]
    for r, n, x, y, w, h, v in A:
        if abs(x)+w/2 > X1-.3 or y+h/2 > Y1-.3 or y-h/2 < 0: print('over the edge', r, n, round(abs(x)+w/2, 2), y)
    for i, a in enumerate(A):
        for b in A[i+1:]:
            if a[0] == b[0]: continue
            d = max(abs(a[2]-b[2])-(a[4]+b[4])/2, abs(a[3]-b[3])-(a[5]+b[5])/2)
            if d < .2 and a[6] != b[6]: print('close', a[0], a[1], b[0], b[1], round(d, 2))
    R = list(P)
    for i, a in enumerate(R):
        for b in R[i+1:]:
            (wa, ha), (wb, hb) = ext(a, 3), ext(b, 3); d = max(abs(pos[a][0]-pos[b][0])-(wa+wb)/2, abs(pos[a][1]-pos[b][1])-(ha+hb)/2)
            if d < .25: print('bodies close', a, b, round(d, 2))
    print('board', 2*X1, 'x', round(Y1-Y0, 2), 'mm; antenna from x', min(p[0] for p in ANT), 'to', max(p[0] for p in ANT), 'top', min(p[1] for p in ANT))

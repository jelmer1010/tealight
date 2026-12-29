"""Writes ../../housing/board.scad: the board and its parts for the housing. Run after a change of the board"""
from design import *
H = {'0402': .55, '0603': .9, '0805': 1.35, 'L2520': 1.2, 'SOT-23': 1.12, 'SOT-23-6': 1.45, 'XTAL3225': .9, 'QFN32_4x4': .9, 'WSON12_2x3': .8, 'WIRE2': 1.5}
o = []
for r in P:
    if P[r][5]: continue
    if P[r][1] == 'WIRE2': o += [[round(x, 2), round(y-Y0, 2), w, h, 1.5] for n, x, y, w, h, v in pads(r)]; continue
    x, y, a = pos[r]; w, h = FP[P[r][1]][3:5]
    if a % 180: w, h = h, w
    o.append([round(x, 2), round(y-Y0, 2), w, h, H[P[r][1]]])
open('../../housing/board.scad', 'w').write(f"""// Written by hardware/generator/scad.py from the board design. Don't edit.
bd_w = {2*X1:g}; bd_l = {Y1-Y0:.2f}; bd_t = 0.8; bd_ant = {-Y0:.2f}; // width, length, thickness, length of the antenna's end
bd_led = {[[round(p[1], 2), round(p[2]-Y0, 2)] for p in pads('LED1')]}; bd_dock = {[[round(p[1], 2), round(p[2]-Y0, 2)] for p in pads('J1')]}; bd_bat = {[[round(p[1], 2), round(p[2]-Y0, 2)] for p in pads('BT1')]}; // wire pads: x, from the top
bd_parts = {o}; // x, from the top, width, length, height
""")

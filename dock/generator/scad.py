"""Writes ../board.scad: the board and its parts for the housing model. y points to the back there, and the front candle is at 0,0"""
from design import *
Y = lambda y: round(PITCH-y, 2)
SIZE = {'SOIC-14': (8.7, 6.2, 1.75), 'R_0603': (1.6, .8, .5), 'C_0603': (1.6, .8, .9), 'C_0805': (2, 1.25, 1.4), 'R_1206': (3.2, 1.6, .6), 'F_1206': (3.4, 1.8, 1.2), 'USB_C_6P': (9, 7.4, 3.2)}
box = {True: [], False: []}
for r, (x, y, a, s) in POS.items():
    f, first = PARTS[r][1], PARTS[r][5]
    if f in SIZE:
        l, w, h = SIZE[f]; y -= .1 if f == 'USB_C_6P' else 0
        if a % 180 and f != 'SOIC-14': l, w = w, l
        box[first].append([x, Y(y), l, w, h])
pt = lambda k: [[POS[r][0], Y(POS[r][1])] for r in k]
open('../board.scad', 'w').write(f'''// Written by generator/scad.py from the board design. Don't edit.
pcb_x = [{X0}, {X1}]; pcb_y = [{Y(Y1)}, {Y(Y0)}]; pcb_h = 1.6;
pcb_holes = {[[x, Y(y), r] for x, y, r in HOLES]}; // x, y, radius
pcb_pins = {pt([f'J{i}' for i in range(1, 7)])};
pcb_leds = {[[POS[f'D{i}'][0], Y(POS[f'D{i}'][1]-2.54)] for i in (1, 2, 3)]}; // middle lead
pcb_wires = {pt(['J7', 'J8', 'J9', 'J10'])}; // 5 V and ground on the left, 5 V and ground on the right
pcb_usb = {pt(['J11'])[0]};
pcb_parts = {box[False]}; // x, y, length, width, height
pcb_usb_parts = {box[True]};
''')

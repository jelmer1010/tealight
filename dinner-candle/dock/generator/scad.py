"""Writes ../board.scad: the board and its parts for the housing model. y points to the back there, and the front left candle is at 0,0"""
from design import *
Y = lambda y: round(PITCH*(ROWS-1)-y, 2)
SIZE = {'SOIC-14': (8.7, 6.2, 1.75), 'R_0603': (1.6, .8, .5), 'C_0603': (1.6, .8, .9), 'C_0805': (2, 1.25, 1.4), 'R_1206': (3.2, 1.6, .6), 'F_1206': (3.4, 1.8, 1.2), 'USB_C_6P': (9, 7.4, 3.2)}
box = [[POS[r][0], Y(POS[r][1]-(.5 if r == 'J1' else 0)), *SIZE[PARTS[r][1]]] for r in POS if PARTS[r][1] in SIZE]
pt = lambda f: [[POS[r][0], Y(POS[r][1])] for r in POS if PARTS[r][1] == f]
open('../board.scad', 'w').write(f'''// Written by generator/scad.py from the board design. Don't edit.
cols = {COLS}; rows = {ROWS}; pitch = {PITCH};
pcb_x = [{X0}, {X1}]; pcb_y = [{Y(Y1)}, {Y(Y0)}]; pcb_h = 1.6;
pcb_pins = {pt('POGO')};
pcb_leds = {[[x, round(y+2.54, 2)] for x, y in pt('LED_RG_3MM')]}; // middle lead
pcb_usb = {pt('USB_C_6P')[0]};
pcb_screws = {[[x, Y(y)] for x, y in SCREWS]};
pcb_parts = {box}; // x, y, length, width, height
''')

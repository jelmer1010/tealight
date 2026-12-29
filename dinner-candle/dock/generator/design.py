"""Charging dock for 12 dinner candles, one board: parts, nets and positions. The circuit of every column of 3 candles and all
parts are those of the tealight's dock, read from its design.py.
Coordinates in mm: the back left candle is at 0,0, x points right, y down (KiCad) to the front of the dock, seen from above."""
import importlib.util, os
_s = importlib.util.spec_from_file_location('tealight_dock', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tealight/dock/generator/design.py')); T = importlib.util.module_from_spec(_s); _s.loader.exec_module(T)
PITCH, COLS, ROWS = 28, 4, 3
X0, X1, Y0, Y1 = -3, 97, -13.4, 70.4  # edges of the board: 100 x 83.8 mm. Up to 100 x 100 mm is cheap
CX0, CX1 = -3, 13                     # a column uses this strip, seen from its candles. Between the strips there is only ground copper
PIN = 7.5                             # the spring pins stand behind (5 V) and in front of (ground) the middle of a candle
LED = 10.5                            # light: this far to the right and to the front of its candle
SCREWS = [(17.5, 17.5), (73.5, 17.5), (17.5, 45.5), (73.5, 45.5)]
PARTS, POS, NET = {}, {}, {}
def add(ref, like, x, y, a, side, **net): v = T.PARTS[like]; PARTS[ref] = (*v[:5], False); POS[ref] = (round(x, 3), round(y, 3), a, side)
CELL = {}                             # parts of one column: name -> (part of the tealight's dock, x, y, rotation, side)
for r in range(ROWS):
    y = PITCH*r; CELL[f'J{2*r+1}'] = ('J1', 0, y-PIN, 0, 'F'); CELL[f'J{2*r+2}'] = ('J2', 0, y+PIN, 0, 'F')
    CELL[f'D{r+1}'] = ('D1', LED, y+LED+2.54, 90, 'F'); CELL[f'R{r+1}'] = (f'R{r+1}', 4.6, y+PIN, 0, 'B'); CELL[f'R{r+4}'] = (f'R{r+4}', 5.4, y+11.4, 0, 'B')
CELL.update(U=('U1', 7.6, 23.6, 270, 'B'), R7=('R7', 4.4, 16.4, 0, 'B'), R8=('R8', 5, 30.6, 0, 'B'), C=('C1', 9.6, 16.4, 0, 'B'), F=('F1', 5, -3.2, 180, 'B'))
name = lambda n, k: f'{n}{k}' if len(n) == 1 else f'{n[0]}{k}{n[1:]}'   # J2 in column 3 is J32
for k in range(1, COLS+1):
    for n, (like, x, y, a, s) in CELL.items(): add(name(n, k), like, x+PITCH*(k-1), y, a, s)
UX = 42                               # the USB socket sits at the back, in the middle
add('J1', 'J11', UX, Y0+3.2, 0, 'B'); add('R1', 'R9', UX-2.2, -2.2, 180, 'B'); add('R2', 'R10', UX+2.2, -2.2, 0, 'B'); add('C5', 'C2', UX+7.6, -3.2, 0, 'B')

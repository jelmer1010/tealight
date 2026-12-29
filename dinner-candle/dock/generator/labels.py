"""Text on the board: text, x, y, side, size, angle. The parts side is the bottom."""
from design import *
LABELS = [('DINNER CANDLE DOCK v1.0', 47, 32, 'B', 1.2, 90), ('THIS SIDE UP', 47, 28, 'F', 1.6), ('FRONT', 47, 68, 'F', 1.6), ('USB', 42, 1.6, 'F', 1.2), ('red = charging, green = full', 47, 31, 'F', 1),
          ('J1', UX, -10.9, 'B', 1), ('R1', UX-2.2, -.7, 'B', .8), ('R2', UX+2.2, -.7, 'B', .8), ('C5', UX+7.6, -1.4, 'B', .8)]
for k in range(1, COLS+1):
    for n, dx, dy, t in [(f'R{r+1}', 0, -1.5, .8) for r in range(3)]+[(f'R{r+4}', 0, 1.2, .8) for r in range(3)]+[('R7', 0, -1.2, .8), ('C', 0, -1.2, .8), ('R8', 0, 1.3, .8), ('U', 0, 0, 1), ('F', 0, -1.6, .8)]:
        x, y, *_ = POS[name(n, k)]; LABELS.append((name(n, k), x+dx, y+dy, 'B', t))
    for r in range(3): x, y, *_ = POS[f'D{k}{r+1}']; LABELS += [('R', x-1.6, y, 'F', .9), ('G', x-1.6, y-5.08, 'F', .9)]
    for r in range(3): LABELS += [('5V', PITCH*(k-1)+2.4, PITCH*r-PIN, 'F', .9), ('GND', PITCH*(k-1)+2.9, PITCH*r+PIN, 'F', .9)]

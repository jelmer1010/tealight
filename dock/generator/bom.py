"""Writes ../dock_parts.csv: parts and prices for one dock (four boards), and prints the cost"""
import csv, math
from design import PARTS, BOARDS
BUY = {'C5221287': 5, 'C25340': 50, 'C21190': 100, 'C23137': 100, 'C2895554': 10, 'C5236695': 5, 'C14663': 100, 'C70082': 10, 'C456012': 10, 'C23186': 100, 'C15850': 20}  # smallest order
OTHER = [('Board', 5, '', 2.10 / 5, '28 x 96.8 mm, 2 layers, 1.6 mm. Five is the smallest order, one is spare'), ('Magnet 8 x 2 mm', 12, '', .06, 'Neodymium N35, round'),
         ('Screw M3 x 8', 7, '', .02, 'For plastic, or an M3 machine screw'), ('Wire 0.5 mm2', 1, '', .10, 'About 15 cm, two colours')]
g = {}
for r, (v, f, c, p, d, first) in PARTS.items():
    if c: g.setdefault((c, v, d.split(',')[0] if c in ('C21190',) else d, p), []).append((r, 1 if first else BOARDS))
m = {}
for (c, v, d, p), rs in g.items(): e = m.setdefault(c, [v, d, p, [], 0]); e[3] += [r for r, _ in rs]; e[4] += sum(n for _, n in rs)
use = buy = 0
with open('../dock_parts.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Part', 'References', 'Per dock', 'LCSC', 'Price each (USD)', 'Per dock (USD)', 'Smallest order', 'Note'])
    for c, (v, d, p, rs, n) in m.items():
        q = max(n, BUY[c]); use += n*p; buy += q*p; w.writerow([v, ' '.join(rs), n, c, p, round(n*p, 3), BUY[c], 'Several uses' if c == 'C21190' else d])
    for v, n, c, p, d in OTHER: use += n*p; buy += n*p; w.writerow([v, '', n, c, round(p, 3), round(n*p, 3), '', d])
print(f'one dock: ${use:.2f} for the parts used, ${buy:.2f} with the smallest orders at LCSC, without shipping')

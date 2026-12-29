"""Writes ../dock_parts.csv: parts and prices, and prints the cost"""
import csv
from design import *
BUY = {'C5221287': 5, 'C25340': 50, 'C21190': 100, 'C23137': 100, 'C2895554': 10, 'C5236695': 5, 'C14663': 100, 'C70082': 10, 'C456012': 10, 'C23186': 100, 'C15850': 20}  # smallest order
g = {}
for r, (v, f, c, p, d, _) in PARTS.items(): g.setdefault(c, [v, 'Several uses' if c == 'C21190' else d, p, []])[3].append(r)
rows = [(v, ' '.join(rs), len(rs), c, p, BUY[c], d) for c, (v, d, p, rs) in g.items()]+[('Board', '', 1, '', .42, 5, f'{X1-X0:g} x {Y1-Y0:.1f} mm, 2 layers, 1.6 mm'), ('Screw M3 x 8', '', 6, '', .02, '', 'For plastic, or an M3 machine screw')]
with open('../dock_parts.csv', 'w', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['Part', 'References', 'Number', 'LCSC', 'Price each (USD)', 'Smallest order', 'Note']); w.writerows(rows)
print(f"dock for {COLS*ROWS} candles: ${sum(r[2]*r[4] for r in rows):.2f} for the parts used, ${sum(max(r[2], r[5] or 0)*r[4] for r in rows):.2f} with the smallest orders (5 boards), without shipping")

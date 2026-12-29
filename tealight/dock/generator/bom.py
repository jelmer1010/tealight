"""Writes ../dock_parts.csv: parts and prices for the docks for 3, 6 and 12 candles, and prints the cost"""
import csv
from design import PARTS, SIZES
BUY = {'C5221287': 5, 'C25340': 50, 'C21190': 100, 'C23137': 100, 'C2895554': 10, 'C5236695': 5, 'C14663': 100, 'C70082': 10, 'C456012': 10, 'C23186': 100, 'C15850': 20}  # smallest order
BOARD = 2.10 / 5
OTHER = [('Screw M3 x 8', (4, 5, 7), .02, 'For plastic, or an M3 machine screw'), ('Wire 0.5 mm2, 2 cm', (0, 2, 6), .02, 'Two colours')]
g = {}
for r, (v, f, c, p, d, usb) in PARTS.items():
    if c: e = g.setdefault(c, [v, 'Several uses' if c == 'C21190' else d, p, [], 0, 0]); e[3].append(r); e[4 + usb] += 1  # parts on every board, parts on the USB board only
use = [0]*3; buy = [0]*3
with open('../dock_parts.csv', 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(['Part', 'References', 'For 3 candles', 'For 6 candles', 'For 12 candles', 'LCSC', 'Price each (USD)', 'Smallest order', 'Note'])
    for c, (v, d, p, rs, every, usb) in g.items():
        n = [every*k+usb for k in SIZES]; w.writerow([v, ' '.join(rs), *n, c, p, BUY[c], d])
        for i in range(3): use[i] += n[i]*p; buy[i] += max(n[i], BUY[c])*p
    w.writerow(['Board', '', *SIZES, '', round(BOARD, 2), 5, '28 x 96.8 mm, 2 layers, 1.6 mm'])
    for v, n, p, d in OTHER: w.writerow([v, '', *n, '', p, '', d]); use = [u+k*p for u, k in zip(use, n)]; buy = [u+k*p for u, k in zip(buy, n)]
for i, k in enumerate(SIZES): print(f'dock for {3*k:2} candles: ${use[i]+k*BOARD:.2f} for the parts used, ${buy[i]+5*BOARD:.2f} with the smallest orders (5 boards), without shipping')

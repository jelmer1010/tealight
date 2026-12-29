"""Copper of the dock for 12 dinner candles, with the solver of the tealight's dock. From this folder:
/usr/bin/python3 copper.py export     writes copper.json with KiCad's module
python3 copper.py                     ground error at the comparators and voltage lost on the way to the candles (numpy, scipy, matplotlib)"""
import sys, re
sys.path.insert(0, '../generator'); from design import *
src = open('../../../tealight/dock/calc/copper.py').read(); nets = ('GND', 'VBUS', *[f'5V{k}' for k in range(1, COLS+1)])
src = re.sub(r"for n in \('GND', 'VBUS', '5V', 'S1', 'S2', 'S3'\):", f'for n in {nets}:', src)
src = src.replace("h = .1; x = np.arange(-9.2+h/2, 18.8, h); y = np.arange(-37.6+h/2, 59.2, h)", f"h = .2; x = np.arange({X0}+h/2, {X1}, h); y = np.arange({Y0}+h/2, {Y1}, h)").replace('(px+9.2)', f'(px-{X0})').replace('(py+37.6)', f'(py-{Y0})')
exec(src[:src.index("usb = [('J11")])
I = .213; g = [('J1.A12', .3*12*I), ('J1.B12', .3*12*I), ('J1.S1', .4*12*I)]
v = solve('GND', [(f'R{k}{r}.2', I) for k in range(1, 5) for r in (1, 2, 3)]+[(f'R{k}8.2', 0) for k in range(1, 5)], g); worst = 0
for k in range(1, 5): e = [1e3*(v[f'R{k}{r}.2']-v[f'R{k}8.2']) for r in (1, 2, 3)]; worst = max(worst, *map(abs, e)); print(f'column {k}: ground of R{k}1, R{k}2, R{k}3 against R{k}8, all 12 candles charging:', *[f'{x:+.2f}' for x in e], 'mV')
print(f'worst {worst:.2f} mV of the 15 mV threshold, so a light can change {worst/.5:.1f} mA early or late')
back = max(v[f'R{k}{r}.2'] for k in range(1, 5) for r in (1, 2, 3))-min(v[n] for n, _ in g); print(f'ground from the furthest candle to USB {1e3*back:.1f} mV')
w = solve('VBUS', [('J1.A9', 6*I), ('J1.B9', 6*I)], [(f'F{k}.1', 3*I) for k in range(1, 5)]); a = max(w['J1.A9'], w['J1.B9']); print('USB to the fuses, all charging:', *[f"{1e3*(a-w[f'F{k}.1']):.1f}" for k in range(1, 5)], 'mV')
f = solve('5V1', [('F1.2', 3*I)], [('J11.1', I), ('J13.1', I), ('J15.1', I)]); print('fuse to the pins of a column:', *[f"{1e3*(f['F1.2']-f[n]):.1f}" for n in ('J11.1', 'J13.1', 'J15.1')], 'mV')
drop = 1e3*back+max(1e3*(a-w[f'F{k}.1']) for k in range(1, 5))+1e3*(f['F1.2']-f['J15.1']); print(f'copper loses {drop:.0f} mV at most on the way to a candle and back')

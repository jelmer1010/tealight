"""Draws the schematic of the dock and writes the KiCad project files. Uses ksch.py of the tealight's dock"""
import json, os, sys
sys.path.append('../../../tealight/dock/generator')
from design import *
import ksch; from ksch import Sheet, U, pl
O = '../kicad'; os.makedirs(O, exist_ok=True); K = range(1, COLS+1)
for n in ('VBUS', *[f'5V{k}' for k in K]): ksch.power(n)
src = open('../../../tealight/dock/generator/sch.py').read(); exec(src[src.index("ksch.SY['LED_RG']"):src.index('desc = ')])  # the same symbols for LED, LM339 and USB socket
desc = lambda r: {'Description': PARTS[r][4], 'LCSC': PARTS[r][2]}
s = Sheet('Charging dock for 12 dinner candles', '2026-12-29', '1.0', PARTS, lambda r: 'dock:'+PARTS[r][1], desc, 'Four times the circuit of the tealight dock')
gnd = lambda *p: [s.pw('GND', x, y) for x, y in p]
s.text('USB-C', 6, 6, 2.4, True)
s.put('J1', 'USB_C_6P', 11, 13); s.w((16, 13), (28, 13)); s.w((16, 15), (18, 15), (18, 13)); s.pw('VBUS', 28, 13)
s.put('C5', 'C_V', 28, 15); gnd((28, 17))
s.w((16, 18), (24, 18), (24, 19)); s.put('R1', 'R_V', 24, 21); gnd((24, 23)); s.w((16, 20), (20, 20), (20, 21)); s.put('R2', 'R_V', 20, 23); gnd((20, 25)); s.label('CC1', 17, 18); s.label('CC2', 17, 20)
s.w((16, 23), (17, 23), (17, 28)); s.w((16, 25), (17, 25)); s.w((16, 27), (17, 27)); gnd((17, 28))
s.text('One fuse for each column of 3 candles', 6, 34, 2.4, True)
for k in K:
    y = 36+5*k; s.pw('VBUS', 9, y); s.w((9, y), (11, y)); s.put(f'F{k}', 'F_H', 13, y); s.w((15, y), (18, y)); s.pw(f'5V{k}', 18, y); s.flag(f'5V{k}', 23, y)
s.flag('VBUS', 9, 62); s.flag('GND', 16, 62)
s.text('Notes\n1. R1 and R2 make any USB-C PD charger give 5 V, up to 3 A.\n2. A candle takes 213 mA and stops at about 21 mA.\n    Its light turns green between 15 and 45 mA.\n'
       '3. Both colours share one resistor. While red is on,\n    its 2 V is too low for green, so green goes out.\n4. The fourth comparator of each chip is not used.', 6, 70, 1.6)
for k in K:
    dx, dy = 2+74*((k-1) % 2), 50*((k-1)//2); q = lambda n: name(n, k); P5 = f'5V{k}'
    w = lambda *p: s.w(*[(x+dx, y+dy) for x, y in p]); put = lambda r, t, x, y: s.put(q(r), t, x+dx, y+dy); pw = lambda n, x, y: s.pw(n, x+dx, y+dy); lab = lambda n, x, y, d='n': s.label(n, x+dx, y+dy, d); g = lambda x, y: gnd((x+dx, y+dy))
    s.text(f'Column {k}, '+('left' if k == 1 else 'right' if k == COLS else 'middle')+': contacts, 0.5 ohm for the charge current, comparator (30 mA), lights', 42+dx, 6+dy, 2.4, True)
    for i in range(3):
        x = 46+13*i; pw(P5, x, 12); w((x, 12), (x+2, 12)); put(f'J{2*i+1}', 'PAD_L', x+4, 12)
        put(f'J{2*i+2}', 'PAD_L', x+4, 16); w((x+2, 16), (x, 16)); put(f'R{i+1}', 'R_V', x, 18); g(x, 20); w((x, 16), (x-1, 16)); lab(f'S{k}{i+1}', x-1, 16, 'l')
    put('U', 'LM339', 60, 30)
    for i, y in enumerate((30, 35, 40)): w((54, y), (52, y)); lab(f'S{k}{i+1}', 52, y, 'l'); w((54, y+2), (47, y+2))
    w((47, 32), (47, 45), (54, 45)); w((54, 47), (53, 47), (53, 48)); g(53, 48)
    put('R7', 'R_V', 47, 30); pw(P5, 47, 28); put('R8', 'R_V', 47, 47); g(47, 49); lab(f'REF{k}', 48, 32)
    w((66, 30), (69, 30)); pw(P5, 69, 30); w((66, 49), (67, 49), (67, 50)); g(67, 50); put('C', 'C_V', 72, 32); w((69, 30), (72, 30)); g(72, 34)
    for i, y in enumerate((34, 38, 42)): w((66, y), (68, y)); lab(f'L{k}{i+1}', 68, y, 'r')
    for i in range(3):
        x = 84+9*i; pw(P5, x, 30); put(f'R{4+i}', 'R_V', x, 32); w((x, 34), (x, 35)); put(f'D{i+1}', 'LED_RG', x, 37); w((x-1, 39), (x-1, 41), (x-2, 41)); lab(f'L{k}{i+1}', x-2, 41, 'l'); lab(f'A{k}{i+1}', x, 34.5); w((x+1, 39), (x+1, 40)); g(x+1, 40)
s.write(O+'/dock', 'dock'); t = open(O+'/dock.kicad_sch').read(); open(O+'/dock.kicad_sch', 'w').write(t.replace('(paper "A4")', '(paper "A2")'))
for a, e in (('fp', 'dock.pretty'), ('sym', 'dock.kicad_sym')): open(f'{O}/{a}-lib-table', 'w').write(f'({a}_lib_table (version 7)\n  (lib (name "dock")(type "KiCad")(uri "${{KIPRJMOD}}/{e}")(options "")(descr ""))\n)\n')
j = json.load(open('../../../tealight/dock/kicad/dock.kicad_pro')); j['net_settings']['netclass_patterns'] = [{"netclass": "Power", "pattern": n} for n in ('GND', 'VBUS', '5V?')]; json.dump(j, open(O+'/dock.kicad_pro', 'w'), indent=2)  # the tealight's rules
missing = set(PARTS)-{e[0] for e in s.E}; print('schematic written; not drawn:', missing or 'none', '; open pins:', len(s.open))

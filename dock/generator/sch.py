"""Draws the schematic of the charging strip and writes the KiCad project files"""
import json, os
from design import PARTS
import ksch; from ksch import Sheet, U, pl
O = '../kicad'; os.makedirs(O, exist_ok=True)
for n in ('VBUS', '5V'): ksch.power(n)
ksch.SY['LED_RG'] = ([pl((-1, 1.2), (1, 1.2)), *[g for x in (-1, 1) for g in (pl((x, 1.2), (x, .8)), pl((x-.5, .8), (x+.5, .8), (x, 0), (x-.5, .8)), pl((x-.5, 0), (x+.5, 0)), pl((x+.4, .2), (x+.8, -.1)), pl((x, 0), (x, -.6)))]],
                     [('3', 0, 2, 270, .8, 'A'), ('2', -1, -2, 90, 1.4, 'R'), ('1', 1, -2, 90, 1.4, 'G')], 0, 0)
ksch.ic('LM339', 5, -2, 21, [('4', 0, 'IN1-'), ('5', 2, 'IN1+'), ('6', 5, 'IN2-'), ('7', 7, 'IN2+'), ('8', 10, 'IN3-'), ('9', 12, 'IN3+'), ('10', 15, 'IN4-'), ('11', 17, 'IN4+')],
        [('3', 0, 'VCC'), ('2', 4, 'OUT1'), ('1', 8, 'OUT2'), ('14', 12, 'OUT3'), ('13', 16, 'OUT4'), ('12', 19, 'GND')])
ksch.ic('USB_C_6P', 4, -2, 15, [], [('A9', 0, 'VBUS'), ('B9', 2, 'VBUS'), ('A5', 5, 'CC1'), ('B5', 7, 'CC2'), ('A12', 10, 'GND'), ('B12', 12, 'GND'), ('S1', 14, 'SHIELD')])
desc = lambda r: {'Description': PARTS[r][4], 'LCSC': PARTS[r][2]}
s = Sheet('Tealight charging dock, strip for 3 candles', '2026-12-29', '1.0', PARTS, lambda r: 'dock:'+PARTS[r][1], desc, 'Four of these boards make a dock for 12 candles')
gnd = lambda *p: [s.pw('GND', x, y) for x, y in p]
s.text('1  USB-C, on one board only', 6, 6, 2.4, True)
s.put('J11', 'USB_C_6P', 11, 13); s.w((16, 13), (28, 13)); s.w((16, 15), (18, 15), (18, 13)); s.pw('VBUS', 28, 13)
s.put('C2', 'C_V', 28, 15); gnd((28, 17))
s.w((16, 18), (24, 18), (24, 19)); s.put('R9', 'R_V', 24, 21); gnd((24, 23)); s.w((16, 20), (20, 20), (20, 21)); s.put('R10', 'R_V', 20, 23); gnd((20, 25)); s.label('CC1', 17, 18); s.label('CC2', 17, 20)
s.w((16, 23), (17, 23), (17, 28)); s.w((16, 25), (17, 25)); s.w((16, 27), (17, 27)); gnd((17, 28))
s.text('2  Wires', 6, 32, 2.4, True)
for j, y, n in (('J7', 37, 'VBUS'), ('J9', 40, 'VBUS')): s.put(j, 'PAD_R', 11, y); s.w((13, y), (16, y)); s.pw(n, 16, y)
for j, y in (('J8', 43), ('J10', 46)): s.put(j, 'PAD_R', 11, y); s.w((13, y), (16, y)); gnd((16, y))
s.text('3  Fuse for these 3 candles', 24, 32, 2.4, True)
s.pw('VBUS', 27, 39); s.w((27, 39), (29, 39)); s.put('F1', 'F_H', 31, 39); s.w((33, 39), (36, 39)); s.pw('5V', 36, 39)
s.text('Power flags (no parts)', 24, 44); s.flag('VBUS', 27, 48); s.flag('5V', 32, 48); s.flag('GND', 38, 48)
s.text('4  Contacts for 3 candles, charge current through 0.5 ohm', 42, 6, 2.4, True)
for i in range(3):
    x = 46+13*i; s.pw('5V', x, 12); s.w((x, 12), (x+2, 12)); s.put(f'J{2*i+1}', 'PAD_L', x+4, 12)
    s.put(f'J{2*i+2}', 'PAD_L', x+4, 16); s.w((x+2, 16), (x, 16)); s.put(f'R{i+1}', 'R_V', x, 18); gnd((x, 20)); s.w((x, 16), (x-1, 16)); s.label(f'S{i+1}', x-1, 16, 'l')
s.text('5  Compares each current with 30 mA', 42, 24, 2.4, True)
s.put('U1', 'LM339', 60, 30)
for i, y in enumerate((30, 35, 40)): s.w((54, y), (52, y)); s.label(f'S{i+1}', 52, y, 'l'); s.w((54, y+2), (47, y+2))
s.w((47, 32), (47, 45), (54, 45)); s.w((54, 47), (53, 47), (53, 48)); gnd((53, 48))
s.put('R7', 'R_V', 47, 30); s.pw('5V', 47, 28); s.put('R8', 'R_V', 47, 47); gnd((47, 49)); s.label('REF', 48, 32)
s.w((66, 30), (69, 30)); s.pw('5V', 69, 30); s.w((66, 49), (67, 49), (67, 50)); gnd((67, 50)); s.put('C1', 'C_V', 72, 32); s.w((69, 30), (72, 30)); gnd((72, 34))
for i, y in enumerate((34, 38, 42)): s.w((66, y), (68, y)); s.label(f'L{i+1}', 68, y, 'r')
s.text('6  Red = charging, green = full (or no candle)', 80, 24, 2.4, True)
for i in range(3):
    x = 84+9*i; s.pw('5V', x, 30); s.put(f'R{4+i}', 'R_V', x, 32); s.w((x, 34), (x, 35)); s.put(f'D{i+1}', 'LED_RG', x, 37); s.w((x-1, 39), (x-1, 41), (x-2, 41)); s.label(f'L{i+1}', x-2, 41, 'l'); s.label(f'A{i+1}', x, 34.5); s.w((x+1, 39), (x+1, 40)); gnd((x+1, 40))
s.text('Notes\n1. All four boards are the same. J11, R9, R10 and C2 go on one board only.\n2. R9 and R10 make any USB-C PD charger give 5 V, up to 3 A. No PD chip is needed.\n'
       '3. A candle takes 213 mA and stops at about 21 mA. The LED turns green between 15 and 45 mA.\n4. R1, R2, R3 and R8 share one ground point, so other currents do not upset the 15 mV.\n5. Both colours share one resistor. While red is on, its 2 V is too low for green, so green goes out by itself.\n6. The fourth comparator is not used.', 6, 55, 1.6)
s.write(O+'/dock', 'dock')
for a, e in (('fp', 'dock.pretty'), ('sym', 'dock.kicad_sym')): open(f'{O}/{a}-lib-table', 'w').write(f'({a}_lib_table (version 7)\n  (lib (name "dock")(type "KiCad")(uri "${{KIPRJMOD}}/{e}")(options "")(descr ""))\n)\n')
cls = lambda n, w, p: {"name": n, "clearance": .15, "track_width": w, "via_diameter": .6, "via_drill": .3, "microvia_diameter": .3, "microvia_drill": .1, "diff_pair_gap": .25, "diff_pair_width": .2, "diff_pair_via_gap": .25, "line_style": 0, "wire_width": 6, "bus_width": 12, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": p}
json.dump({"board": {"design_settings": {"defaults": {}, "rules": {"min_clearance": .15, "min_track_width": .2, "min_via_diameter": .5, "min_via_annular_width": .13, "min_through_hole_diameter": .3, "min_hole_to_hole": .25, "min_hole_clearance": .2, "min_copper_edge_clearance": .3}}},
  "meta": {"filename": "dock.kicad_pro", "version": 1}, "net_settings": {"classes": [cls("Default", .25, 2147483647), cls("Power", .8, 0)], "meta": {"version": 3}, "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in ('GND', 'VBUS', '5V')]},
  "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}, "sheets": [[U('root'), "Root"]], "text_variables": {}}, open(O+'/dock.kicad_pro', 'w'), indent=2)
missing = set(PARTS)-{e[0] for e in s.E}; print('schematic written; not drawn:', missing or 'none', '; open pins:', len(s.open))

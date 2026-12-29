"""Reads both KiCad boards back and compares every connection with the tealight's. /usr/bin/python3 compare.py"""
import pcbnew
N = {}
for k, f in (('tealight', '../../../tealight/hardware/kicad/tealight.kicad_pcb'), ('dinner', '../kicad/dinner_candle.kicad_pcb')):
    b = pcbnew.LoadBoard(f); N[k] = {(p.GetParentFootprint().GetReference(), p.GetNumber()): p.GetNetname().lstrip('/') for p in b.GetPads() if p.GetNumber()}
a, c = N['tealight'], N['dinner']; same = [k for k in a if k in c]; nc = lambda n: not n or n.startswith('unconnected')
diff = [(k, a[k], c[k]) for k in same if a[k] != c[k] and not (nc(a[k]) and nc(c[k]))]
print(len(same), 'pads compared, different:', diff); print('only on the tealight:', [k for k in a if k not in c], ' only here:', [k for k in c if k not in a])

# the contacts in the foot against the pins of the dock, both seen from above with the front of the candle towards you
from design import foot, FOOT, G
b = pcbnew.LoadBoard('../kicad/dinner_candle.kicad_pcb'); d = pcbnew.LoadBoard('../../dock/kicad/dock.kicad_pcb'); at = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(100+x), pcbnew.FromMM(80+y)); ok = True
import re; pins = eval(re.search(r'pcb_pins = ([^;]+);', open('../../dock/board.scad').read()).group(1)); net = {}
o = min(d.GetBoardEdgesBoundingBox().GetLeft(), 1e12); t = d.GetBoardEdgesBoundingBox().GetTop(); X = eval(re.search(r'pcb_x = ([^;]+);', open('../../dock/board.scad').read()).group(1)); Y = eval(re.search(r'pcb_y = ([^;]+);', open('../../dock/board.scad').read()).group(1))
for x, y in pins:
    q = pcbnew.VECTOR2I(int(o+pcbnew.FromMM(x-X[0]+.05)), int(t+pcbnew.FromMM(Y[1]-y+.05))); n = {p.GetNetname() for p in d.GetPads() if p.HitTest(q)}; side = 'back' if (y+14) % 28 > 14 else 'front'; net.setdefault(side, set()).update(n or {'nothing'})
for side, s in (('back', -1), ('front', 1)):
    c = [p.GetNetname() for p in b.GetPads() if p.IsOnLayer(pcbnew.B_Cu) and p.HitTest(at(*foot(0, 7.5*s)))]; good = c == [dict(back='FOOT_5V', front='FOOT_GND')[side]] and all(n.startswith(dict(back='5V', front='S')[side]) for n in net[side]); print('ok     ' if good else 'WRONG  ', f'contact at the {side}: candle {c}, dock {sorted(net[side])}'[:260])

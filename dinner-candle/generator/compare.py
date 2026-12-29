"""Reads both KiCad boards back and compares every connection with the tealight's. /usr/bin/python3 compare.py"""
import pcbnew
N = {}
for k, f in (('tealight', '../../hardware/kicad/tealight.kicad_pcb'), ('dinner', '../kicad/dinner_candle.kicad_pcb')):
    b = pcbnew.LoadBoard(f); N[k] = {(p.GetParentFootprint().GetReference(), p.GetNumber()): p.GetNetname().lstrip('/') for p in b.GetPads() if p.GetNumber()}
a, c = N['tealight'], N['dinner']; same = [k for k in a if k in c]; nc = lambda n: not n or n.startswith('unconnected')
diff = [(k, a[k], c[k]) for k in same if a[k] != c[k] and not (nc(a[k]) and nc(c[k]))]
print(len(same), 'pads compared, different:', diff); print('only on the tealight:', [k for k in a if k not in c], ' only here:', [k for k in c if k not in a])

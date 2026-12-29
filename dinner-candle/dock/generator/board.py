"""Builds the dock's board with KiCad's Python module, on top of board.py of the tealight's dock. Run with /usr/bin/python3.
board.py place    parts, outline and thick tracks, and cell.json (one column) for route.py
board.py finish   adds the tracks of route.json to every column, then ground fill and text"""
import sys, os, json, importlib.util
from design import *; import pcbnew
sp = importlib.util.spec_from_file_location('dockboard', '../../../tealight/dock/generator/board.py'); D = importlib.util.module_from_spec(sp); sp.loader.exec_module(D)
F, B, P, FromMM = D.F, D.B, D.P, pcbnew.FromMM; G = 'GND'
class Maker(D.Maker):
    def power(s):
        tb = s.b.GetTitleBlock(); tb.SetTitle('Charging dock for 12 dinner candles'); tb.SetRevision('1.0')
        u = UX; right = PITCH*(COLS-1)+8.6   # VBUS: a strip on top from the USB socket to the four fuses
        s.zone('VBUS', F, [(7, -5.2), (u-3.7, -5.2), (u-3.7, -6.5), (u+3.7, -6.5), (u+3.7, -5.2), (right, -5.2), (right, -1.2), (7, -1.2)], 5, .25, True)
        for q in (-1, 1): s.track('VBUS', B, .6, (u+q*1.52, -7.1), (u+q*1.52, -5.8), (u+q*3.1, -5.8)); s.via('VBUS', (u+q*1.52, -5.8), (u+q*2.3, -5.8), (u+q*3.1, -5.8))
        s.track('VBUS', B, .8, (u+6.65, -3.2), (u+5.2, -3.2)); s.via('VBUS', (u+5.2, -3.2))
        s.track('/CC1', B, .2, (u-.5, -7.1), (u-.5, -3.1), (u-1.4, -2.2)); s.track('/CC2', B, .2, (u+.5, -7.1), (u+.5, -3.1), (u+1.4, -2.2))
        for k in range(COLS):
            x = PITCH*k; v = f'5V{k+1}'; s.track('VBUS', B, 1.2, (x+6.4, -3.2), (x+7.9, -3.2)); s.track('VBUS', B, .6, (x+7.9, -4.1), (x+7.9, -2.3)); s.via('VBUS', *[(x+7.9, y) for y in (-4.1, -3.2, -2.3)])
            s.track(v, B, .9, (x+3.6, -3.2), (x-1.1, -3.2), (x-1.95, -4.05), (x-1.95, -6), (x, -7.5)); s.track(v, B, .9, (x-1.1, -3.2), (x-1.95, -2.35), (x-1.95, 47), (x, 48.5)); s.track(v, B, .9, (x-1.95, 19), (x, 20.5))
            for r in range(ROWS): s.track(f'S{k+1}{r+1}', B, .8, (x, PITCH*r+PIN), (x+3.1, PITCH*r+PIN))
        for x, y in SCREWS:
            c = pcbnew.PCB_SHAPE(s.b, pcbnew.SHAPE_T_CIRCLE); c.SetCenter(P(x, y)); c.SetEnd(P(x+1.7, y)); c.SetLayer(pcbnew.Edge_Cuts); c.SetWidth(FromMM(.1)); s.b.Add(c)
    def cell(s):
        """The second column with the USB socket next to it, moved to x = 0"""
        s.dump(); o = json.load(open('board.json')); os.remove('board.json'); d = PITCH; k = '2'; out = {'pads': [], 'tracks': [], 'vias': [], 'zones': []}; near = lambda x: CX0-2 < x-d < CX1+2
        out['pads'] = [[r, n, t, x-d, *q] for r, n, t, x, *q in o['pads'] if near(x)]; out['tracks'] = [[t, l, x-d, y, u-d, v, w] for t, l, x, y, u, v, w in o['tracks'] if near(x) or near(u)]; out['vias'] = [[t, x-d, y] for t, x, y in o['vias'] if near(x)]
        out['zones'] = [[t, l, [[min(max(x-d, CX0-1), CX1+1), y] for x, y in p]] for t, l, p in o['zones']]; json.dump(out, open('cell.json', 'w'))
if __name__ == '__main__':
    os.makedirs('../kicad', exist_ok=True); D.library(); m = Maker(); m.place(); m.power(); m.cell()
    if sys.argv[1] == 'finish':
        rt = json.load(open('route.json')); swap = lambda n, k: n if n == G else '5V'+k if n[:2] == '5V' else '/REF'+k if 'REF' in n else n.replace('2', k, 1)
        for k in range(COLS):
            q = lambda n: swap(n, str(k+1)); d = PITCH*k
            for n, l, x, y, X, Y, w in rt['tracks']: m.track(q(n), [F, B][l], w, (x+d, y), (X+d, Y))
            for n, x, y in rt['vias']:
                if n != G or not (UX-6 < x+d < UX+6 and y < -5): m.via(q(n), (x+d, y))
        for k in range(COLS-1):  # ground holes between the columns
            for x in (15.5, 19, 22.5):
                for y in range(-11, 70, 4):
                    a = PITCH*k+x
                    if not (abs(a-UX) < 9 and y < 0) and min((a-u)**2+(y-v)**2 for u, v in SCREWS) > 9 and not -6 < y < -.6: m.via(G, (a, y))
        e = .4; r = [(X0+e, Y0+e), (X1-e, Y0+e), (X1-e, Y1-e), (X0+e, Y1-e)]; m.zone(G, F, r); m.zone(G, B, r)
        from labels import LABELS
        for t in LABELS: m.text(*t[:3], pcbnew.F_SilkS if t[3] == 'F' else pcbnew.B_SilkS, *t[4:])
        fill = lambda: (m.b.BuildConnectivity(), pcbnew.ZONE_FILLER(m.b).Fill(m.b.Zones())); fill(); lone = 0
        for v in [t for t in m.b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == G]:
            if not all(any(z.GetNetname() == G and z.IsOnLayer(l) and z.HitTestFilledArea(l, v.GetPosition(), 0) for z in m.b.Zones()) for l in (F, B)): m.b.Delete(v); lone += 1
        fill(); print('ground holes without use, removed:', lone)
    pcbnew.SaveBoard('../kicad/dock.kicad_pcb', m.b); print('saved', len(m.b.GetPads()), 'pads')

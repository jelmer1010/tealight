"""Builds the KiCad board from design.py and route.json, with KiCad's own Python module: /usr/bin/python3 board.py
Also writes fill.json (ground areas, tracks, holes) for picture.py. The footprints are those of the tealight."""
import os, json, shutil, pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from design import *
O = os.path.abspath('../kicad'); NAME = 'dinner_candle'; LIB = O+f'/{NAME}.pretty'; SRC = os.path.abspath('../../hardware/kicad'); OX, OY = 100, 80
V = lambda x, y: VECTOR2I(FromMM(x), FromMM(y)); PT = lambda x, y: V(OX+x, OY+y); F, B = pcbnew.F_Cu, pcbnew.B_Cu
SEXP = pcbnew.PCB_IO_MGR.PluginFind(pcbnew.PCB_IO_MGR.KICAD_SEXP)
def rect(fp, layer, x0, y0, x1, y1, w=.05):
    s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT); s.SetLayer(layer); s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetWidth(FromMM(w)); fp.Add(s)
def library():
    shutil.rmtree(O, ignore_errors=True); os.makedirs(LIB)
    for n in sorted({p[1] for p in P.values()}): shutil.copy(f'{SRC}/tealight.pretty/{n}.kicad_mod', LIB)
    shutil.copy(f'{SRC}/tealight.pretty/PAD_{CW:g}x{CH:g}.kicad_mod', LIB)
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID(NAME, 'ANT_7x11')); fp.SetReference('REF**'); fp.SetValue('ANT_7x11'); fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetLayer(pcbnew.F_Fab); fp.SetLibDescription('Printed 2.4 GHz antenna, dimensions from Infineon/Cypress AN91445, for a board of 0.8 mm')
    fp.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM); fp.AddNetTiePadGroup('1,2')
    s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_POLY); s.SetLayer(F); s.SetFilled(True); s.SetWidth(0)
    c = pcbnew.SHAPE_LINE_CHAIN(); [c.Append(V(x-FEED[0], y-FEED[1])) for x, y in ANT]; c.SetClosed(True); q = pcbnew.SHAPE_POLY_SET(); q.AddOutline(c); s.SetPolyShape(q); fp.Add(s)
    for n, x, y, d in (('1', 0, .1, 0), ('2', ANTVIA[0]-FEED[0], ANTVIA[1]-FEED[1], .3)):
        p = pcbnew.PAD(fp); p.SetNumber(n); p.SetPosition(V(x, y)); p.SetSize(V(.5, .5) if d else V(.5, .4))
        if d: p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetDrillSize(V(d, d)); l = pcbnew.LSET(); [l.AddLayer(k) for k in (F, B)]; p.SetLayerSet(l); p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        else: p.SetAttribute(pcbnew.PAD_ATTRIB_CONN); p.SetShape(pcbnew.PAD_SHAPE_RECTANGLE); l = pcbnew.LSET(); l.AddLayer(F); p.SetLayerSet(l)
        fp.Add(p)
    x = [p[0]-FEED[0] for p in ANT]; y = [p[1]-FEED[1] for p in ANT]; rect(fp, pcbnew.F_CrtYd, min(x)-.3, min(y)-.3, max(x)+.3, .3); SEXP.FootprintSave(LIB, fp)
    open(O+'/fp-lib-table', 'w').write(f'(fp_lib_table (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.pretty")(options "")(descr ""))\n)\n')
def main():
    library(); b = pcbnew.NewBoard(f'{O}/{NAME}.kicad_pcb'); nets = {}; b.GetDesignSettings().SetBoardThickness(FromMM(.8)); b.GetDesignSettings().SetAuxOrigin(PT(0, 0))
    t = b.GetTitleBlock(); t.SetTitle('LED dinner candle, DRAFT'); t.SetDate('2026-12-29'); t.SetRevision('0.1')
    def net(n):
        if n not in nets: nets[n] = pcbnew.NETINFO_ITEM(b, n); b.Add(nets[n])
        return nets[n]
    def add(ref, val, lib, x, y, a, con, back=False):
        fp = pcbnew.FootprintLoad(LIB, lib); fp.SetFPID(pcbnew.LIB_ID(NAME, lib)); fp.SetReference(ref); fp.SetValue(val); b.Add(fp); fp.SetPosition(PT(x, y)); fp.SetOrientationDegrees(a); fp.Value().SetVisible(False)
        for p in fp.Pads():
            n = con.get(p.GetNumber())
            if n: p.SetNet(net(n))
            if lib == 'WIRE2': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL); p.SetLocalThermalSpokeWidthOverride(FromMM(.6))
        return fp
    for r, (v, f, con, d, m, dnp) in P.items(): fp = add(r, v, f, *pos[r], con); fp.SetDNP(dnp)
    for r, (n, x, y, l) in CON.items(): add(r, l, f'PAD_{CW:g}x{CH:g}', x, y, 0, {'1': n})
    add('AE1', 'antenna', 'ANT_7x11', *FEED, 0, {'1': 'ANT', '2': G})
    for a, c in zip(e := [(-X1, Y0), (X1, Y0), (X1, Y1), (-X1, Y1)], e[1:]+e[:1]):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(PT(*a)); s.SetEnd(PT(*c)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(.1)); b.Add(s)
    R = json.load(open('route.json'))
    for n, l, x, y, u, v, w in R['tracks']: t = pcbnew.PCB_TRACK(b); t.SetStart(PT(x, y)); t.SetEnd(PT(u, v)); t.SetWidth(FromMM(w)); t.SetLayer([F, B][l]); t.SetNet(net(n)); b.Add(t)
    for n, x, y in R['vias']:
        t = pcbnew.PCB_VIA(b); t.SetPosition(PT(x, y)); [t.SetWidth(k, FromMM(.5)) for k in (F, B)]; t.SetDrill(FromMM(.3)); t.SetNet(net(n)); b.Add(t)
    k = .3; zones = {F: [(-X1+k, 0), (X1-k, 0), (X1-k, Y1-k), (-X1+k, Y1-k)], B: [(-X1+k, 0), (STEP[0], 0), STEP, (X1-k, STEP[1]), (X1-k, Y1-k), (-X1+k, Y1-k)]}
    for l, pts in zones.items():
        z = pcbnew.ZONE(b); z.SetLayer(l); z.SetNet(net(G)); o = z.Outline(); o.NewOutline(); [o.Append(PT(*p)) for p in pts]
        z.SetLocalClearance(FromMM(.2)); z.SetMinThickness(FromMM(.2)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetThermalReliefGap(FromMM(.25)); z.SetThermalReliefSpokeWidth(FromMM(.5)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
    try: from labels import LAB
    except ImportError: LAB = []
    for t, x, y, a, l, z in LAB:
        g = pcbnew.PCB_TEXT(b); g.SetText(t); g.SetPosition(PT(x, y)); g.SetLayer(pcbnew.F_SilkS if l == 'F' else pcbnew.B_SilkS); g.SetTextSize(V(z, z)); g.SetTextThickness(FromMM(round(z*.15, 3))); g.SetTextAngleDegrees(a); g.SetMirrored(l == 'B'); b.Add(g)
    pcbnew.SaveBoard(f'{O}/{NAME}.kicad_pcb', b)
    def rules():  # the tealight's design rules, but with letters down to .6 mm
        j = json.load(open(f'{SRC}/tealight.kicad_pro')); j['meta']['filename'] = f'{NAME}.kicad_pro'; j['board']['design_settings']['rules'].update(min_text_height=.6, min_text_thickness=.08); j['sheets'] = []; json.dump(j, open(f'{O}/{NAME}.kicad_pro', 'w'), indent=2)
    rules()
    b = pcbnew.LoadBoard(f'{O}/{NAME}.kicad_pcb'); fill = lambda: (b.BuildConnectivity(), pcbnew.ZONE_FILLER(b).Fill(b.Zones())); fill(); lone = 0
    for t in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == G]:  # a ground hole must reach the ground on both sides
        if not all(any(z.IsOnLayer(l) and z.HitTestFilledArea(l, t.GetPosition(), 0) for z in b.Zones()) for l in (F, B)) and not any(p.HitTest(t.GetPosition()) for p in b.GetPads()): b.Delete(t); lone += 1
    fill(); pcbnew.SaveBoard(f'{O}/{NAME}.kicad_pcb', b); rules(); J = {'fill': [[], []], 'tracks': [], 'vias': []}
    for z in b.Zones():
        l = 0 if z.IsOnLayer(F) else 1; q = z.GetFilledPolysList(z.GetLayer())
        for i in range(q.OutlineCount()): J['fill'][l].append([[[ToMM(c.CPoint(j).x)-OX, ToMM(c.CPoint(j).y)-OY] for j in range(c.PointCount())] for c in [q.Outline(i)]+[q.Hole(i, h) for h in range(q.HoleCount(i))]])
    for t in b.GetTracks():
        a, c = t.GetStart(), t.GetEnd()
        if t.Type() == pcbnew.PCB_VIA_T: J['vias'].append([t.GetNetname(), ToMM(a.x)-OX, ToMM(a.y)-OY])
        else: J['tracks'].append([t.GetNetname(), 0 if t.GetLayer() == F else 1, ToMM(a.x)-OX, ToMM(a.y)-OY, ToMM(c.x)-OX, ToMM(c.y)-OY, ToMM(t.GetWidth())])
    json.dump(J, open('fill.json', 'w')); print('saved', len(b.GetPads()), 'pads,', len(J['vias']), 'holes, removed without use:', lone, 'ground areas', [len(f) for f in J['fill']])
main()

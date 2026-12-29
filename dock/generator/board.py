"""Builds the charging strip with KiCad's own Python module. Run with /usr/bin/python3.
board.py place    footprints, outline and thick tracks, and board.json for route.py
board.py finish   adds the tracks of route.json, ground fill and text"""
import sys, os, json, re, subprocess, pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from design import *
O = os.path.abspath('../kicad'); LIB = '/usr/share/kicad/footprints/'; PRETTY = O+'/dock.pretty'; OX, OY = 150, 100
SEXP = pcbnew.PCB_IO_MGR.PluginFind(pcbnew.PCB_IO_MGR.KICAD_SEXP)
P = lambda x, y: VECTOR2I(FromMM(OX+x), FromMM(OY+y)); F, B = pcbnew.F_Cu, pcbnew.B_Cu
SRC = {'R_0603': 'Resistor_SMD:R_0603_1608Metric', 'R_1206': 'Resistor_SMD:R_1206_3216Metric', 'C_0603': 'Capacitor_SMD:C_0603_1608Metric', 'C_0805': 'Capacitor_SMD:C_0805_2012Metric',
       'LED_RG_3MM': 'LED_THT:LED_D3.0mm-3', 'SOIC-14': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', 'F_1206': 'Fuse:Fuse_1206_3216Metric',
       'USB_C_6P': 'Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal'}
def library():
    os.makedirs(PRETTY, exist_ok=True)
    for n, s in SRC.items():
        l, m = s.split(':'); fp = pcbnew.FootprintLoad(LIB+l+'.pretty', m); fp.SetFPID(pcbnew.LIB_ID('dock', n)); fp.SetValue(n)
        for t in list(fp.Models()): pass
        fp.Models().clear()
        if n == 'USB_C_6P':  # land pattern of the SHOU HAN TYPE-C 6P data sheet: slots 0.6 x 1.4, tabs in the same place
            fp.SetLibDescription('USB-C power socket, 6 pins, SHOU HAN TYPE-C 6P (LCSC C456012)')
            for p in fp.Pads():
                if p.GetNumber() == 'S1': p.SetDrillSize(VECTOR2I(FromMM(.6), FromMM(1.4))); p.SetSize(VECTOR2I(FromMM(1.1), FromMM(1.9)))
        if n == 'LED_RG_3MM':  # numbers of the XINGLIGHT data sheet: 1 green, 2 red (flat side), 3 shared plus. The outline hangs over the edge, so it is not printed
            fp.SetLibDescription('Red/green 3 mm LED with shared plus side, XL-B324SURUGW (LCSC C2895554)')
            for g in [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS]: fp.Delete(g)
            for p, m in zip(sorted(fp.Pads(), key=lambda p: p.GetPosition().x), '231'): p.SetNumber(m); p.SetDrillSize(VECTOR2I(FromMM(1), FromMM(1))); p.SetSize(VECTOR2I(FromMM(1.7), FromMM(1.7)))
        SEXP.FootprintSave(PRETTY, fp)
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID('dock', 'POGO')); fp.SetReference('REF**'); fp.SetValue('POGO'); fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    fp.SetLibDescription('Spring pin with a 2 mm flat base (YTC1P-2010-01). The hole lets a soldering iron heat it from below')
    p = pcbnew.PAD(fp); p.SetNumber('1'); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(VECTOR2I(FromMM(2.4), FromMM(2.4))); p.SetDrillSize(VECTOR2I(FromMM(.8), FromMM(.8)))
    ls = pcbnew.PAD.PTHMask(); ls.AddLayer(pcbnew.F_Paste); p.SetLayerSet(ls); fp.Add(p)
    for layer, r, w in ((pcbnew.F_CrtYd, 1.45, .05), (pcbnew.F_Fab, 1.0, .1)):
        c = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE); c.SetLayer(layer); c.SetCenter(VECTOR2I(0, 0)); c.SetEnd(VECTOR2I(FromMM(r), 0)); c.SetWidth(FromMM(w)); fp.Add(c)
    SEXP.FootprintSave(PRETTY, fp)
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID('dock', 'WIRE')); fp.SetReference('REF**'); fp.SetValue('WIRE'); fp.SetAttributes(pcbnew.FP_THROUGH_HOLE); fp.SetLibDescription('Hole and pad for a 0.5 mm2 wire')
    p = pcbnew.PAD(fp); p.SetNumber('1'); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetShape(pcbnew.PAD_SHAPE_RECTANGLE); p.SetSize(VECTOR2I(FromMM(2.6), FromMM(2))); p.SetDrillSize(VECTOR2I(FromMM(1.1), FromMM(1.1))); p.SetLayerSet(pcbnew.PAD.PTHMask()); fp.Add(p)
    for layer, w, h, t in ((pcbnew.F_CrtYd, 1.4, 1.1, .05), (pcbnew.F_Fab, 1.3, 1, .1)):
        c = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT); c.SetLayer(layer); c.SetStart(VECTOR2I(FromMM(-w), FromMM(-h))); c.SetEnd(VECTOR2I(FromMM(w), FromMM(h))); c.SetWidth(FromMM(t)); fp.Add(c)
    SEXP.FootprintSave(PRETTY, fp)
def netlist():
    n = '/tmp/dock_%d.net' % os.getpid(); subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', n, O+'/dock.kicad_sch'], check=True, capture_output=True)
    t = open(n).read(); os.remove(n); out = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)', t, re.S):
        for r, p in re.findall(r'\(ref "(\w+)"\) \(pin "(\w+)"\)', m[2]): out[r, p] = m[1]
    ids = dict(re.findall(r'\(comp \(ref "(\w+)"\).*?\(tstamps "([^"]+)"\)', t, re.S)); return out, ids
class Maker:
    def __init__(s):
        s.b = pcbnew.NewBoard(O+'/dock.kicad_pcb'); s.nets = {}
        s.b.GetDesignSettings().SetAuxOrigin(P(0, 0))
        tb = s.b.GetTitleBlock(); tb.SetTitle('Tealight charging dock, strip for 3 candles'); tb.SetDate('2026-12-29'); tb.SetRevision('1.0')
    def net(s, n):
        if n not in s.nets: i = pcbnew.NETINFO_ITEM(s.b, n); s.b.Add(i); s.nets[n] = i
        return s.nets[n]
    def track(s, n, layer, w, *pts):
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(s.b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(FromMM(w)); t.SetLayer(layer); t.SetNet(s.net(n)); s.b.Add(t)
    def via(s, n, *pts, d=.6, h=.3):
        for x, y in pts: v = pcbnew.PCB_VIA(s.b); v.SetPosition(P(x, y)); [v.SetWidth(k, FromMM(d)) for k in (F, B)]; v.SetDrill(FromMM(h)); v.SetNet(s.net(n)); s.b.Add(v)
    def zone(s, n, layer, pts, prio=0, clear=.2, solid=False):
        z = pcbnew.ZONE(s.b); z.SetLayer(layer); z.SetNet(s.net(n)); o = z.Outline(); o.NewOutline()
        for x, y in pts: o.Append(P(x, y))
        z.SetAssignedPriority(prio); z.SetLocalClearance(FromMM(clear)); z.SetMinThickness(FromMM(.2)); z.SetThermalReliefGap(FromMM(.25)); z.SetThermalReliefSpokeWidth(FromMM(.6)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); s.b.Add(z); return z
    def text(s, t, x, y, layer, z=.9, a=0):
        g = pcbnew.PCB_TEXT(s.b); g.SetText(t); g.SetPosition(P(x, y)); g.SetLayer(layer); g.SetTextSize(VECTOR2I(FromMM(z), FromMM(z))); g.SetTextThickness(FromMM(z*.16)); g.SetTextAngleDegrees(a); g.SetMirrored(layer == pcbnew.B_SilkS); s.b.Add(g)
    def place(s):
        con, ids = netlist()
        for r, (x, y, a, side) in POS.items():
            v, n = PARTS[r][:2]; fp = pcbnew.FootprintLoad(PRETTY, n); fp.SetFPID(pcbnew.LIB_ID('dock', n)); fp.SetReference(r); fp.SetValue(v); s.b.Add(fp); fp.SetPosition(P(x, y))
            if side == 'B': fp.Flip(P(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(a); fp.SetPath(pcbnew.KIID_PATH('/'+ids[r])); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
            for p in fp.Pads():
                p.SetNet(s.net(con[r, p.GetNumber()]))
                if p.GetNumber() == 'S1': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            fp.SetExcludedFromBOM(not PARTS[r][2])
        for x, y, r in HOLES:
            e = pcbnew.PCB_SHAPE(s.b, pcbnew.SHAPE_T_CIRCLE); e.SetCenter(P(x, y)); e.SetEnd(P(x+r, y)); e.SetLayer(pcbnew.Edge_Cuts); e.SetWidth(FromMM(.1)); s.b.Add(e)
        for a, c in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0))):
            e = pcbnew.PCB_SHAPE(s.b, pcbnew.SHAPE_T_SEGMENT); e.SetStart(P(*a)); e.SetEnd(P(*c)); e.SetLayer(pcbnew.Edge_Cuts); e.SetWidth(FromMM(.1)); s.b.Add(e)
    def power(s):
        # VBUS: a wide area on top from the USB socket to the wire pads, around the hole for the magnet
        s.zone('VBUS', F, [(-8.8, 24), (18.4, 24), (18.4, 29.2), (15.6, 29.2), (15.6, 50), (3.6, 50), (3.6, 53.2), (-3.6, 53.2), (-3.6, 50), (-5.8, 50), (-5.8, 29.2), (-8.8, 29.2)], 5, .25, True)
        for q in (-1, 1): s.track('VBUS', B, .6, (q*1.52, 52.9), (q*1.52, 51.6), (q*3.1, 51.6)); s.via('VBUS', (q*1.52, 51.6), (q*2.3, 51.6), (q*3.1, 51.6))
        s.track('VBUS', B, 1.2, (-.1, 21.3), (-.1, 25.2), (1.5, 25.2)); s.via('VBUS', (-.1, 25.2), (.7, 25.2), (1.5, 25.2)); s.track('VBUS', B, .5, (6.9, 49.45), (8.4, 48.9)); s.via('VBUS', (8.4, 48.9))
        # 5 V behind the fuse: along the left edge, around the wire pads
        s.track('5V', B, 1, (-7.5, -35.9), (-7.5, 15.4), (-4.6, 18.3), (-4.6, 30), (-7.5, 32.9), (-7.5, 45.1)); s.track('5V', B, 1.2, (-2.9, 21.3), (-4.6, 21.3))
        # charge currents from the pins to the measuring resistors
        s.track('S1', B, .8, (7.5, -35.9), (6.8, -35.2), (6.8, -19.8))
        s.track('S2', B, .8, (7.5, 4.6), (13.5, -1.4), (13.5, -20), (12.7, -20.8), (11.8, -20.8), (11.8, -19.8))
        s.track('S3', B, .8, (7.5, 45.1), (14.8, 37.8), (14.8, -20.8), (13.4, -22.2), (9.8, -22.2), (9.3, -21.7), (9.3, -19.8))
        s.track('GND', B, 1, (4.6, -16.8), (11.8, -16.8))
    def dump(s):
        L = lambda i: [l for l, k in ((0, F), (1, B)) if i.IsOnLayer(k)]; o = {'pads': [], 'tracks': [], 'vias': [], 'zones': []}
        for p in s.b.GetPads():
            q = p.GetPosition(); z = p.GetSize(); a = p.GetOrientationDegrees() % 180; w, h = (z.x, z.y) if abs(a-90) > 45 else (z.y, z.x)
            o['pads'].append([p.GetParentFootprint().GetReference(), p.GetNumber(), p.GetNetname(), ToMM(q.x)-OX, ToMM(q.y)-OY, ToMM(w), ToMM(h), L(p), p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE])
        for t in s.b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T: o['vias'].append([t.GetNetname(), ToMM(t.GetPosition().x)-OX, ToMM(t.GetPosition().y)-OY])
            else: o['tracks'].append([t.GetNetname(), 0 if t.GetLayer() == F else 1, *[ToMM(v)-d for v, d in ((t.GetStart().x, OX), (t.GetStart().y, OY), (t.GetEnd().x, OX), (t.GetEnd().y, OY))], ToMM(t.GetWidth())])
        for z in s.b.Zones():
            g = z.Outline().Outline(0); o['zones'].append([z.GetNetname(), 0 if z.GetLayer() == F else 1, [[ToMM(g.CPoint(i).x)-OX, ToMM(g.CPoint(i).y)-OY] for i in range(g.PointCount())]])
        json.dump(o, open('board.json', 'w'))
if __name__ == '__main__':
    library(); m = Maker(); m.place(); m.power(); m.dump()
    if sys.argv[1] == 'finish':
        rt = json.load(open('route.json'))
        for n, l, x, y, X, Y_, w in rt['tracks']: m.track(n, [F, B][l], w, (x, y), (X, Y_))
        for n, x, y in rt['vias']: m.via(n, (x, y))
        e = .4; r = [(X0+e, Y0+e), (X1-e, Y0+e), (X1-e, Y1-e), (X0+e, Y1-e)]; m.zone('GND', F, r); m.zone('GND', B, r)
        from labels import LABELS
        for t in LABELS: m.text(*t[:3], pcbnew.F_SilkS if t[3] == 'F' else pcbnew.B_SilkS, *t[4:])
        fill = lambda: (m.b.BuildConnectivity(), pcbnew.ZONE_FILLER(m.b).Fill(m.b.Zones())); fill(); lone = 0
        for v in [t for t in m.b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND']:  # a ground hole must reach the ground on both sides
            if not all(any(z.GetNetname() == 'GND' and z.IsOnLayer(l) and z.HitTestFilledArea(l, v.GetPosition(), 0) for z in m.b.Zones()) for l in (F, B)): m.b.Delete(v); lone += 1
        fill(); print('ground holes without use, removed:', lone)
    pcbnew.SaveBoard(O+'/dock.kicad_pcb', m.b); print('saved', len(m.b.GetPads()), 'pads')

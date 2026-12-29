"""Pictures of the dock and the candle from the STL files of export.sh. usage: render.py <folder with STL files> <picture> ...  (needs vtk)"""
import sys, os, re, vtk
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
D = sys.argv[1]+'/'; P = 40.5; H = 15.3
C = dict(tray=(.93, .92, .88), base=(.55, .57, .6), board=(.05, .33, .2), part=(.18, .18, .2), gold=(.9, .7, .25), steel=(.75, .76, .78), shell=(.96, .95, .92), flame=(1, .62, .18), red=(1, .12, .08), green=(.15, .95, .3), cell=(.55, .66, .8), wire=(.85, .15, .12), black=(.1, .1, .1))
def done(f): f.Update(); return f.GetOutput()
def box(x, y, z, l, w, h): c = vtk.vtkCubeSource(); c.SetBounds(x-l/2, x+l/2, y-w/2, y+w/2, z, z+h); return done(c)
def cyl(x, y, z, d, h, axis='z'):
    c = vtk.vtkCylinderSource(); c.SetRadius(d/2); c.SetHeight(h); c.SetResolution(48); t = vtk.vtkTransform(); t.Translate(x, y, z)
    if axis == 'z': t.Translate(0, 0, h/2); t.RotateX(90)
    else: t.Translate(h/2, 0, 0); t.RotateZ(90)
    f = vtk.vtkTransformFilter(); f.SetInputConnection(c.GetOutputPort()); f.SetTransform(t); return done(f)
def ball(x, y, z, d): c = vtk.vtkSphereSource(); c.SetCenter(x, y, z); c.SetRadius(d/2); c.SetThetaResolution(32); c.SetPhiResolution(32); return done(c)
def stl(n, x=0, y=0, z=0, turn=False):
    r = vtk.vtkSTLReader(); r.SetFileName(D+n+'.stl'); t = vtk.vtkTransform(); t.Translate(x, y, z)
    if turn: t.Translate(0, 0, H); t.RotateX(180)
    f = vtk.vtkTransformFilter(); f.SetInputConnection(r.GetOutputPort()); f.SetTransform(t); return done(f)
class Scene:
    def __init__(s, bg=(1, 1, 1)): s.r = vtk.vtkRenderer(); s.r.SetBackground(*bg)
    def add(s, port, color, op=1, glow=0, cut=None, smooth=True):
        if cut:  # cut open with a closed cutting face
            pl = vtk.vtkPlaneCollection()
            for o, n in cut: q = vtk.vtkPlane(); q.SetOrigin(*o); q.SetNormal(*n); pl.AddItem(q)
            cl = vtk.vtkCleanPolyData(); cl.SetInputData(port); f = vtk.vtkClipClosedSurface(); f.SetInputConnection(cl.GetOutputPort()); f.SetClippingPlanes(pl); f.SetScalarModeToNone(); port = done(f)
        if smooth:
            cl = vtk.vtkCleanPolyData(); cl.SetInputData(port); n = vtk.vtkPolyDataNormals(); n.SetInputConnection(cl.GetOutputPort()); n.SetFeatureAngle(32); n.SplittingOn(); port = done(n)
        m = vtk.vtkPolyDataMapper(); m.SetInputData(port); m.ScalarVisibilityOff(); a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetColor(*C.get(color, color) if isinstance(color, str) else color); p.SetOpacity(op); p.SetSpecular(.12); p.SetSpecularPower(20); p.SetAmbient(.12+glow); p.SetDiffuse(.9-glow*.7); s.r.AddActor(a)
    def save(s, name, focus, frm, size=(1600, 1000), scale=None, up=(0, 0, 1), angle=22, shadow=True):
        w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetSize(*size); w.SetMultiSamples(8); w.AddRenderer(s.r); s.r.RemoveAllLights()
        for d, i in (((-1, -1.1, 2.2), .72), ((1.6, -.5, 1.0), .32), ((0, .6, 2), .16)):
            l = vtk.vtkLight(); l.SetPosition(*[focus[k]+400*d[k] for k in range(3)]); l.SetFocalPoint(*focus); l.SetIntensity(i); l.SetLightTypeToSceneLight(); s.r.AddLight(l)
        c = s.r.GetActiveCamera(); c.SetFocalPoint(*focus); c.SetPosition(*frm); c.SetViewUp(*up); c.SetViewAngle(angle)
        if scale: c.ParallelProjectionOn(); c.SetParallelScale(scale)
        if shadow: b = vtk.vtkRenderStepsPass(); a = vtk.vtkSSAOPass(); a.SetRadius(9); a.SetKernelSize(96); a.SetDelegatePass(b); a.BlurOn(); a.SetBias(.05); s.r.SetPass(a)
        s.r.ResetCameraClippingRange(); w.Render(); g = vtk.vtkWindowToImageFilter(); g.SetInput(w); g.ReadFrontBufferOff(); g.Update(); o = vtk.vtkPNGWriter(); o.SetFileName(name); o.SetInputConnection(g.GetOutputPort()); o.Write(); print(name)
B = {}
for k, v in re.findall(r'(\w+) = ([^;]+);', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'board.scad')).read()): B[k] = eval(v)
def candle(s, x, y, z=0, flame=True, cut=None):
    s.add(stl('shell', x, y, z, True), 'shell', cut=cut)
    if flame: s.add(stl('flame', x, y, z+H+1.5), 'flame', glow=.45, cut=cut)
    s.add(cyl(x, y, z+H-.5, 1.9, 2.2), 'black', cut=cut)
def electronics(s, colors, col=range(4), cut=None):
    for i in col:
        x = P*i; c = vtk.vtkCubeSource(); c.SetBounds(x+B['pcb_x'][0], x+B['pcb_x'][1], *B['pcb_y'], -3, -1.4)
        s.add(done(c), 'board', cut=cut, smooth=False)
        for px, py, l, w, h in B['pcb_parts']+(B['pcb_usb_parts'] if i == 1 else []): s.add(box(x+px, py, -3-h, l, w, h), 'steel' if l == 9 else 'part', cut=cut, smooth=False)
        for px, py in B['pcb_pins']: [s.add(cyl(x+px, py, -1.4, d, h), 'gold', cut=cut) for d, h in ((2, .5), (1.5, 2), (.9, 2.4))]
        for k, (px, py) in enumerate(B['pcb_leds']):
            q = colors[i][2-k]; [s.add(p, q, glow=.55, cut=cut) for p in (cyl(x+px, py, 2.2, 3.8, 1), cyl(x+px, py, 2.2, 3, 3.7), ball(x+px, py, 5.9, 3))]
            [s.add(box(x+px, py+d, -4.3, .5, .5, 6.4), 'steel', cut=cut, smooth=False) for d in (-2.54, 0, 2.54)]
        for j in range(3): s.add(cyl(x, P*j+1.8, -2.7, 8, 2), 'steel', cut=cut)
        if i < 3: [s.add(cyl(x+17.1, y, -4, 1.8, 15.9, 'x'), c, cut=cut) for y, c in ((14, 'wire'), (19, 'black'))]
R_, G_ = 'red', 'green'; COL = [[R_, R_, G_], [G_, R_, R_], [R_, G_, R_], [G_, R_, R_]]
MID = (1.5*P, P, 0)
def dock(n):
    s = Scene(); s.add(stl('tray', 0, 0, -1.4), 'tray'); s.add(stl('base', 0, 0, -8.4), 'base'); electronics(s, COL)
    for i in range(4):
        for j in range(3):
            if (i, j) not in ((3, 0), (1, 0)): candle(s, P*i, P*j)
    s.save(n, (MID[0]+2, P-6, 2), (MID[0]-120, -330, 270), (1700, 1080))
def inside(n):
    s = Scene(); s.add(stl('base', 0, 0, -8.4), 'base'); electronics(s, COL); s.save(n, (MID[0], P-3, -5), (MID[0]-60, -260, 330), (1700, 1150))
def exploded(n):
    s = Scene(); s.add(stl('tray', 0, 0, 48), 'tray'); s.add(stl('base', 0, 0, -52), 'base'); electronics(s, COL); s.save(n, (MID[0], P-8, -4), (MID[0]-190, -400, 260), (1700, 1350))
def section(n):
    """One candle in its pocket, cut through the middle of the magnet. Spring pins and LED are in front of the cut and stay whole"""
    s = Scene(); y = 1.8; L = -23; R = 24.5; cut = [((0, y, 0), (0, 1, 0)), ((L, 0, 0), (1, 0, 0)), ((R, 0, 0), (-1, 0, 0)), ((0, 21, 0), (0, -1, 0))]
    def add(p, c, glow=.22): s.add(p, c, cut=cut, smooth=False, glow=glow)
    add(stl('tray', 0, 0, -1.4), 'tray'); add(stl('base', 0, 0, -8.4), 'base')
    for x0, x1 in ((B['pcb_x'][0], -4.3), (4.3, B['pcb_x'][1])): add(box((x0+x1)/2, 20, -3, x1-x0, 40, 1.6), 'board')
    add(cyl(0, 1.8, -2.7, 8, 2), 'steel'); add(stl('shell', 0, 0, 0, True), 'shell'); add(stl('flame', 0, 0, H+1.5), 'flame', glow=.45); s.add(cyl(0, 0, H-.5, 1.9, 2.6), 'black')
    add(cyl(0, 0, 1, 36, .8), 'board'); add(cyl(0, 1.8, .1, 9, .9), 'steel'); add(box(0, 0, 3.7, 30, 20, 9), 'cell')
    for px, py in B['pcb_pins']:
        if abs(py) < 10: [s.add(cyl(px, py, z, d, h), 'gold') for z, d, h in ((-1.4, 2, .5), (-1.4, 1.5, 2), (-1.4, .9, 2.4))]
    px, py = min(B['pcb_leds'], key=lambda p: abs(p[1])); [s.add(p, 'red', glow=.55) for p in (cyl(px, py, 2.2, 3.8, 1), cyl(px, py, 2.2, 3, 3.7), ball(px, py, 5.9, 3))]
    s.add(box(px, py, -4.3, .5, .5, 6.4), 'steel', smooth=False)
    W, HH, half = 2300, 1240, 20.; foc = np.array([1.6, 0, 10.4]); cam = foc+(0, -300, 16)
    s.save(n, tuple(foc), tuple(cam), (W, HH), scale=half, shadow=False)
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(n).convert('RGB'); d = ImageDraw.Draw(im); f = ImageFont.truetype('DejaVuSans.ttf', 34); v = (foc-cam)/np.linalg.norm(foc-cam); up = np.cross((1, 0, 0), v)
    for p, side, ty, t in (((-1.5, 1.8, 21), 0, 260, 'flame'), ((-12, 1.8, 9), 0, 560, 'battery'), ((-18.7, 1.8, 6), 0, 700, 'candle shell'), ((-7.5, -4.6, .3), 0, 860, 'spring pin'), ((-8.4, 1.8, -2.2), 0, 960, 'dock board'), ((-20.6, 1.8, -5.5), 0, 1080, 'base'),
                           ((px, py-1, 5), 1, 700, 'red/green LED'), ((14, 1.8, 1.4), 1, 800, 'candle board'), ((4, 1.8, .5), 1, 880, 'steel washer'), ((22.5, 1.8, -.7), 1, 960, 'tray'), ((3, 1.8, -1.7), 1, 1060, 'magnet, 8 x 2 mm')):
        q = np.array(p)-foc; x = W/2+q[0]*HH/2/half; y = HH/2-q@up*HH/2/half; w = d.textlength(t, f); tx = W-385 if side else 385-w
        d.line([(tx-12 if side else tx+w+12, ty+20), (x, y)], fill=(40, 40, 40), width=3); d.ellipse((x-8, y-8, x+8, y+8), fill=(40, 40, 40), outline='white', width=2); d.text((tx, ty), t, fill=(20, 20, 20), font=f)
    im.save(n)
if __name__ == '__main__':
    for a in sys.argv[2:]: globals()[os.path.basename(a).split('.')[0]](a)

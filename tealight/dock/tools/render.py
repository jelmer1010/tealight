"""Pictures of the dock and the candle from the STL files of export.sh. usage: render.py <folder with STL files> <picture> ...  (needs vtk)"""
import sys, os, re, vtk
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
D = sys.argv[1]+'/'; P = 40.5; H = 15.3; W0 = 3.; SKIN = 1.6; DEEP = 8.4; LEAN = .963
C = dict(tray=(.93, .92, .88), base=(.55, .57, .6), board=(.05, .33, .2), part=(.18, .18, .2), gold=(.9, .7, .25), steel=(.75, .76, .78), shell=(.96, .95, .92), flame=(1, .62, .18), red=(1, .12, .08), green=(.15, .95, .3), cell=(.55, .66, .8), wire=(.85, .15, .12), black=(.1, .1, .1))
def done(f): f.Update(); return f.GetOutput()
def box(x, y, z, l, w, h): c = vtk.vtkCubeSource(); c.SetBounds(x-l/2, x+l/2, y-w/2, y+w/2, z, z+h); return done(c)
def cyl(x, y, z, d, h, axis='z'):
    c = vtk.vtkCylinderSource(); c.SetRadius(d/2); c.SetHeight(h); c.SetResolution(48); t = vtk.vtkTransform(); t.Translate(x, y, z)
    if axis == 'z': t.Translate(0, 0, h/2); t.RotateX(90)
    else: t.Translate(h/2, 0, 0); t.RotateZ(90)
    f = vtk.vtkTransformFilter(); f.SetInputConnection(c.GetOutputPort()); f.SetTransform(t); return done(f)
def ball(x, y, z, d): c = vtk.vtkSphereSource(); c.SetCenter(x, y, z); c.SetRadius(d/2); c.SetThetaResolution(32); c.SetPhiResolution(32); return done(c)
def stl(n, x=0, y=0, z=0, turn=False, lean=False):
    r = vtk.vtkSTLReader(); r.SetFileName(D+n+'.stl'); t = vtk.vtkTransform(); t.Translate(x, y, z)
    if lean: t.Translate(0, 19.2, 0); t.RotateX(-LEAN); t.Translate(0, -19.2, 0)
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
def candle(s, x, y, z=0):
    s.add(stl('shell', x, y, z, True), 'shell'); s.add(stl('flame', x, y, z+H+W0), 'flame', glow=.45); s.add(cyl(x, y, z+H-.5, 1.9, W0+.7), 'black')
R_, G_ = 'red', 'green'; COL = [[R_, R_, G_], [G_, R_, R_], [R_, G_, R_], [G_, R_, R_]]
def electronics(s, n=4, x0=0, y0=0):
    zb = -SKIN-1.6
    for i in range(n):
        x = x0+P*i; c = vtk.vtkCubeSource(); c.SetBounds(x+B['pcb_x'][0], x+B['pcb_x'][1], y0+B['pcb_y'][0], y0+B['pcb_y'][1], zb, -SKIN); s.add(done(c), 'board', smooth=False)
        for px, py, l, w, h in B['pcb_parts']+(B['pcb_usb_parts'] if i == (n-1)//2 else []): s.add(box(x+px, y0+py, zb-h, l, w, h), 'steel' if l == 9 else 'part', smooth=False)
        for px, py in B['pcb_pins']: [s.add(cyl(x+px, y0+py, -SKIN, d, h), 'gold') for d, h in ((2, .5), (1.5, 2), (.9, 3))]
        for k, (px, py) in enumerate(B['pcb_leds']):
            q = COL[i][2-k]; [s.add(p, q, glow=.55) for p in (cyl(x+px, y0+py, 2.2, 3.8, 1), cyl(x+px, y0+py, 2.2, 3, 3.7), ball(x+px, y0+py, 5.9, 3))]
            [s.add(box(x+px, y0+py+d, -4.3, .5, .5, 6.4), 'steel', smooth=False) for d in (-2.54, 0, 2.54)]
        if i < n-1: [s.add(cyl(x+17.1, y0+y, -SKIN-2.6, 1.8, 15.9, 'x'), c) for y, c in ((14, 'wire'), (19, 'black'))]
def whole(s, n, empty=(), x0=0, y0=0):
    s.add(stl(f'tray_{3*n}', x0, y0, -SKIN), 'tray'); s.add(stl(f'base_{3*n}', x0, y0, -DEEP), 'base'); electronics(s, n, x0, y0)
    for i in range(n):
        for j in range(3):
            if (i, j) not in empty: candle(s, x0+P*i, y0+P*j)
MID = (1.5*P, P, 0)
def dock(n):
    s = Scene(); whole(s, 4, ((3, 0), (1, 0))); s.save(n, (MID[0]+2, P-3, 6), (MID[0]-120, -330, 270), (1700, 1150))
def sizes(n):
    """The three docks next to each other"""
    s = Scene(); whole(s, 4, ((3, 0), (1, 0))); whole(s, 2, ((0, 0),), 4*P+22); whole(s, 1, ((0, 1),), 6*P+44)
    s.save(n, (3.6*P+10, P-6, 4), (3.6*P-60, -480, 390), (2300, 1050), angle=25)
def inside(n):
    s = Scene(); s.add(stl('base_12', 0, 0, -DEEP), 'base'); electronics(s); s.save(n, (MID[0], P-3, -5), (MID[0]-60, -260, 330), (1700, 1150))
def section(n):
    """One candle in its pocket, cut through the middle. Spring pins and LED are in front of the cut and stay whole"""
    s = Scene(); L = -23; R = 24.5; cut = [((0, 0, 0), (0, 1, 0)), ((L, 0, 0), (1, 0, 0)), ((R, 0, 0), (-1, 0, 0)), ((0, 21, 0), (0, -1, 0))]; up = .32  # the pins lift the candle a little
    def add(p, c, glow=.22): s.add(p, c, cut=cut, smooth=False, glow=glow)
    add(stl('tray_12', 0, 0, -SKIN), 'tray'); add(stl('base_12', 0, 0, -DEEP), 'base'); x0, x1 = B['pcb_x']; add(box((x0+x1)/2, 20, -SKIN-1.6, x1-x0, 60, 1.6), 'board')
    add(stl('shell', 0, 0, up, True), 'shell'); add(stl('flame', 0, 0, H+W0+up), 'flame', glow=.45); s.add(cyl(0, 0, H-.5+up, 1.9, W0+1.7), 'black'); s.add(box(0, 0, H+W0+1.2+up, 3.5, 2.8, .8), (1, .95, .6), glow=.5, smooth=False)
    add(cyl(0, 0, 1+up, 36, .8), 'board'); add(box(0, 0, 3.7+up, 30, 20, 9), 'cell')
    for px, py in B['pcb_pins']:
        if abs(py) < 10: [s.add(cyl(px, py, -SKIN, d, h), 'gold', glow=.15) for d, h in ((2, .5), (1.5, 2), (.9, 3))]
    px, py = min(B['pcb_leds'], key=lambda p: abs(p[1])); [s.add(p, 'red', glow=.55) for p in (cyl(px, py, 2.2, 3.8, 1), cyl(px, py, 2.2, 3, 3.7), ball(px, py, 5.9, 3))]
    s.add(box(px, py, -4.3, .5, .5, 6.4), 'steel', smooth=False)
    W, HH, half = 2300, 1640, 27.; foc = np.array([1.6, 0, 17.4]); cam = foc+(0, -300, 16)
    s.save(n, tuple(foc), tuple(cam), (W, HH), scale=half, shadow=False)
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(n).convert('RGB'); d = ImageDraw.Draw(im); f = ImageFont.truetype('DejaVuSans.ttf', 34); v = (foc-cam)/np.linalg.norm(foc-cam); up_ = np.cross((1, 0, 0), v)
    for p, side, ty, t in (((-2.6, 0, 30), 0, 380, 'flame, hollow above the LED'), ((-1.6, 0, H+W0+1.9), 0, 600, 'candle LED'), ((-12, 0, 9), 0, 860, 'battery'), ((-18.7, 0, 6), 0, 1000, 'candle shell'), ((-7.5, -4.6, .3), 0, 1160, 'spring pin'), ((-8.4, 0, -2.4), 0, 1260, 'dock board'), ((-20.6, 0, -5.5), 0, 1380, 'base'),
                           ((px, py-1, 5), 1, 1000, 'red/green LED'), ((14, 0, 1.7), 1, 1100, 'candle board'), ((22.5, 0, -.8), 1, 1200, 'tray')):
        q = np.array(p)-foc; x = W/2+q[0]*HH/2/half; y = HH/2-q@up_*HH/2/half; w = d.textlength(t, f); tx = W-385 if side else 385-w
        if tx < 10: tx = 10
        d.line([(tx-12 if side else tx+w+12, ty+20), (x, y)], fill=(40, 40, 40), width=3); d.ellipse((x-8, y-8, x+8, y+8), fill=(40, 40, 40), outline='white', width=2); d.text((tx, ty), t, fill=(20, 20, 20), font=f)
    im.save(n)
if __name__ == '__main__':
    for a in sys.argv[2:]: globals()[os.path.basename(a).split('.')[0]](a)

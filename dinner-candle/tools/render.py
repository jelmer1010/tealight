"""Pictures of the dinner candle and its dock from the STL files of export.sh. usage: render.py <folder with STL files> <picture> ...  (needs vtk)"""
import sys, os, re, importlib.util, numpy as np, vtk
HERE = os.path.dirname(os.path.abspath(__file__)); q = importlib.util.spec_from_file_location('dockrender', HERE+'/../../tealight/dock/tools/render.py'); R = importlib.util.module_from_spec(q); q.loader.exec_module(R)
D = sys.argv[1]+'/'; box, cyl, ball = R.box, R.cyl, R.ball; SKIN, DEEP, P = 1.6, 8.4, 28; R.C.update(shell=(1., .96, .86), seat=(.62, .64, .68), foam=(.85, .6, .65))
B = {k: eval(v) for f in ('housing', 'dock') for k, v in re.findall(r'(\w+) = ([^;]+);', open(f'{HERE}/../{f}/board.scad').read())}
class Scene(R.Scene):
    def save(s, name, focus, frm, size, up=(0, 0, 1), angle=22, scale=None, shadow=True):
        w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetSize(*size); w.SetMultiSamples(8); w.AddRenderer(s.r); s.r.RemoveAllLights(); v = np.subtract(frm, focus); v = v/np.linalg.norm(v); side = np.cross(up, v)
        for d, i in ((v+.9*np.array(up)-.9*side, .8), (v+1.2*side, .5), (v, .3), (np.array(up)*1., .2)):  # tall white candles need light from the front
            l = vtk.vtkLight(); l.SetPosition(*(np.array(focus)+900*d)); l.SetFocalPoint(*focus); l.SetIntensity(i); l.SetLightTypeToSceneLight(); s.r.AddLight(l)
        c = s.r.GetActiveCamera(); c.SetFocalPoint(*focus); c.SetPosition(*frm); c.SetViewUp(*up); c.SetViewAngle(angle)
        if scale: c.ParallelProjectionOn(); c.SetParallelScale(scale)
        if shadow: b = vtk.vtkRenderStepsPass(); a = vtk.vtkSSAOPass(); a.SetRadius(12); a.SetKernelSize(128); a.SetDelegatePass(b); a.BlurOn(); a.SetBias(.6); s.r.SetPass(a)
        s.r.ResetCameraClippingRange(); w.Render(); g = vtk.vtkWindowToImageFilter(); g.SetInput(w); g.ReadFrontBufferOff(); g.Update(); o = vtk.vtkPNGWriter(); o.SetFileName(name); o.SetInputConnection(g.GetOutputPort()); o.Write(); print(name)
def sizes(n): return dict((k, float(v)) for k, v in re.findall(r'\["(\w+)", ([-\d.]+)\]', open(D+n+'.txt').read()))
def stl(n, x=0, y=0, z=0, first=0, rx=0):
    """a part: first moved up, then turned around x, then put in its place"""
    r = vtk.vtkSTLReader(); r.SetFileName(D+n+'.stl'); t = vtk.vtkTransform(); t.Translate(x, y, z); t.RotateX(rx); t.Translate(0, 0, first)
    f = vtk.vtkTransformFilter(); f.SetInputConnection(r.GetOutputPort()); f.SetTransform(t); return R.done(f)
def candle(s, look, x=0, y=0, z=0):
    q = sizes('shell_'+look); H = q['candle_h']; s.add(stl('foot', x, y, z), 'shell'); s.add(stl('shell_'+look, x, y, z+q['z_shell']), 'shell'); s.add(stl('wick_ring', x, y, z+q['z_pool']+1.4, 0, 180), 'shell')
    s.add(cyl(x, y, z+H-1, 1.9, 5), 'black'); s.add(stl('flame', x, y, z+H+3), 'flame', glow=.45)
def holder(s, x, y=0):  # a simple candlestick, not part of the project
    p = vtk.vtkPoints(); c = vtk.vtkCellArray(); prof = [(0, -46), (33, -46), (34, -44), (20, -41), (7, -36), (5, -26), (6, -14), (13, -5), (14.5, 17.5), (13.6, 18), (11.2, 18), (11.2, 0), (0, 0)]
    c.InsertNextCell(len(prof)); [c.InsertCellPoint(p.InsertNextPoint(r, 0, z)) for r, z in prof]; d = vtk.vtkPolyData(); d.SetPoints(p); d.SetLines(c)
    f = vtk.vtkRotationalExtrusionFilter(); f.SetInputData(d); f.SetResolution(96); t = vtk.vtkTransform(); t.Translate(x, y, 0); g = vtk.vtkTransformFilter(); g.SetInputConnection(f.GetOutputPort()); g.SetTransform(t); s.add(R.done(g), (.42, .36, .3))
def looks(n):
    s = Scene()
    for i, l in enumerate(('straight', 'taper', 'twist')): holder(s, 82*i); candle(s, l, 82*i)
    s.save(n, (82, 0, 92), (40, -880, 235), (1700, 1700), angle=22)
RED, GREEN = 'red', 'green'
def electronics(s):
    zb = -SKIN-1.6; c = vtk.vtkCubeSource(); c.SetBounds(*B['pcb_x'], *B['pcb_y'], zb, -SKIN); s.add(R.done(c), 'board', smooth=False)
    for x, y, l, w, h in B['pcb_parts']: s.add(box(x, y, zb-h, l, w, h), 'steel' if l > 8.8 else 'part', smooth=False)
    for x, y in B['pcb_pins']: [s.add(cyl(x, y, -SKIN, d, h), 'gold') for d, h in ((2, .5), (1.5, 2), (.9, 3))]
    for i, (x, y) in enumerate(B['pcb_leds']):
        q = GREEN if i in (0, 5, 7, 8, 11) else RED; [s.add(p, q, glow=.55) for p in (cyl(x, y, 15.2, 3.8, 1), cyl(x, y, 15.2, 3, 3.7), ball(x, y, 18.9, 3))]; [s.add(box(x, y+d, -4, .5, .5, 18.8), 'steel', smooth=False) for d in (-2.54, 0, 2.54)]
def dock(n):
    s = Scene(); s.add(stl('tray', 0, 0, -SKIN), 'tray'); s.add(stl('base', 0, 0, -DEEP), 'base'); electronics(s); L = ('twist', 'straight', 'taper')
    for i in range(4):
        for j in range(3):
            if (i, j) not in ((3, 0), (1, 0), (2, 0)): candle(s, L[j] if i % 2 else L[(j+1) % 3], P*i, P*j)
    s.save(n, (43, 26, 92), (-190, -600, 480), (1500, 1650), angle=24)
def inside(n):
    s = Scene(); s.add(stl('base', 0, 0, -DEEP), 'base'); electronics(s); s.save(n, (42, 27, 2), (-20, -270, 260), (1700, 1100), angle=23)
def callouts(n, W, HH, half, foc, cam, up, marks, size=34):
    """texts above (row 0) and below (row 1) the picture, with a line to the part"""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(n).convert('RGB'); d = ImageDraw.Draw(im); f = ImageFont.truetype('DejaVuSans.ttf', size); v = np.subtract(foc, cam); v = v/np.linalg.norm(v); right = np.cross(v, up); right /= np.linalg.norm(right); u = np.cross(right, v)
    for p, tx, ty, t in marks:
        q = np.subtract(p, foc); x = W/2+q@right*HH/2/half; y = HH/2-q@u*HH/2/half; lines = t.split('|'); w = max(d.textlength(l, f) for l in lines); x0 = tx-w/2; h = len(lines)*(size+8); assert x0 > 5 and x0+w < W-5, (t, x0, w)
        d.line([(tx, ty+h+8 if ty < y else ty-6), (x, y)], fill=(40, 40, 40), width=3); d.ellipse((x-8, y-8, x+8, y+8), fill=(40, 40, 40), outline='white', width=2)
        for i, l in enumerate(lines): d.text((tx-d.textlength(l, f)/2, ty+i*(size+8)), l, fill=(20, 20, 20), font=f)
    im.save(n)
def section(n, look='twist'):
    """The candle lying on its back, the front half of the shell cut away"""
    R.C['shell'] = (.76, .71, .6)  # darker, to stand out against the white background
    s = Scene(); z = sizes('shell_'+look); H = z['candle_h']; cut = [((0, 0, 0), (0, 1, 0))]
    for p, c in ((stl('foot'), 'shell'), (stl('shell_'+look, 0, 0, z['z_shell']), 'shell'), (stl('seat', 0, 0, z['z_seat']), 'seat'), (stl('flame', 0, 0, H+3), 'flame'), (stl('wick_ring', 0, 0, z['z_pool']+1.4, 0, 180), 'shell'), (cyl(0, 0, z['z_cell']+z['cell_l'], 13, 2), 'foam')): s.add(p, c, cut=cut, smooth=False, glow=.45 if c == 'flame' else .1)
    s.add(stl('cradle', 0, z['cr_flat'], z['cr_bot'], 0, 90), 'seat'); s.add(cyl(0, 0, z['z_cell'], z['cell_d'], z['cell_l']), 'cell'); s.add(stl('contact_board'), 'board')
    top = np.array(vtk_bounds(stl('fit_board')))[5]; s.add(box(0, 0, top-B['bd_l'], B['bd_w'], B['bd_t'], B['bd_l']), 'board', smooth=False)
    for x, y, w, h, t in B['bd_parts']: s.add(box(x, -B['bd_t']/2-t/2, top-y-h/2, w, t, h), 'part' if t < 1.5 else 'gold', smooth=False)
    s.add(stl(f'fit_wires_{int(H)}'), 'wire'); s.add(stl(f'fit_led_{int(H)}'), (1, .95, .6), glow=.5, smooth=False)
    W, HH, half = 2400, 1000, 51.; foc = np.array([0, 0, 118.]); cam = foc+(-60, -400, 0); up = (-1, 0, 0); s.save(n, tuple(foc), tuple(cam), (W, HH), scale=half, up=up, shadow=False)
    callouts(n, W, HH, half, foc, cam, up, [((-8, 0, 1.4), 170, 60, 'contact board|for the dock'), ((-6, 0, 5.3), 480, 60, 'seat, holds|the two screws'), ((-3, -7, 40), 780, 60, 'protected|14500 cell'), ((-6, 0, 63.5), 1040, 60, 'soft foam'), ((-6.4, 1, 100), 1300, 60, 'cradle'), ((-3.5, -1, 148), 1590, 60, 'candle board'), ((-3, -.5, 166), 1840, 60, 'antenna'), ((0, -1.4, H+4.6), 2190, 60, 'candle LED'),
        ((10.4, 0, 12), 240, 890, 'foot'), ((.5, -8, 50), 800, 890, 'wires to the board'), ((10, 0, 110), 1330, 890, 'shell, printed in one piece'), ((2.6, 0, H-.6), 1880, 890, 'wick ring'), ((3.4, 0, H+12), 2210, 890, 'flame')])
def vtk_bounds(p): return p.GetBounds()
if __name__ == '__main__':
    for a in sys.argv[2:]: globals()[os.path.basename(a).split('.')[0]](a)

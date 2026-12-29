"""Writes a KiCad schematic and draws it as a picture. Unit u = 2.54 mm, y points down on the sheet."""
import uuid, math
U = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, 'tealight-dock/' + s))
q = lambda s: '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
f = lambda v: ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) > 5e-5 else '0'
mm = lambda v: f(v*2.54)
def pl(*p, w=.2, fill='none'): return 'pl', p, w, fill
def rc(a, b, c, d, fill='none', w=.2): return 'pl', ((a, b), (c, b), (c, d), (a, d), (a, b)), w, fill
def ci(x, y, r, fill='none'): return 'ci', (x, y, r), .2, fill
# symbol: drawing, pins (number, x, y, angle, length, name), show pin names, power net
V = [('1', 0, 2, 270, 1, '1'), ('2', 0, -2, 90, 1, '2')]; H = [('1', -2, 0, 0, 1, '1'), ('2', 2, 0, 180, 1, '2')]
SY = {
 'R_V': ([rc(-.4, 1, .4, -1)], V, 0, 0), 'R_H': ([rc(-1, .4, 1, -.4)], H, 0, 0),
 'F_H': ([rc(-1, .4, 1, -.4), pl((-1.3, 0), (1.3, 0)), pl((-1.2, -.8), (-.7, -.8), (.9, .8))], H, 0, 0),
 'C_V': ([pl((-.8, .25), (.8, .25), w=.3), pl((-.8, -.25), (.8, -.25), w=.3)], [('1', 0, 2, 270, 1.75, '1'), ('2', 0, -2, 90, 1.75, '2')], 0, 0),
 'LED_V': ([pl((-.7, .6), (.7, .6), (0, -.6), (-.7, .6)), pl((-.7, -.6), (.7, -.6)), pl((1, .5), (1.9, .1)), pl((1, 0), (1.9, -.4)), pl((1.55, .45), (1.9, .1), (1.45, .08)), pl((1.55, -.05), (1.9, -.4), (1.45, -.42))],
           [('2', 0, 2, 270, 1.4, 'A'), ('1', 0, -2, 90, 1.4, 'K')], 0, 0),
 'PAD_L': ([ci(.3, 0, .6, 'background')], [('1', -2, 0, 0, 1.7, '1')], 0, 0), 'PAD_R': ([ci(-.3, 0, .6, 'background')], [('1', 2, 0, 180, 1.7, '1')], 0, 0),
 'GND': ([pl((-.7, -.6), (.7, -.6)), pl((-.4, -.85), (.4, -.85)), pl((-.12, -1.1), (.12, -1.1))], [('1', 0, 0, 270, .6, 'GND')], 0, 'GND'),
 'PWR_FLAG': ([pl((0, .4), (-.5, .8), (0, 1.2), (.5, .8), (0, .4))], [('1', 0, 0, 90, .4, 'pwr')], 0, 'PWR_FLAG'),
}
def power(n): SY[n] = ([pl((-.35, .6), (0, 1), (.35, .6)), pl((0, .6), (0, 1))], [('1', 0, 0, 90, .6, n)], 0, n)
def ic(name, hw, top, bot, L, R):
    p = [(n, -hw-1, -y, 0, 1, t) for n, y, t in L] + [(n, hw+1, -y, 180, 1, t) for n, y, t in R]
    SY[name] = ([rc(-hw, -top, hw, -bot, 'background', .25)], p, 1, 0)
class Sheet:
    def __init__(s, title, date, rev, parts, fpname, fields, comment=''):
        s.E, s.W, s.L, s.T, s.n = [], [], [], [], 0; s.title, s.date, s.rev, s.parts, s.fpname, s.fields, s.comment = title, date, rev, parts, fpname, fields, comment
    def put(s, ref, kind, x, y): s.E.append((ref, kind, x, y))
    def pw(s, net, x, y): s.n += 1; s.E.append((f'#PWR{s.n:02d}', net, x, y))
    def flag(s, net, x, y):
        s.n += 1; s.E.append((f'#FLG{s.n:02d}', 'PWR_FLAG', x, y))
        if net == 'GND': s.w((x, y), (x, y+1)); s.pw(net, x, y+1)
        else: s.w((x, y), (x+2, y)); s.pw(net, x+2, y)
    def w(s, *p): s.W += list(zip(p, p[1:]))
    def label(s, n, x, y, d='n'): s.L.append((n, x, y, d))
    def text(s, t, x, y, z=1.6, bold=False): s.T.append((t, x, y, z, bold))
    def pins(s, e): return [(p[0], e[2]+p[1], e[3]-p[2]) for p in SY[e[1]][1]]
    def finish(s):
        """KiCad joins wires only at their ends: cut them where something connects"""
        r = lambda p: (round(p[0], 3), round(p[1], 3)); out = []
        pts = {r(p) for w in s.W for p in w} | {r(p[1:]) for e in s.E for p in s.pins(e)} | {r(l[1:3]) for l in s.L}
        for a, b in s.W:
            a, b = r(a), r(b)
            on = [p for p in pts if (a[0] == b[0] == p[0] and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])) or (a[1] == b[1] == p[1] and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]))]
            on.sort(key=lambda p: math.dist(a, p)); out += list(zip(on, on[1:]))
        s.W = out; ends = {}
        for p in [p for w in s.W for p in w] + [r(p[1:]) for e in s.E for p in s.pins(e)]: ends[p] = ends.get(p, 0)+1
        s.J = [p for p, c in ends.items() if c >= 3]; s.open = [r(p[1:]) for e in s.E for p in s.pins(e) if ends[r(p[1:])] == 1 and r(p[1:]) not in {r(l[1:3]) for l in s.L}]
    def props(s, e):
        ref, kd, x, y = e; pwr = SY[kd][3]
        if pwr: return [('Reference', ref, x, y, 1, ''), ('Value', kd, x, y+1.9 if kd == 'GND' else y-1.6, kd == 'PWR_FLAG', '')]
        v = s.parts[ref][0]
        if SY[kd][2]: t = min(-c[1] for g in SY[kd][0] for c in g[1]); return [('Reference', ref, x, y+t-1.5, 0, ''), ('Value', v, x, y+t-.6, 0, '')]
        if kd.endswith('_H'): return [('Reference', ref, x, y-1.5, 0, ''), ('Value', v, x, y+1.4, 0, '')]
        if kd == 'PAD_R': return [('Reference', ref, x-1.4, y-.45, 0, 'right'), ('Value', v, x-1.4, y+.5, 0, 'right')]
        if kd == 'PAD_L': return [('Reference', ref, x+1.4, y-.45, 0, 'left'), ('Value', v, x+1.4, y+.5, 0, 'left')]
        o = 2.3 if kd[:3] == 'LED' else 1.1; return [('Reference', ref, x+o, y-.45, 0, 'left'), ('Value', v, x+o, y+.5, 0, 'left')]
    def write(s, path, project):
        s.finish(); root = U('root'); eff = lambda z, j='', h=0: f'(effects (font (size {z} {z})){" (justify "+j+")" if j else ""}{" (hide yes)" if h else ""})'
        def gfx(g):
            o = []
            for kd, p, w, fi in g:
                t = f'(stroke (width {w}) (type default)) (fill (type {fi}))'
                o.append('(polyline (pts ' + ' '.join(f'(xy {mm(x)} {mm(y)})' for x, y in p) + f') {t})' if kd == 'pl' else f'(circle (center {mm(p[0])} {mm(p[1])}) (radius {mm(p[2])}) {t})')
            return ' '.join(o)
        def sym(n, pre):
            g, pn, show, pwr = SY[n]; tp = 'power_out' if n == 'PWR_FLAG' else 'power_in' if pwr else 'passive'
            pr = ''.join(f'(property {q(a)} {q(v)} (at 0 0 0) {eff(1.27, "", h)}) ' for a, v, h in (('Reference', '#PWR' if pwr else 'U', pwr), ('Value', n, 0), ('Footprint', '', 1), ('Datasheet', '', 1), ('Description', '', 1)))
            return f'(symbol {q(pre+n)} {"(power) " if pwr else ""}{"" if show else "(pin_numbers hide) "}(pin_names (offset 0.7){"" if show else " hide"}) (exclude_from_sim no) (in_bom {"no" if pwr else "yes"}) (on_board yes) {pr}(symbol {q(n+"_0_1")} {gfx(g)}) (symbol {q(n+"_1_1")} ' + ' '.join(
                f'(pin {tp} line (at {mm(x)} {mm(y)} {a}) (length {mm(l)}) (name {q(t)} {eff(1.27)}) (number {q(m)} {eff(1.1)}))' for m, x, y, a, l, t in pn) + '))'
        head = '(version 20231120) (generator "tealight_gen") (generator_version "8.0")'; used = sorted({e[1] for e in s.E})
        open(path+'.kicad_sym', 'w').write(f'(kicad_symbol_lib {head}\n' + '\n'.join(sym(n, '') for n in used) + '\n)\n')
        o = [f'(kicad_sch {head} (uuid {q(root)}) (paper "A4")', f'(title_block (title {q(s.title)}) (date {q(s.date)}) (rev {q(s.rev)}) (comment 1 {q(s.comment)}))', '(lib_symbols ' + '\n'.join(sym(n, project+':') for n in used) + ')']
        for e in s.E:
            ref, kd, x, y = e; pwr = SY[kd][3]; pr = s.props(e)
            if not pwr: pr += [('Footprint', s.fpname(ref), x, y, 1, ''), ('Datasheet', '', x, y, 1, ''), ('Description', s.fields(ref)['Description'], x, y, 1, '')] + [(k, v, x, y, 1, '') for k, v in s.fields(ref).items() if k != 'Description']
            o.append(f'(symbol (lib_id {q(project+":"+kd)}) (at {mm(x)} {mm(y)} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if pwr or not s.parts[ref][2] else "yes"}) (on_board yes) (dnp no) (uuid {q(U("s"+ref))}) ' +
                     ' '.join(f'(property {q(a)} {q(c)} (at {mm(X)} {mm(Y)} 0) {eff(1.27, j, h)})' for a, c, X, Y, h, j in pr) + ' ' + ' '.join(f'(pin {q(m[0])} (uuid {q(U("p"+ref+m[0]))}))' for m in SY[kd][1]) +
                     f' (instances (project {q(project)} (path "/{root}" (reference {q(ref)}) (unit 1)))))')
        o += [f'(no_connect (at {mm(x)} {mm(y)}) (uuid {q(U(f"nc{x}{y}"))}))' for x, y in s.open]
        o += [f'(wire (pts (xy {mm(a[0])} {mm(a[1])}) (xy {mm(b[0])} {mm(b[1])})) (stroke (width 0) (type default)) (uuid {q(U(f"w{i}"))}))' for i, (a, b) in enumerate(s.W)]
        o += [f'(junction (at {mm(x)} {mm(y)}) (diameter 0) (color 0 0 0 0) (uuid {q(U(f"j{x}{y}"))}))' for x, y in s.J]
        for i, (n, x, y, d) in enumerate(s.L):
            o.append(f'(label {q(n)} (at {mm(x)} {mm(y)} 0) (fields_autoplaced yes) {eff(1.27, "left bottom")} (uuid {q(U(f"l{i}"))}))' if d == 'n' else
                     f'(global_label {q(n)} (shape bidirectional) (at {mm(x)} {mm(y)} {0 if d == "r" else 180}) (fields_autoplaced yes) {eff(1.27, "left" if d == "r" else "right")} (uuid {q(U(f"l{i}"))}))')
        o += [f'(text {q(t)} (exclude_from_sim no) (at {mm(x)} {mm(y)} 0) (effects (font (size {z} {z}){" (bold yes)" if b else ""}) (justify left top)) (uuid {q(U(f"t{i}"))}))' for i, (t, x, y, z, b) in enumerate(s.T)]
        open(path+'.kicad_sch', 'w').write('\n'.join(o) + '\n(sheet_instances (path "/" (page "1")))\n)\n')

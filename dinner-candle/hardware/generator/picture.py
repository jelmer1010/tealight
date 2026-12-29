"""Realistic pictures of the board, in the style of the tealight's. Reads fill.json, writes ../../pictures. Needs rsvg-convert"""
import json, subprocess
from design import *
from labels import LAB, dot
J = json.load(open('fill.json')); OUT = '../../pictures/'
MASK, CU, TRK, EDGE, GOLD, SILK = '#0d5236', '#17714a', '#1c8156', '#083623', '#d9b65c', '#f2f4ef'
path = lambda cs: ' '.join('M'+' L'.join(f'{x:.3f} {y:.3f}' for x, y in c)+'Z' for c in cs)
def text(t, x, y, a, z, fill=SILK, flip=False, w='700'):
    tr = f'translate({x} {y})'+(' scale(-1 1)' if flip else '')+(f' rotate({-a})' if a else '')
    return f'<text transform="{tr}" y="{z*1.28*.365:.3f}" font-family="DejaVu Sans Mono,monospace" font-weight="{w}" font-size="{z*1.28:.2f}" text-anchor="middle" fill="{fill}">{t}</text>'
def edge():
    d = 'M%g %g' % outline()[0][0]
    for a, m, c in outline(): d += f' A{CR} {CR} 0 0 {1 if (m[0]-a[0])*(c[1]-m[1])-(m[1]-a[1])*(c[0]-m[0]) > 0 else 0} {c[0]} {c[1]}' if m else f' L{c[0]} {c[1]}'
    return d+'Z'
def snap(l):  # contact board for the foot
    o = [f'<path d="{path([[foot(*q) for q in moon(s)]])}" fill="url(#g)" stroke="#a98a3c" stroke-width=".06"/>' for _, _, _, s, _ in FOOT] if l else [f'<path d="{path([[foot(*q) for q in FOOTCU[n]]])}" fill="{CU}"/>' for _, _, n, _, _ in FOOT]
    if l == 0: o += [f'<rect x="{foot(x, 0)[0]-1.5}" y="{foot(x, 0)[1]-1.3}" width="3" height="2.6" rx=".2" fill="{GOLD}"/>' for _, _, _, _, x in FOOT]
    o += [f'<circle cx="{foot(x, y)[0]}" cy="{foot(x, y)[1]}" r=".25" fill="{"#c49b3f" if l else "#1a7a50"}"/><circle cx="{foot(x, y)[0]}" cy="{foot(x, y)[1]}" r=".13" fill="{"#7d6224" if l else "#0a4029"}"/>' for _, x, y in FOOTVIA]
    return o+[f'<circle cx="{x}" cy="{y}" r="{BITE/2}" fill="#fff" stroke="{EDGE}" stroke-width=".05"/>' for x, y in BITES]
def side(l):
    o = [f'<path d="{edge()}" fill="{MASK}" stroke="{EDGE}" stroke-width=".18"/>']+snap(l)
    o += [f'<path d="{path(c)}" fill="{CU}" fill-rule="evenodd"/>' for c in J['fill'][l]]
    if l == 0: o.append(f'<path d="{path([ANT])}" fill="#2a9a68"/>')
    o += [f'<path d="M{x} {y} L{u} {v}" stroke="{TRK}" stroke-width="{w}" stroke-linecap="round"/>' for n, m, x, y, u, v, w in J['tracks'] if m == l]
    o += [f'<circle cx="{x}" cy="{y}" r=".25" fill="#1a7a50"/><circle cx="{x}" cy="{y}" r=".13" fill="#0a4029"/>' for n, x, y in J['vias']+[[G, *ANTVIA]]]
    if l: o += [f'<rect x="{x-CW/2}" y="{y-CH/2}" width="{CW}" height="{CH}" rx="{CW/2}" fill="url(#g)" stroke="#a98a3c" stroke-width=".06"/>' for n, x, y, t in CON.values()]
    else: o += [f'<rect x="{x-w/2:.3f}" y="{y-h/2:.3f}" width="{w}" height="{h}" rx="{min(w, h)*.2:.2f}" fill="{GOLD}"/>' for r in P for n, x, y, w, h, _ in pads(r)]
    return o
def part(r):
    v, fp, _, _, _, dnp = P[r]; x, y, a = pos[r]; w, h = FP[fp][3:5]; o = [f'<g transform="translate({x} {y}) rotate({-a})">']; up = f'<g transform="rotate({180 if a in (180, 270) else 0})">'
    if dnp or fp == 'WIRE2': return []
    sh = f'<rect x="{-w/2+.12}" y="{-h/2+.14}" width="{w}" height="{h}" rx=".1" fill="#000" opacity=".35"/>'
    B = lambda c, rx=.08: f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{rx}" fill="{c}"/>'
    if fp in ('0402', '0603', '0805'):
        t = {'0402': .24, '0603': .32, '0805': .42}[fp]; c = '#17191b' if r[0] == 'R' else '#8c7a66' if r[0] == 'C' else '#3a3d42' if r[0] == 'F' else '#e8e6df'
        o += [sh, B('#cfd3d6', .05), f'<rect x="{-w/2+t}" y="{-h/2}" width="{w-2*t}" height="{h}" fill="{c}"/>']
        if r[0] == 'R': o.append(up+text({'1M': '105', '100k': '104', '22': '220', '4.7k': '472'}[v], 0, 0, 0, .42, '#e8e8e8', w='400')+'</g>')
    elif fp == 'L2520': o += [sh, B('#cfd3d6', .1), '<rect x="-.85" y="-1" width="1.7" height="2" fill="#4a4d52"/>', up+text('2R2', 0, 0, 0, .6, '#c9ccd0', w='400')+'</g>']
    elif fp.startswith('SOT'):
        o += [f'<rect x="{1.25*(1 if px > 0 else -1)-.35}" y="{py-.2}" width=".7" height=".4" fill="#c5c9cc"/>' for n, px, py, pw, ph in FP[fp][0]]
        o += [sh, B('#1c1e21'), '<g transform="rotate(90)">'+text({'U1': '4057', 'Q1': 'A09T', 'D1': 'KL3'}[r], 0, 0, 0, .62, '#c9ccd0', w='400')+'</g>']
        if fp == 'SOT-23-6': o.append('<circle cx="-.5" cy="-1.1" r=".13" fill="#777"/>')
    elif fp == 'XTAL3225': o += [sh, B('#8f8468', .3), f'<rect x="{-w/2+.18}" y="{-h/2+.18}" width="{w-.36}" height="{h-.36}" rx=".25" fill="#d3d6d8"/>', text('38.400', 0, 0, 0, .6, '#555', w='400')]
    else:
        T_ = [('EFR32', -.75, .62), ('BG22', 0, .62), ('C112', .75, .62)] if r == 'U3' else [('PD5I', -.4, .42), ('740', .4, .42)]
        o += [sh, B('#1a1c1f', .05), f'<circle cx="{-w/2+.4}" cy="{-h/2+.4}" r=".16" fill="#8a8d90"/>', up+''.join(text(t, 0, dy, 0, z, '#c9ccd0', w='400') for t, dy, z in T_)+'</g>']
    return o+['</g>']
silk = lambda l: [text(t, x, y, a, z, flip=l == 1) for t, x, y, a, s, z in LAB if (s == 'B') == (l == 1)]
marks = [f'<circle cx="{d[0]}" cy="{d[1]}" r=".14" fill="{SILK}"/>' for d in map(dot, P) if d]
top = side(0)+marks+silk(0)+[z for r in P for z in part(r)]; back = ['<g transform="scale(-1 1)">']+side(1)+silk(1)+['</g>']
DEF = '<defs><radialGradient id="g" cx=".35" cy=".3" r="1"><stop offset="0" stop-color="#f0d68a"/><stop offset="1" stop-color="#cda648"/></radialGradient></defs>'
def call(x, y, tx, ty, t, sub):
    an, e = ('start', -.4) if tx > x else ('end', .4)
    return f'<path d="M{tx+e} {ty} L{x} {y}" stroke="#444" stroke-width=".08" fill="none"/><circle cx="{x}" cy="{y}" r=".26" fill="#fff" stroke="#444" stroke-width=".08"/><text x="{tx}" y="{ty-.1}" font-family="DejaVu Sans" font-size="1.05" font-weight="700" text-anchor="{an}" fill="#1b1b1b">{t}</text><text x="{tx}" y="{ty+1.15}" font-family="DejaVu Sans" font-size=".85" text-anchor="{an}" fill="#555">{sub}</text>'
def dim(x0, y0, x1, y1, t):
    h = y0 == y1; m = f'M{x0} {y0-.5} V{y0+.5} M{x1} {y0-.5} V{y0+.5}' if h else f'M{x0-.5} {y0} H{x0+.5} M{x0-.5} {y1} H{x0+.5}'
    p = f'<text x="{(x0+x1)/2}" y="{y0-.5}"' if h else f'<text transform="translate({x0-.5} {(y0+y1)/2}) rotate(-90)"'
    return f'<path d="M{x0} {y0} L{x1} {y1} {m}" stroke="#777" stroke-width=".07" fill="none"/>{p} font-family="DejaVu Sans" font-size=".95" text-anchor="middle" fill="#555">{t}</text>'
def save(name, body, vb, wpx):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(str, vb))}">{DEF}<rect x="{vb[0]}" y="{vb[1]}" width="{vb[2]}" height="{vb[3]}" fill="#fff"/>'+''.join(body)+'</svg>'
    open(name+'.svg', 'w').write(s); subprocess.run(['rsvg-convert', '-w', str(wpx), name+'.svg', '-o', OUT+name+'.png'], check=True)
if __name__ == '__main__':
    at = lambda r, dx=0, dy=0: (pos[r][0]+dx, pos[r][1]+dy); R, L = 10.5, -10.5
    C = [call(3.5, -5.2, R, -5.2, 'Printed 2.4 GHz antenna', 'this end up, no metal beside it'), call(*at('LED1', 1.4), R, .9, 'LED wires', 'to the flame, solder after reflow'), call(*at('Y1', 1.35, -.95), R, 6.4, '38.4 MHz crystal', 'for the radio'),
         call(*at('U2', .75, -1.2), R, 14.2, 'Step-down converter', 'TPS62740, 2.6 to 2.9 V'), call(*at('Q1', 1.2, .4), R, 22.6, 'LED driver', 'transistor and current sense'), call(*at('BT1', 1.4), R, 33.2, 'Battery wires', 'protected 14500 cell, solder last'),
         call(*at('L3'), L, 1.6, 'Radio matching', '4 parts, 1 spare spot'), call(*at('U3', -1.65, -1.2), L, 8.2, 'Bluetooth chip', 'EFR32BG22, 4 x 4 mm'), call(*at('D1', -1.2, .4), L, 21.2, 'Programmer protection', 'diode and 2 resistors'),
         call(*at('U1', -.55, 1.1), L, 26.8, 'Battery charger', 'TP4057, about 210 mA'), call(*at('J1', -1.4), L, 33.2, 'Dock wires', '5 V and ground, to the contact board'),
         call(BITES[-1][0]+.3, Y1+GAP/2, R, Y1+GAP/2+1, 'Snap off here', 'before soldering the wires'), call(foot(-2.8, 0)[0]-1.4, foot(-2.8, 0)[1], L, CY-2.8, 'Contact board', 'for the foot, wires on this side'),
         dim(-X1, Y0-1.1, X1, Y0-1.1, f'{2*X1:g} mm')]
    save('board_top', top+C, (-31, Y0-3.2, 62, CY+CR-Y0+5.4), 1700)
    p = list(CON.values()); D = [call(-p[0][1], p[0][2], R, 31.0, 'Programming contacts', 'same 6-pin clamp as the tealight'),
         call(-3, 20, L, 18, 'Flat side', 'no parts, sits flat on the heater'), call(-3, -3.5, L, -4.5, 'Antenna', 'no copper on this side'),
         call(-foot(0, 6)[0], CY+3, R, CY+3, 'Dock contacts', 'gold, 5 V at the back and ground at the front'), dim(X1+2.2, Y0, X1+2.2, Y1, '44 mm'), dim(-CR, CY+CR+1.6, CR, CY+CR+1.6, f'{2*CR:g} mm')]
    save('board_bottom', back+D, (-31, Y0-3.2, 62, CY+CR-Y0+5.4), 1700)

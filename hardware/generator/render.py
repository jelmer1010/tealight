# realistic pictures of the board, drawn from the same data as the KiCad file
import math,subprocess,sys
import kicad;from kicad import FILL;from geom import *;from labels import LAB,RING
WASH=f'<circle cx="{RING[0]}" cy="{RING[1]}" r="{RING[2]}" fill="none" stroke="#f2f2ee" stroke-width=".15"/>'
OUT='../pictures/'
MASK='#0d5236';CU='#17714a';EDGE='#083623';GOLD='#d9b65c';SILK='#f2f4ef'
p2=lambda P_:'M'+' L'.join(f'{x:.3f} {y:.3f}' for x,y in P_)+'Z'
def outline():
    hw=NW/2;yb=math.sqrt(BR*BR-hw*hw);yc=BR-ND+hw
    return f'M{hw} {yb} A{BR} {BR} 0 1 0 {-hw} {yb} L{-hw} {yc} A{hw} {hw} 0 0 1 {hw} {yc} Z'
def text(t,x,y,a,z,fill=SILK,flip=False,w='700'):
    tr=f'translate({x} {y})'+(' scale(-1 1)' if flip else '')+(f' rotate({-a})' if a else '')
    return f'<text transform="{tr}" y="{z*1.28*.365:.3f}" font-family="DejaVu Sans Mono,monospace" font-weight="{w}" font-size="{z*1.28:.2f}" text-anchor="middle" fill="{fill}">{t}</text>'
def side(l):
    o=[f'<path d="{outline()}" fill="{MASK}" stroke="{EDGE}" stroke-width=".18"/>']
    o+=[f'<path d="{p2(z)}" fill="{CU}"/>' for z in FILL[l]]
    if l==0:o.append(f'<path d="{p2(ANT)}" fill="#1c8156"/>')
    o+=[f'<path d="M{t[2][0]} {t[2][1]} L{t[3][0]} {t[3][1]}" stroke="#1c8156" stroke-width="{t[4]}" stroke-linecap="round"/>' for t in TR if t[1]==l]
    o+=[f'<circle cx="{v[1]}" cy="{v[2]}" r=".25" fill="#1a7a50"/><circle cx="{v[1]}" cy="{v[2]}" r=".13" fill="#0a4029"/>' for v in VI]
    if l==1:o+=[f'<rect x="{x-d/2}" y="{y-(d+BL.get(j,0))/2}" width="{d}" height="{d+BL.get(j,0)}" rx="{d/2}" fill="url(#g)" stroke="#a98a3c" stroke-width=".06"/>' for j,(n,x,y,d) in BP.items()]
    else:
        for r in P:
            for n,x,y,w,h,_ in pads(r,pos[r]):q=min(w,h)*.2;o.append(f'<rect x="{x-w/2:.3f}" y="{y-h/2:.3f}" width="{w}" height="{h}" rx="{q:.2f}" fill="{GOLD}"/>')
    return o
def part(r):
    v,fp,_,_,_,dnp=P[r];x,y,a=pos[r];w,h=FP[fp][3:5];o=[f'<g transform="translate({x} {y}) rotate({-a})">']
    if dnp or fp=='WIRE2':return []
    sh=lambda:f'<rect x="{-w/2+.12}" y="{-h/2+.14}" width="{w}" height="{h}" rx=".1" fill="#000" opacity=".35"/>'
    B=lambda c,rx=.08:f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{rx}" fill="{c}"/>'
    if fp in('0402','0603','0805'):
        t={'0402':.24,'0603':.32,'0805':.42}[fp];o+=[sh(),B('#cfd3d6',.05)]
        c='#17191b' if r[0]=='R' else '#8c7a66' if r[:2]!='FB' and r[0]=='C' else '#3a3d42' if r[0]=='F' else '#e8e6df'
        o.append(f'<rect x="{-w/2+t}" y="{-h/2}" width="{w-2*t}" height="{h}" fill="{c}"/>')
        if r[0]=='R':
            m={'1M':'105','100k':'104','22':'220','4.7k':'472'}[v];o.append(f'<g transform="rotate({180 if a in(180,270) else 0})">'+text(m,0,0,0,.42,'#e8e8e8',w='400')+'</g>')
    elif fp=='L2520':o+=[sh(),B('#cfd3d6',.1),f'<rect x="-.85" y="-1" width="1.7" height="2" fill="#4a4d52"/>',f'<g transform="rotate({180 if a in(180,270) else 0})">'+text('2R2',0,0,0,.6,'#c9ccd0',w='400')+'</g>']
    elif fp.startswith('SOT'):
        for n,px,py,pw_,ph in FP[fp][0]:lx=1.25*(1 if px>0 else -1);o.append(f'<rect x="{min(px*1.05,px*.55) if 0 else (lx-.35)}" y="{py-.2}" width=".7" height=".4" fill="#c5c9cc"/>')
        o+=[f'<rect x="{-w/2+.12}" y="{-h/2+.14}" width="{w}" height="{h}" rx=".1" fill="#000" opacity=".35"/>',B('#1c1e21')]
        o.append(f'<g transform="rotate(90)">'+text({'U1':'4057','Q1':'A09T','D1':'KL3'}[r],0,0,0,.62,'#c9ccd0',w='400')+'</g>')
        if fp=='SOT-23-6':o.append('<circle cx="-.5" cy="-1.1" r=".13" fill="#777"/>')
    elif fp=='XTAL3225':o+=[sh(),B('#8f8468',.3),f'<rect x="{-w/2+.18}" y="{-h/2+.18}" width="{w-.36}" height="{h-.36}" rx=".25" fill="#d3d6d8"/>',text('38.400',0,0,0,.6,'#555',w='400')]
    else:
        o+=[sh(),B('#1a1c1f',.05)];u=180 if a==180 else 0
        o.append(f'<circle cx="{-w/2+.4}" cy="{-h/2+.4}" r=".16" fill="#8a8d90"/>')
        T=[('EFR32',-.75,.62),('BG22',0,.62),('C112',.75,.62)] if r=='U3' else [('PD5I',-.4,.42),('740',.4,.42)]
        o.append(f'<g transform="rotate({u})">'+''.join(text(t,0,dy,0,z,'#c9ccd0',w='400') for t,dy,z in T)+'</g>')
    return o+['</g>']
def silk(l):return [text(t,x,y,a,z,flip=l==1) for t,x,y,a,ly,z in LAB if (ly=='B')==(l==1)]
def dots():
    o=[]
    for r in P:
        d={'QFN32_4x4':(-2.55,-1.75),'WSON12_2x3':(-1.45,-1.6),'SOT-23-6':(-1.1375,-1.55),'XTAL3225':(-2.1,1.2)}.get(P[r][1])
        if d:a=rot(*d,pos[r][2]);o.append(f'<circle cx="{pos[r][0]+a[0]}" cy="{pos[r][1]+a[1]}" r=".14" fill="{SILK}"/>')
    return o
DEF='<defs><radialGradient id="g" cx=".35" cy=".3" r="1"><stop offset="0" stop-color="#f0d68a"/><stop offset="1" stop-color="#cda648"/></radialGradient></defs>'
def call(x,y,tx,ty,t,sub,an='start'):
    e=-.5 if an=='start' else .5
    return f'<path d="M{tx+e} {ty} L{x} {y}" stroke="#444" stroke-width=".09" fill="none"/><circle cx="{x}" cy="{y}" r=".28" fill="#fff" stroke="#444" stroke-width=".09"/><text x="{tx}" y="{ty-.15}" font-family="DejaVu Sans" font-size="1.05" font-weight="700" text-anchor="{an}" fill="#1b1b1b">{t}</text><text x="{tx}" y="{ty+1.15}" font-family="DejaVu Sans" font-size=".88" text-anchor="{an}" fill="#555">{sub}</text>'
def save(name,body,vb,wpx):
    s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(str,vb))}">{DEF}<rect x="{vb[0]}" y="{vb[1]}" width="{vb[2]}" height="{vb[3]}" fill="#fff"/>'+''.join(body)+'</svg>'
    open(''+name+'.svg','w').write(s);subprocess.run(['rsvg-convert','-w',str(wpx),''+name+'.svg','-o',OUT+name+'.png'],check=True)
top=side(0)+dots()+silk(0)+[z for r in P for z in part(r)];bot=side(1)+silk(1)
if __name__=='__main__':
    C=[call(4.8,-13.0,21,-14.5,'Printed 2.4 GHz antenna','no copper or battery here'),call(2.3,-4.9,21,-8.5,'38.4 MHz crystal','for the radio'),call(5.7,.8,21,-2.5,'Step-down converter','TPS62740, 2.6 to 2.9 V'),call(10.6,9.9,21,4.5,'LED driver','transistor and current sense'),call(8.4,14.7,21,11.5,'LED wires','solder after reflow'),
       call(-4.88,-7.16,-21,-14.5,'Radio matching','4 parts, 1 spare spot','end'),call(-6.4,-4.2,-21,-7.5,'Bluetooth chip','EFR32BG22, 4 x 4 mm','end'),call(-11.2,7.7,-21,3.5,'Battery charger','TP4057, about 210 mA','end'),call(-8.3,14.7,-21,10.5,'Battery wires','solder last','end'),call(0,16.8,-21,16.5,'Notch','fixes the position in the shell','end')]
    save('board_top',top+C,(-38,-19.5,76,39),1900)
    fl=['<g transform="scale(-1 1)">']+side(1)+[text(t,x,y,a,z,flip=True) for t,x,y,a,ly,z in LAB if ly=='B']+[WASH,'</g>']
    D=[call(-7.5,4.6,-21,-6,'Ground','dock contact, 6 mm','end') if 0 else '']
    D=[call(7.5,4.6,21,-2,'5 V dock contact','6 mm pad'),call(-7.5,4.6,-21,-2,'Ground dock contact','6 mm pad','end'),call(-6.35,13.5,-21,10.5,'Programming contacts','for a 6-pin clamp, 2.54 mm','end'),call(12,-3,21,-10,'Flat side','no parts, sits flat on the heater'),call(-3.6,-4.8,-21,-10,'Steel washer','the magnet in the dock holds it','end')]
    save('board_bottom',fl+D,(-38,-19.5,76,39),1900)

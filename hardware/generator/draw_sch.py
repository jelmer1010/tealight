import subprocess,html
from verify import parse,ch,F,O
s=parse(open(O+'tealight.kicad_sch').read());lib={x[1]:x for x in ch(ch(s,'lib_symbols')[0],'symbol')};o=[]
RED='#9b2226';GR='#1f6f43';TL='#0b5563'
def t(txt,x,y,z,anchor='middle',col='#222',base='central',w='400',rot=0):
    txt=txt.replace('~{','').replace('}','') if '~{' in txt else txt
    o.append(f'<text x="{x:.2f}" y="{y+{"central":.365,"hanging":.8,"auto":0}[base]*z:.2f}" font-family="DejaVu Sans" font-size="{z:.2f}" font-weight="{w}" text-anchor="{anchor}" fill="{col}"'+(f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else '')+f'>{html.escape(txt)}</text>')
for w in ch(s,'wire'):
    a,b=[(F(q[1]),F(q[2])) for q in ch(ch(w,'pts')[0],'xy')];o.append(f'<path d="M{a[0]} {a[1]} L{b[0]} {b[1]}" stroke="{GR}" stroke-width=".28" stroke-linecap="round"/>')
for j in ch(s,'junction'):a=ch(j,'at')[0];o.append(f'<circle cx="{a[1]}" cy="{a[2]}" r=".55" fill="{GR}"/>')
for j in ch(s,'no_connect'):x,y=map(F,ch(j,'at')[0][1:3]);o.append(f'<path d="M{x-.7} {y-.7} l1.4 1.4 M{x+.7} {y-.7} l-1.4 1.4" stroke="#355" stroke-width=".22"/>')
for y in ch(s,'symbol'):
    l=lib[ch(y,'lib_id')[0][1]];X,Y=map(F,ch(y,'at')[0][1:3]);dn=ch(y,'dnp')[0][1]=='yes';col='#999' if dn else RED
    hide_n=bool(ch(l,'pin_numbers'));hide_nm='hide' in ch(l,'pin_names')[0]
    for sub in ch(l,'symbol'):
        for kd in('rectangle','polyline','circle'):
            for g in ch(sub,kd):
                sw=max(F(ch(ch(g,'stroke')[0],'width')[0][1]),.2);fi={'none':'none','background':'#fff8dc','outline':col}[ch(ch(g,'fill')[0],'type')[0][1]];st=f'stroke="{col}" stroke-width="{sw}" fill="{fi}" stroke-linejoin="round" stroke-linecap="round"'
                if kd=='rectangle':a,b=ch(g,'start')[0],ch(g,'end')[0];x1,x2=sorted((F(a[1]),F(b[1])));y1,y2=sorted((F(a[2]),F(b[2])));o.append(f'<rect x="{X+x1:.2f}" y="{Y-y2:.2f}" width="{x2-x1:.2f}" height="{y2-y1:.2f}" {st}/>')
                elif kd=='circle':a=ch(g,'center')[0];o.append(f'<circle cx="{X+F(a[1]):.2f}" cy="{Y-F(a[2]):.2f}" r="{ch(g,"radius")[0][1]}" {st}/>')
                else:o.append('<path d="M'+' L'.join(f'{X+F(q[1]):.2f} {Y-F(q[2]):.2f}' for q in ch(ch(g,'pts')[0],'xy'))+f'" {st}/>')
        for p in ch(sub,'pin'):
            a=ch(p,'at')[0];L=F(ch(p,'length')[0][1]);an=int(a[3]);dx,dy={0:(1,0),90:(0,-1),180:(-1,0),270:(0,1)}[an];x0,y0=X+F(a[1]),Y-F(a[2]);o.append(f'<path d="M{x0:.2f} {y0:.2f} l{dx*L:.2f} {dy*L:.2f}" stroke="{col}" stroke-width=".2"/>')
            if not hide_nm and not ch(l,'power'):
                n=ch(p,'name')[0][1];m=ch(p,'number')[0][1];ov=n.startswith('~{')
                if an in(0,180):t(n,x0+dx*(L+.8),y0,1.5,'start' if dx>0 else 'end',TL);t(m,x0+dx*L*.5,y0-.85,1.15,'middle',RED)
                else:t(n,x0,y0+dy*(L+.8),1.35,'start',TL,rot=-90);t(m,x0-.75,y0+dy*L*.45,1.05,'middle',RED,rot=-90)
    for p in ch(y,'property'):
        if p[1] not in('Reference','Value'):continue
        ef=ch(p,'effects')[0]
        if ch(ef,'hide'):continue
        a=ch(p,'at')[0];ju=ch(ef,'justify');an={'left':'start','right':'end'}.get(ju[0][1] if ju else '','middle');pw=bool(ch(l,'power'));t(p[2],F(a[1]),F(a[2]),1.45 if not pw else 1.3,an,'#222' if p[1]=='Reference' else ('#7a1f1f' if pw else '#555'),w='700' if p[1]=='Reference' else '400')
for g in ch(s,'global_label'):
    a=ch(g,'at')[0];x,y=F(a[1]),F(a[2]);W=len(g[1])*1.0+1.6;d=1 if a[3]=='0' else -1;o.append(f'<path d="M{x} {y} l{d*.9} -1.1 h{d*W} v2.2 h{-d*W} Z" fill="#fff" stroke="#8a5a00" stroke-width=".2"/>');t(g[1],x+d*(.9+W/2),y,1.4,'middle','#8a5a00')
for g in ch(s,'label'):a=ch(g,'at')[0];t(g[1],F(a[1]),F(a[2])-.4,1.35,'start','#8a5a00','auto')
for g in ch(s,'text'):
    a=ch(g,'at')[0];z=F(ch(ch(ch(g,'effects')[0],'font')[0],'size')[0][1]);bo=bool(ch(ch(ch(g,'effects')[0],'font')[0],'bold'))
    for i,ln in enumerate(g[1].replace('\\n','\n').split('\n')):
        if ln:t(ln,F(a[1]),F(a[2])+i*z*1.65,z*1.12,'start','#1b3a4b' if bo else '#333','hanging','700' if bo else '400')
v=(8,10,404,252);svg=f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="{v[0]} {v[1]} {v[2]} {v[3]}"><rect x="{v[0]}" y="{v[1]}" width="{v[2]}" height="{v[3]}" fill="#fff"/>'+''.join(o)
svg+=f'<text x="404" y="256" font-family="DejaVu Sans" font-size="3" font-weight="700" text-anchor="end" fill="#1b3a4b">LED tealight candle v3.0 schematic</text></svg>'
open('schematic.svg','w').write(svg);subprocess.run(['rsvg-convert','-w','3000','schematic.svg','-o','../pictures/schematic.png'],check=True)

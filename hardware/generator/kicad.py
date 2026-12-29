# writes the KiCad 8 project from design.py, pos.py, rt.json and sch.py
import json,os,shutil,math
from sch import *;from design import *
import geom;from geom import *
from pos import pos
O='../kicad';
if __name__=='__main__':shutil.rmtree(O,ignore_errors=True)
os.makedirs(O+'/tealight.pretty',exist_ok=True)
S0=100.0;DATE='2026-12-29';REV='3.0'
for ref,p in P2.items(): # open pins get the name KiCad gives them
    P2[ref]=(*p[:2],{n:v or open_name(ref,n) for n,v in p[2].items()},*p[3:])
nets=sorted({n for p in P2.values() for n in p[2].values()});ni={n:i+1 for i,n in enumerate(nets)};ROOT=U('root')
def eff(s,j='',hide=''):return f'(effects (font (size {f(s)} {f(s)}) (thickness {f(s*.15)})){j}{hide})'
def fpbody(name,nm,ang,key):
    s=[]
    nt=lambda v:f' (net {ni[v]} {q(kname(v))})' if v else ''
    if name.startswith('PAD_'):
        if 'x' in name:
            d,h_=map(float,name[4:].split('x'));a_,b_=d/2+.25,h_/2+.25
            return [f'(pad "1" smd oval (at 0 0) (size {f(d)} {f(h_)}) (layers "B.Cu" "B.Mask"){nt(nm.get("1"))} (uuid {q(U(key+"p1"))}))',f'(fp_rect (start {f(-a_)} {f(-b_)}) (end {f(a_)} {f(b_)}) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd") (uuid {q(U(key+"c"))}))']
        d=float(name[4:]);return [f'(pad "1" smd circle (at 0 0) (size {f(d)} {f(d)}) (layers "B.Cu" "B.Mask"){nt(nm.get("1"))} (uuid {q(U(key+"p1"))}))',f'(fp_circle (center 0 0) (end {f(d/2+.25)} 0) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd") (uuid {q(U(key+"c"))}))']
    if name=='ANT_MIFA':
        pts=' '.join(f'(xy {f(x-FEED[0])} {f(y-FEED[1])})' for x,y in ANT)
        return [f'(fp_poly (pts {pts}) (stroke (width 0) (type solid)) (fill solid) (layer "F.Cu") (uuid {q(U(key+"poly"))}))',
        f'(pad "1" connect rect (at 0 0) (size 0.5 0.5) (layers "F.Cu"){nt(nm.get("1"))} (uuid {q(U(key+"p1"))}))',
        f'(pad "2" thru_hole circle (at -2.1 0) (size 0.5 0.5) (drill 0.3) (layers "*.Cu"){nt(nm.get("2"))} (zone_connect 2) (uuid {q(U(key+"p2"))}))',
        f'(fp_rect (start -3.2 -5.6) (end 12.3 0.35) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(U(key+"cy"))}))']
    ps,cw,chh,bw,bh,paste=FP[name]
    for a,b,lay,wd in((cw,chh,'F.CrtYd',.05),(bw,bh,'F.Fab',.1)):s.append(f'(fp_rect (start {f(-a/2)} {f(-b/2)}) (end {f(a/2)} {f(b/2)}) (stroke (width {wd}) (type solid)) (fill none) (layer "{lay}") (uuid {q(U(key+lay))}))')
    d={'QFN32_4x4':(-2.55,-1.75),'WSON12_2x3':(-1.45,-1.6),'SOT-23-6':(-1.1375,-1.55),'XTAL3225':(-2.1,1.2)}.get(name)
    if d:s.append(f'(fp_circle (center {d[0]} {d[1]}) (end {d[0]+.12} {d[1]}) (stroke (width 0.12) (type solid)) (fill solid) (layer "F.SilkS") (uuid {q(U(key+"dot"))}))')
    last=ps[-1][0]
    for n,x,y,pw_,ph in ps:
        ep=paste and n==last;lay='"F.Cu" "F.Mask"' if ep or name=='WIRE2' else '"F.Cu" "F.Paste" "F.Mask"';v=nm.get(n)
        zc=' (zone_connect 0)' if name=='WIRE2' else ''
        sh='rect' if ep or (name=='WIRE2' and n=='1') else 'roundrect'
        s.append(f'(pad {q(n)} smd {sh} (at {f(x)} {f(y)}{" "+str(ang) if ang else ""}) (size {f(pw_)} {f(ph)}) (layers {lay}){" (roundrect_rratio 0.2)" if sh=="roundrect" else ""}{nt(v)}{zc} (uuid {q(U(key+"p"+n))}))')
    if paste:
        for i,(x,y,a,b) in enumerate(paste):s.append(f'(pad "" smd roundrect (at {f(x)} {f(y)}{" "+str(ang) if ang else ""}) (size {f(a)} {f(b)}) (layers "F.Paste") (roundrect_rratio 0.2) (uuid {q(U(key+"ps"+str(i)))}))')
    return s
def where(ref):
    if ref in BP:return BP[ref][1],BP[ref][2],0
    if ref=='AE1':return FEED[0],FEED[1],0
    return pos[ref]
def footprint(name,ref=None):
    lib=ref is None;p=None if lib else P2[ref];back=name.startswith('PAD_');x,y,a=(0,0,0) if lib else where(ref);L='B' if back else 'F';key=ref or 'lib'+name;j=' (justify mirror)' if back else ''
    s=[f'(footprint {q(name if lib else "tealight:"+name)}']
    if lib:s.append('(version 20240108) (generator "tealight_gen") (generator_version "8.0")')
    s.append(f'(layer "{L}.Cu")')
    if not lib:s.append(f'(uuid {q(U(key+"fp"))}) (at {f(S0+x)} {f(S0+y)}{" "+str(a) if a else ""})')
    if name=='ANT_MIFA':s.append('(descr "Printed 2.4 GHz antenna, dimensions from Texas Instruments AN043 (SWRA117D)")')
    s.append(f'(property "Reference" {q("REF**" if lib else ref)} (at 0 0 {a}) (layer "{L}.Fab") (uuid {q(U(key+"r"))}) {eff(.5,j)})')
    s.append(f'(property "Value" {q(name if lib else p[0])} (at 0 1 {a}) (layer "{L}.Fab") (hide yes) (uuid {q(U(key+"v"))}) {eff(.5,j)})')
    if not lib:s.append(f'(path "/{U("sym"+ref)}") (sheetname "Root") (sheetfile "tealight.kicad_sch")')
    if name=='ANT_MIFA':s.append('(net_tie_pad_groups "1,2")')
    at='smd exclude_from_pos_files exclude_from_bom' if back or name=='ANT_MIFA' else 'smd dnp' if not lib and p[5] else 'smd'
    s.append(f'(attr {at})');s+=fpbody(name,{} if lib else p[2],a,key);return '\n  '.join(s)+'\n)'
for n in sorted({p[1] for p in P2.values()}):open(f'{O}/tealight.pretty/{n}.kicad_mod','w').write(footprint(n)+'\n')
# ---- ground pours as filled polygons
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
area=lambda p:.5*sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))
def simp(p,e=.006):
    out=[p[0]];i=0
    while i<len(p)-1:
        j=min(len(p)-1,i+60)
        while j>i+1:
            A,B=p[i],p[j];L=math.dist(A,B) or 1e-9
            if max(abs((B[0]-A[0])*(A[1]-z[1])-(A[0]-z[0])*(B[1]-A[1]))/L for z in p[i+1:j])<e:break
            j-=1
        out.append(p[j]);i=j
    return out
def fracture(outer,holes):
    """join holes to the outline with zero-width cuts, the way KiCad stores a fill"""
    poly=outer[:]
    for h in sorted(holes,key=lambda h:min(z[0] for z in h)):
        i=min(range(len(h)),key=lambda i:h[i][0]);x,y=h[i];best=None
        for a in range(len(poly)):
            A,B=poly[a],poly[(a+1)%len(poly)]
            if A[1]!=B[1] and min(A[1],B[1])<=y<=max(A[1],B[1]):
                X_=A[0]+(y-A[1])*(B[0]-A[0])/(B[1]-A[1])
                if X_<=x and (best is None or X_>best[0]):best=(X_,a)
        X_,a=best;poly=poly[:a+1]+[(X_,y)]+h[i:]+h[:i]+[h[i],(X_,y)]+poly[a+1:]
    return poly
FILL={}
for l in(0,1):
    p,fl=pour(l);g=np.where(p|(fl<=0),fl,-.01);cs=plt.contour(ax,ax,g,levels=[0.0]);ps=[simp([(float(a),float(b)) for a,b in z[:-1]]) for z in cs.allsegs[0] if len(z)>8];plt.close()
    ps=[z for z in ps if abs(area(z))>.01]
    from matplotlib.path import Path
    def solid(z):
        x,y=min(z);i,j=ix(y),ix(x);return bool(p[max(0,i-1):i+2,j+1:j+3].any())
    outs=[z for z in ps if solid(z)];hol=[z for z in ps if not solid(z)];FILL[l]=[]
    pr=[Path(o) for o in outs];mine={i:[] for i in range(len(outs))}
    for h in hol:
        c=[i for i in range(len(outs)) if pr[i].contains_point(h[0])];mine[min(c,key=lambda i:abs(area(outs[i])))].append(h)
    for i,o in enumerate(outs):FILL[l].append(fracture(o,mine[i]))
    net_a=sum(abs(area(z)) for z in outs)-sum(abs(area(z)) for z in hol);print('layer',l,'fills',len(outs),'cut-outs',len(hol),'area %.0f vs raster %.0f mm2'%(net_a,p.sum()*st*st))
if __name__=='__main__':
    b=['(kicad_pcb (version 20240108) (generator "tealight_gen") (generator_version "8.0")','(general (thickness 0.8) (legacy_teardrops no))','(paper "A4")',f'(title_block (title "LED tealight candle") (date "{DATE}") (rev "{REV}"))',
    '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments") (44 "Edge.Cuts" user) (45 "Margin" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user))',
    '(setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints yes) (aux_axis_origin 100 100))','(net 0 "")']+[f'(net {i} {q(kname(n))})' for n,i in ni.items()]
    b+=[footprint(p[1],r) for r,p in P2.items()]
    # outline: circle with a rounded notch
    hw=NW/2;r_=hw;yb=math.sqrt(BR*BR-hw*hw);yt=BR-ND+0 # notch floor is a half circle of radius 1
    yc=BR-ND+r_ if ND>r_ else yb
    b.append(f'(gr_arc (start {f(S0+hw)} {f(S0+yb)}) (mid {f(S0)} {f(S0-BR)}) (end {f(S0-hw)} {f(S0+yb)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid {q(U("e1"))}))')
    b.append(f'(gr_line (start {f(S0-hw)} {f(S0+yb)}) (end {f(S0-hw)} {f(S0+yc)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid {q(U("e2"))}))')
    b.append(f'(gr_arc (start {f(S0-hw)} {f(S0+yc)}) (mid {f(S0)} {f(S0+yc-r_)}) (end {f(S0+hw)} {f(S0+yc)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid {q(U("e3"))}))')
    b.append(f'(gr_line (start {f(S0+hw)} {f(S0+yc)}) (end {f(S0+hw)} {f(S0+yb)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid {q(U("e4"))}))')
    from labels import LAB,RING
    b.append(f'(gr_circle (center {f(S0+RING[0])} {f(S0+RING[1])}) (end {f(S0+RING[0]+RING[2])} {f(S0+RING[1])}) (stroke (width 0.15) (type default)) (fill no) (layer "B.SilkS") (uuid {q(U("washer"))}))')
    for i,(t,x,y,a,lay,z) in enumerate(LAB):b.append(f'(gr_text {q(t)} (at {f(S0+x)} {f(S0+y)}{" "+str(a) if a else ""}) (layer "{lay}.SilkS") (uuid {q(U(f"lb{i}"))}) {eff(z," (justify mirror)" if lay=="B" else "")})')
    b.append(f'(gr_rect (start {S0-15} {S0-10}) (end {S0+15} {S0+10}) (stroke (width 0.1) (type dash)) (fill none) (layer "Dwgs.User") (uuid {q(U("bat"))}))');b.append(f'(gr_text "battery 902030 above this area" (at 100 91) (layer "Dwgs.User") (uuid {q(U("batt"))}) {eff(.8)})')
    for i,(n,l,A,B,wd) in enumerate(TR):b.append(f'(segment (start {f(S0+A[0])} {f(S0+A[1])}) (end {f(S0+B[0])} {f(S0+B[1])}) (width {f(wd)}) (layer "{["F.Cu","B.Cu"][l]}") (net {ni[n]}) (uuid {q(U(f"t{i}"))}))')
    for i,(n,x,y) in enumerate(VI[:-1]):b.append(f'(via (at {f(S0+x)} {f(S0+y)}) (size 0.5) (drill 0.3) (layers "F.Cu" "B.Cu") (net {ni[n]}) (uuid {q(U(f"v{i}"))}))')
    zp=[(17.5*math.cos(math.radians(a)),17.5*math.sin(math.radians(a))) for a in np.arange(0,360,3)];zp=[z for z in zp if z[1]>GE];c=math.sqrt(17.5**2-GE**2);zp=[(c,GE)]+sorted(zp,key=lambda z:(math.degrees(math.atan2(z[1],z[0]))+90)%360)+[(-c,GE)]
    pt=lambda P_:' '.join(f'(xy {f(S0+x)} {f(S0+y)})' for x,y in P_)
    for l,ly in((0,'F.Cu'),(1,'B.Cu')):
        fp_=' '.join(f'(filled_polygon (layer "{ly}") (pts {pt(z)}))' for z in FILL[l])
        b.append(f'(zone (net {ni[G]}) (net_name "GND") (layer "{ly}") (uuid {q(U("z"+ly))}) (name "GND {"top" if l==0 else "bottom"}") (hatch edge 0.5) (connect_pads yes (clearance 0.2)) (min_thickness 0.2) (filled_areas_thickness no) (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.5)) (polygon (pts {pt(zp)})) {fp_})')
    ka=[(-14.2,GE),(14.2,GE)]+[(18*math.cos(math.radians(a)),18*math.sin(math.radians(a))) for a in range(-38,-143,-5)]
    b.append(f'(zone (net 0) (net_name "") (layers "F&B.Cu") (uuid {q(U("ko"))}) (name "Antenna: no copper") (hatch full 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no) (keepout (tracks allowed) (vias allowed) (pads allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {pt(ka)})))')
    open(O+'/tealight.kicad_pcb','w').write('\n'.join(b)+'\n)\n')
    # ---- schematic
    mm=lambda v:f(v*k)
    def gfx(g):
        o=[]
        for kd,p,wd,fi in g:
            tail=f'(stroke (width {wd}) (type default)) (fill (type {fi}))'
            if kd=='pl':o.append('(polyline (pts '+' '.join(f'(xy {mm(x)} {mm(y)})' for x,y in p)+f') {tail})')
            elif kd=='rc':o.append(f'(rectangle (start {mm(p[0])} {mm(p[1])}) (end {mm(p[2])} {mm(p[3])}) {tail})')
            else:o.append(f'(circle (center {mm(p[0])} {mm(p[1])}) (radius {mm(p[2])}) {tail})')
        return ' '.join(o)
    def symdef(n,pre):
        g,pn,show,pwr=SY[n];hd='' if show else '(pin_numbers hide) ';hn='' if show else ' hide'
        H=' (hide yes)';tp='power_in' if pwr and pwr!='PWR_FLAG' else 'power_out' if pwr else 'passive'
        pr=''.join(f'(property {q(a)} {q(v)} (at 0 0 0) {eff(1.27,"",h)}) ' for a,v,h in(('Reference','#PWR' if pwr else 'U',H if pwr else ''),('Value',n,''),('Footprint','',H),('Datasheet','',H),('Description','',H)))
        return f'(symbol {q(pre+n)} {"(power) " if pwr else ""}{hd}(pin_names (offset 0.7){hn}) (exclude_from_sim no) (in_bom {"no" if pwr or n in("PAD_R","ANT") else "yes"}) (on_board yes) {pr}(symbol {q(n+"_0_1")} {gfx(g)}) (symbol {q(n+"_1_1")} '+' '.join(f'(pin {tp} line (at {mm(x)} {mm(y)} {a}) (length {mm(l)}) (name {q(t)} {eff(1.27)}) (number {q(m)} {eff(1.1)}))' for m,x,y,a,l,t in pn)+'))'
    open(O+'/tealight.kicad_sym','w').write('(kicad_symbol_lib (version 20231120) (generator "tealight_gen") (generator_version "8.0")\n'+'\n'.join(symdef(n,'') for n in SY)+'\n)\n')
    s=[f'(kicad_sch (version 20231120) (generator "tealight_gen") (generator_version "8.0") (uuid {q(ROOT)}) (paper "A3")',f'(title_block (title "LED tealight candle") (date "{DATE}") (rev "{REV}") (comment 1 "EFR32BG22 Bluetooth LE, TPS62740 step-down, TP4057 charger"))','(lib_symbols '+'\n'.join(symdef(n,'tealight:') for n in SY)+')']
    for ref,kd,x,y,_ in E_:
        pwr=SY[kd][3];val=(kd if pwr else P2[ref][0]);H=' (hide yes)'
        if pwr:pr=[('Reference',ref,x,y,H,''),('Value',kd,x,y+1.9 if kd=='GND' else y-1.6,H if kd=='PWR_FLAG' else '','')]
        elif SY[kd][2]:
            t=min(b_ for _,p_,_,_ in SY[kd][0] for b_ in(-p_[1],));pr=[('Reference',ref,x,y+t-1.5,'',''),('Value',val,x,y+t-.6,'','')]
        elif kd.endswith(('_H','_HR')):pr=[('Reference',ref,x,y-1.5,'',''),('Value',val,x,y+1.3,'','')]
        elif kd=='PAD_R':pr=[('Reference',ref,x-1.4,y-.45,'',' (justify right)'),('Value',val,x-1.4,y+.5,'',' (justify right)')]
        elif kd=='ANT':pr=[('Reference',ref,x+2.6,y-1.3,'',' (justify left)'),('Value',val,x+2.6,y-.4,'',' (justify left)')]
        elif kd=='XTAL':pr=[('Reference',ref,x-1.4,y-.45,'',' (justify right)'),('Value',val,x-1.4,y+.5,'',' (justify right)')]
        else:
            o={'NMOS':1.6,'LED_V':-1.3,'BAT_V':1.5,'D_CC':1.9}.get(kd,1.1);ju=' (justify right)' if o<0 else ' (justify left)';pr=[('Reference',ref,x+o,y-.45,'',ju),('Value',val,x+o,y+.5,'',ju)]
        if not pwr:pr+=[('Footprint','tealight:'+P2[ref][1],x,y,H,''),('Datasheet','',x,y,H,''),('Description',P2[ref][3],x,y,H,''),('MPN',P2[ref][4],x,y,H,'')]
        dnp='yes' if not pwr and P2[ref][5] else 'no';nb='no' if pwr or kd in('PAD_R','ANT') else 'yes'
        s.append(f'(symbol (lib_id {q("tealight:"+kd)}) (at {mm(x)} {mm(y)} 0) (unit 1) (exclude_from_sim no) (in_bom {nb}) (on_board yes) (dnp {dnp}) (uuid {q(U("sym"+ref))}) '+' '.join(f'(property {q(a)} {q(c)} (at {mm(X_)} {mm(Y_)} 0) {eff(1.27,j,h)})' for a,c,X_,Y_,h,j in pr)+' '+' '.join(f'(pin {q(m[0])} (uuid {q(U("sp"+ref+m[0]))}))' for m in SY[kd][1])+f' (instances (project "tealight" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))')
        if not pwr:
            for n,X_,Y_ in pins((ref,kd,x,y,0)):
                if P2[ref][2][n].startswith('unconnected-'):s.append(f'(no_connect (at {mm(X_)} {mm(Y_)}) (uuid {q(U("nc"+ref+n))}))')
    r=lambda p:(round(p[0],3),round(p[1],3));ends={}
    for i,(a,c) in enumerate(W_):
        s.append(f'(wire (pts (xy {mm(a[0])} {mm(a[1])}) (xy {mm(c[0])} {mm(c[1])})) (stroke (width 0) (type default)) (uuid {q(U(f"w{i}"))}))')
        for z in(a,c):ends[r(z)]=ends.get(r(z),0)+1
    for e in E_:
        for n,x,y in pins(e):ends[r((x,y))]=ends.get(r((x,y)),0)+1
    on=lambda p,a,b:((a[0]==b[0]==p[0] and min(a[1],b[1])<p[1]<max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<p[0]<max(a[0],b[0])))
    J=[p for p,c in ends.items() if c+2*sum(on(p,r(a),r(b_)) for a,b_ in W_)>=3]
    for i,p in enumerate(J):s.append(f'(junction (at {mm(p[0])} {mm(p[1])}) (diameter 0) (color 0 0 0 0) (uuid {q(U(f"j{i}"))}))')
    for i,(n,x,y,d) in enumerate(LB):
        if d=='n':s.append(f'(label {q(n)} (at {mm(x)} {mm(y)} 0) (fields_autoplaced yes) {eff(1.27," (justify left bottom)")} (uuid {q(U(f"l{i}"))}))')
        else:s.append(f'(global_label {q(n)} (shape bidirectional) (at {mm(x)} {mm(y)} {0 if d=="r" else 180}) (fields_autoplaced yes) {eff(1.27," (justify "+("left" if d=="r" else "right")+")")} (uuid {q(U(f"l{i}"))}))')
    for i,(t,x,y,z,bo) in enumerate(TX):s.append(f'(text {q(t).replace(chr(92)*2+"n",chr(92)+"n")} (exclude_from_sim no) (at {mm(x)} {mm(y)} 0) (effects (font (size {z} {z}){" (bold yes)" if bo else ""}) (justify left top)) (uuid {q(U(f"tx{i}"))}))')
    s.append('(sheet_instances (path "/" (page "1")))');open(O+'/tealight.kicad_sch','w').write('\n'.join(s)+'\n)\n')
    for a,b_,e_ in(('fp','fp_lib_table','tealight.pretty'),('sym','sym_lib_table','tealight.kicad_sym')):open(f'{O}/{a}-lib-table','w').write(f'({b_} (version 7)\n  (lib (name "tealight")(type "KiCad")(uri "${{KIPRJMOD}}/{e_}")(options "")(descr ""))\n)\n')
    cl=lambda n,w_,pr:{"name":n,"clearance":.14,"track_width":w_,"via_diameter":.5,"via_drill":.3,"microvia_diameter":.3,"microvia_drill":.1,"diff_pair_gap":.25,"diff_pair_width":.2,"diff_pair_via_gap":.25,"line_style":0,"wire_width":6,"bus_width":12,"pcb_color":"rgba(0, 0, 0, 0.000)","schematic_color":"rgba(0, 0, 0, 0.000)","priority":pr}
    json.dump({"board":{"design_settings":{"defaults":{},"rules":{"min_clearance":.13,"min_track_width":.2,"min_via_diameter":.5,"min_via_annular_width":.1,"min_through_hole_diameter":.3,"min_hole_to_hole":.25,"min_hole_clearance":.2,"min_copper_edge_clearance":.3},"track_widths":[0,.2,.3,.4,.5],"via_dimensions":[{"diameter":0,"drill":0},{"diameter":.5,"drill":.3}]}},"meta":{"filename":"tealight.kicad_pro","version":1},"net_settings":{"classes":[cl("Default",.2,2147483647),cl("Power",.4,0)],"meta":{"version":3},"netclass_patterns":[{"netclass":"Power","pattern":n} for n in('GND','VBAT','VDD','VCHG','VDCDC')]},"schematic":{"legacy_lib_dir":"","legacy_lib_list":[]},"sheets":[[ROOT,"Root"]],"text_variables":{}},open(O+'/tealight.kicad_pro','w'),indent=2)
    print('written, junctions',len(J))
    # ground fill: KiCad's own, if its Python module is there; otherwise the one calculated above stays
    import subprocess
    if subprocess.run(['/usr/bin/python3','fill.py',O+'/tealight.kicad_pcb']).returncode:print('NOTE: KiCad fill not used, press B in KiCad before making Gerbers')

import json,math,uuid,sys,os,csv,shutil
from design import *
seed=sys.argv[1];pos={r:tuple(v) for r,v in json.load(open(f'pl{seed}.json')).items()};rt=json.load(open(f'rt{seed}.json'))
_s=set();rt['vias']=[v for v in rt['vias'] if tuple(v) not in _s and not _s.add(tuple(v))]
O='out/tealight_kicad';shutil.rmtree(O,ignore_errors=True);os.makedirs(O+'/tealight.pretty')
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'tealight/'+s))
q=lambda s:'"'+str(s).replace('\\','\\\\').replace('"','\\"')+'"'
f=lambda v:('%.4f'%v).rstrip('0').rstrip('.') if abs(v)>5e-5 else '0'
ROOT=U('root');S0=100.0
allp=dict(P)
for j,(n,r,w) in RINGS.items(): allp[j]=({'J1':'GND','J2':'VCHG 5V','J3':'UPDI','J4':'VTG'}[j],'Ring_'+j,{'1':n},'Pogo contact on PCB, bottom side','PCB feature',False)
nets=sorted({n for p in allp.values() for n in p[2].values() if n});ni={n:i+1 for i,n in enumerate(nets)}
# ---------- footprints
def eff(s,j='',hide=''): return f'(effects (font (size {s} {s}) (thickness {f(s*.15)})){j}{hide})'
def silk(fp):
    c=lambda x,y:f'(fp_circle (center {x} {y}) (end {x+.15} {y}) (stroke (width 0.15) (type solid)) (fill solid) (layer "F.SilkS"))'
    l=lambda x,h:f'(fp_line (start {x} {-h}) (end {x} {h}) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))'
    if fp.startswith('SOIC'):return c(-1.3,-2.2)
    if fp=='SOT-23-6':return c(-.3,-1.1)
    if fp=='XTAL_3225':return c(0,1.3)
    if fp=='LED_1210_4P':return l(-.6,.9)
    if fp=='SOD-123':return l(-.8,.7)
    if fp=='SOD-323':return l(-.5,.5)
    if fp=='LED_0603':return l(-.15,.4)
    return ''
def body(name,netmap,ang,key):
    s=[]
    if name.startswith('Ring_'):
        n,r,w=RINGS[name[5:]];nt=f' (net {ni[n]} {q(n)})' if netmap else ''
        if r==0:s.append(f'(pad "1" smd circle (at 0 0) (size {2*w} {2*w}) (layers "B.Cu" "B.Mask"){nt} (uuid {q(U(key+"p1"))}))')
        else:s.append(f'(pad "1" smd custom (at {f(r)} 0) (size {w} {w}) (layers "B.Cu" "B.Mask"){nt} (options (clearance outline) (anchor circle)) (primitives (gr_circle (center {f(-r)} 0) (end 0 0) (width {w}) (fill none))) (uuid {q(U(key+"p1"))}))')
        return s
    ps,w,h=FP[name]
    s.append(f'(fp_rect (start {f(-w/2)} {f(-h/2)}) (end {f(w/2)} {f(h/2)}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(U(key+"cy"))}))')
    s.append(f'(fp_rect (start {f(-w/2+.3)} {f(-h/2+.2)}) (end {f(w/2-.3)} {f(h/2-.2)}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid {q(U(key+"fb"))}))')
    k=silk(name)
    if k:s.append(k[:-1]+f' (uuid {q(U(key+"sk"))}))')
    for n,x,y,pw,ph in ps:
        v=netmap.get(n) if netmap else None
        nt=f' (net {ni[v]} {q(v)})' if v else ''
        sh='rect' if (name=='WirePads' and n=='1') else 'roundrect'
        rr='' if sh=='rect' else ' (roundrect_rratio 0.15)'
        lay='"F.Cu" "F.Mask"' if name in('WirePads','TP_1.2') else '"F.Cu" "F.Paste" "F.Mask"'
        s.append(f'(pad {q(n)} smd {sh} (at {f(x)} {f(y)}{" "+str(ang) if ang else ""}) (size {pw} {ph}) (layers {lay}){rr}{nt} (uuid {q(U(key+"p"+n))}))')
    return s
def footprint(name,ref=None):
    lib=ref is None;p=None if lib else allp[ref];back=name.startswith('Ring_')
    x,y,a_=(0,0,0) if lib or back else pos[ref];L='B' if back else 'F';key=(ref or 'lib'+name)
    j=' (justify mirror)' if back else ''
    s=[f'(footprint {q(name if lib else "tealight:"+name)}']
    if lib:s.append('(version 20240108) (generator "tealight_gen") (generator_version "8.0")')
    s.append(f'(layer "{L}.Cu")')
    if not lib:s.append(f'(uuid {q(U(key+"fp"))}) (at {f(S0+x)} {f(S0+y)}{" "+str(a_) if a_ else ""})')
    s.append(f'(property "Reference" {q("REF**" if lib else ref)} (at 0 0 {a_}) (layer "{L}.Fab") (uuid {q(U(key+"r"))}) {eff(.6,j)})')
    s.append(f'(property "Value" {q(name if lib else p[0])} (at 0 1 {a_}) (layer "{L}.Fab") hide yes (uuid {q(U(key+"v"))}) {eff(.5,j)})'.replace(' hide yes (uuid',' (hide yes) (uuid'))
    if not lib:s.append(f'(path "/{U("sym"+ref)}") (sheetname "Root") (sheetfile "tealight.kicad_sch")')
    at='smd'
    if back or name in('TP_1.2',):at='smd exclude_from_pos_files exclude_from_bom'
    if not lib and p[5]:at='smd dnp'
    s.append(f'(attr {at})');s+=body(name,None if lib else p[2],a_,key)
    return '\n  '.join(s)+'\n)'
for n in sorted({p[1] for p in allp.values()}):open(f'{O}/tealight.pretty/{n}.kicad_mod','w').write(footprint(n)+'\n')
# ---------- pcb
b=['(kicad_pcb (version 20240108) (generator "tealight_gen") (generator_version "8.0")','(general (thickness 1.6) (legacy_teardrops no))','(paper "A4")','(title_block (title "LED tealight candle") (date "2026-12-28") (rev "2.5"))',
'(layers (0 "F.Cu" signal) (1 "In1.Cu" power "GND") (2 "In2.Cu" power "GND2") (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments") (44 "Edge.Cuts" user) (45 "Margin" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user))',
'(setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no) (aux_axis_origin 100 100))','(net 0 "")']
b+=[f'(net {i} {q(n)})' for n,i in ni.items()]
b+=[footprint(p[1],r) for r,p in allp.items()]
b.append(f'(gr_circle (center 100 100) (end 118 100) (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts") (uuid {q(U("edge"))}))')
b.append(f'(gr_text "TEALIGHT v2.5" (at 100 84.35) (layer "F.Fab") (uuid {q(U("t1"))}) {eff(.8)})')
tr=[(n,l,A,B,w) for n,l,A,B,w in rt['tr']]
from labels import place as _pl
LB,LM=_pl(pos,rt['vias']);print('silk labels',len(LB),'no room:',LM)
for i,(t,x,y,a_) in enumerate(LB):b.append(f'(gr_text {q(t)} (at {f(S0+x)} {f(S0+y)}{" "+str(a_) if a_ else ""}) (layer "F.SilkS") (uuid {q(U(f"lb{i}"))}) {eff(.8)})')
# antenna: feed + square-wave meander
r1,r2=14.75,17.2;pts=[(0,12.575),(0,r1)];r=r1;ang=90;ST=290/29
for k in range(29):
    for m in range(1,5):
        t=math.radians(ang+ST*m/4);pts.append((r*math.cos(t),r*math.sin(t)))
    ang+=ST
    if k<28:
        r=r1+r2-r;t=math.radians(ang);pts.append((r*math.cos(t),r*math.sin(t)))
ant=sum(math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1));print('antenna length mm',round(ant,1))
tr+=[('ANT_FEED',0,pts[i],pts[i+1],.5) for i in range(len(pts)-1)]
for i,(n,l,A,B,w) in enumerate(tr):b.append(f'(segment (start {f(S0+A[0])} {f(S0+A[1])}) (end {f(S0+B[0])} {f(S0+B[1])}) (width {w}) (layer "{["F.Cu","In2.Cu"][l]}") (net {ni[n]}) (uuid {q(U(f"t{i}"))}))')
for i,(n,x,y) in enumerate(rt['vias']):b.append(f'(via (at {f(S0+x)} {f(S0+y)}) (size 0.5) (drill 0.3) (layers "F.Cu" "B.Cu") (net {ni[n]}) (uuid {q(U(f"v{i}"))}))')
z=' '.join(f'(xy {f(S0+RG*math.cos(math.radians(5*k)))} {f(S0+RG*math.sin(math.radians(5*k)))})' for k in range(72))
b.append(f'(zone (net {ni[G]}) (net_name "GND") (layer "In1.Cu") (uuid {q(U("z1"))}) (name "GND plane") (hatch edge 0.5) (connect_pads (clearance 0.2)) (min_thickness 0.2) (filled_areas_thickness no) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4)) (polygon (pts {z})))')
b.append(f'(zone (net {ni[G]}) (net_name "GND") (layer "In2.Cu") (uuid {q(U("z3"))}) (name "GND plane 2") (hatch edge 0.5) (connect_pads (clearance 0.2)) (min_thickness 0.2) (filled_areas_thickness no) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4)) (polygon (pts {z})))')
b.append(f'(zone (net {ni[G]}) (net_name "GND") (layer "F.Cu") (uuid {q(U("z2"))}) (name "GND top") (hatch edge 0.5) (priority 1) (connect_pads (clearance 0.25)) (min_thickness 0.25) (filled_areas_thickness no) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4)) (polygon (pts {z})))')
open(O+'/tealight.kicad_pcb','w').write('\n'.join(b)+'\n)\n')
# ---------- symbols
def pin(n,name,x,y,a,ln=2.54,t='passive'):return f'(pin {t} line (at {f(x)} {f(y)} {a}) (length {ln}) (name {q(name)} {eff(1.27)}) (number {q(n)} {eff(1.0)}))'
ln=lambda *p:'(polyline (pts '+' '.join(f'(xy {f(x)} {f(y)})' for x,y in p)+') (stroke (width 0.2) (type default)) (fill (type none)))'
rc=lambda x,y:f'(rectangle (start {f(-x)} {f(y)}) (end {f(x)} {f(-y)}) (stroke (width 0.2) (type default)) (fill (type background)))'
two=[('1',-5.08,0,0),('2',5.08,0,180)]
tri=[ln((1.27,1.27),(1.27,-1.27),(-1.27,0),(1.27,1.27)),ln((-1.27,1.27),(-1.27,-1.27)),ln((-2.54,0),(-1.27,0)),ln((1.27,0),(2.54,0))]
ICN={'TP4057':['~{CHRG}','GND','BAT','VCC','~{STDBY}','PROG'],'XC6206':['VSS','VOUT','VIN'],'ATtiny412':['VDD','PA6','PA7','PA1','PA2','PA0/UPDI','PA3','GND'],'CMT2210LB':['SDA','SCL','DOUT','XIN','RFIN','GND','VDD','CSB']}
SY={'R':([rc(2.54,1.016)],two),'C':([ln((-.5,1.6),(-.5,-1.6)),ln((.5,1.6),(.5,-1.6)),ln((-2.54,0),(-.5,0)),ln((.5,0),(2.54,0))],two),
'L':([ln((-2.54,0),(-1.9,1),(-1.27,0),(-.6,1),(0,0),(.6,1),(1.27,0),(1.9,1),(2.54,0))],two),'D':(tri,two),'LED':(tri+[ln((0,1.6),(-1,2.9)),ln((1,1.6),(0,2.9))],two),
'Y':([rc(.6,1.6),ln((-1.2,1.4),(-1.2,-1.4)),ln((1.2,1.4),(1.2,-1.4)),ln((-2.54,0),(-1.2,0)),ln((1.2,0),(2.54,0))],[('1',-5.08,0,0),('3',5.08,0,180),('4',-5.08,-2.54,0),('2',5.08,-2.54,180)]),
'LED2':([ln(*[(x,y+1.27) for x,y in t]) for t in (((1.27,1),(1.27,-1),(-1.27,0),(1.27,1)),((-1.27,1),(-1.27,-1)),((-2.54,0),(-1.27,0)),((1.27,0),(2.54,0)))]+[ln(*[(x,y-1.27) for x,y in t]) for t in (((1.27,1),(1.27,-1),(-1.27,0),(1.27,1)),((-1.27,1),(-1.27,-1)),((-2.54,0),(-1.27,0)),((1.27,0),(2.54,0)))],[('1',-5.08,1.27,0),('2',-5.08,-1.27,0),('3',5.08,1.27,180),('4',5.08,-1.27,180)]),
'BAT':([ln((-.5,2),(-.5,-2)),ln((.5,1),(.5,-1)),ln((-2.54,0),(-.5,0)),ln((.5,0),(2.54,0)),ln((-2,1.2),(-1.2,1.2)),ln((-1.6,1.6),(-1.6,.8))],two),
'NMOS':([ln((-2.54,0),(-1.4,0),(-1.4,1.8)),ln((-1.4,0),(-1.4,-1.8)),ln((-.7,2.2),(-.7,-2.2)),ln((-.7,1.6),(1.27,1.6),(1.27,2.54),(2.54,2.54)),ln((-.7,-1.6),(1.27,-1.6),(1.27,-2.54),(2.54,-2.54)),ln((1.27,-1.6),(1.27,0),(-.7,0)),ln((-.7,0),(0,.5)),ln((-.7,0),(0,-.5))],[('1',-5.08,0,0),('3',5.08,2.54,180),('2',5.08,-2.54,180)]),
'PAD':([rc(2.54,1.016)],[('1',5.08,0,180)])}
for k,v in ICN.items():
    m=len(v)//2;pl=[(str(i+1),-12.7,3.81-2.54*i,0) for i in range(m)]+[(str(2*m-i),12.7,3.81-2.54*i,180) for i in range(m)]
    h=6.35
    if k=='XC6206':pl=[('3',-12.7,3.81,0),('1',-12.7,-1.27,0),('2',12.7,3.81,180)]
    SY[k]=([rc(10.16,h)],pl)
def symdef(k,pre):
    g,pl=SY[k];ic=k in ICN;hide='' if ic else ' (hide yes)'
    nm=lambda n:ICN[k][int(n)-1] if ic else {'NMOS':{'1':'G','2':'S','3':'D'},'D':{'1':'K','2':'A'},'LED':{'1':'K','2':'A'},'LED2':{'1':'K_GRN','2':'K_RED','3':'A_GRN','4':'A_RED'},'BAT':{'1':'+','2':'-'}}.get(k,{}).get(n,n)
    hn='(pin_numbers hide) ' if k in('R','C','L') else ''
    return f'(symbol {q(pre+k)} {hn}(pin_names (offset 0.5){"" if ic else " hide"}) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 10 0) {eff(1.27)}) (property "Value" {q(k)} (at 0 -10 0) {eff(1.27)}) (property "Footprint" "" (at 0 0 0) {eff(1.27,"",hide=" (hide yes)")}) (property "Datasheet" "" (at 0 0 0) {eff(1.27,"",hide=" (hide yes)")}) (property "Description" "" (at 0 0 0) {eff(1.27,"",hide=" (hide yes)")}) (symbol {q(k+"_0_1")} {" ".join(g)}) (symbol {q(k+"_1_1")} {" ".join(pin(n,nm(n),x,y,a) for n,x,y,a in pl)}))'
def kind(r):
    if r in('U1','U2','U3','U4'):return ['TP4057','XC6206','ATtiny412','CMT2210LB'][int(r[1])-1]
    if r[0]=='Q':return 'NMOS'
    if r[0]=='J' or r.startswith('TP'):return 'PAD'
    if r=='DS1':return 'LED2'
    if r=='LED1':return 'LED'
    return {'BT1':'BAT','Y1':'Y'}.get(r,r[0])
open(O+'/tealight.kicad_sym','w').write('(kicad_symbol_lib (version 20231120) (generator "tealight_gen") (generator_version "8.0")\n'+'\n'.join(symdef(k,'') for k in SY)+'\n)\n')
s=[f'(kicad_sch (version 20231120) (generator "tealight_gen") (generator_version "8.0") (uuid {q(ROOT)}) (paper "A3")','(title_block (title "LED tealight candle") (date "2026-12-28") (rev "2.5") (comment 1 "Nets joined by global labels. TBD parts are tuned on the bench."))','(lib_symbols '+'\n'.join(symdef(k,'tealight:') for k in SY)+')']
gd=1.27;sn=lambda v:round(v/gd)*gd
def put(r,x,y):
    x,y=sn(x),sn(y);v,fp,nm,desc,mpn,dnp=allp[r];k=kind(r);ic=k in ICN;h=7.8 if ic else 4.3 if k in('NMOS','LED2') else 3
    H=' (hide yes)'
    pr=[('Reference',r,x-(0 if not ic else 0),y-h-(1.8 if ic or k=='NMOS' else 0),'') if (ic or k=='NMOS') else ('Reference',r,x-4,y-h+.2,''),('Value',v,x,y-h,'') if (ic or k=='NMOS') else ('Value',v,x+4+max(0,len(v)-6)*.45,y-h+.2,''),('Footprint','tealight:'+fp,x,y,H),('Datasheet','',x,y,H),('Description',desc,x,y,H),('MPN',mpn,x,y,H)]
    if v=='L128-1890HA35000B1':pr[1]=('Value',v,x+15,y-h+.2,'')
    t=f'(symbol (lib_id {q("tealight:"+k)}) (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if k=="PAD" else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid {q(U("sym"+r))}) '
    t+=' '.join(f'(property {q(a)} {q(c)} (at {f(X)} {f(Y)} 0) {eff(1.27,"",h_)})' for a,c,X,Y,h_ in pr)
    t+=' '.join(f'(pin {q(n)} (uuid {q(U("sp"+r+n))}))' for n,*_ in SY[k][1])+f' (instances (project "tealight" (path "/{ROOT}" (reference {q(r)}) (unit 1)))))'
    s.append(t)
    for n,px,py,a_ in SY[k][1]:
        X,Y=x+px,y-py;d=-2.54 if px<0 else 2.54;net=nm.get(n)
        if net is None:s.append(f'(no_connect (at {f(X)} {f(Y)}) (uuid {q(U("nc"+r+n))}))');continue
        s.append(f'(wire (pts (xy {f(X)} {f(Y)}) (xy {f(X+d)} {f(Y)})) (stroke (width 0) (type default)) (uuid {q(U("w"+r+n))}))')
        s.append(f'(global_label {q(net)} (shape passive) (at {f(X+d)} {f(Y)} {180 if d<0 else 0}) (fields_autoplaced yes) {eff(1.27," (justify "+("right" if d<0 else "left")+")")} (uuid {q(U("gl"+r+n))}))')
def text(t,x,y,z=1.6):s.append(f'(text {q(t).replace(chr(92)*2+"n",chr(92)+"n")} (exclude_from_sim no) (at {f(x)} {f(y)} 0) {eff(z," (justify left top)")} (uuid {q(U("tx"+t[:30]))}))')
BL=[('A. Pogo contacts and charger',15,20,['U1'],['J1','J2','J3','J4'],['D1','C1','C2','R2','R3','R4','DS1','BT1','R1','R7']),
('B. 3.3 V regulator',150,20,['U2'],[],['C4']),
('C. Microcontroller, dock sense, flame LED',285,20,['U3'],[],['C5','R5','R6','R11','LED1']),
('D. 433.92 MHz receiver and antenna match',15,160,['U4'],['TP1','TP2','TP3','TP4','TP5'],['C7','C8','R8','Y1','L3','C12','L2','C13'])]
for t,x0,y0,ic,sm,pas in BL:
    text(t,x0,y0-6,2.5);y=y0+16
    for r in ic:put(r,x0+32,y);y+=32
    for r in sm:put(r,x0+22,y-6);y+=10.16
    for i,r in enumerate(pas):put(r,x0+92,y0+6+i*10.16)
text('Notes, v2.5\n\n1. U2 always runs (about 1 uA). Firmware sees docking on PA6 (DOCK high) and switches the flame LED off.\n2. Undocking (DOCK falling) starts the 15 s pairing window. Charging ends storage mode.\n3. PA2 powers the receiver: high = on, low = off. Allow 3 ms start-up. No pull-up on PA1 while it is off.\n4. PA3 drives the flame LED through R11. Stay below 10 mA.\n5. U1 must be a 4.2 V version (TPOWER). The UMW part charges to 4.24 V.\n6. TP2-TP5 are for the optional CMOSTEK USB programmer. Hold PA2 high while using it.\n7. RF parts L2, L3, C12, C13 are start values. Tune with battery and shell fitted.\n\nPogo rings J1-J4, inside to outside: GND, VCHG, UPDI, VTG (target voltage through 10k).\nLED1 and BT1 connect by wire. Square pad is pin 1 (LED cathode, battery +).',150,160,1.6)
s.append('(sheet_instances (path "/" (page "1")))')
open(O+'/tealight.kicad_sch','w').write('\n'.join(s)+'\n)\n')
open(O+'/fp-lib-table','w').write('(fp_lib_table (version 7)\n  (lib (name "tealight")(type "KiCad")(uri "${KIPRJMOD}/tealight.pretty")(options "")(descr ""))\n)\n')
open(O+'/sym-lib-table','w').write('(sym_lib_table (version 7)\n  (lib (name "tealight")(type "KiCad")(uri "${KIPRJMOD}/tealight.kicad_sym")(options "")(descr ""))\n)\n')
cl=lambda n,w,pr:{"name":n,"clearance":.15,"track_width":w,"via_diameter":.5,"via_drill":.3,"microvia_diameter":.3,"microvia_drill":.1,"diff_pair_gap":.25,"diff_pair_width":.2,"diff_pair_via_gap":.25,"line_style":0,"wire_width":6,"bus_width":12,"pcb_color":"rgba(0, 0, 0, 0.000)","schematic_color":"rgba(0, 0, 0, 0.000)","priority":pr}
json.dump({"board":{"design_settings":{"defaults":{},"rules":{"min_clearance":.15,"min_track_width":.2,"min_via_diameter":.5,"min_via_annular_width":.1,"min_through_hole_diameter":.3,"min_hole_to_hole":.25,"min_hole_clearance":.2,"min_copper_edge_clearance":.3},"track_widths":[0,.2,.3,.5],"via_dimensions":[{"diameter":0,"drill":0},{"diameter":.5,"drill":.3}]}},"meta":{"filename":"tealight.kicad_pro","version":1},"net_settings":{"classes":[cl("Default",.2,2147483647),cl("Power",.3,0)],"meta":{"version":3},"netclass_patterns":[{"netclass":"Power","pattern":n} for n in('GND','VBAT','3V3','VCHG','VCHG_5V','RF_VDD')]},"schematic":{"legacy_lib_dir":"","legacy_lib_list":[]},"sheets":[[ROOT,"Root"]],"text_variables":{}},open(O+'/tealight.kicad_pro','w'),indent=2)
# ---------- BOM

fx={'USD':.86,'GBP':1.15,'EUR':1.0}
SRC={ # key ref:(supplier,order no,price,cur,basis,alternative)
'U1':('LCSC','C440390',.0734,'USD','listed, 10+',''),'U2':('LCSC','C5446',.1118,'USD','listed, 5+',''),
'U3':('Farnell','3018708',.349,'GBP','listed, 1+','Mouser ATTINY412-SSN, EUR 0.497'),'U4':('LCSC','C177240',.30,'USD','estimate; volume price $0.155',''),
'Y1':('LCSC','C2981696',.0954,'USD','listed, 5+','LCSC 3TJ427138NYFBC, 12 pF'),'DS1':('LCSC','C115448',.08,'USD','estimate; volume price $0.032','TME, about $0.13'),
'LED1':('Mouser','997-L1281890HA35B1',.196,'GBP','listed, 1+','DigiKey, $0.22; LCSC C17341625 out of stock'),
'BT1':('Your source','',2.0,'EUR','your figure',''),'D1':('LCSC','C8598',.028,'USD','listed',''),
'L3':('LCSC','C74308',.0111,'USD','listed, 20+',''),
'C1':('LCSC','C15850',.08,'USD','listed',''),'C5':('LCSC','C14663',.014,'USD','listed',''),'C8':('LCSC','C1588',.0089,'USD','listed',''),
'C12':('LCSC','C1634',.01,'USD','estimate',''),
'R1':('LCSC','C23179',.0023,'USD','listed',''),'R2':('LCSC','C23159',.0018,'USD','listed',''),'R6':('LCSC','C22809',.002,'USD','estimate',''),
'R7':('LCSC','C25804',.0018,'USD','listed',''),'R11':('LCSC','C22775',.002,'USD','estimate',''),'L2':('LCSC','C21189',.003,'USD','estimate','')}
gr={}
for r,p in P.items():
    if r.startswith('TP'):continue
    gr.setdefault((p[0],p[1],p[5]),[]).append(r)
pk={'WirePads':'off-board, wired','R_0603':'0603','C_0805':'0805','LED_1210_4P':'1210, 4 pads','XTAL_3225':'3225, 4 pads'}
tot=0;miss=[];n=0
with open(O+'/tealight_BOM.csv','w',newline='') as fh:
    w=csv.writer(fh);w.writerow(['References','Qty','Value','Package','Manufacturer part','Description','Supplier','Order number','Unit price','Currency','Price basis','EUR per candle','Alternative','Fit','Footprint'])
    for (v,fp,d),rs in gr.items():
        p=P[rs[0]];s_=next((SRC[r] for r in rs if r in SRC),None)
        if d:w.writerow([' '.join(rs),len(rs),v,pk.get(fp,fp),'',p[3],'','','','','','0.00','','DNP','tealight:'+fp]);continue
        if not s_:miss.append(rs);continue
        e=s_[2]*fx[s_[3]]*len(rs);tot+=e;n+=len(rs)
        w.writerow([' '.join(rs),len(rs),v,pk.get(fp,fp),p[4],'; '.join(dict.fromkeys(P[r][3] for r in rs)),s_[0],s_[1],s_[2],s_[3],s_[4],'%.3f'%e,s_[5],'Yes','tealight:'+fp])
    w.writerow(['PCB',1,'36 mm round, 4-layer, ENIG','','','','PCB maker','',1.5,'EUR','estimate, small quantity','1.500','','Yes','']);tot+=1.5
    w.writerow(['','','','','','Total excluding shell, wire, shipping, VAT and minimum quantities. Assumes USD 0.86 and GBP 1.15 to EUR.','','','','','','%.2f'%tot,'','',''])
print('BOM total',round(tot,2),'lines',len(gr),'fitted parts',n,'missing',miss)

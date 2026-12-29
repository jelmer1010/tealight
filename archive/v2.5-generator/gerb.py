import json,math,os,csv,shutil
import numpy as np
from scipy import ndimage as nd
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from check_parse import parse,ch
from labels import strokes
O='out/';K=O+'tealight_kicad/';D=O+'jlcpcb/';shutil.rmtree(D,ignore_errors=True);os.makedirs(D+'g')
Fl=float;b=parse(open(K+'tealight.kicad_pcb').read());name={n[1]:n[2] for n in ch(b,'net')}
PAD=[];RING=[];parts={}
for fp in ch(b,'footprint'):
    ref=[p[2] for p in ch(fp,'property') if p[1]=='Reference'][0];a=[Fl(v) for v in ch(fp,'at')[0][1:]]+[0];t=math.radians(a[2]);parts[ref]=(a[0]-100,a[1]-100,a[2])
    tr=lambda x,y:(a[0]-100+x*math.cos(t)+y*math.sin(t),a[1]-100-x*math.sin(t)+y*math.cos(t))
    parts[ref]+=([],)
    for z in ch(fp,'fp_circle'):
        c=ch(z,'center')[0];parts[ref][3].append(('dot',tr(Fl(c[1]),Fl(c[2]))))
    for z in ch(fp,'fp_line'):
        s,e=ch(z,'start')[0],ch(z,'end')[0];parts[ref][3].append(('line',tr(Fl(s[1]),Fl(s[2])),tr(Fl(e[1]),Fl(e[2]))))
    for p in ch(fp,'pad'):
        q=[Fl(v) for v in ch(p,'at')[0][1:]]+[0];w,h=map(Fl,ch(p,'size')[0][1:]);n=ch(p,'net');n=n[0][2] if n else f'NC{ref}{p[1]}'
        if p[3]=='custom':g=ch(ch(p,'primitives')[0],'gr_circle')[0];RING.append((n,abs(Fl(ch(g,'center')[0][1])),w))
        elif p[3]=='circle':RING.append((n,0,w))
        else:
            if round(q[2]%180)==90:w,h=h,w
            x,y=tr(q[0],q[1]);PAD.append((ref,p[1],n,x,y,w,h,'F.Paste' in ch(p,'layers')[0]))
SEG=[(name[ch(g,'net')[0][1]],ch(g,'layer')[0][1],*[Fl(v)-100 for v in ch(g,'start')[0][1:]+ch(g,'end')[0][1:]],Fl(ch(g,'width')[0][1])) for g in ch(b,'segment')]
VIA=[(name[ch(v,'net')[0][1]],*[Fl(q)-100 for q in ch(v,'at')[0][1:]]) for v in ch(b,'via')]
TXT=[(t[1],Fl(ch(t,'at')[0][1])-100,Fl(ch(t,'at')[0][2])-100,int(float((ch(t,'at')[0]+['0'])[3]))) for t in ch(b,'gr_text') if ch(t,'layer')[0][1]=='F.SilkS']
# ---- top pour as smooth polygons from a signed distance field
R=13.5;st=.04;ax=np.arange(-14,14+st/2,st);X,Y=np.meshgrid(ax,ax);d=R-np.hypot(X,Y);C=.25
for ref,num,n,x,y,w,h,_ in PAD:
    if (ref,num)==('U1','2'):continue   # solid connection for charger heat
    d=np.minimum(d,np.hypot(np.maximum(abs(X-x)-w/2,0),np.maximum(abs(Y-y)-h/2,0))-C)
def sd(x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1;L=dx*dx+dy*dy;t=np.clip(((X-x1)*dx+(Y-y1)*dy)/L,0,1) if L else 0;return np.hypot(X-x1-t*dx,Y-y1-t*dy)
for n,l,x1,y1,x2,y2,w in SEG:
    if l=='F.Cu' and n!='GND':d=np.minimum(d,sd(x1,y1,x2,y2)-w/2-C)
for n,x,y in VIA:
    if n!='GND':d=np.minimum(d,np.hypot(X-x,Y-y)-.25-C)
core=d>=.125                                  # min copper width 0.25
grow=.125-nd.distance_transform_edt(~core)*st  # opening by reconstruction of discs
f=np.minimum(d,np.where(core,1,grow))
lab,k=nd.label(f>0);keep=set()
for n,x,y in VIA:
    if n=='GND' and math.hypot(x,y)<R-.3:keep.add(lab[int(round((y+14)/st)),int(round((x+14)/st))])
keep.discard(0);f=np.where(np.isin(lab,list(keep))|(f<=0),f,-.01)
print('pour islands',k,'kept',len(keep),'area mm2',round((f>0).sum()*st*st,1))
cs=plt.contour(X,Y,f,levels=[0.0]);polys=[p for p in cs.allsegs[0] if len(p)>3]
def area(p):x,y=p[:,0],p[:,1];return .5*np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))
def simp(p,e=.008):
    p=[tuple(q) for q in p];out=[p[0]]
    i=0
    while i<len(p)-1:
        j=min(len(p)-1,i+40)
        while j>i+1:
            A,B=p[i],p[j];L=math.dist(A,B) or 1e-9
            if max(abs((B[0]-A[0])*(A[1]-q[1])-(A[0]-q[0])*(B[1]-A[1]))/L for q in p[i+1:j])<e:break
            j-=1
        out.append(p[j]);i=j
    return out
polys.sort(key=lambda p:-abs(area(p)))
def inside(p): # does copper lie inside this contour?
    from matplotlib.path import Path
    x,y=p[0];gx=[(x+dx*st*.75,y+dy*st*.75) for dx in(-1,0,1) for dy in(-1,0,1)];P_=Path(p);v=[]
    for g in gx:
        if P_.contains_point(g):v.append(nd.map_coordinates(f,[[(g[1]+14)/st],[(g[0]+14)/st]],order=1)[0])
    return np.mean(v)>0 if v else True
POUR=[('D' if inside(p) else 'C',simp(p)) for p in polys]
# ---- gerber writer
class G:
    def __init__(s,func,pol='Positive'):s.ap={};s.b=[];s.func=func;s.pol=pol;s.cur=None
    def a(s,k):
        if k not in s.ap:s.ap[k]=10+len(s.ap)
        if s.cur!=k:s.cur=k;s.b.append(f'D{s.ap[k]}*')
    def c(s,x,y):return f'X{round(x*1e6)}Y{round(-y*1e6)}'
    def flash(s,k,x,y):s.a(k);s.b.append(s.c(x,y)+'D03*')
    def line(s,w,pts):
        s.a(('C',w));s.b.append(s.c(*pts[0])+'D02*');s.b+= [s.c(*p)+'D01*' for p in pts[1:]]
    def circle(s,w,r):
        s.a(('C',w));s.b+=[s.c(r,0)+'D02*','G75*','G03*',s.c(r,0)+f'I{round(-r*1e6)}J0D01*','G01*']
    def region(s,pts):s.b+=['G36*',s.c(*pts[0])+'D02*']+[s.c(*p)+'D01*' for p in pts[1:]]+([s.c(*pts[0])+'D01*'] if pts[0]!=pts[-1] else [])+['G37*']
    def pole(s,p):s.b.append(f'%LP{p}*%')
    def save(s,fn):
        h=['%TF.GenerationSoftware,tealight_gen,2.5*%',f'%TF.FileFunction,{s.func}*%',f'%TF.FilePolarity,{s.pol}*%','%FSLAX46Y46*%','%MOMM*%','%LPD*%','G01*']
        for k,i in s.ap.items():h.append(f'%ADD{i}C,{k[1]:.4f}*%' if k[0]=='C' else f'%ADD{i}R,{k[1]:.4f}X{k[2]:.4f}*%')
        open(D+'g/'+fn,'w').write('\n'.join(h+s.b+['M02*'])+'\n')
circ=[(R*math.cos(math.radians(2*i)),R*math.sin(math.radians(2*i))) for i in range(181)]
g=G('Copper,L1,Top')
for p,q in POUR:g.pole(p);g.region(q)
g.pole('D')
for p in PAD:g.flash(('R',p[5],p[6]),p[3],p[4])
for s in SEG:
    if s[1]=='F.Cu':g.line(s[6],[s[2:4],s[4:6]])
for v in VIA:g.flash(('C',.5),v[1],v[2])
g.save('tealight-F_Cu.gtl')
assert not [s for s in SEG if s[1]=='In2.Cu']
for ly,fn in(('L2','In1_Cu.g1'),('L3','In2_Cu.g2')):
    g=G(f'Copper,{ly},Inr');g.region(circ);g.pole('C')
    for v in VIA:
        if v[0]!='GND':g.flash(('C',.9),v[1],v[2])
    g.pole('D')
    for v in VIA:g.flash(('C',.5),v[1],v[2])
    g.save('tealight-'+fn)
def rings(g,e):
    for n,r,w in RING:
        if r==0:g.flash(('C',round(w+2*e,3)),0,0)
        else:g.circle(round(w+2*e,3),r)
g=G('Copper,L4,Bot');rings(g,0)
for v in VIA:g.flash(('C',.5),v[1],v[2])
g.save('tealight-B_Cu.gbl')
g=G('Soldermask,Top','Negative');[g.flash(('R',round(p[5]+.1,3),round(p[6]+.1,3)),p[3],p[4]) for p in PAD];g.save('tealight-F_Mask.gts')
g=G('Soldermask,Bot','Negative');rings(g,.05);g.save('tealight-B_Mask.gbs')
g=G('Paste,Top');[g.flash(('R',p[5],p[6]),p[3],p[4]) for p in PAD if p[7]];g.save('tealight-F_Paste.gtp')
g=G('Legend,Top')
for t in TXT:
    for s in strokes(*t):g.line(.15,s)
for r,p in parts.items():
    for s in p[3]:
        if s[0]=='dot':g.flash(('C',.45),*s[1])
        else:g.line(.15,[s[1],s[2]])
g.save('tealight-F_Silkscreen.gto')
G('Legend,Bot').save('tealight-B_Silkscreen.gbo')
g=G('Profile,NP');g.circle(.1,18);g.save('tealight-Edge_Cuts.gm1')
open(D+'g/tealight-PTH.drl','w').write('M48\n; FORMAT={-:-/ absolute / metric / decimal}\nFMAT,2\nMETRIC\nT1C0.300\n%\nG90\nG05\nT1\n'+''.join(f'X{v[1]:.3f}Y{-v[2]:.3f}\n' for v in VIA)+'M30\n')
shutil.make_archive(D+'tealight_v2.5_gerbers','zip',D+'g')
# ---- BOM + CPL
LC={r:x[7] for x in csv.reader(open(K+'tealight_BOM.csv')) if x[6]=='LCSC' for r in x[0].split()};LC['U3']='C1337190'
rows=[x for x in csv.reader(open(K+'tealight_BOM.csv')) if x[0] and x[0].split()[0] in LC]
JF={'R_0603':'0603','C_0805':'0805'}
with open(D+'tealight_BOM_JLCPCB.csv','w',newline='') as fh:
    w=csv.writer(fh);w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for x in rows:
        rs=x[0].split();fp=x[14].split(':')[1];w.writerow([x[2] if rs[0]!='U3' else 'ATTINY412-SSNR',','.join(rs),JF.get(fp,fp),LC[rs[0]]])
OFF={'SOT-23-6':180,'SOT-23':180,'SOIC-8':270};fpn={r:x[14].split(':')[1] for x in rows for r in x[0].split()}
with open(D+'tealight_CPL_JLCPCB.csv','w',newline='') as fh:
    w=csv.writer(fh);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r in sorted(fpn):x,y,a=parts[r][:3];w.writerow([r,f'{x:.3f}mm',f'{-y:.3f}mm','Top',int((a+OFF.get(fpn[r],0))%360)])
print('BOM refs',len(fpn),'pads',len(PAD),'vias',len(VIA),'labels',len(TXT))

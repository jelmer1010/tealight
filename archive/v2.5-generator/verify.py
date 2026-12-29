# independent: parse the zipped gerbers, rasterise, trace connectivity, compare with netlist
import zipfile,re,math,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from design import *
import json
Z=zipfile.ZipFile('out/jlcpcb/tealight_v2.5_gerbers.zip');print(sorted(Z.namelist()))
PX=50;H=19;N=2*H*PX
def ras(fn):
    im=Image.new('1',(N,N));d=ImageDraw.Draw(im);ap={};cur=None;pol=1;x=y=0;reg=None
    p=lambda x,y:((x+H)*PX,(H-y)*PX)
    for l in Z.read(fn).decode().split('\n'):
        m=re.match(r'%ADD(\d+)([CR]),([\d.]+)(?:X([\d.]+))?\*%',l)
        if m:ap[int(m[1])]=(m[2],float(m[3]),float(m[4] or m[3]));continue
        if l.startswith('%LP'):pol=int(l[3]=='D');continue
        if l=='G36*':reg=[];continue
        if l=='G37*':d.polygon([p(*q) for q in reg],fill=pol);reg=None;continue
        m=re.match(r'D(\d+)\*$',l)
        if m:cur=ap[int(m[1])];continue
        m=re.match(r'X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*',l)
        if not m:continue
        X,Y=int(m[1])/1e6,int(m[2])/1e6;op=m[5]
        def disk(a,b,r):q=p(a,b);d.ellipse([q[0]-r*PX,q[1]-r*PX,q[0]+r*PX,q[1]+r*PX],fill=pol)
        if reg is not None:reg.append((X,Y))
        elif op=='3':
            if cur[0]=='C':disk(X,Y,cur[1]/2)
            else:q=p(X,Y);d.rectangle([q[0]-cur[1]/2*PX,q[1]-cur[2]/2*PX,q[0]+cur[1]/2*PX,q[1]+cur[2]/2*PX],fill=pol)
        elif op=='1':
            if m[3]:
                cx,cy=x+int(m[3])/1e6,y+int(m[4])/1e6;r=math.hypot(x-cx,y-cy)
                for k in range(0,3600):t=k*math.pi/1800;disk(cx+r*math.cos(t),cy+r*math.sin(t),cur[1]/2)
            else:
                n=max(1,int(math.hypot(X-x,Y-y)*PX))
                for k in range(n+1):disk(x+(X-x)*k/n,y+(Y-y)*k/n,cur[1]/2)
        x,y=X,Y
    return np.array(im)
fs=['tealight-F_Cu.gtl','tealight-In1_Cu.g1','tealight-In2_Cu.g2','tealight-B_Cu.gbl'];L=[ras(f) for f in fs]
lab=[nd.label(a,np.ones((3,3)))[0] for a in L];off=0;par={}
def fd(i):
    par.setdefault(i,i)
    while par[i]!=i:i=par[i]
    return i
at=lambda l,x,y:(l,int(lab[l][int((H-y)*PX),int((x+H)*PX)]))
vs=[(float(m[1]),float(m[2])) for m in re.finditer(r'^X([-\d.]+)Y([-\d.]+)',Z.read('tealight-PTH.drl').decode(),re.M)]
for x,y in vs:
    c=[at(l,x,y) for l in range(4)];assert all(q[1] for q in c)
    for q in c[1:]:par[fd(q)]=fd(c[0])
pos={r:tuple(v) for r,v in json.load(open('pl21.json')).items()};net={}
for r in P:
    for n,x,y,w,h,v in pads(r,pos[r]):net.setdefault(v or f'NC{r}.{n}',set()).add(fd(at(0,x,-y)))
for j,(n,r,w) in RINGS.items():net[n].add(fd(at(3,r,0)))
net['ANT_FEED'].add(fd(at(0,14.75*math.cos(math.radians(100)),-14.75*math.sin(math.radians(100)))))
print('nets',len(net),'opens',[n for n,s in net.items() if len(s)>1],'pads off copper',[n for n,s in net.items() if any(q[1]==0 for q in s)])
own={}
for n,s in net.items():
    for q in s:own.setdefault(q,[]).append(n)
print('shorts',[v for v in own.values() if len(v)>1])
used={q for s in net.values() for q in s}
print('floating copper',sum(1 for l in range(4) for i in range(1,lab[l].max()+1) if fd((l,i)) not in used))
for l in range(4): # min spacing between different nets
    roots=np.array([0]+[hash(fd((l,i)))%99991+1 for i in range(1,lab[l].max()+1)])[lab[l]];mn=9
    for v in np.unique(roots)[1:]:
        o=(roots>0)&(roots!=v)
        if o.any():mn=min(mn,nd.distance_transform_edt(roots!=v)[o].min()/PX)
    print(fs[l],'min spacing between nets ~%.2f mm'%(mn-1/PX))
mask=ras('tealight-F_Mask.gts');silk=ras('tealight-F_Silkscreen.gto');print('silk on pads px',int((mask&silk).sum()))
bm=ras('tealight-B_Mask.gbs')
def expo(m,l): # every mask opening may only expose copper of one net
    ml,k=nd.label(m);bad=0;multi=0
    for i in range(1,k+1):
        ys,xs=np.nonzero(ml==i);r={fd((l,int(v))) for v in np.unique(lab[l][ys,xs]) if v};bad+=len(r)>1;multi+=len(r)==0
    return k,'expose 2 nets:',bad,'expose no copper:',multi
print('top mask openings',*expo(mask,0));print('bottom mask openings',*expo(bm,3))
fp=ras('tealight-F_Paste.gtp');print('paste outside mask px',int((fp&~mask).sum()))
def img(cu,mk,sk=None,flip=False):
    yy,xx=np.mgrid[0:N,0:N];bd=np.hypot(xx-N/2,yy-N/2)<18*PX;a=np.full((N,N,3),255,np.uint8);a[bd]=(12,84,58);a[bd&cu]=(24,120,80);a[bd&mk]=(190,175,120);a[bd&mk&cu]=(236,196,92)
    if sk is not None:a[sk]=(255,255,255)
    for x,y in vs:
        i,j=int((H-y)*PX),int((x+H)*PX);a[i-6:i+7,j-6:j+7]=(30,30,30)
    return a[:,::-1] if flip else a
Image.fromarray(np.hstack([img(L[0],mask,silk),img(L[3],bm,None,True)])).resize((2000,1000),Image.LANCZOS).save('out/jlcpcb/gerber_preview.png')

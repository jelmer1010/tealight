# reads the finished KiCad files back; uses nothing from the generator except the wanted parts list
import re,math,sys,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
O='../kicad/'
def parse(t):
    st=[[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)',t):
        if m[2]=='(':st.append([])
        elif m[2]==')':x=st.pop();st[-1].append(x)
        else:st[-1].append(m[1] if m[1] is not None else m[3])
    assert len(st)==1,'unbalanced';return st[0][0]
ch=lambda e,n:[x for x in e if isinstance(x,list) and x and x[0]==n];F=float
def nets_sch():
    s=parse(open(O+'tealight.kicad_sch').read());lib={x[1]:x for x in ch(ch(s,'lib_symbols')[0],'symbol')}
    r=lambda x,y:(round(F(x),2),round(F(y),2));par={}
    def fd(a):
        while par.setdefault(a,a)!=a:a=par[a]
        return a
    wires=[[r(*xy[1:]) for xy in ch(ch(w,'pts')[0],'xy')] for w in ch(s,'wire')];jn={r(*ch(j,'at')[0][1:3]) for j in ch(s,'junction')};nc={r(*ch(j,'at')[0][1:3]) for j in ch(s,'no_connect')}
    pins=[];tags=[]
    for y in ch(s,'symbol'):
        l=lib[ch(y,'lib_id')[0][1]];x0,y0=map(F,ch(y,'at')[0][1:3]);pr={p[1]:p[2] for p in ch(y,'property')}
        for sub in ch(l,'symbol'):
            for pn in ch(sub,'pin'):
                a=ch(pn,'at')[0];pt=r(x0+F(a[1]),y0-F(a[2]))
                if ch(l,'power'):
                    if pr['Value']!='PWR_FLAG':tags.append((pt,pr['Value']))
                else:pins.append((pr['Reference'],ch(pn,'number')[0][1],pt))
    for n in('global_label','label'):tags+=[(r(*ch(g,'at')[0][1:3]),g[1]) for g in ch(s,n)]
    for a,b in wires:par[fd(a)]=fd(b)
    allp={p for w in wires for p in w}|{p for *_,p in pins}|{p for p,_ in tags};miss=[]
    for a,b in wires:
        for p in allp:
            if p not in(a,b) and ((a[0]==b[0]==p[0] and min(a[1],b[1])<p[1]<max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<p[0]<max(a[0],b[0]))):
                if p not in jn and not any(p==q for q,_ in tags):miss.append(p)
                par[fd(p)]=fd(a)
    nm={}
    for p,n in tags:
        z=fd(p)
        if nm.setdefault(z,n)!=n:print('NAME CLASH',nm[z],n)
    # same name = same net
    grp={}
    for z,n in nm.items():grp.setdefault(n,z)
    out={};cnt={}
    for a,b,p in pins:z=fd(p);z=grp[nm[z]] if z in nm else z;out[(a,b)]=z;cnt[z]=cnt.get(z,0)+1
    return out,{k:(nm[z] if z in nm else None) for k,z in out.items()},cnt,{k for k in out if [p for a,b,p in pins if (a,b)==k][0] in nc},miss
def main():
    zs,ns,cnt,nc,miss=nets_sch()
    b=parse(open(O+'tealight.kicad_pcb').read());name={n[1]:n[2] for n in ch(b,'net')};PD=[];poly=None
    for fp in ch(b,'footprint'):
        ref=[p[2] for p in ch(fp,'property') if p[1]=='Reference'][0];a=[F(v) for v in ch(fp,'at')[0][1:]]+[0];t=math.radians(a[2])
        for p in ch(fp,'pad'):
            if p[1]=='':continue
            z=[F(v) for v in ch(p,'at')[0][1:]]+[0];x=a[0]+z[0]*math.cos(t)+z[1]*math.sin(t)-100;y=a[1]-z[0]*math.sin(t)+z[1]*math.cos(t)-100;w,h=map(F,ch(p,'size')[0][1:]);n=ch(p,'net');n=n[0][2] if n and not n[0][2].startswith('unconnected-') else None
            if round(z[2]%180)==90:w,h=h,w
            PD.append((ref,p[1],n,x,y,w,h,p[3],ch(p,'layers')[0][1:]))
        for g in ch(fp,'fp_poly'):poly=[(a[0]+F(q[1])-100,a[1]+F(q[2])-100) for q in ch(ch(g,'pts')[0],'xy')]
    pn={(p[0],p[1]):p[2] for p in PD}
    # compare: same grouping of pins in schematic and board
    bad=[k for k in set(pn)|set(zs) if (k in pn)!=(k in zs)];g1={};g2={}
    for k in pn:
        if pn[k] is None:
            if cnt.get(zs.get(k))!=1 or k not in nc:bad.append((k,'open pin differs'))
        else:g1.setdefault(pn[k],set()).add(k);g2.setdefault(zs[k],set()).add(k)
    diff=[(n,s^g2.get(zs[next(iter(s))],set())) for n,s in g1.items() if s!=g2.get(zs[next(iter(s))])]
    print('schematic pins',len(zs),'board pads',len(pn),'nets',len(g1),'differences',bad+diff,'junctions missing',miss)
    # rasterise copper from the file
    PX=40;M=18.6;N=int(2*M*PX);c=lambda x,y:((x+M)*PX,(y+M)*PX);lay=['F.Cu','B.Cu'];im=[Image.new('1',(N,N)) for _ in lay];D=[ImageDraw.Draw(i) for i in im]
    dsk=lambda d,x,y,r:d.ellipse([*c(x-r,y-r),*c(x+r,y+r)],fill=1)
    for z in ch(b,'zone'):
        for fpg in ch(z,'filled_polygon'):D[lay.index(ch(fpg,'layer')[0][1])].polygon([c(F(q[1])-100,F(q[2])-100) for q in ch(ch(fpg,'pts')[0],'xy')],fill=1)
    pour=[np.array(i) for i in im]
    for r,n,nt,x,y,w,h,sh,ly in PD:
        for l in((0,1) if '*.Cu' in ly else (0,) if 'F.Cu' in ly else (1,)):
            if sh=='circle':dsk(D[l],x,y,w/2)
            elif sh=='oval':dsk(D[l],x,y-h/2+w/2,w/2);dsk(D[l],x,y+h/2-w/2,w/2);D[l].rectangle([*c(x-w/2,y-h/2+w/2),*c(x+w/2,y+h/2-w/2)],fill=1)
            else:D[l].rectangle([*c(x-w/2,y-h/2),*c(x+w/2,y+h/2)],fill=1)
    segs=[]
    for g in ch(b,'segment'):
        s=[F(v)-100 for v in ch(g,'start')[0][1:]];e=[F(v)-100 for v in ch(g,'end')[0][1:]];w=F(ch(g,'width')[0][1]);l=lay.index(ch(g,'layer')[0][1]);n=max(1,int(math.dist(s,e)*PX));segs.append((name[ch(g,'net')[0][1]],l,s,e,w))
        for i in range(n+1):dsk(D[l],s[0]+(e[0]-s[0])*i/n,s[1]+(e[1]-s[1])*i/n,w/2)
    vs=[(name[ch(v,'net')[0][1]],*[F(q)-100 for q in ch(v,'at')[0][1:]]) for v in ch(b,'via')]+[('GND',p[3],p[4]) for p in PD if p[0]=='AE1' and p[1]=='2']
    for v in vs:
        for d in D:dsk(d,v[1],v[2],.25)
    D[0].polygon([c(*q) for q in poly],fill=1)
    A=[np.array(i) for i in im];L=[nd.label(a,np.ones((3,3)))[0] for a in A];par={}
    def fd(a):
        while par.setdefault(a,a)!=a:a=par[a]
        return a
    at=lambda l,x,y:(l,int(L[l][int((y+M)*PX),int((x+M)*PX)]))
    for v in vs:par[fd(at(0,v[1],v[2]))]=fd(at(1,v[1],v[2]))
    net={}
    for r,n,nt,x,y,w,h,sh,ly in PD:net.setdefault(nt or f'NC {r}.{n}',set()).add(fd(at(1 if ly[0]=='B.Cu' else 0,x,y)))
    own={}
    for n,s in net.items():
        for z in s:own.setdefault(z,set()).add(n)
    print('copper from the file: open nets',[n for n,s in net.items() if len(s)>1],'joined nets',[sorted(v) for v in own.values() if len(v)>1])
    used={z for s in net.values() for z in s};fl=[(l,int((L[l]==i).sum())/PX**2) for l in(0,1) for i in range(1,L[l].max()+1) if fd((l,i)) not in used];print('loose copper areas mm2',[f for f in fl if f[1]>.01])
    rr=np.hypot(*np.mgrid[-M:M:N*1j,-M:M:N*1j]);print('copper to board edge min %.2f mm'%(18-max(rr[a].max() for a in A)))
    yy=np.linspace(-M,M,N);ka=(yy<-11.05);ant=Image.new('1',(N,N));ImageDraw.Draw(ant).polygon([c(*q) for q in poly],fill=1);ant=nd.binary_dilation(np.array(ant),iterations=2);feed=np.abs(np.linspace(-M,M,N)+4.6)<.4
    print('copper under the antenna other than the antenna:',[int((a&~ant)[ka][:,~feed].sum()) for a in A])
    return b,PD
if __name__=='__main__':main()

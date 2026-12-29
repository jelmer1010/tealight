# exact geometry: connections, clearance, vias; raster: pours, opens, shorts, spacing
from geom import *
def samp(g):
    L=math.hypot(g[2]-g[0],g[3]-g[1]);m=max(1,int(L/.04));return [(g[0]+(g[2]-g[0])*i/m,g[1]+(g[3]-g[1])*i/m) for i in range(m+1)]
def pd(x,y,k,g):
    if k=='r':return math.hypot(max(abs(x-g[0])-g[2],0),max(abs(y-g[1])-g[3],0))
    if k=='c':return max(math.hypot(x-g[0],y-g[1])-g[2],0)
    dx,dy=g[2]-g[0],g[3]-g[1];L=dx*dx+dy*dy;t=max(0,min(1,((x-g[0])*dx+(y-g[1])*dy)/L)) if L else 0
    return max(math.hypot(x-g[0]-t*dx,y-g[1]-t*dy)-g[4],0)
def gap(A,B):
    (_,k,g),(_,j,h)=A,B
    if k=='r' and j=='r':return math.hypot(max(abs(g[0]-h[0])-g[2]-h[2],0),max(abs(g[1]-h[1])-g[3]-h[3],0))
    if k=='r':A,B=B,A;(_,k,g),(_,j,h)=A,B
    if k=='c':return max(pd(g[0],g[1],j,h)-g[2],0)
    if j=='c':return max(pd(h[0],h[1],k,g)-h[2],0)
    return max(min(pd(x,y,j,h) for x,y in samp(g))-g[4],0)
if __name__=='__main__':
    bad=[];mn=9;par={}
    fd=lambda i:i if par.setdefault(i,i)==i else fd(par[i])
    allit=[]
    for l in(0,1):
        S=shapes(l)
        for i,A in enumerate(S):
            for j in range(i):
                B=S[j];d=gap(A,B)
                if A[0]!=B[0]:
                    mn=min(mn,d)
                    if d<.1495:bad.append((round(d,3),l,A,B))
    # copper to antenna polygon
    from matplotlib.path import Path
    ap=[(ANT[i],ANT[(i+1)%len(ANT)]) for i in range(len(ANT))];mA=9
    for n,k,g in shapes(0):
        if n not in('ANT',G):
            for p,q in ap:mA=min(mA,gap((n,k,g),('a','s',(*p,*q,0))))
    print('min clearance %.3f'%mn,'violations',bad,'antenna to other nets %.2f'%mA)
    O=[];LAB=[]
    for l in(0,1):
        p,_=pour(l);a=owner(l,p);O.append(a)
        lab=np.zeros(a.shape,np.int32);c=0
        for v in np.unique(a)[1:]:
            q,k=nd.label(a==v,np.ones((3,3)));lab[q>0]=q[q>0]+c;c+=k
        LAB.append(lab)
        print('layer',l,'ground area mm2 %.0f'%((a==NI[G]).sum()*st*st))
    nid=lambda l,x,y:(l,int(LAB[l][ix(y),ix(x)]))
    for v in VI:
        r=[nid(l,v[1],v[2]) for l in(0,1)];assert all(O[l][ix(v[2]),ix(v[1])]==NI[v[0]] or v[0]==G for l in(0,1)),v;par[fd(r[0])]=fd(r[1])
    net={}
    for r,n,nt,x,y,w,h in PADS:net.setdefault(nt,set()).add(fd(nid(0,x,y)))
    for n,x,y,d in BP.values():net.setdefault(n,set()).add(fd(nid(1,x,y)))
    net['ANT'].add(fd(nid(0,FEED[0],FEED[1]-1)))
    print('nets',len([n for n in net if not n.startswith('NC')]),'open',{n:len(s) for n,s in net.items() if len(s)>1})
    own={}
    for n,s in net.items():
        for q in s:own.setdefault(q,[]).append(n)
    print('shorts',[v for v in own.values() if len(v)>1])
    for l in(0,1):
        a=O[l];g=a==NI[G];o=(a>0)&~g
        if l==0:o&=~antm
        print('layer',l,'pour to other nets min %.2f mm'%(nd.distance_transform_edt(~g)[o].min()*st))
    vs=[v[1:] for v in VI];hh=min(math.dist(a,b)-.3 for i,a in enumerate(vs) for b in vs[:i])
    inp=[(r,n) for r,n,nt,x,y,w,h in PADS for v in vs if pd(*v,'r',(x,y,w/2,h/2))<.25 and not(r in('U3','U2') and n in('33','13'))]
    print('vias',len(VI),'hole spacing min %.2f'%hh,'vias touching pads',inp,'max radius %.2f'%max(math.hypot(*v)+.25 for v in vs))
    tl={};
    for t in TR:tl[(t[1])]=tl.get(t[1],0)+(math.dist(t[2],t[3]) if t[0]!=G else 0)
    print('track length top/bottom mm',{k:round(v) for k,v in tl.items()})

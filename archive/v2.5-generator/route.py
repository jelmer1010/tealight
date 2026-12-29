import json,sys,math,heapq,random
import numpy as np
from design import *
seed=sys.argv[1];pos={r:tuple(v) for r,v in json.load(open(f'pl{seed}.json')).items()}
res=.1;H=136;N=2*H+1;CL=.16;VR=.25;VD=.3
ax=(np.arange(N)-H)*res;X,Y=np.meshgrid(ax,ax,indexing='ij');RR=np.hypot(X,Y)
PAD=[(n,x,y,w,h,net if net else f'NC_{r}_{n}',r) for r in P for n,x,y,w,h,net in pads(r,pos[r])]
W=lambda n:.3 if n in('VBAT','3V3','VCHG','VCHG_5V','RF_VDD') else .2
def rectd(x,y,w,h): return np.hypot(np.maximum(abs(X-x)-w/2,0),np.maximum(abs(Y-y)-h/2,0))
padd=[rectd(p[1],p[2],p[3],p[4]) for p in PAD]
def segd(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=dx*dx+dy*dy
    t=np.clip(((X-a[0])*dx+(Y-a[1])*dy)/L,0,1) if L else 0
    return np.hypot(X-a[0]-t*dx,Y-a[1]-t*dy)
BAND={'VCHG':4.8,'UPDI':7.9,'VTG':11.0}
gap=((RR>=2.93)&(RR<=3.47))|((RR>=6.13)&(RR<=6.57))|((RR>=9.23)&(RR<=9.67))|((RR>=12.33)&(RR<=13.1))
def band(n):
    m=gap.copy()
    if n in BAND:m|=abs(RR-BAND[n])<=.6
    if n==G:m|=RR<=2.2
    return m
anypad=np.min([d for d in padd],axis=0)
class Fail(Exception):pass
def attempt(order):
    tr=[];vias=[] # tr:(net,layer,a,b,w,dist)  vias:(net,x,y,dist)
    def masks(net,w):
        F=RR>13.35;I=F.copy();V=(RR>13.1)|~band(net)
        F0=F|False
        for p,d in zip(PAD,padd):
            if p[5]!=net:F0|=d<CL+w/2-1e-6
        V|=anypad<VR+.08
        for p,d in zip(PAD,padd):
            if p[5]!=net:V|=d<VR+CL
        I=I.copy()
        for t in tr:
            if t[0]!=net:
                if t[1]==0:F0|=t[5]<CL+(w+t[4])/2-1e-6
                else:I|=t[5]<CL+(w+t[4])/2-1e-6
                V|=t[5]<CL+VR+t[4]/2-1e-6
        for v in vias:
            if v[0]!=net:
                m=v[3]<CL+VR+w/2-1e-6;F0|=m;I|=m
            V|=v[3]<.75
        return F0,I,V
    def astar(net,src,goalF,goalI,goalV,w,Fonly=False):
        # goalV: finishing via allowed there
        F0,I,V=masks(net,w);B=[F0,I]
        dist={};par={};q=[]
        for s in src:
            if not B[s[0]][s[1],s[2]]:dist[s]=0;heapq.heappush(q,(0,s))
        while q:
            d,s=heapq.heappop(q)
            if d>dist.get(s,1e9):continue
            l,i,j=s
            g=goalF if l==0 else goalI
            if g is not None and g[i,j]:
                return s,par,None
            if goalV is not None and l==0 and goalV[i,j] and not V[i,j]:
                return s,par,(i,j)
            for di,dj,c in((1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)):
                a,b=i+di,j+dj
                if 0<=a<N and 0<=b<N and not B[l][a,b]:
                    nd=d+c;t=(l,a,b)
                    if nd<dist.get(t,1e9):dist[t]=nd;par[t]=s;heapq.heappush(q,(nd,t))
            if not Fonly and not V[i,j] and not B[1-l][i,j]:
                t=(1-l,i,j);nd=d+12
                if nd<dist.get(t,1e9):dist[t]=nd;par[t]=s;heapq.heappush(q,(nd,t))
        return None
    def commit(net,end,par,vend,w):
        path=[end]
        while path[-1] in par:path.append(par[path[-1]])
        path.reverse()
        k=0
        while k<len(path)-1:
            a=path[k];b=path[k+1]
            if a[0]!=b[0]:
                p=(ax[a[1]],ax[a[2]]);vias.append((net,p[0],p[1],np.hypot(X-p[0],Y-p[1])));k+=1;continue
            d=(b[1]-a[1],b[2]-a[2]);m=k+1
            while m<len(path)-1 and path[m+1][0]==a[0] and (path[m+1][1]-path[m][1],path[m+1][2]-path[m][2])==d:m+=1
            e=path[m];p=(ax[a[1]],ax[a[2]]);r=(ax[e[1]],ax[e[2]])
            tr.append((net,a[0],p,r,w,segd(p,r)));k=m
        if vend:
            p=(ax[vend[0]],ax[vend[1]]);vias.append((net,p[0],p[1],np.hypot(X-p[0],Y-p[1])))
        return path
    def cells(mask,l):return [(l,int(i),int(j)) for i,j in zip(*np.nonzero(mask))]
    # centre-disc GND via(s)
    _,_,V=masks(G,.3);F0=masks(G,.5)[0];c=np.argwhere((RR<=2.0)&~V&~F0)
    if len(c)==0:raise Fail('J1')
    i,j=c[np.argmin([RR[a,b] for a,b in c])];vias.append((G,ax[i],ax[j],np.hypot(X-ax[i],Y-ax[j])))
    for net in order:
        w=W(net);ps=[k for k,p in enumerate(PAD) if p[5]==net]
        if net.startswith('GND#'):
            k=int(net[4:]);w=.3;ok=None
            for w in(.3,.2):
                ok=astar(G,cells(padd[k]<=.0,0),None,None,np.ones((N,N),bool),w,True)
                if ok:break
            if not ok:raise Fail(net)
            commit(G,*ok,w);continue
        Fonly=net in('RFIN','RF_M','ANT_FEED','XIN')
        tree=set();rem=ps[1:]
        tree|=set(cells(padd[ps[0]]<=.0,0))
        while rem:
            gm=np.zeros((N,N),bool)
            for k in rem:gm|=padd[k]<=.0
            r=None
            for ww in((w,.2) if w>.2 else (w,)):
                r=astar(net,tree,gm,None,None,ww,Fonly)
                if r:break
            if not r:raise Fail(net)
            pth=commit(net,*r,ww);tree|=set(pth)
            hit=[k for k in rem if padd[k][r[0][1],r[0][2]]<=0]
            for k in hit:rem.remove(k);tree|=set(cells(padd[k]<=.0,0))
        if net in BAND:
            r=astar(net,[t for t in tree if t[0]==0],None,None,abs(RR-BAND[net])<=.6,.2)
            if not r:raise Fail(net)
            commit(net,*r,.2)
    return tr,vias
gn=[f'GND#{k}' for k,p in enumerate(PAD) if p[5]==G]
sig=sorted({p[5] for p in PAD if p[5]!=G and not p[5].startswith('NC_')})
def hp(n):
    q=[p for p in PAD if p[5]==n];return max(p[1] for p in q)-min(p[1] for p in q)+max(p[2] for p in q)-min(p[2] for p in q)
first=['RFIN','RF_M','ANT_FEED','XIN']
order=first+gn+sorted([s for s in sig if s not in first],key=hp)
best=0;random.seed(1);import time;t0=time.time()
for k in range(200):
    if time.time()-t0>270:print('timeout');break
    try:
        tr,vias=attempt(order)
        json.dump({'tr':[[t[0],t[1],[round(z,3) for z in t[2]],[round(z,3) for z in t[3]],t[4]] for t in tr],'vias':[[v[0],round(float(v[1]),3),round(float(v[2]),3)] for v in vias]},open(f'rt{seed}.json','w'))
        print('ROUTED',seed,'try',k,len(tr),len(vias));break
    except Fail as e:
        n=str(e);print(k,'fail',n, PAD[int(n[4:])][6]+'.'+PAD[int(n[4:])][0] if n.startswith('GND#') else '',flush=True)
        if n=='J1':break
        i=order.index(n);order.pop(i);order.insert(max(0,i//2 - 1),n)

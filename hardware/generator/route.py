import json,math,heapq,random,sys,time
import numpy as np
from design import *;from pos import pos
res=.1;H=176;N=2*H+1;CL=.15;VR=.25
ax=np.round((np.arange(N)-H)*res,3);X,Y=np.meshgrid(ax,ax,indexing='ij');RR=np.hypot(X,Y)
PAD=[(n,x,y,w,h,net or f'NC_{r}_{n}',r) for r in P for n,x,y,w,h,net in pads(r,pos[r])]
rect=lambda x,y,w,h:np.hypot(np.maximum(abs(X-x)-w/2,0),np.maximum(abs(Y-y)-h/2,0))
padd=[rect(p[1],p[2],p[3],p[4]) for p in PAD]
bpd={j:np.maximum(np.hypot(X-x,np.maximum(abs(Y-y)-BL.get(j,0)/2,0))-d/2,0) for j,(n,x,y,d) in BP.items()}
anyp=np.min(padd,axis=0)
def segd(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=dx*dx+dy*dy;t=np.clip(((X-a[0])*dx+(Y-a[1])*dy)/L,0,1) if L else 0
    return np.hypot(X-a[0]-t*dx,Y-a[1]-t*dy)
notch=(abs(X)<NW/2+.45)&(Y>BR-ND-.45)
EDGE=(RR>17.45)|(Y<GE+.35)|notch
QUIET=((X>-8.3)&(X<-1.9)&(Y<-1.9))|((X>-2.0)&(X<3.2)&(Y<-2.6))|((X>-7.6)&(X<-1.9)&(Y<-.1))   # solid ground under radio and crystal
W=lambda n:{'VBAT':.4,'VCHG':.4,'VDD':.4,'SW1':.4,'SW2':.3,'VDCDC':.3,'LED_K':.4,'RFVDD':.3,'PAVDD':.3,'DEC':.3}.get(n,.2)
U3x,U3y=pos['U3'][:2];U2x,U2y=pos['U2'][:2]
FIX_T=[('RF_IC',0,(-4.6, -4.6),(-4.6, -5.2),0.24),('RF_IC',0,(-4.6, -5.2),(-4.88, -5.86),0.24),('RF_IC',0,(-4.88, -5.86),(-4.88, -6.68),0.5),('RF_50',0,(-4.88, -7.64),(-4.6, -8.3),0.5),('RF_50',0,(-4.6, -8.3),(-4.6, -8.87),0.5),('RF_50',0,(-4.88, -7.64),(-5.67, -7.64),0.4),('GND',0,(-4.2,-4.6),(-4.2,-5.3),.2),('GND',0,(-4.2,-5.3),(-4.0,-5.7),.2),
('ANT',0,(-4.6,-9.83),(-4.6,-10.75),.5),('ANT',0,(-4.6,-10.3),(-3.83,-10.3),.4),
('SW2',0,(-6.2,-.6),(-6.2,-.2),.2),('SW2',0,(-6.2,-.2),(-6.4,0),.2),('SW2',0,(-6.4,0),(-8.2,0),.3),('SW2',0,(-8.2,0),(-8.4,.2),.3),('GND',0,(-4.2,-4.6),(-4.2,-3.8),.2),('GND',0,(-5.4,-.6),(-5.4,-1.4),.2),('GND',0,(5.95,2.35),(5.0,2.35),.2),('GND',0,(5.95,1.85),(5.0,1.85),.2),('GND',0,(4.05,1.85),(5.0,1.85),.2)]
FIX_V=[('GND',U3x+dx,U3y+dy) for dx,dy in((0,0),(1.2,0),(-1.2,0),(0,1.2),(0,-1.2))]+[('GND',U2x,U2y),('GND',U2x,U2y+1.0),('GND',U2x,U2y-1.0)]
class Fail(Exception):pass
KEEP={}
def attempt(order,verbose=False):
    tr=[];vias=[]
    addt=lambda n,l,a,b,w:tr.append((n,l,a,b,w,segd(a,b)));addv=lambda n,x,y:vias.append((n,x,y,np.hypot(X-x,Y-y)))
    for t in FIX_T:addt(*t)
    for v in FIX_V:addv(*v)
    def masks(net,w):
        CL=.15 if net in('XI','XO','PAVDD') else .16
        nt,nv=len(FIX_T),len(FIX_V)
        if (net,w) not in KEEP:KEEP[net,w]=layers(net,w,CL,tr[:nt],vias[:nv],True)
        K=KEEP[net,w];M=layers(net,w,CL,tr[nt:],vias[nv:],False)
        return tuple(a|b for a,b in zip(K,M))
    def layers(net,w,CL,tr,vias,base):
        F,B,V=(EDGE.copy() if base else np.zeros((N,N),bool) for _ in range(3))
        if base:
            for p,d in zip(PAD,padd):
                if p[5]!=net:F|=d<CL+w/2-1e-6;V|=d<VR+CL
            V|=anyp<VR+.05
            for j,d in bpd.items():
                if BP[j][0]!=net:B|=d<CL+.05+w/2;V|=d<VR+CL+.05
                elif BP[j][3]<3:V|=d<=VR+.02
            if net!=G:B|=QUIET;V|=QUIET&(rect(-4.8,-2.6,5.4,5.4)<=0)
        for t in tr:
            if t[0]!=net:
                m=t[5]<CL+(w+t[4])/2-1e-6
                if t[1]==0:F|=m
                else:B|=m
                V|=t[5]<CL+VR+t[4]/2-1e-6
        for v in vias:
            if v[0]!=net:m=v[3]<CL+VR+w/2-1e-6;F|=m;B|=m
            V|=v[3]<(.6 if v[0]==net else .665)
        return F,B,V
    def astar(net,src,gF,gB,goalV,w,viac=14,bc=1.35):
        F,B,V=masks(net,w);M=[F,B];dist={};par={};q=[]
        for s in src:
            if not M[s[0]][s[1],s[2]]:dist[s]=0;heapq.heappush(q,(0,s))
        while q:
            d,s=heapq.heappop(q)
            if d>dist.get(s,1e9):continue
            l,i,j=s;g=gF if l==0 else gB
            if g is not None and g[i,j]:return s,par,None
            if goalV and l==0 and not V[i,j]:return s,par,(i,j)
            c0=1 if l==0 else bc
            for di,dj,c in((1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)):
                a,b=i+di,j+dj
                if 0<=a<N and 0<=b<N and not M[l][a,b]:
                    p=par.get(s);bend=0
                    if p and p[0]==l and (i-p[1],j-p[2])!=(di,dj):bend=.35
                    nd=d+c*c0+bend;t=(l,a,b)
                    if nd<dist.get(t,1e9):dist[t]=nd;par[t]=s;heapq.heappush(q,(nd,t))
            if not goalV and not V[i,j] and not M[1-l][i,j]:
                t=(1-l,i,j);nd=d+viac
                if nd<dist.get(t,1e9):dist[t]=nd;par[t]=s;heapq.heappush(q,(nd,t))
        return None
    def commit(net,end,par,vend,w):
        path=[end]
        while path[-1] in par:path.append(par[path[-1]])
        path.reverse();k=0
        while k<len(path)-1:
            a_=path[k];b=path[k+1]
            if a_[0]!=b[0]:addv(net,float(ax[a_[1]]),float(ax[a_[2]]));k+=1;continue
            d=(b[1]-a_[1],b[2]-a_[2]);m=k+1
            while m<len(path)-1 and path[m+1][0]==a_[0] and (path[m+1][1]-path[m][1],path[m+1][2]-path[m][2])==d:m+=1
            e=path[m];addt(net,a_[0],(float(ax[a_[1]]),float(ax[a_[2]])),(float(ax[e[1]]),float(ax[e[2]])),w);k=m
        if vend:addv(net,float(ax[vend[0]]),float(ax[vend[1]]))
        return path
    cells=lambda m,l:[(l,int(i),int(j)) for i,j in zip(*np.nonzero(m))]
    core=lambda k:rect(PAD[k][1],PAD[k][2],max(PAD[k][3]-.2,.01),max(PAD[k][4]-.2,.01))<=.051
    for net in order:
        if net.startswith('GND#'):
            k=int(net[4:]);ok=None
            for w in(.4,.3,.2):
                ok=astar(G,cells(core(k),0),None,None,True,w)
                if ok:break
            if not ok:raise Fail(net)
            commit(G,*ok,w);continue
        ps=[k for k,p in enumerate(PAD) if p[5]==net];bs=[j for j in BP if BP[j][0]==net]
        terms=[('p',k) for k in ps]+[('b',j) for j in bs]
        def tc(t):return cells(core(t[1]),0) if t[0]=='p' else cells(np.hypot(X-BP[t[1]][1],Y-BP[t[1]][2])<BP[t[1]][3]/2-.3,1)
        # pre-joined by fixed tracks
        grp=[[t] for t in terms]
        tree=set(tc(terms[0]));rem=terms[1:]
        for t in tr:
            if t[0]==net:tree|=set(cells(t[5]<=.05,t[1]))
        def absorb():
            for t in rem[:]:
                if set(tc(t))&tree:rem.remove(t);tree.update(tc(t))
        absorb()
        while rem:
            gF=np.zeros((N,N),bool);gB=np.zeros((N,N),bool)
            for t in rem:
                for l,i,j in tc(t):(gF if l==0 else gB)[i,j]=True
            r=None
            for w in sorted({W(net),.3 if W(net)>.3 else .2,.2},reverse=True):
                r=astar(net,tree,gF,gB,False,w)
                if r:break
            if not r:raise Fail(net)
            pth=commit(net,*r,w);tree|=set(pth);absorb()
    return tr,vias
gn=[f'GND#{k}' for k,p in enumerate(PAD) if p[5]==G and not(p[6] in('U3','U2'))]
sig=sorted({p[5] for p in PAD if p[5]!=G and not p[5].startswith('NC_')}|{b[0] for b in BP.values() if b[0]!=G and not b[0].startswith('NC_')})
def hp(n):
    q=[p[1:3] for p in PAD if p[5]==n]+[b[1:3] for b in BP.values() if b[0]==n]
    return max(p[0] for p in q)-min(p[0] for p in q)+max(p[1] for p in q)-min(p[1] for p in q)
first=['XI','XO','PAVDD','RFVDD','DEC','SW2','SW1','RESETn','VDCDC','VDD','ISENSE']
skip={'RF_IC','RF_50','ANT'}
order=first+gn+sorted([s for s in sig if s not in first and s not in skip],key=hp)
CRIT={'SW1','SW2','VDCDC','VDD','VBAT','VCHG','XI','XO','PAVDD','RFVDD','DEC'}
def score(tr,vias):
    s=0
    for t in tr:
        L=math.dist(t[2],t[3]);s+=L*(1 if t[1]==0 else 1.8 if t[0]!=G else 1)
        if W(t[0])>=.3 and t[4]<W(t[0])-.01:s+=L*2
    for v in vias:s+=0 if v[0]==G else (6 if v[0] in CRIT else 3)
    return s
if __name__=='__main__':
    sd=int(sys.argv[1]);T=float(sys.argv[2]);random.seed(sd);t0=time.time();best=None;cur=order[:];bo=None;n=0
    while time.time()-t0<T:
        o=cur[:]
        if n:
            for _ in range(random.choice((1,1,2,3))):
                k=random.randrange(len(o));x=o.pop(k);o.insert(random.randrange(len(o)+1) if random.random()<.5 else max(0,k-random.randrange(12)),x)
        for k in range(14):
            if time.time()-t0>T:break
            try:tr,vias=attempt(o)
            except Fail as e:
                f=str(e);i=o.index(f);o.pop(i);o.insert(max(0,i//2-1),f);continue
            s=score(tr,vias)
            if best is None or s<best:
                best=s;bo=o[:];json.dump({'score':s,'tr':[[t[0],t[1],list(t[2]),list(t[3]),t[4]] for t in tr],'vias':[list(v[:3]) for v in vias]},open(f'rt_{sd}.json','w'));print(sd,round(time.time()-t0),'score',round(s,1),'vias',len(vias),flush=True)
            break
        n+=1
        if bo:cur=bo[:]
        else:cur=o[:]

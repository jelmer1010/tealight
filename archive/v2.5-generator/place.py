import random,math,json,sys
from design import *
seed=int(sys.argv[1]);random.seed(seed)
AFF=[('C2.1','U2.3',7),('C2.1','U1.3',7),('C2.2','U2.1',3),('C4.1','U2.2',7),('C4.2','U2.1',3),('C5.1','U3.1',9),('C5.2','U3.8',4),('C7.1','U4.7',9),('C8.1','U4.7',6),('Y1.1','U4.4',10),('U4.5','L3.2',10),('L3.1','L2.1',8),('C12.1','L3.1',8),('C1.1','U1.4',7),('R2.1','U1.6',4)]
fixed={'L2':(0,11.75,270),'C13':(2.6,12.2,0),'TP1':(-2.3,12.55,0),'DS1':(-11.35,0,270)}
nets={}
for r,p in P.items():
    for n,v in p[2].items():
        if v and v!=G: nets.setdefault(v,[]).append((r,n))
of={r:[] for r in P}
for v,l in nets.items():
    for r in {q for q,_ in l}: of[r].append(v)
af={r:[] for r in P}
for i,(x,y,w) in enumerate(AFF):
    for q in {x.split('.')[0],y.split('.')[0]}: af[q].append(i)
refs=[r for r in P if r not in fixed]
pos=dict(fixed)
for r in refs:
    t=random.random()*6.28;d=random.random()*9;pos[r]=(d*math.cos(t),d*math.sin(t),random.choice((0,90,180,270)))
pp={r:{q[0]:q for q in pads(r,pos[r])} for r in P}
M=float(sys.argv[2]) if len(sys.argv)>2 else .3
def nc(v):
    xs=[pp[r][n][1] for r,n in nets[v]];ys=[pp[r][n][2] for r,n in nets[v]]
    return (max(xs)-min(xs)+max(ys)-min(ys))*(.4 if v=='3V3' else 1)
def ac(i):
    x,y,w=AFF[i];a,b=x.split('.');c,d=y.split('.');p=pp[a][b];q=pp[c][d];return w*math.hypot(p[1]-q[1],p[2]-q[2])*.5
def ov(r):
    x,y,_=pos[r];w,h=cy(r,pos[r]);s=0
    c=math.hypot(abs(x)+w/2,abs(y)+h/2)-13.35
    if c>0:s+=c*c+c*2
    for q in P:
        if q==r:continue
        a,b,_=pos[q];W,H=cy(q,pos[q]);ox=(w+W)/2+M-abs(x-a);oy=(h+H)/2+M-abs(y-b)
        if ox>0 and oy>0:s+=ox*oy+min(ox,oy)*1.5
    # keep a GND via site in the centre disc
    ox=(w)/2+.45-abs(x);oy=h/2+.45-abs(y)
    if ox>0 and oy>0:s+=min(ox,oy)*2
    return s
def cost(rs,K):
    vs={v for r in rs for v in of[r]};a={i for r in rs for i in af[r]}
    return sum(map(nc,vs))+sum(map(ac,a))+K*sum(map(ov,rs))
N=450000
for it in range(N):
    f=it/N;T=6*(1-f)**2+.02;K=2+60*f*f
    r=random.choice(refs);rs=[r];u=random.random()
    if u<.12:
        q=random.choice(refs)
        if q!=r:rs.append(q)
    old=[(z,pos[z],pp[z]) for z in rs];c0=cost(rs,K)
    x,y,o=pos[r]
    if len(rs)==2: pos[r]=pos[rs[1]][:2]+(o,);pos[rs[1]]=(x,y)+pos[rs[1]][2:]
    elif u<.3: pos[r]=(x,y,random.choice((0,90,180,270)))
    else:
        s=5*(1-f)**1.5+.08;pos[r]=(x+random.gauss(0,s),y+random.gauss(0,s),o)
    for z in rs:pp[z]={q[0]:q for q in pads(z,pos[z])}
    d=cost(rs,K)-c0
    if d>0 and random.random()>math.exp(-d/T):
        for z,p,q in old:pos[z]=p;pp[z]=q
tot=sum(map(ov,P));wl=sum(map(nc,nets))+sum(map(ac,range(len(AFF))))
print(seed,'overlap %.3f wl %.1f'%(tot,wl),[r for r in P if ov(r)>.01])
json.dump({r:[round(p[0],2),round(p[1],2),p[2]] for r,p in pos.items()},open(f'pl{seed}.json','w'))

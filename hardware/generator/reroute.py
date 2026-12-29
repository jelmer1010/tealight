# keeps the routing in rt.json and only redoes the nets that changed or are in the way. Then run finish.py.
# usage: reroute.py <seed> <seconds> <net> [net ...]     result: rt_<seed>.json
import sys,json,random,time,math
import route;from route import *
seed,limit,redo=int(sys.argv[1]),float(sys.argv[2]),set(sys.argv[3:])
old=json.load(open('rt.json'))
fixed={(t[0],t[1],t[2],t[3]) for t in FIX_T}
tr=[(t[0],t[1],tuple(t[2]),tuple(t[3]),t[4]) for t in old['tr']];vias=[tuple(v) for v in old['vias']]
ends={(round(p[0],2),round(p[1],2)) for t in tr if t[0]==G for p in t[2:4]}
bx,by=[(p[1],p[2]) for p in pads('BT1',pos['BT1']) if p[0]=='2'][0] # finish.py adds these spokes again
tr=[t for t in tr if not(t[0]==G and t[2]==(bx,by)) and (t[0],t[1],t[2],t[3]) not in fixed]
vias=[v for v in vias if v not in FIX_V and (v[0]!=G or (round(v[1],2),round(v[2],2)) in ends)] # without the extra ground vias of finish.py
# which kept nets run into the new pads? For ground only the stub itself is made again
at=lambda d,v:d[tuple(int(round(c/res))+H for c in v[1:])]
lost=set()
shapes_=[(p[5],0,.14,np.nonzero(d<=0),d) for p,d in zip(PAD,padd)]+[(BP[j][0],1,.19,np.nonzero(d<=0),d) for j,d in bpd.items()]
for t in tr:
    D=segd(t[2],t[3])
    for net,layer,gap,cells_,d in shapes_:
        if t[1]==layer and t[0]!=net and len(cells_[0]) and D[cells_].min()<gap+t[4]/2:
            lost.add(t) if t[0]==G else redo.add(t[0])
for v in vias:
    for net,layer,gap,cells_,d in shapes_:
        if (v[0]!=net and at(d,v)<gap+.25) or (layer==1 and at(d,v)<.27 and math.dist(v[1:],(0,13.5))<9):lost.add(v) if v[0]==G else redo.add(v[0])
redo-={'RF_IC','RF_50','ANT'}
grown=True
while grown: # a ground stub consists of pieces: drop it as a whole
    pts={p for c in lost for p in ([c[2],c[3]] if len(c)==5 else [c[1:]])}
    more={c for c in tr+vias if c[0]==G and c not in lost and any(math.dist(p,q)<.02 for p in ([c[2],c[3]] if len(c)==5 else [c[1:]]) for q in pts)}
    more={c for c in more if c not in FIX_V};lost|=more;grown=bool(more)
KT=[t for t in tr if t[0] not in redo and t not in lost];KV=[v for v in vias if v[0] not in redo and v not in lost]
served=lambda p:any(t[0]==G and t[1]==0 and rect(p[1],p[2],p[3],p[4])[tuple(int(round(c/res))+H for c in q)]<.05 for t in KT for q in t[2:4])
gn=[g for g in gn if not served(PAD[int(g[4:])])]
print('redo',sorted(redo),[PAD[int(g[4:])][6] for g in gn],'keep',len(KT),'tracks',flush=True)
F0,V0=list(FIX_T),list(FIX_V);route.FIX_T=F0+KT;route.FIX_V=V0+KV
random.seed(seed);t0=time.time();best=None
base=[n for n in first if n in redo]+gn+sorted([n for n in redo if n not in first],key=hp);cur=base[:];bo=None
if seed%2:cur=[n for n in base if not n.startswith('GND#')]+gn
n=0
while time.time()-t0<limit:
    o=cur[:]
    if n:
        for _ in range(random.choice((1,1,2,3))):
            k=random.randrange(len(o));x=o.pop(k);o.insert(random.randrange(len(o)+1),x)
    for k in range(14):
        if time.time()-t0>limit:break
        try:T,V=attempt(o)
        except Fail as e:
            f=str(e);i=o.index(f);o.pop(i);o.insert(max(0,i//2-1),f)
            if best is None:print(seed,round(time.time()-t0),'no way for',f,flush=True)
            continue
        s=score(T,V)
        if best is None or s<best:
            best=s;bo=o[:];json.dump({'score':s,'tr':[[t[0],t[1],list(t[2]),list(t[3]),t[4]] for t in T],'vias':[list(v[:3]) for v in V]},open(f'rt_{seed}.json','w'));print(seed,round(time.time()-t0),'score',round(s,1),'vias',len(V),flush=True)
        break
    n+=1;cur=(bo or o)[:]

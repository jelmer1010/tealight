import json,math,numpy as np
import sys;d=json.load(open(sys.argv[1]));json.dump(d,open('rt.json','w'))
import geom;from geom import *
base=len(d['vias'])
# thermal spokes for the hand-soldered battery minus pad
bx,by=[(p[1],p[2]) for p in pads('BT1',pos['BT1']) if p[0]=='2'][0]
SP=[(G,0,(bx,by),(bx+dx,by+dy),.5) for dx,dy in((1.7,0),(0,-1.8),(0,1.75))]
far=np.full(X.shape,9,np.float32) # distance to foreign copper on either layer / to pads
for l in(0,1):
    for n,k,g in shapes(l):
        w=win(k,g,1.0);q=dist(k,g,w)
        if n!=G:far[w]=np.minimum(far[w],q-.21)
for r,n,net,x,y,w_,h_ in PADS:
    g=(x,y,w_/2,h_/2);w=win('r',g,1);far[w]=np.minimum(far[w],dist('r',g,w)-.08)
for n,x,y,dd in BP.values():
    g=(x,y,dd/2);w=win('c',g,1);far[w]=np.minimum(far[w],dist('c',g,w)-.08)
ok=(far>=.25)&(RR<17.0)&(Y>GE+.35)&~((abs(X)<NW/2+.8)&(Y>BR-ND-.8))
vs=[v[1:] for v in VI];new=[]
def add(x,y,s):
    if all(math.dist((x,y),v)>=s for v in vs):
        vs.append((x,y));new.append([G,round(x,3),round(y,3)]);return True
def near(x,y,rad):
    w=win('c',(x,y,0),rad);yy,xx=np.nonzero(ok[w]);
    if len(xx)==0:return None
    xs=ax[w[1]][xx];ys=ax[w[0]][yy];i=np.argmin(np.hypot(xs-x,ys-y));return float(xs[i]),float(ys[i])
for x in np.arange(-13,13.1,2.0): # fence along the antenna edge
    p=near(x,GE+.4,.45);p and add(*p,1.4)
for x,y in((-6.9,-9.0),(-2.4,-10.5),(-5.9,-8.4),(-6.6,-9.9)):
    p=near(x,y,.6);p and add(*p,1.2)
for a in range(0,360,18): # rim
    p=near(16.7*math.cos(math.radians(a)),16.7*math.sin(math.radians(a)),.6);p and add(*p,3)
for x in np.arange(-15,15.1,2.5):
    for y in np.arange(-10,15.1,2.5):p=near(x,y,.8);p and add(*p,2.4)
d['vias']+=new;d['tr']+=[[t[0],t[1],list(t[2]),list(t[3]),t[4]] for t in SP]
json.dump(d,open('rt.json','w'))
# islands of top copper that still lack a ground via
geom.VI=[tuple(v) for v in d['vias']]+[(G,*ANTVIA)];geom.TR=[(t[0],t[1],tuple(t[2]),tuple(t[3]),t[4]) for t in d['tr']]
for l in(0,1):
    p,f=geom.pour(l);lab,k=nd.label((f>0)&~p);sz=nd.sum(f>0,lab,range(1,k+1))*st*st
    for i,s in enumerate(sz):
        if s<.6:continue
        yy,xx=np.nonzero((lab==i+1)&ok)
        if len(xx):
            j=len(xx)//2;add(float(ax[xx[j]]),float(ax[yy[j]]),.6)
            if new:d['vias'].append(new[-1]) if new[-1] not in d['vias'] else None
        print('layer',l,'island %.1f mm2'%s,'fixed' if len(xx) else 'removed from pour')
json.dump(d,open('rt.json','w'));print('vias',base,'->',len(d['vias']))

# every ground area must hang on the main ground: join or drop leftovers
import importlib
for rnd in range(6):
    geom.VI=[tuple(v) for v in d['vias']]+[(G,*ANTVIA)]
    ps=[geom.pour(l)[0] for l in(0,1)];labs=[]
    for l in(0,1):
        a=ps[l].copy()
        for n,k,g in geom.shapes(l):
            if n==G:w=win(k,g,.1);a[w]|=dist(k,g,w)<=st*.51
        labs.append(nd.label(a,np.ones((3,3)))[0])
    par={};fd=lambda i:i if par.setdefault(i,i)==i else fd(par[i])
    for v in geom.VI:
        if v[0]==G:par[fd((0,int(labs[0][ix(v[2]),ix(v[1])])))]=fd((1,int(labs[1][ix(v[2]),ix(v[1])])))
    main=fd((1,int(labs[1][ix(BP['J2'][2]),ix(BP['J2'][1])])));todo=[]
    for l in(0,1):
        for i in range(1,labs[l].max()+1):
            if fd((l,i))!=main and (labs[l]==i).sum()*st*st>.02:todo.append((l,i))
    if not todo:print('ground is one piece after',rnd,'rounds');break
    for l,i in todo:
        m=labs[l]==i;o=labs[1-l];mm=np.isin(o,[j for j in range(1,o.max()+1) if fd((1-l,j))==main])
        yy,xx=np.nonzero(m&mm&ok)
        cand=[(float(ax[x]),float(ax[y])) for x,y in list(zip(xx,yy))[::25]];cand=[c for c in cand if all(math.dist(c,v)>=.58 for v in vs)]
        ii=[v for v in d['vias'] if v[0]==G and labs[l][ix(v[2]),ix(v[1])]==i]
        print('round',rnd,'layer',l,'area %.1f'%(m.sum()*st*st),'at',round(float(ax[np.nonzero(m)[1]].mean()),1),round(float(ax[np.nonzero(m)[0]].mean()),1),'candidates',len(cand),'vias inside',len(ii))
        if cand:vs.append(cand[len(cand)//2]);d['vias'].append([G,*[round(c,3) for c in cand[len(cand)//2]]])
        else:
            for v in ii:
                if v in new:d['vias'].remove(v)
json.dump(d,open('rt.json','w'));print('vias',len(d['vias']))

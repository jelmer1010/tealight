# copper model on a 0.025 mm raster: pours, connectivity, spacing (windowed, float32)
import json,math,numpy as np
from scipy import ndimage as nd
from matplotlib.path import Path
from design import *;from pos import pos
rt=json.load(open('rt.json'));TR=[(t[0],t[1],tuple(t[2]),tuple(t[3]),t[4]) for t in rt['tr']];VI=[tuple(v) for v in rt['vias']]+[(G,*ANTVIA)]
st=.025;M=18.5;ax=np.arange(-M,M+st/2,st,dtype=np.float32);X,Y=np.meshgrid(ax,ax);RR=np.hypot(X,Y);Nn=len(ax)
ix=lambda v:int(round((v+M)/st))
PADS=[(r,n,net or f'NC_{r}_{n}',x,y,w,h) for r in P for n,x,y,w,h,net in pads(r,pos[r])]
def bp(j):
    n,x,y,d=BP[j];e=BL.get(j,0)/2;return (n,'s',(x,y-e,x,y+e,d/2)) if e else (n,'c',(x,y,d/2))
def shapes(l):
    """(net, kind, geometry): r=rect, c=circle, s=segment"""
    o=[]
    if l==0:o+=[(p[2],'r',(p[3],p[4],p[5]/2,p[6]/2)) for p in PADS]
    else:o+=[bp(j) for j in BP]
    o+=[(t[0],'s',(*t[2],*t[3],t[4]/2)) for t in TR if t[1]==l]
    return o+[(v[0],'c',(v[1],v[2],.25)) for v in VI]
def win(k,g,m):
    if k=='r':b=(g[0]-g[2],g[1]-g[3],g[0]+g[2],g[1]+g[3])
    elif k=='c':b=(g[0]-g[2],g[1]-g[2],g[0]+g[2],g[1]+g[2])
    else:b=(min(g[0],g[2])-g[4],min(g[1],g[3])-g[4],max(g[0],g[2])+g[4],max(g[1],g[3])+g[4])
    c=lambda v:max(0,min(Nn-1,v));return slice(c(ix(b[1]-m)),c(ix(b[3]+m))+1),slice(c(ix(b[0]-m)),c(ix(b[2]+m))+1)
def dist(k,g,w):
    x,y=X[w],Y[w]
    if k=='r':return np.hypot(np.maximum(abs(x-g[0])-g[2],0),np.maximum(abs(y-g[1])-g[3],0))
    if k=='c':return np.maximum(np.hypot(x-g[0],y-g[1])-g[2],0)
    dx,dy=g[2]-g[0],g[3]-g[1];L=dx*dx+dy*dy;t=np.clip(((x-g[0])*dx+(y-g[1])*dy)/L,0,1) if L else 0
    return np.maximum(np.hypot(x-g[0]-t*dx,y-g[1]-t*dy)-g[4],0)
antm=Path(ANT).contains_points(np.c_[X.ravel(),Y.ravel()]).reshape(X.shape)
CP=.2
def pour(l):
    d=np.minimum(17.5-RR,Y-GE);d[(abs(X)<NW/2+.5)&(Y>BR-ND-.5)]=-1
    for n,k,g in shapes(l):
        if n!=G:w=win(k,g,1.2);d[w]=np.minimum(d[w],dist(k,g,w)-CP)
    core=d>=.1;grow=.1-nd.distance_transform_edt(~core).astype(np.float32)*st
    f=np.minimum(d,np.where(core,1,grow));lab,k=nd.label(f>0);keep={int(lab[ix(v[2]),ix(v[1])]) for v in VI if v[0]==G}-{0}
    return np.isin(lab,list(keep)),f
NET=sorted({p[2] for p in PADS}|{b[0] for b in BP.values()}|{'ANT',G});NI={n:i+1 for i,n in enumerate(NET)}
def owner(l,p):
    a=np.zeros(X.shape,np.int16);a[p]=NI[G]
    for n,k,g in shapes(l):w=win(k,g,.1);a[w][dist(k,g,w)<=st*.51]=NI[n]
    if l==0:a[antm]=NI['ANT']
    return a

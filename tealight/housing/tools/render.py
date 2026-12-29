import numpy as np,scad,math,sys
from scipy import ndimage as nd
from PIL import Image,ImageDraw,ImageFont,ImageFilter
st=.1;lo=np.array([-20.,-20.,-.2])
g,E=scad.load('../tealight_housing.scad',part='none');M=lambda n:scad.module(E,n);v=lambda n:E.g('v',n)
def vox(g,z0,z1,x=20):
    X=np.arange(-x+st/2,x,st);Z=np.arange(z0+st/2,z1,st);yy,xx=np.meshgrid(X,X,indexing='ij');b=np.c_[xx.ravel(),yy.ravel()];o=np.zeros((len(Z),len(X),len(X)),bool)
    for i in range(0,len(Z),8):z=Z[i:i+8];o[i:i+8]=g(np.c_[np.tile(b,(len(z),1)),np.repeat(z,len(b))]).reshape(-1,len(X),len(X))
    return o
TOP=v('body_h')+v('wick_gap')+v('flame_h');nz=int(round((TOP+.6)/st));V=np.zeros((nz,400,400),np.uint8)
S=np.load('shell.npy');V[:len(S)][S]=1
F=np.load('flame.npy');fz=v('body_h')+v('wick_gap');k0=int(round((fz)/st)); # flame grid starts at -0.2
V[k0:k0+len(F),140:260,140:260][F]=2
P=vox(M('flame_plug'),0,1.2,6);V[k0+2:k0+2+len(P),140:260,140:260][P]=3
for n,m,z1 in(('board',4,3),('board_components',5,4),('battery',6,14),('led_and_wick',7,24)):
    o=vox(M(n),-.2,z1);V[:len(o)][o&(V[:len(o)]==0)]=m
kl=int(round((fz+1.2+.2)/st));V[kl:][V[kl:]==7]=9
X=np.arange(-20+st/2,20,st);YY,XX=np.meshgrid(X,X,indexing='ij');kb=int(round((v('rim')+.2)/st))
for x,y,d,l in[*[(*c,0) for c in v('contacts')],*v('prog_pads')]:
    q=(np.hypot(XX-x,np.maximum(abs(YY-y)-l/2,0))<d/2);V[kb][q&(V[kb]==4)]=8
COL=np.array([[0,0,0],[.93,.915,.88],[1.0,.72,.34],[.93,.9,.84],[.07,.36,.24],[.2,.2,.21],[.72,.74,.77],[.1,.1,.1],[.93,.74,.34],[1.0,.93,.62]],np.float32)
def render(cam,look,W,H,fov=24,clip=None,glow=1,bg=(.955,.95,.94),floor=True,light=(-.45,-.55,.8)):
    A=V.copy()
    if clip is not None:A[clip]=0
    occ=nd.gaussian_filter((A>0).astype(np.float32),1.0);nrm=nd.gaussian_filter((A>0).astype(np.float32),1.9);amb=nd.gaussian_filter((A>0)[::2,::2,::2].astype(np.float32),6)
    cam=np.array(cam,float);f=np.array(look,float)-cam;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f)
    s=math.tan(math.radians(fov/2));px=(np.arange(W)+.5-W/2)/(H/2)*s;py=-(np.arange(H)+.5-H/2)/(H/2)*s;PX,PY=np.meshgrid(px,py);D=(f+PX[...,None]*r+PY[...,None]*u).reshape(-1,3);D/=np.linalg.norm(D,axis=1)[:,None]
    hi=lo+np.array([400,400,nz])*st
    def box(O,D):
        with np.errstate(divide='ignore',invalid='ignore'):a=(lo-O)/D;b=(hi-O)/D
        return np.nanmax(np.minimum(a,b),1),np.nanmin(np.maximum(a,b),1)
    shp=np.array([nz,400,400])
    def samp(F_,Q,sc=1):
        q=((Q-lo)/st/sc-.5)[:,::-1];return nd.map_coordinates(F_,q.T,order=1,mode='constant',prefilter=False)
    def march(O,D,t0,t1,step):
        t=np.maximum(t0,0);hit=np.zeros(len(O),bool);act=np.nonzero(t1>t)[0]
        while len(act):
            Q=O[act]+D[act]*t[act,None];i=np.floor((Q-lo)/st).astype(int)[:,::-1];ok=np.all((i>=0)&(i<shp),1);z=np.zeros(len(act),np.float32);z[ok]=occ[tuple(i[ok].T)];h=z>.5
            hit[act[h]]=True;act=act[~h];t[act]+=step;act=act[t[act]<t1[act]]
        return hit,t
    O=np.repeat(cam[None],len(D),0);t0,t1=box(O,D);hit,t=march(O,D,t0,t1,.08)
    for _ in range(4): # refine
        Q=O[hit]+D[hit]*t[hit,None];t[hit]-=.04*np.sign(samp(occ,Q)-.5)*(.5**_)
    img=np.ones((len(D),3),np.float32)*np.array(bg,np.float32);L1=np.array(light,float);L1/=np.linalg.norm(L1);fl=np.array([.3,0,fz+8])
    if floor: # table with soft shadow
        tf=np.where(D[:,2]<0,-(cam[2])/np.minimum(D[:,2],-1e-6),1e9);w=np.nonzero(~hit&(tf<400))[0];Q=O[w]+D[w]*tf[w,None]
        rr=np.hypot(Q[:,0]+3,Q[:,1]+3.5);sh=.42*np.clip(1-(rr-17.5)/7.5,0,1)**1.6;wm=glow*.32*np.exp(-np.hypot(Q[:,0],Q[:,1])**2/900.);fade=np.clip(1-(np.hypot(Q[:,0],Q[:,1])-40)/50,0,1)
        c=np.array([.90,.885,.865],np.float32)*(1-sh)[:,None]+wm[:,None]*np.array([.22,.10,-.06]);img[w]=c*fade[:,None]+np.array(bg)*(1-fade)[:,None]
    if hit.any():
        Q=O[hit]+D[hit]*t[hit,None];h=.15;N=-np.stack([samp(nrm,Q+np.eye(3)[k]*h)-samp(nrm,Q-np.eye(3)[k]*h) for k in range(3)],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
        i=np.floor((Q-N*.09-lo)/st).astype(int)[:,::-1];i=np.clip(i,0,shp-1);m=A[tuple(i.T)];z=m==0
        if z.any():j=np.clip(np.floor((Q[z]-N[z]*.2-lo)/st).astype(int)[:,::-1],0,shp-1);m[z]=A[tuple(j.T)]
        O2=Q+N*.25;a0,a1=box(O2,np.repeat(L1[None],len(Q),0));sh,_=march(O2,np.repeat(L1[None],len(Q),0),a0,a1,.25)
        ao=np.clip(1.12-1.1*samp(amb,Q+N*1.4,2),.25,1);df=np.clip(N@L1,0,1)*(1-.8*sh);sky=.5+.5*N[:,2]*np.sign(L1[2])
        c=COL[m]*(.27*ao[:,None]+.25*(sky*ao)[:,None]+.50*df[:,None])
        l=fl-Q;dl=np.linalg.norm(l,axis=1);wm=np.clip((l*N).sum(1)/dl,0,1)*np.exp(-dl/9)*1.0*glow;c+=(COL[m]*np.array([1.0,.55,.18]))*wm[:,None]*(m!=2)[:,None]
        H_=L1-D[hit];H_/=np.linalg.norm(H_,axis=1)[:,None];sp=np.clip((N*H_).sum(1),0,1)**40*(1-sh);c+=sp[:,None]*np.where(np.isin(m,(6,8)),.35,.08)[:,None]
        q=m==2
        if q.any():
            zz=(Q[q,2]-fz)/v('flame_h');fr=np.abs((N[q]*D[hit][q]).sum(1));core=(.35+.65*fr)
            fc=np.array([1.0,.80,.45])*(1-zz)[:,None]+np.array([1.0,.55,.16])*zz[:,None];c[q]=fc*(.72+.42*core*(1.05-.5*zz))[:,None]*(glow*.85+.15)+.10*df[q][:,None]*np.ones(3)
        img[hit]=c
    img=np.clip(img,0,1.3).reshape(H,W,3)
    if glow: # soft halo
        fm=np.zeros(W*H,np.float32);a=np.zeros(hit.sum(),np.float32);a[m==2]=1;fm[hit]=a;fm=fm.reshape(H,W);gl=nd.gaussian_filter(fm,H*.028)*.45+nd.gaussian_filter(fm,H*.08)*.55;img+=gl[...,None]*np.array([.55,.26,.06])*(1-.6*fm[...,None])
    return Image.fromarray((np.clip(img,0,1)**(1/1.12)*255).astype(np.uint8)).resize((W//2,H//2),Image.LANCZOS)
if __name__=='__main__':
    W,H=1800,1680
    render((46,-112,66),(0,0,18.5),W,H,24).save('v1.png')
    cl=np.zeros(V.shape,bool);cl[:,:200,:]=True # take away the front half (y<0)
    render((24,-120,34),(0,0,19.5),W,H,23,clip=cl,glow=.6).save('v2.png')
    render((-30,-62,-92),(0,0,4),W,H,24,glow=0,floor=False,light=(-.5,-.35,-.8)).save('v3.png')

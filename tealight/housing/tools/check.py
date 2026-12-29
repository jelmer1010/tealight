import numpy as np,scad,math
from scipy import ndimage as nd
st=.1
def grid(lo,hi):return [np.arange(a+st/2,b,st) for a,b in zip(lo,hi)]
def vox(g,ax):
    X,Y,Z=ax;o=np.zeros((len(Z),len(Y),len(X)),bool);yy,xx=np.meshgrid(Y,X,indexing='ij');b=np.c_[xx.ravel(),yy.ravel()]
    for i in range(0,len(Z),8):
        z=Z[i:i+8];Q=np.c_[np.tile(b,(len(z),1)),np.repeat(z,len(b))];o[i:i+8]=g(Q).reshape(len(z),len(Y),len(X))
    return o
def pieces(v):l,n=nd.label(v);s=np.bincount(l.ravel())[1:];return sorted((s*st**3).round(2),reverse=True)
def thin(v,r):
    """parts of a body narrower than 2r (opening with a ball)"""
    d=nd.distance_transform_edt(np.pad(v,1))[1:-1,1:-1,1:-1]*st;core=d>=r
    back=nd.distance_transform_edt(~core)*st<=r+.09;return v&~back
def unsupported(v): # v[z] in print position, z up
    m=0;w=None;hz=[]
    for k in range(1,len(v)):
        lay=v[k];
        if not lay.any():continue
        sup=nd.binary_dilation(v[k-1],np.ones((3,3)));new=lay&~sup
        if new.any():
            d=nd.distance_transform_edt(~v[k-1])*st;x=d[new].max();
            if x>m:m=x;w=k
            if x>.35:hz.append((round(k*st,1),round(float(x),2),round(float(new.sum()*st*st),1)))
    return m,w,hz
def job_(j):return globals()['job'](j)
if __name__=='__main__':
    g,E=scad.load('../tealight_housing.scad',part='none');M=lambda n:scad.module(E,n);v=lambda n:E.g('v',n)
    ax=grid([-20,-20,-.2],[20,20,15.6]);S=vox(M('shell'),ax);np.save('shell.npy',S)
    print('shell pieces mm3',pieces(S)[:3],'weight PLA g %.1f'%(S.sum()*st**3*1.24/1000))
    B=vox(M('board'),ax);C=vox(M('board_components'),ax);A=vox(M('battery'),ax);L=vox(M('led_and_wick'),ax)
    for n,o in(('board',B),('parts and solder',C),('battery',A),('wick',L)):print('shell hits',n,'mm3',round(float((S&o).sum()*st**3),3),'| closest gap %.2f mm'%(nd.distance_transform_edt(~S)[o].min()*st-st/2))
    print('battery to parts below %.2f mm'%(v('z_batt')-v('z_top')-1.5),'(solder joints 1.5 mm)')
    # board: play up and down, snaps under the edge
    zt,rim=v('z_top'),v('rim');up=0
    for k in range(1,12):
        if (np.roll(B,k,0)&S).any():up=k*st;break
    dn=0
    for k in range(1,12):
        if (np.roll(B,-k,0)&S).any():dn=k*st;break
    ov=(np.roll(B,-3,0)&S).any(0);print('board blocked after moving up %.1f, down %.1f mm; snap overlap area %.1f mm2'%(up,dn,ov.sum()*st*st))
    X,Y,Z=ax;below=(Z<rim)[:,None,None]&S;foot=B.any(0);an=np.degrees(np.arctan2(*np.meshgrid(Y,X,indexing='ij')))%360
    bl=(below&foot[None]).any(0);print('inside the board outline below the board: angles',sorted({int(a//10*10) for a in an[bl]}))
    # rotated board cannot go in: notch key
    for a in(5,90,180):
        r=scad.xf(M('board'),(np.array([[math.cos(math.radians(a)),-math.sin(math.radians(a)),0],[math.sin(math.radians(a)),math.cos(math.radians(a)),0],[0,0,1]]),np.zeros(3)));print('board turned',a,'deg: collision mm3 %.2f'%((vox(r,ax)&S).sum()*st**3))
    for r in(.22,.3,.42):t=thin(S,r);l,n=nd.label(t);sz=np.bincount(l.ravel())[1:]*st**3;print('thinner than %.2f mm: %.2f mm3 in'%(2*r,t.sum()*st**3),[(round(float(sz[i]),2),[round(float(q),1) for q in (np.array(nd.center_of_mass(t,l,i+1))[[2,1,0]]*st+np.array([-20,-20,-.2]))]) for i in np.argsort(-sz)[:5]] if n else '')
    print('shell upside down: longest unsupported reach mm, layer, list',unsupported(S[::-1][3:]))
    # flame
    af=grid([-6,-6,-.2],[6,6,v('flame_h')+.4]);F=vox(M('flame'),af);np.save('flame.npy',F);print('flame pieces',pieces(F)[:3],'overhang',unsupported(F[2:])[:2])
    t=thin(F,.35);print('flame thinner than 0.7 mm: %.2f mm3'%(t.sum()*st**3));hol=~F;l,n=nd.label(np.pad(hol,1,constant_values=True));print('closed holes in flame',n-1)
    inn=nd.binary_fill_holes(F.any(1).any(1));G=vox(M('flame_plug'),af);LD=scad.xf(M('led_and_wick'),(np.eye(3),np.array([0,0,-(v('body_h')+v('wick_gap'))])));LV=vox(LD,af);print('plug hits flame',int((F&G).sum()),'LED hits flame',int((F&LV).sum()),'wick hits plug',int((G&LV).sum()))
    import sys
    if 'dock' not in sys.argv:sys.exit()
    # dock: the angles are tried on several processor cores
    import multiprocessing as mp
    ad=grid([-22,-22,-.2],[22,22,8]);K=vox(M('dock_test'),ad);print('dock pieces',pieces(K)[:2],'overhang',unsupported(K[2:])[:2]);sh=M('shell');ft=2.4
    K2=K[24:60];q=np.argwhere(K2);Q=np.c_[ad[0][q[:,2]],ad[1][q[:,1]],ad[2][24:60][q[:,0]]]  # only where the dock has material
    near=np.arange(-6,6.1,.5);far=range(8,353,4)
    def free(a,dz=0):
        c,s=math.cos(math.radians(a)),math.sin(math.radians(a));g=scad.xf(sh,(np.array([[c,-s,0],[s,c,0],[0,0,1]]),np.array([0,0,ft+dz+.001])))
        return not any(np.any(g(Q[i:i+200000])) for i in range(0,len(Q),200000))
    def height(a):
        h=0
        while not free(a,h):h+=.1
        return h
    def job(j):return free(j[1]) if j[0]=='free' else height(j[1])
    globals()['job']=job;turned=(30,117,180);J=[('height',a) for a in turned]+[('free',a) for a in [*near,*far]]
    with mp.get_context('fork').Pool(max(1,min(5,mp.cpu_count()-2))) as p:out=p.map(job_,J,chunksize=1)
    fr=out[3:];ok=[a for a,f in zip(near,fr) if f];print('seats fully at angles',ok[0],'to',ok[-1])
    print('other angles that seat:',[a for a,f in zip(far,fr[len(near):]) if f])
    for a,h in zip(turned,out):print('turned',a,'deg: candle stays up at the key by %.1f mm'%h)

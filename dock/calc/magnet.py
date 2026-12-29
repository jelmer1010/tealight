"""Pull between the round magnet in the dock and the steel washer under the candle.
Round-symmetric magnetic field on a grid, steel with saturation. Checked against a magnet on a magnet (see test())."""
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as la
mu0=4e-7*np.pi
def pull(D,t,gap,od=7,id_=3.2,w=.5,Br=1.17,h=.1,R=24.,Z=20.,other=None,Bs=1.9,steps=25):
    """magnet D x t (mm), top at z=0; washer from z=gap. Returns grams"""
    nr,nz=int(R/h),int(2*Z/h);r=(np.arange(nr)+.5)*h;z=-Z+(np.arange(nz)+.5)*h
    rr,zz=np.meshgrid(r,z,indexing='ij');nu=np.ones((nr,nz));st=np.zeros((nr,nz),bool)
    if w:st=(rr>id_/2)&(rr<od/2)&(zz>gap)&(zz<gap+w);nu[st]=1/500
    # magnet = a sheet of current on its side, M=Br/mu0
    J=np.zeros((nr,nz));k=int(round(D/2/h));J[k,(zz[0]>-t)&(zz[0]<0)]=1
    if other:J[k,(zz[0]>gap)&(zz[0]<gap+other)]=1
    # psi=r*A at corners would be neater; here psi in cell centres, flux of nu/r*grad(psi)
    I=np.arange(nr*nz).reshape(nr,nz);psi=None
    for s in range(steps if w else 1):
        def link(a,b,na,nb,q):
            c=q*2/(1/na+1/nb);return c
        rows,cols,val=[],[],[];dia=np.zeros(nr*nz)
        # radial links: face at r=i*h ; the tangential field (Bz) sees nu in series with r
        c=(2/(1/nu[:-1]+1/nu[1:]))/(np.arange(1,nr)*h)[:,None];a,b=I[:-1].ravel(),I[1:].ravel();c=c.ravel()
        rows+=[a,b];cols+=[b,a];val+=[c,c];np.add.at(dia,a,-c);np.add.at(dia,b,-c)
        c=(2/(1/nu[:,:-1]+1/nu[:,1:]))/r[:,None];a,b=I[:,:-1].ravel(),I[:,1:].ravel();c=c.ravel()
        rows+=[a,b];cols+=[b,a];val+=[c,c];np.add.at(dia,a,-c);np.add.at(dia,b,-c)
        dia[I[0]]-=nu[0]/(.5*h)*2;dia[I[-1]]-=2/R;dia[I[:,0]]-=2/r;dia[I[:,-1]]-=2/r
        A=sp.csc_matrix((np.r_[np.concatenate(val),dia],(np.r_[np.concatenate(rows),I.ravel()],np.r_[np.concatenate(cols),I.ravel()])))
        psi=la.spsolve(A,-(J*Br*h).ravel()).reshape(nr,nz)  # B in tesla, mm units
        Bz=np.gradient(psi,h,axis=0)/rr;Brr=-np.gradient(psi,h,axis=1)/rr;B=np.hypot(Bz,Brr)
        if w:
            n=np.where(st,np.maximum(1/500,1-Bs/np.maximum(B,1e-6)),1.);d=abs(n-nu)[st].max();nu=np.where(st,.5*nu+.5*n,1.)
            if d<2e-3:break
    j=int(round((gap/2+Z)/h));bz=(Bz[:,j-1]+Bz[:,j])/2;br=(Brr[:,j-1]+Brr[:,j])/2
    return float((((bz**2-br**2)/(2*mu0))*2*np.pi*r*h).sum()*1e-6/9.81e-3)
def test():
    # axial pull of two equal magnets 8x3 at 2 mm, from the sum over current loops (elliptic integrals)
    from scipy.special import ellipk,ellipe
    a=4.;M=1.17/mu0;n=60;t=3.;g=2.;dz=t/n;F=0
    for i in range(n):
        for j in range(n):
            d=g+(i+.5)*dz+(j+.5)*dz;m=4*a*a/(4*a*a+d*d);k=np.sqrt(m)
            F+=mu0*(M*dz*1e-3)**2*d*k/(4*a*np.sqrt(1))*((2-m)/(1-m)*ellipe(m)-2*ellipk(m))/1
    return F/9.81e-3,pull(8,3,2.,w=0,other=3.)
if __name__=='__main__':
    print('two magnets 8x3 at 2 mm: loops %.0f g, grid %.0f g'%test())
    for D,t in((6,2),(8,2),(8,3),(10,2)):
        for nm,od,i,w in(('M3 washer 7x0.5',7,3.2,.5),('M3 wide 9x0.8',9,3.2,.8),('M4 washer 9x0.8',9,4.3,.8)):
            print(f'magnet {D}x{t} mm, {nm}:',*('%.1f mm: %.0f g;'%(g,pull(D,t,g,od,i,w)) for g in(.4,.6,.8,1.,1.4)))

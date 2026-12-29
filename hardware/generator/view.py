from geom import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
f,A=plt.subplots(1,2,figsize=(30,15))
for l in(0,1):
    p,_=pour(l);a=owner(l,p);im=np.full(X.shape+(3,),255,np.uint8);im[RR<18]=(12,60,45);im[a==NI[G]]=(60,130,95);im[(a>0)&(a!=NI[G])]=(205,85,45)
    if l==0:
        for r,n,net,x,y,w,h in PADS:z=win('r',(x,y,w/2,h/2),0);im[z]=(232,192,96)
    else:
        for j,(n,x,y,d) in BP.items():z=win('c',(x,y,d/2),0);im[z][dist('c',(x,y,d/2),z)<=0]=(232,192,96)
    for v in VI:z=win('c',(v[1],v[2],.15),0);im[z]=(20,20,20)
    B=A[l];B.imshow(im,extent=(-M,M,M,-M),interpolation='nearest');B.set_xlim(-18.5,18.5);B.set_ylim(18.5,-18.5)
    if l==0:
        for r in P:B.text(*pos[r][:2],r,color='w',fontsize=11,ha='center',va='center',weight='bold')
    else:
        for j,(n,x,y,d) in BP.items():B.text(x,y,BPN[j],fontsize=11,ha='center',va='center')
    done=set()
    for t in sorted(TR,key=lambda t:-math.dist(t[2],t[3])):
        if t[1]==l and t[0]!=G and t[0] not in done:done.add(t[0]);B.text((t[2][0]+t[3][0])/2,(t[2][1]+t[3][1])/2,t[0],color='yellow',fontsize=9,ha='center')
plt.tight_layout();plt.savefig('view.png',dpi=62)

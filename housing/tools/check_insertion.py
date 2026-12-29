import numpy as np,check as c,scad
g,E=scad.load('../tealight_housing.scad',part='none');M=lambda n:scad.module(E,n);v=lambda n:E.g('v',n);st=.1
ax=c.grid([-20,-20,-.2],[20,20,15.6]);S=np.load('shell.npy')
for n in('battery','board','board_components'):
    o=c.vox(M(n),ax);foot=o.any(0);lowest=np.where(foot,o.argmax(0),0)
    k=np.arange(len(S))[:,None,None];hit=S&foot[None]&(k<lowest[None]);p=hit.any(0);Y,X=np.nonzero(p)
    print(n,'has to pass over',round(p.sum()*st*st,2),'mm2',[ (round(float(ax[0][X[i]]),1),round(float(ax[1][Y[i]]),1)) for i in range(0,len(X),max(1,len(X)//10))])

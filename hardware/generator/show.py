import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,sys,math
from matplotlib.patches import Rectangle,Circle,Polygon
from design import *;from pos import pos
bad=[]
R=list(P)
for i,r in enumerate(R):
    w,h=ext(r,pos[r]);x,y=pos[r][:2];c=math.hypot(abs(x)+w/2,abs(y)+h/2)
    if c>17.7:bad.append((r,'edge',round(c,2)))
    for q in R[:i]:
        W,H=ext(q,pos[q]);ox=(w+W)/2-abs(x-pos[q][0]);oy=(h+H)/2-abs(y-pos[q][1])
        if ox>.02 and oy>.02:bad.append((q,r,round(ox,2),round(oy,2)))
print('overlaps',bad,'missing',[r for r in P if r not in pos])
f,A=plt.subplots(figsize=(13,13));A.set_aspect('equal');A.set_xlim(-18.5,18.5);A.set_ylim(18.5,-18.5)
A.add_patch(Circle((0,0),18,fc='#0d3b2e'));A.add_patch(Polygon(ANT,fc='#c8502d'));A.add_patch(Rectangle((-15,-10),30,20,fill=False,ec='yellow',ls='--'))
for j,(n,x,y,d) in BP.items():A.add_patch(Circle((x,y),d/2,fill=False,ec='#6cf',ls='--'))
for r in P:
    for n,x,y,w,h,net in pads(r,pos[r]):A.add_patch(Rectangle((x-w/2,y-h/2),w,h,fc='#e8c060'));A.text(x,y,net or '',fontsize=4.5,ha='center',va='center')
    x,y,_=pos[r];w,h=ext(r,pos[r]);A.add_patch(Rectangle((x-w/2,y-h/2),w,h,fill=False,ec='w',lw=.7));A.text(x,y,r,color='w',fontsize=8,ha='center',va='center',weight='bold')
plt.tight_layout();plt.savefig('place.png',dpi=80)

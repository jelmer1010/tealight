import math
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,Annulus
from check import parse,ch,F,O,P,RINGS
import json,sys
from design import *
pos={r:tuple(v) for r,v in json.load(open('pl21.json')).items()}
b=parse(open(O+'tealight.kicad_pcb').read())
fig,ax=plt.subplots(1,3,figsize=(30,10.6))
for k,A in enumerate(ax):
    A.set_aspect('equal');A.set_xlim(-18.6,18.6) if k<2 else A.set_xlim(18.6,-18.6);A.set_ylim(18.6,-18.6);A.axis('off');A.add_patch(Circle((0,0),18,fc='#0d3b2e',ec='k'));A.set_title(['Top: components, F.Cu, antenna','Inner layers: both solid GND planes','Bottom, seen from below: pogo rings'][k],fontsize=18)
ax[0].add_patch(Circle((0,0),13.5,fill=False,ec='#5a8',ls=':'))
for g in ch(b,'segment'):
    s=[F(v)-100 for v in ch(g,'start')[0][1:]];e=[F(v)-100 for v in ch(g,'end')[0][1:]];A=ax[0] if ch(g,'layer')[0][1]=='F.Cu' else ax[1]
    A.plot([s[0],e[0]],[s[1],e[1]],color='#c8502d' if A is ax[0] else '#d9a520',lw=F(ch(g,'width')[0][1])*18.5,solid_capstyle='round',zorder=2)
for r in P:
    for n,x,y,w,h,net in pads(r,pos[r]):ax[0].add_patch(Rectangle((x-w/2,y-h/2),w,h,fc='#e8c060',zorder=3));ax[0].text(x,y,n,fontsize=6,ha='center',va='center',zorder=6)
    x,y,_=pos[r];w,h=cy(r,pos[r]);ax[0].add_patch(Rectangle((x-w/2,y-h/2),w,h,fill=False,ec='w',lw=.8,zorder=4));ax[0].text(x,y,r,color='w',fontsize=10,weight='bold',ha='center',va='center',zorder=7,bbox=dict(fc='#0008',ec='none',pad=.6))
for j,(n,r,w) in RINGS.items():
    ax[2].add_patch(Circle((0,0),w,fc='#e8c060') if r==0 else Annulus((0,0),r+w/2,w,fc='#e8c060'));ax[2].text(0,-r,n,ha='center',va='center',fontsize=11,weight='bold')
for v in ch(b,'via'):
    x,y=[F(q)-100 for q in ch(v,'at')[0][1:]]
    for A in ax:A.add_patch(Circle((x,y),.25,fc='#bbb',zorder=5));A.add_patch(Circle((x,y),.15,fc='k',zorder=5))
plt.tight_layout();plt.savefig('out/tealight_pcb_preview.png',dpi=75);plt.close()
s=parse(open(O+'tealight.kicad_sch').read());lib={x[1]:x for x in ch(ch(s,'lib_symbols')[0],'symbol')}
fig=plt.figure(figsize=(26,18.4));A=fig.add_axes([0,0,1,1]);A.set_xlim(0,420);A.set_ylim(297,0);A.axis('off')
for y in ch(s,'symbol'):
    X,Y=map(F,ch(y,'at')[0][1:3])
    for u in ch(lib[ch(y,'lib_id')[0][1]],'symbol'):
        for p in ch(u,'polyline'):
            q=[(X+F(a[1]),Y-F(a[2])) for a in ch(ch(p,'pts')[0],'xy')];A.plot(*zip(*q),color='#a00',lw=1.4)
        for p in ch(u,'rectangle'):
            a,c=ch(p,'start')[0],ch(p,'end')[0];A.add_patch(Rectangle((X+F(a[1]),Y-F(a[2])),F(c[1])-F(a[1]),F(a[2])-F(c[2]),fc='#ffc',ec='#a00'))
        for p in ch(u,'pin'):
            a=ch(p,'at')[0];L=F(ch(p,'length')[0][1]);d=1 if a[3]=='0' else -1;x0,y0=X+F(a[1]),Y-F(a[2]);A.plot([x0,x0+d*L],[y0,y0],color='#a00',lw=1)
            if 'U'==[z[2] for z in ch(y,'property') if z[1]=='Reference'][0][0]:A.text(x0+d*(L+.6),y0,ch(p,'name')[0][1],fontsize=8,va='center',ha='left' if d>0 else 'right');A.text(x0+d*1.2,y0-.2,ch(p,'number')[0][1],fontsize=6,va='bottom',ha='center')
    for p in ch(y,'property'):
        if p[1] in('Reference','Value'):a=ch(p,'at')[0];A.text(F(a[1]),F(a[2]),p[2],fontsize=8,color='#066',ha='center',va='center')
for w in ch(s,'wire'):A.plot(*zip(*[(F(a[1]),F(a[2])) for a in ch(ch(w,'pts')[0],'xy')]),color='g',lw=1.2)
for g in ch(s,'global_label'):a=ch(g,'at')[0];A.text(F(a[1]),F(a[2]),g[1],fontsize=8,color='#800',va='center',ha='right' if a[3]=='180' else 'left',bbox=dict(fc='none',ec='#800',lw=.6,pad=1.2))
for t in ch(s,'text'):a=ch(t,'at')[0];A.text(F(a[1]),F(a[2]),t[1].replace('\\n','\n'),fontsize=9 if len(t[1])>60 else 13,va='top')
plt.savefig('sch.png',dpi=62)

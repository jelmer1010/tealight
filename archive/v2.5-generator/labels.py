import json,math
from design import *
F={'0':['0,0 4,0 4,6 0,6 0,0'],'1':['1,1 2,0 2,6','1,6 3,6'],'2':['0,1 1,0 3,0 4,1 4,2 0,6 4,6'],'3':['0,0 4,0 2,2 4,4 4,5 3,6 1,6 0,5'],'4':['3,6 3,0 0,4 4,4'],'5':['4,0 0,0 0,2 3,2 4,3 4,5 3,6 0,6'],'6':['3,0 1,0 0,2 0,5 1,6 3,6 4,5 4,3 0,3'],'7':['0,0 4,0 1,6'],'8':['1,0 3,0 4,1 4,2 3,3 1,3 0,2 0,1 1,0','1,3 0,4 0,5 1,6 3,6 4,5 4,4 3,3'],'9':['4,3 0,3 0,1 1,0 3,0 4,1 4,4 3,6 1,6'],
'B':['0,0 3,0 4,1 4,2 3,3 0,3','3,3 4,4 4,5 3,6 0,6 0,0'],'C':['4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5'],'D':['0,0 2,0 4,2 4,4 2,6 0,6 0,0'],'E':['4,0 0,0 0,6 4,6','0,3 3,3'],'L':['0,0 0,6 4,6'],'P':['0,6 0,0 3,0 4,1 4,2 3,3 0,3'],'R':['0,6 0,0 3,0 4,1 4,2 3,3 0,3','2,3 4,6'],'S':['4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5'],'T':['0,0 4,0','2,0 2,6'],'U':['0,0 0,5 1,6 3,6 4,5 4,0'],'Y':['0,0 2,3 4,0','2,3 2,6'],'V':['0,0 2,6 4,0'],'.':['2,6 2,5.6'],'+':['2,1 2,5','0,3 4,3']}
H=.8;S=H/6
def strokes(t,x,y,r):
    W=(len(t)*6-2)*S;out=[]
    for i,c in enumerate(t):
        for p in F[c]:
            q=[tuple(map(float,k.split(','))) for k in p.split()]
            q=[(i*6*S+a*S-W/2,b*S-H/2) for a,b in q]
            out.append([(x+rot(a,b,r)[0],y+rot(a,b,r)[1]) for a,b in q])
    return out
def place(pos,vias):
    hard=[];body=[]
    for r in P:
        for n,x,y,w,h,_ in pads(r,pos[r]):hard.append((x,y,w/2+.12,h/2+.12))
        w,h=cy(r,pos[r]);body.append((r,pos[r][0],pos[r][1],w/2-.35,h/2-.3))
    res=[];used=[]
    def ok(x,y,w,h,me):
        if math.hypot(abs(x)+w,abs(y)+h)>13.9:return False
        hit=lambda o:abs(x-o[0])<w+o[2] and abs(y-o[1])<h+o[3]
        return not any(map(hit,hard)) and not any(map(hit,used)) and not any(hit(b[1:]) for b in body)
    items=[(r,r) for r in P]
    for r,pn in(('BT1','1'),('LED1','2')):items.append((r+':'+pn,'+'))
    miss=[]
    for key,t in sorted(items,key=lambda i:(i[1]!='+',-len(i[1]))):
        r=key.split(':')[0]
        if ':' in key:
            cx,cy_=[(p[1],p[2]) for p in pads(r,pos[r]) if p[0]==key.split(':')[1]][0];bw=bh=.6
        else:
            cx,cy_=pos[r][:2];bw,bh=[v/2 for v in cy(r,pos[r])]
        best=None
        for a in(0,90):
            w=((len(t)*6-2)*S+.15)/2+.05;h=(H+.15)/2+.05
            if a:w,h=h,w
            for i in range(-60,61):
                for j in range(-60,61):
                    dx,dy=i*.1,j*.1
                    d=math.hypot(max(0,abs(dx)-bw),max(0,abs(dy)-bh))+.15*math.hypot(dx,dy)+(.1 if a else 0)
                    if d<2.2 and (best is None or d<best[0]) and ok(cx+dx,cy_+dy,w,h,r):best=(d,cx+dx,cy_+dy,a,w,h)
        if best:_,x,y,a,w,h=best;used.append((x,y,w+.4,h+.12));res.append((t,round(x,2),round(y,2),a))
        else:miss.append(t)
    t='V2.5';w=((len(t)*6-2)*S+.15)/2+.05;h=(H+.15)/2+.05;b=None
    for i in range(-120,121):
        for j in range(-120,121):
            x,y=i*.1,j*.1;d=math.hypot(x,y)
            if (b is None or d<b[0]) and ok(x,y,w,h,None):b=(d,x,y)
    if b:res.append((t,round(b[1],2),round(b[2],2),0))
    else:miss.append(t)
    return res,miss

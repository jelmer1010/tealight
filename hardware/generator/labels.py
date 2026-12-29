# silkscreen texts: (text,x,y,angle,layer,height), placed clear of pads, bodies and each other
import math,json
from design import *;from pos import pos
W=lambda t,z:(len(t)*.92-.12)*z   # KiCad stroke font, close enough
LAB=[];used=[]
hard=[(x,y,w/2+.17,h/2+.17) for r in P for n,x,y,w,h,_ in pads(r,pos[r])];body={r:(*pos[r][:2],ext(r,pos[r],3)[0]/2+.05,ext(r,pos[r],3)[1]/2+.05) for r in P}
def ok(x,y,w,h):
    if math.hypot(abs(x)+w,abs(y)+h)>17.4 or y-h<GE+.1 or (abs(x)-w<1.6 and y+h>16):return False
    hit=lambda o:abs(x-o[0])<w+o[2] and abs(y-o[1])<h+o[3]
    return not any(map(hit,hard)) and not any(map(hit,used)) and not any(map(hit,body.values()))
MISS=[]
def place(t,cx,cy_,bw,bh,z=.8,far=2.6,angs=(0,90)):
    best=None
    for a in angs:
        w,h=W(t,z)/2+.08,z/2+.12
        if a:w,h=h,w
        for i in range(-44,45):
            for j in range(-44,45):
                dx,dy=i*.1,j*.1;d=math.hypot(max(0,abs(dx)-bw),max(0,abs(dy)-bh))+.12*math.hypot(dx,dy)+(.25 if a else 0)
                if d<far and (best is None or d<best[0]) and ok(cx+dx,cy_+dy,w,h):best=(d,cx+dx,cy_+dy,a,w,h)
    if not best:MISS.append(t);return
    _,x,y,a,w,h=best;used.append((x,y,w+.12,h+.02));LAB.append((t,round(x,2),round(y,2),a,'F',z))
for r,t in(('BT1','BAT'),('LED1','LED')):
    p=pads(r,pos[r]);place('+',p[0][1],p[0][2],1.1,1.2,1.0);place('-',p[1][1],p[1][2],1.1,1.2,1.0);place(t,*pos[r][:2],.3,1.2,1.0)
dense=['C11','C12','L3','C15','C19','C16','C17','C14','C13','C8','C9','C4','C6','FB1','FB2']
for r in dense+[r for r in P if r not in dense and P[r][1]!='WIRE2']:
    w,h=ext(r,pos[r],3);place(r,*pos[r][:2],w/2,h/2)
place('TEALIGHT 3.0',2.5,7.0,.1,.1,1.0,9,(0,))
for j,(n,x,y,d) in BP.items():
    if d>3:LAB.append((BPN[j],x,round(y-d/2-1.0,2),0,'B',1.2))
    elif not n.startswith('NC_'):LAB.append((BPN[j],x,round(y-(d+BL[j])/2-.75,2),0,'B',.8))
LAB+=[('TEALIGHT 3.0',0,-9.4,0,'B',1.2),('EFR32BG22  BLE',0,-7.7,0,'B',.9),('WASHER',0,-1.8,0,'B',1)]
RING=(0,-1.8,4.7)  # place of the washer on the bottom: x, y, radius. The magnet in the dock pulls on it
if __name__=='__main__':print(len(LAB),'texts, no room for',MISS)

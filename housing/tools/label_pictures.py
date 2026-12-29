import numpy as np,math,base64,subprocess
def proj(cam,look,fov,p,W=900,H=840):
    cam=np.array(cam,float);f=np.array(look,float)-cam;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);d=np.array(p,float)-cam;s=math.tan(math.radians(fov/2))
    return W/2+(d@r)/(d@f)/s*H/2,H/2-(d@u)/(d@f)/s*H/2
def make(src,out,view,title,labs):
    o=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1500" height="1400" viewBox="0 0 900 840"><image width="900" height="840" xlink:href="data:image/png;base64,{base64.b64encode(open(src,"rb").read()).decode()}"/><text x="28" y="44" font-family="DejaVu Sans" font-size="21" font-weight="bold" fill="#222">{title[0]}</text><text x="28" y="70" font-family="DejaVu Sans" font-size="16" fill="#555">{title[1]}</text>'
    for p,(tx,ty),t in labs:
        x,y=proj(*view,p);w=len(t)*9.1;left=tx+w/2<x;ex=min(max(x,tx),tx+w);ey=ty+7 if y>ty else ty-19
        if abs(ex-x)>w/2+20 or not(tx<=x<=tx+w):ex=tx+w+5 if left else tx-5;ey=ty-6
        o+=f'<path d="M{ex:.0f} {ey:.0f}L{x:.0f} {y:.0f}" stroke="#222" stroke-width="1.6" fill="none"/><circle cx="{x:.0f}" cy="{y:.0f}" r="3.6" fill="#222" stroke="#fff" stroke-width="1.2"/><text x="{tx}" y="{ty}" font-family="DejaVu Sans" font-size="16" fill="#111">{t}</text>'
    open('t.svg','w').write(o+'</svg>');subprocess.run(['rsvg-convert','t.svg','-o',out],check=True)
v1=((46,-112,66),(0,0,18.5),24);v2=((24,-120,34),(0,0,19.5),23);v3=((-30,-62,-92),(0,0,4),24)
make('v1.png','../pictures/candle.png',v1,('Assembled','Body 39 mm wide and 15.3 mm high, 43.3 mm with the flame'),[((0,-19.4,2.2),(120,808),'index groove for the dock'),((0,-.95,15.45),(610,318),'wick (LED wires)')])
make('v2.png','../pictures/cutaway.png',v2,('Cut open','Front half removed'),[((1.4,0,19.9),(640,420),'LED in the flame'),((0,0,27),(600,250),'hollow, brings light to the tip'),((-1.3,0,18.9),(170,450),'plug'),((.6,0,16.8),(190,490),'wick'),((6,-.5,8.5),(560,800),'902030 battery'),((-6,0,1.4),(230,800),'board, parts on top'),((-18.8,0,.5),(24,740),'rim')])
make('v3.png','../pictures/underside.png',v3,('Underside','Contacts sit 1 mm above the table'),[((-7.5,-4.6,1),(90,300),'5 V'),((7.5,-4.6,1),(770,560),'ground'),((-6.35,-13.5,1),(40,160),'programming contacts'),((0,-17.2,.8),(330,130),'key in the board notch'),((0,-19,1.6),(690,120),'index groove'),((-4.6,17.3,.6),(180,770),'snap (4x)'),((18.2,0,.6),(700,640),'pry slot')])

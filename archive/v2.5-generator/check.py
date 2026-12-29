import math,re,sys
O='out/tealight_kicad/'
def parse(t):
    st=[[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)',t):
        if m[2]=='(':st.append([])
        elif m[2]==')':x=st.pop();st[-1].append(x)
        else:st[-1].append(m[1] if m[1] is not None else m[3])
    assert len(st)==1,'unbalanced';return st[0][0]
ch=lambda e,k:[x for x in e if isinstance(x,list) and x and x[0]==k]
F=float
from design import P,RINGS
want={}
for r,p in P.items():
    for n in p[2]:want[(r,n)]=p[2][n]
for j,v in RINGS.items():want[(j,'1')]=v[0]
# schematic: geometric netlist
s=parse(open(O+'tealight.kicad_sch').read());lib={x[1]:x for x in ch(ch(s,'lib_symbols')[0],'symbol')}
lab={(round(F(l_[1]),2),round(F(l_[2]),2)):x[1] for x in ch(s,'global_label') for l_ in ch(x,'at')}
wires=[[tuple(round(F(v),2) for v in xy[1:]) for xy in ch(ch(w,'pts')[0],'xy')] for w in ch(s,'wire')];nc={tuple(round(F(v),2) for v in ch(x,'at')[0][1:3]) for x in ch(s,'no_connect')}
got={}
for y in ch(s,'symbol'):
    ref=[p[2] for p in ch(y,'property') if p[1]=='Reference'][0];x0,y0=map(F,ch(y,'at')[0][1:3])
    for sub in ch(lib[ch(y,'lib_id')[0][1]],'symbol'):
        for pn in ch(sub,'pin'):
            a=ch(pn,'at')[0];pt=(round(x0+F(a[1]),2),round(y0-F(a[2]),2));n=ch(pn,'number')[0][1]
            e=[b if pt==a_ else a_ for a_,b in wires if pt in(a_,b)]
            got[(ref,n)]=lab.get(e[0]) if e else (None if pt in nc else 'FLOATING')
print('schematic pins',len(got),'mismatch:',{k:(got.get(k),want.get(k)) for k in set(got)|set(want) if got.get(k)!=want.get(k) or (k in got)!=(k in want)})
# pcb
b=parse(open(O+'tealight.kicad_pcb').read());name={n[1]:n[2] for n in ch(b,'net')};it=[];gp={}
for fp in ch(b,'footprint'):
    ref=[p[2] for p in ch(fp,'property') if p[1]=='Reference'][0];a=[F(v) for v in ch(fp,'at')[0][1:]]+[0];t=math.radians(a[2])
    for p in ch(fp,'pad'):
        q=[F(v) for v in ch(p,'at')[0][1:]]+[0];x=a[0]+q[0]*math.cos(t)+q[1]*math.sin(t);y=a[1]-q[0]*math.sin(t)+q[1]*math.cos(t);w,h=map(F,ch(p,'size')[0][1:])
        n=ch(p,'net');n=n[0][2] if n else None;gp[(ref,p[1])]=n;n=n or f'NC{ref}{p[1]}'
        if p[3]=='custom':g=ch(ch(p,'primitives')[0],'gr_circle')[0];r=abs(F(ch(g,'center')[0][1]));it.append(('ring',3,n,(a[0],a[1],r,w/2),ref))
        elif p[3]=='circle':it.append(('c',3,n,(x,y,w/2),ref))
        else:
            if round(q[2]%180)==90:w,h=h,w
            it.append(('r',0,n,(x,y,w/2,h/2),ref+'.'+p[1]))
print('pcb pad nets mismatch:',{k:(gp.get(k),want.get(k)) for k in set(gp)|set(want) if gp.get(k)!=want.get(k)})
LY={'F.Cu':0,'In2.Cu':2}
for g in ch(b,'segment'):it.append(('s',LY[ch(g,'layer')[0][1]],name[ch(g,'net')[0][1]],tuple(map(F,ch(g,'start')[0][1:]+ch(g,'end')[0][1:]+[F(ch(g,'width')[0][1])/2])),'trk'))
vs=[(F(ch(v,'at')[0][1]),F(ch(v,'at')[0][2]),name[ch(v,'net')[0][1]]) for v in ch(b,'via')]
for x,y,n in vs:
    for l in(0,2,3):it.append(('c',l,n,(x,y,.25),'via%.1f,%.1f'%(x-100,y-100)))
def samp(o): # dense outline/centreline samples with radius
    k,_,_,g,_=o
    if k=='c':return [(g[0],g[1],g[2])]
    if k=='s':
        L=math.hypot(g[2]-g[0],g[3]-g[1]);m=max(1,int(L/.05));return [(g[0]+(g[2]-g[0])*i/m,g[1]+(g[3]-g[1])*i/m,g[4]) for i in range(m+1)]
def dist(A,B):
    if A[0] in('r','ring') and B[0] not in('r','ring'):A,B=B,A
    if A[0]=='r' and B[0]=='r':
        a,c=A[3],B[3];return math.hypot(max(0,abs(a[0]-c[0])-a[2]-c[2]),max(0,abs(a[1]-c[1])-a[3]-c[3]))
    if A[0]=='ring':
        a,c=A[3],B[3];return abs(a[2]-c[2])-a[3]-c[3] if B[0]=='ring' else 9
    d=9
    for x,y,r in samp(A):
        g=B[3]
        if B[0]=='r':e=math.hypot(max(0,abs(x-g[0])-g[2]),max(0,abs(y-g[1])-g[3]))-r
        elif B[0]=='ring':e=abs(math.hypot(x-g[0],y-g[1])-g[2])-g[3]-r
        else:e=min(math.hypot(x-u,y-v)-r-r2 for u,v,r2 in ([(g[0],g[1],g[2])] if B[0]=='c' else [seg(x,y,g)]))
        d=min(d,e)
    return d
def seg(x,y,g):
    dx,dy=g[2]-g[0],g[3]-g[1];L=dx*dx+dy*dy;t=max(0,min(1,((x-g[0])*dx+(y-g[1])*dy)/L)) if L else 0;return g[0]+t*dx,g[1]+t*dy,g[4]
par=list(range(len(it)))
def fd(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
mn=9;bad=[]
for i in range(len(it)):
    for j in range(i):
        A,B=it[i],it[j]
        if A[2]==B[2]:
            if A[1]==B[1] and dist(A,B)<=1e-3:par[fd(i)]=fd(j)
        elif A[1]==B[1]:
            d=dist(A,B);mn=min(mn,d)
            if d<.1495:bad.append((round(d,3),A[2],A[4],B[2],B[4]))
vi=[i for i,o in enumerate(it) if o[4].startswith('via')]
for k in range(0,len(vi),3):par[fd(vi[k])]=fd(vi[k+1]);par[fd(vi[k])]=fd(vi[k+2])
g=[i for i in vi if it[i][2]=='GND']
for i in g:par[fd(i)]=fd(g[0])
op={}
for i,o in enumerate(it):
    if not o[2].startswith('NC'):op.setdefault(o[2],set()).add(fd(i))
print('copper items',len(it),'min clearance %.3f'%mn,'violations',bad);print('open nets',{k:len(v) for k,v in op.items() if len(v)>1})
print('vias',len(vs),'min hole-hole %.2f'%min(math.hypot(a[0]-c[0],a[1]-c[1])-.3 for i,a in enumerate(vs) for c in vs[:i]),'via-in-pad',[n for x,y,n in vs for o in it if o[0]=='r' and math.hypot(max(0,abs(x-o[3][0])-o[3][2]),max(0,abs(y-o[3][1])-o[3][3]))<.25])
print('max copper radius %.2f'%max(math.hypot(x-100,y-100)+r for o in it if o[0] in'cs' for x,y,r in samp(o)))
pp={o[4]:o[3] for o in it if o[0]=='r'}

import re as _r;exec([l for l in open('place.py') if l.startswith('AFF')][0]);print('critical',{a+'-'+c:round(math.hypot(pp[a][0]-pp[c][0],pp[a][1]-pp[c][1]),1) for a,c,w in AFF})

"""Small OpenSCAD reader: parses the real .scad file and answers 'is this point inside?'"""
import re,math,sys,numpy as np
from matplotlib.path import Path
TK=re.compile(r'\s+|//[^\n]*|/\*.*?\*/|(?P<n>\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+)|(?P<s>"(?:\\.|[^"\\])*")|(?P<i>\$?[A-Za-z_]\w*)|(?P<o><=|>=|==|!=|&&|\|\||[-+*/%<>=!?:;,.(){}\[\]#])',re.S)
def lex(t):
    p=0;o=[]
    while p<len(t):
        m=TK.match(t,p)
        if not m:raise SyntaxError('character %r at line %d'%(t[p],t.count('\n',0,p)+1))
        if m.lastgroup:o.append((m.lastgroup,m[m.lastgroup],t.count('\n',0,p)+1))
        p=m.end()
    return o+[('e','',-1)]
class P:
    def __init__(s,t):s.t=lex(t);s.i=0
    def pk(s,v=None):return s.t[s.i][1]==v and s.t[s.i][0]!='s' if v is not None else s.t[s.i]
    def nx(s):s.i+=1;return s.t[s.i-1]
    def ex(s,v):
        k=s.nx()
        if k[1]!=v:raise SyntaxError(f'line {k[2]}: expected {v!r}, found {k[1]!r}')
    def ac(s,v):
        if s.pk(v):s.i+=1;return True
    def prog(s):
        o=[]
        while s.pk()[0]!='e':o.append(s.st())
        return [x for x in o if x]
    def block(s):
        if s.ac('{'):
            o=[]
            while not s.ac('}'):o.append(s.st())
            return [x for x in o if x]
        x=s.st();return [x] if x else []
    def params(s):
        s.ex('(');o=[]
        while not s.ac(')'):
            n=s.nx()[1];d=None
            if s.ac('='):d=s.e()
            o.append((n,d));s.ac(',')
        return o
    def args(s,c=')'):
        o=[]
        while not s.ac(c):
            if s.pk()[0]=='i' and s.t[s.i+1][1]=='=' :n=s.nx()[1];s.ex('=');o.append((n,s.e()))
            else:o.append((None,s.e()))
            if not s.pk(c):s.ex(',')
        return o
    def st(s):
        if s.ac(';'):return None
        if s.pk('{'):return ('mod','union',[],s.block(),s.pk()[2])
        k,v,l=s.pk()
        if v=='module':s.nx();n=s.nx()[1];p=s.params();return ('def',n,p,s.block())
        if v=='function':s.nx();n=s.nx()[1];p=s.params();s.ex('=');b=s.e();s.ex(';');return ('fun',n,p,b)
        if v=='if':
            s.nx();s.ex('(');c=s.e();s.ex(')');a=s.block();b=s.block() if s.ac('else') else [];return ('if',c,a,b)
        if k!='i':raise SyntaxError(f'line {l}: unexpected {v!r}')
        s.nx()
        if s.ac('='):b=s.e();s.ex(';');return ('set',v,b,l)
        s.ex('(');a=s.args();ch=[] if s.ac(';') else s.block();return ('mod',v,a,ch,l)
    def e(s):
        c=s.bi(0)
        if s.ac('?'):a=s.e();s.ex(':');b=s.e();return ('?',c,a,b)
        return c
    LV=[['||'],['&&'],['==','!='],['<','>','<=','>='],['+','-'],['*','/','%']]
    def bi(s,n):
        if n==len(s.LV):return s.un()
        a=s.bi(n+1)
        while s.pk()[0]=='o' and s.pk()[1] in s.LV[n]:o=s.nx()[1];a=('b',o,a,s.bi(n+1))
        return a
    def un(s):
        if s.ac('-'):return ('neg',s.un())
        if s.ac('!'):return ('not',s.un())
        if s.ac('+'):return s.un()
        a=s.at()
        while s.pk('['):s.nx();i=s.e();s.ex(']');a=('ix',a,i)
        return a
    def comp(s):
        if s.pk('for') or s.pk('let') or s.pk('if'):
            k=s.nx()[1];s.ex('(')
            if k=='if':c=s.e();s.ex(')');return ('cif',c,s.comp())
            a=s.args();return ('c'+k,a,s.comp())
        return ('one',s.e())
    def at(s):
        k,v,l=s.nx()
        if k=='n':return ('v',float(v))
        if k=='s':return ('v',v[1:-1])
        if v=='(':a=s.e();s.ex(')');return a
        if v=='[':
            if s.ac(']'):return ('l',[])
            f=s.comp()
            if f[0]=='one' and s.ac(':'):
                b=s.e();c=s.e() if s.ac(':') else None;s.ex(']');return ('r',f[1],b,c)
            o=[f]
            while not s.ac(']'):
                s.ex(',')
                if s.ac(']'):break
                o.append(s.comp())
            return ('l',o)
        if v in('true','false'):return ('v',v=='true')
        if v=='undef':return ('v',None)
        if k=='i':
            if s.ac('('):return ('c',v,s.args(),l)
            return ('n',v,l)
        raise SyntaxError(f'line {l}: unexpected {v!r}')
class Env:
    def __init__(s,up=None):s.v={};s.f={};s.m={};s.up=up;s.ch=None
    def g(s,k,n):
        e=s
        while e:
            if n in getattr(e,k):return getattr(e,k)[n]
            e=e.up
        raise NameError(f'unknown {dict(v="variable",f="function",m="module")[k]} {n}')
D=math.radians;ECHO=[]
def tol(x):return x if not isinstance(x,range_) else list(x)
class range_:
    def __init__(s,a,c,b):s.a,s.c,s.b=a,c,b
    def __iter__(s):
        n=int(math.floor((s.b-s.a)/s.c+1e-9))
        return iter([s.a+i*s.c for i in range(n+1)])
FN={'sin':lambda x:math.sin(D(x)),'cos':lambda x:math.cos(D(x)),'sqrt':math.sqrt,'pow':lambda a,b:a**b,'max':lambda *a:max(a if len(a)>1 else a[0]),'min':lambda *a:min(a if len(a)>1 else a[0]),'abs':abs,'norm':lambda v:math.sqrt(sum(x*x for x in v)),'len':len,'floor':math.floor,'str':lambda *a:''.join(f'{x:g}' if isinstance(x,float) else str(x) for x in a),'concat':lambda *a:sum((list(x) for x in a),[])}
def ev(e,E):
    t=e[0]
    if t=='v':return e[1]
    if t=='n':
        try:return E.g('v',e[1])
        except NameError as x:raise NameError(f'line {e[2]}: {x}')
    if t=='neg':a=ev(e[1],E);return [-x for x in a] if isinstance(a,list) else -a
    if t=='not':return not ev(e[1],E)
    if t=='?':return ev(e[2],E) if ev(e[1],E) else ev(e[3],E)
    if t=='ix':return ev(e[1],E)[int(ev(e[2],E))]
    if t=='r':a=ev(e[1],E);b=ev(e[2],E);c=ev(e[3],E) if e[3] else None;return range_(a,1.0 if c is None else b,b if c is None else c)
    if t=='l':
        o=[]
        def co(c,E):
            if c[0]=='one':o.append(ev(c[1],E));return
            if c[0]=='cif':
                if ev(c[1],E):co(c[2],E)
                return
            N=Env(E)
            if c[0]=='clet':
                for n,x in c[1]:N.v[n]=ev(x,N)
                co(c[2],N);return
            def lp(i,N):
                if i==len(c[1]):co(c[2],N);return
                for x in ev(c[1][i][1],N):M=Env(N);M.v[c[1][i][0]]=x;lp(i+1,M)
            lp(0,N)
        for c in e[1]:co(c,E)
        return o
    if t=='c':
        a=[ev(x,E) for _,x in e[2]]
        try:p,b,U=E.g('f',e[1])
        except NameError:
            if e[1] in FN:return FN[e[1]](*a)
            raise NameError(f'line {e[3]}: unknown function {e[1]}')
        N=Env(U);bind(N,p,e[2],E);return ev(b,N)
    if t=='b':
        o=e[1];a=ev(e[2],E)
        if o=='&&':return a and ev(e[3],E)
        if o=='||':return a or ev(e[3],E)
        b=ev(e[3],E)
        if isinstance(a,list) and isinstance(b,list) and o in '+-':return [x+y if o=='+' else x-y for x,y in zip(a,b)]
        if o=='*' and isinstance(a,list):return [x*b for x in a]
        if o=='*' and isinstance(b,list):return [a*x for x in b]
        return {'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b,'%':lambda:math.fmod(a,b),'<':lambda:a<b,'>':lambda:a>b,'<=':lambda:a<=b,'>=':lambda:a>=b,'==':lambda:a==b,'!=':lambda:a!=b}[o]()
    raise ValueError(t)
def bind(N,p,args,E):
    pos=[x for n,x in args if n is None];nm={n:x for n,x in args if n}
    for (n,d) in p:
        if n in nm:N.v[n]=ev(nm.pop(n),E)
        elif pos:N.v[n]=ev(pos.pop(0),E)
        else:N.v[n]=ev(d,N) if d else None
    for n,x in nm.items():
        if not n.startswith('$'):raise TypeError(f'no parameter {n}')
        N.v[n]=ev(x,E)
# ---- geometry: (test(points Nx3)->bool, lo, hi)
class Geo:
    def __init__(s,f,lo,hi,dim=3,mesh=None):s.f,s.lo,s.hi,s.dim,s.mesh=f,np.array(lo,float),np.array(hi,float),dim,mesh
    def __call__(s,Q):
        r=np.zeros(len(Q),bool);n=len(s.lo);k=np.all((Q[:,:n]>=s.lo-1e-9)&(Q[:,:n]<=s.hi+1e-9),1)
        if k.any():r[k]=s.f(Q[k])
        return r
def uni(g):
    g=[x for x in g if x]
    if not g:return None
    if len(g)==1:return g[0]
    return Geo(lambda Q:np.logical_or.reduce([x(Q) for x in g]),np.min([x.lo for x in g],0),np.max([x.hi for x in g],0),g[0].dim)
def xf(g,M): # M 3x3+t
    A,t=M;Ai=np.linalg.inv(A);c=np.array([[x,y,z] for x in(g.lo[0],g.hi[0]) for y in(g.lo[1],g.hi[1]) for z in(g.lo[2],g.hi[2])])@A.T+t
    return Geo(lambda Q:g((Q-t)@Ai.T),c.min(0),c.max(0))
MESH=[]
def poly3(pts,faces):
    V=np.array(pts,float);T=np.array([[int(f[0]),int(f[i]),int(f[i+1])] for f in faces for i in range(1,len(f)-1)])
    ed={};
    for a,b,c in T:
        for u,v in((a,b),(b,c),(c,a)):ed[(u,v)]=ed.get((u,v),0)+1
    bad=[k for k,n in ed.items() if n!=1 or ed.get((k[1],k[0]))!=1];vol=np.einsum('ij,ij->i',V[T[:,0]],np.cross(V[T[:,1]],V[T[:,2]])).sum()/6
    MESH.append(dict(faces=len(T),open_edges=len(bad),volume=vol));A,B,C=V[T[:,0]],V[T[:,1]],V[T[:,2]]
    def f(Q): # count crossings of a ray straight up
        o=np.zeros(len(Q),int);q=Q[:,:2]+np.array([1.3e-6,2.7e-6]);key=np.round(q,9);u,inv=np.unique(key,axis=0,return_inverse=True);inv=inv.ravel();zs=[[] for _ in u]
        for a,b,c in zip(A,B,C):
            d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(d)<1e-15:continue
            m=np.nonzero((u[:,0]>=min(a[0],b[0],c[0]))&(u[:,0]<=max(a[0],b[0],c[0]))&(u[:,1]>=min(a[1],b[1],c[1]))&(u[:,1]<=max(a[1],b[1],c[1])))[0]
            if not len(m):continue
            x,y=u[m,0],u[m,1];l1=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d;l2=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d;k=(l1>=0)&(l2>=0)&(l1+l2<=1)
            for i,z in zip(m[k],(l1*a[2]+l2*b[2]+(1-l1-l2)*c[2])[k]):zs[i].append(z)
        od=np.argsort(inv,kind='stable');st=np.searchsorted(inv[od],np.arange(len(u)));en=np.append(st[1:],len(od))
        r=np.zeros(len(Q),bool)
        for i in range(len(u)):
            if zs[i]:s_=od[st[i]:en[i]];r[s_]=((np.array(zs[i])[None]>Q[s_,2][:,None]).sum(1)%2)==1
        return r
    return Geo(f,V.min(0),V.max(0))
def run(sts,E):
    for s in sts:
        if s[0]=='def':E.m[s[1]]=(s[2],s[3],E)
        elif s[0]=='fun':E.f[s[1]]=(s[2],s[3],E)
    seen={}
    for s in sts:
        if s[0]=='set':
            if s[1] in seen:print(f'WARNING line {s[3]}: {s[1]} assigned twice')
            seen[s[1]]=1
            if s[1] in OVER and E.up is None:E.v[s[1]]=OVER[s[1]]
            else:E.v[s[1]]=ev(s[2],E)
    out=[]
    for s in sts:
        if s[0]=='if':out+=run(s[2] if ev(s[1],E) else s[3],Env(E))
        elif s[0]=='mod':
            g=call(s,E)
            if g:out.append(g)
    return out
def call(s,E):
    _,n,args,ch,l=s
    try:p,b,U=E.g('m',n)
    except NameError:p=None
    if p is not None:N=Env(U);bind(N,p,args,E);N.ch=(ch,E);return uni(run(b,N))
    if n=='for':
        o=[]
        def lp(i,N):
            if i==len(args):o.extend(run(ch,Env(N)));return
            for x in ev(args[i][1],N):M=Env(N);M.v[args[i][0]]=x;lp(i+1,M)
        lp(0,Env(E));return uni(o)
    A={k or i:ev(x,E) for i,(k,x) in enumerate(args)};a=lambda k,i,d=None:A.get(k,A.get(i,d))
    if n=='assert':
        if not a('condition',0):raise AssertionError(a('message',1,''))
        return None
    if n=='echo':ECHO.append(', '.join(f'{k} = {v:g}' if isinstance(v,float) else f'{k} = {v}' for k,v in A.items()));return None
    kids=lambda:run(ch,Env(E))
    if n in('union','color'):return uni(kids())
    if n=='difference':
        k=kids();return Geo(lambda Q:k[0](Q)&~np.logical_or.reduce([x(Q) for x in k[1:]]),k[0].lo,k[0].hi)
    if n=='intersection':k=kids();return Geo(lambda Q:np.logical_and.reduce([x(Q) for x in k]),np.max([x.lo for x in k],0),np.min([x.hi for x in k],0))
    if n=='translate':g=uni(kids());return g and xf(g,(np.eye(3),np.array(a('v',0),float)))
    if n=='rotate':
        g=uni(kids());v=a('a',0);x,y,z=[D(q) for q in(v if isinstance(v,list) else[0,0,v])];c,s_=math.cos,math.sin
        return xf(g,(np.array([[c(z),-s_(z),0],[s_(z),c(z),0],[0,0,1]])@np.array([[c(y),0,s_(y)],[0,1,0],[-s_(y),0,c(y)]])@np.array([[1,0,0],[0,c(x),-s_(x)],[0,s_(x),c(x)]]),np.zeros(3)))
    if n=='cube':
        z=a('size',0);z=np.array(z if isinstance(z,list) else[z]*3,float);assert (z>0).all(),f'line {l}: cube size {z}';lo=-z/2 if a('center',1) else 0*z;return Geo(lambda Q:np.ones(len(Q),bool),lo,lo+z)
    if n=='cylinder':
        h=a('h',0);r=A['d']/2 if 'd' in A else A['r'];return Geo(lambda Q:Q[:,0]**2+Q[:,1]**2<=r*r,[-r,-r,0],[r,r,h])
    if n=='polygon':
        q=np.array(a('points',0),float);P_=Path(q);return Geo(lambda Q:P_.contains_points(Q[:,:2]),q.min(0),q.max(0),2)
    if n=='square':z=np.array(a('size',0),float);lo=-z/2 if a('center',1) else 0*z;return Geo(lambda Q:np.ones(len(Q),bool),lo,lo+z,2)
    if n=='rotate_extrude':
        g=uni(kids());an=a('angle',9,360.0);r=g.hi[0]
        def f(Q):
            q=np.c_[np.hypot(Q[:,0],Q[:,1]),Q[:,2]];k=g(q)
            if an<360:k&=(np.degrees(np.arctan2(Q[:,1],Q[:,0]))%360)<=an
            return k
        return Geo(f,[-r,-r,g.lo[1]],[r,r,g.hi[1]])
    if n=='linear_extrude':
        g=uni(kids());h=a('height',0);sc=a('scale',9,1.0);m=max(1,sc)
        return Geo(lambda Q:g(Q[:,:2]/(1+(sc-1)*Q[:,2:]/h)),[*(g.lo*m),0],[*(g.hi*m),h])
    if n=='polyhedron':return poly3(a('points',0),a('faces',1))
    raise NameError(f'line {l}: unknown module {n}')
OVER={}
def load(fn,**over):
    OVER.clear();OVER.update(over);ECHO.clear();E=Env();T=P(open(fn).read()).prog();g=uni(run(T,E));return g,E
def module(E,name,**kw):return call(('mod',name,[(k,('v',v)) for k,v in kw.items()],[],0),E)

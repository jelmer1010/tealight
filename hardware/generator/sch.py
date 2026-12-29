# schematic v3.0 with real wires. Drawing unit u = 2.54 mm
import math,uuid
from design import *
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'tealight3/'+s))
q=lambda s:'"'+str(s).replace('\\','\\\\').replace('"','\\"')+'"'
f=lambda v:('%.4f'%v).rstrip('0').rstrip('.') if abs(v)>5e-5 else '0'
k=2.54
SY={} # name:(graphics,[ (num,x,y,angle,len,name) ],show pin names, power)
def pl(*p,w=.2,fill='none'):return ('pl',p,w,fill)
def rc(a,b,c,d,fill='none',w=.2):return ('rc',(a,b,c,d),w,fill)
def ci(x,y,r,fill='none'):return ('ci',(x,y,r),.2,fill)
V2=[('1',0,2,270,1,'1'),('2',0,-2,90,1,'2')];H2=[('1',-2,0,0,1,'1'),('2',2,0,180,1,'2')]
cv=[('1',0,2,270,1.75,'1'),('2',0,-2,90,1.75,'2')];ch_=[('1',-2,0,0,1.75,'1'),('2',2,0,180,1.75,'2')]
SY['R_V']=([rc(-.4,1,.4,-1)],V2,0,0);SY['R_H']=([rc(-1,.4,1,-.4)],H2,0,0)
SY['C_V']=([pl((-.8,.25),(.8,.25),w=.3),pl((-.8,-.25),(.8,-.25),w=.3)],cv,0,0);SY['C_H']=([pl((-.25,.8),(-.25,-.8),w=.3),pl((.25,.8),(.25,-.8),w=.3)],ch_,0,0)
arc=[(-1.2+.6*i+.3-.3*math.cos(t*math.pi/6),.34*math.sin(t*math.pi/6)) for i in range(4) for t in range(7)]
SY['L_H']=([pl(*arc)],[('1',-2,0,0,.8,'1'),('2',2,0,180,.8,'2')],0,0)
SY['L_HR']=(SY['L_H'][0],[('2',-2,0,0,.8,'2'),('1',2,0,180,.8,'1')],0,0)
SY['FB_H']=([pl((-1,-.15),(.7,.55),(1,.15),(-.7,-.55),(-1,-.15),fill='background')],[('1',-2,0,0,1.15,'1'),('2',2,0,180,1.15,'2')],0,0)
SY['LED_V']=([pl((-.7,.6),(.7,.6),(0,-.6),(-.7,.6)),pl((-.7,-.6),(.7,-.6)),pl((1,.5),(1.9,.1)),pl((1,0),(1.9,-.4)),pl((1.55,.45),(1.9,.1),(1.45,.08)),pl((1.55,-.05),(1.9,-.4),(1.45,-.42))],[('1',0,2,270,1.4,'A'),('2',0,-2,90,1.4,'K')],0,0)
SY['BAT_V']=([pl((-1,.6),(1,.6),w=.25),pl((-.5,.2),(.5,.2),w=.5),pl((-1,-.2),(1,-.2),w=.25),pl((-.5,-.6),(.5,-.6),w=.5),pl((.6,1.2),(1.2,1.2)),pl((.9,1.5),(.9,.9))],[('1',0,2,270,1.4,'+'),('2',0,-2,90,1.4,'-')],0,0)
SY['NMOS']=([pl((-1,0),(-.2,0)),pl((-.2,.9),(-.2,-.9),w=.3),pl((.1,1),(.1,.5),w=.3),pl((.1,.25),(.1,-.25),w=.3),pl((.1,-.5),(.1,-1),w=.3),pl((.1,.75),(1,.75),(1,1)),pl((.1,-.75),(1,-.75),(1,-1)),pl((.1,0),(1,0),(1,-.75)),pl((.1,0),(.5,.2),(.5,-.2),(.1,0),fill='outline')],[('1',-2,0,0,1,'G'),('3',1,2,270,1,'D'),('2',1,-2,90,1,'S')],0,0)
SY['XTAL']=([rc(-.8,.35,.8,-.35),pl((-.7,.6),(.7,.6),w=.3),pl((-.7,-.6),(.7,-.6),w=.3),pl((1,.9),(1.2,.9),(1.2,-1.3),(1,-1.3))],[('1',0,2,270,1.4,'1'),('3',0,-2,90,1.4,'3'),('2',2,0,180,.8,'2'),('4',2,-1,180,.8,'4')],0,0)
SY['ANT']=([pl((0,-1),(0,1.4)),pl((-.9,1.4),(0,.4),(.9,1.4)),pl((1.2,-1),(1.2,-.2),(0,-.2))],[('1',0,-2,90,1,'FEED'),('2',1.2,-2,90,1,'GND')],0,0)
SY['ANT']=([pl((0,-1),(0,1.4)),pl((-.9,1.4),(0,.4),(.9,1.4)),pl((2,-1),(2,-.2),(0,-.2))],[('1',0,-2,90,1,'FEED'),('2',2,-2,90,1,'GND')],0,0)
SY['D_CC']=([g for s in(-1,1) for g in(pl((s,-1),(s,-.55)),pl((s-.5,-.55),(s+.5,-.55),(s,.25),(s-.5,-.55)),pl((s-.5,.05),(s-.5,.25),(s+.5,.25),(s+.5,.45)),pl((s,.25),(s,.8),(0,.8)))]+[pl((0,.8),(0,1))],[('1',-1,-2,90,1,'A1'),('2',1,-2,90,1,'A2'),('3',0,2,270,1,'K')],0,0)
SY['PAD_R']=([ci(-.3,0,.6,'background')],[('1',2,0,180,1.7,'1')],0,0)
SY['GND']=([pl((-.7,-.6),(.7,-.6)),pl((-.4,-.85),(.4,-.85)),pl((-.12,-1.1),(.12,-1.1))],[('1',0,0,270,.6,'GND')],0,'GND')
for n in('VCHG','VBAT','VDD','VDCDC'):SY[n]=([pl((-.35,.6),(0,1),(.35,.6)),pl((0,.6),(0,1))],[('1',0,0,90,.6,n)],0,n)
SY['PWR_FLAG']=([pl((0,.4),(-.5,.8),(0,1.2),(.5,.8),(0,.4))],[('1',0,0,90,.4,'pwr')],0,'PWR_FLAG')
def ic(name,hw,top,bot,L,R,B=()): # pins given in sheet direction: y down from symbol origin
    p=[(n,-hw-1,-y,0,1,t) for n,y,t in L]+[(n,hw+1,-y,180,1,t) for n,y,t in R]+[(n,x,-bot-1,90,1,t) for n,x,t in B]
    SY[name]=([rc(-hw,-top,hw,-bot,'background',.25)],p,1,0)
ic('TP4057',5,-2,8,[('4',0,'VCC'),('6',3,'PROG'),('2',6,'GND')],[('3',0,'BAT'),('1',3,'~{CHRG}'),('5',6,'~{STDBY}')])
ic('TPS62740',6,-2,14,[('1',0,'VIN'),('12',2,'EN'),('8',4,'VSEL4'),('9',6,'VSEL3'),('4',8,'CTRL'),('3',10,'GND'),('13',12,'PAD')],[('2',0,'SW'),('5',3,'VOUT'),('11',7,'VSEL1'),('10',9,'VSEL2'),('7',11,'PG'),('6',13,'LOAD')])
ic('EFR32BG22',11,-2,40,[('26',0,'VREGVDD'),('29',2,'AVDD'),('30',4,'IOVDD'),('25',8,'VREGSW'),('28',10,'DVDD'),('24',15,'DECOUPLE'),('10',23,'RFVDD'),('13',30,'PAVDD'),('27',35,'VREGVSS'),('11',36,'RFVSS'),('33',37,'VSS (pad)')],
 [('12',0,'RF2G4_IO'),('7',8,'HFXTAL_I'),('8',12,'HFXTAL_O'),('9',15,'RESETn'),('18',17,'PA01 / SWCLK'),('19',19,'PA02 / SWDIO'),('21',22,'PA04'),('22',24,'PA05'),('1',26,'PC00'),('2',28,'PC01'),('4',30,'PC03'),('32',32,'PD00')],
 [(n,-9+2*i,t) for i,(n,t) in enumerate((('17','PA00'),('20','PA03'),('23','PA06'),('16','PB00'),('15','PB01'),('14','PB02'),('3','PC02'),('5','PC04'),('6','PC05'),('31','PD01')))])
E_=[];W_=[];LB=[];NCs=[];TX=[];PW=[0]
def put(ref,kind,x,y,lab=None):E_.append((ref,kind,x,y,lab))
def pw(net,x,y):PW[0]+=1;E_.append((f'#PWR{PW[0]:02d}',net,x,y,None))
def w(*p):
    for a,b in zip(p,p[1:]):W_.append((a,b))
def lb(n,x,y,s):LB.append((n,x,y,s)) # s: 'r' text to the right, 'l' to the left
def tx(t,x,y,z=1.6,bold=False):TX.append((t,x,y,z,bold))
def gnd(*xy):
    for x,y in xy:pw('GND',x,y)
# 1 charger
tx('1  Charging contacts and charger',5,6.5,2.6,1)
put('J1','PAD_R',7,14);put('J2','PAD_R',7,20);w((9,14),(28,14));w((9,20),(9,21));gnd((9,21))
put('C1','C_V',13,16);gnd((13,18));pw('VCHG',13,14)
put('R4','R_V',18,16);put('R5','R_V',18,20);gnd((18,22));w((18,18),(20,18));lb('DOCK',20,18,'r')
put('U1','TP4057',34,14);w((28,17),(25,17));put('R1','R_V',25,19);gnd((25,21));w((28,20),(28,21));gnd((28,21))
E_[-3:]=[e for e in E_[-3:]]
w((40,14),(50,14));put('C2','C_V',44,16);gnd((44,18));pw('VBAT',44,14);put('BT1','BAT_V',50,16);gnd((50,18))
# 2 step-down
tx('2  Step-down converter, 2.6 to 2.9 V',57,6.5,2.6,1)
pw('VBAT',60,14);w((60,14),(64,14));w((64,16),(62,16),(62,14));w((64,18),(62,18),(62,16));put('U2','TPS62740',71,14)
w((64,20),(62,20),(62,27));w((64,22),(62,22));w((64,24),(62,24));w((64,26),(62,26));gnd((62,27))
w((78,14),(80,14));put('L1','L_H',82,14);w((84,14),(90,14));w((78,17),(86,17),(86,14));put('C3','C_V',90,16);gnd((90,18));pw('VDD',90,14)
w((78,21),(94,21));put('R6','R_V',92,23);gnd((92,25));lb('VSEL1',94,21,'r');w((78,23),(84,23));put('R7','R_V',82,25);gnd((82,27));lb('VSEL2',84,23,'r')
# 3 battery voltage
tx('3  Battery voltage',104,6.5,2.6,1)
pw('VBAT',107,14);put('R2','R_V',107,16);put('R3','R_V',107,20);gnd((107,22));w((107,18),(113,18));put('C18','C_V',111,20);gnd((111,22));lb('VBAT_S',113,18,'r')
# 4 flame LED
tx('4  Flame LED driver',127,6.5,2.6,1)
pw('VDD',137,13);put('LED1','LED_V',137,15);put('Q1','NMOS',136,19);w((130,19),(134,19));lb('PWM',130,19,'l');put('R8','R_V',132,21);gnd((132,23))
w((137,21),(141,21));lb('ISENSE',141,21,'r');put('R9','R_V',137,23);gnd((137,25))
# 5 EFR32
tx('5  Bluetooth chip, supplies and radio',5,37,2.6,1)
put('U3','EFR32BG22',75,44)
w((63,44),(50,44));w((63,46),(61,46),(61,44));w((63,48),(61,48),(61,46));put('C9','C_V',57,46);gnd((57,48));put('C4','C_V',50,46);gnd((50,48));pw('VDD',50,44)
w((63,52),(61,52));put('L2','L_HR',59,52);w((57,52),(44,52));w((63,54),(56,54),(56,52));put('C8','C_V',51,54);gnd((51,56));put('C5','C_V',44,54);gnd((44,56));pw('VDCDC',44,52)
w((63,59),(57,59));put('C6','C_V',57,61);gnd((57,63))
for y,c1,c2,fb in((67,'C12','C11','FB1'),(74,'C14','C13','FB2')):
    w((63,y),(49,y));put(c1,'C_V',59,y+2);gnd((59,y+4));put(c2,'C_V',53,y+2);gnd((53,y+4));put(fb,'FB_H',47,y);w((45,y),(43,y));pw('VDCDC',43,y)
w((63,79),(62,79),(62,82));w((63,80),(62,80));w((63,81),(62,81));gnd((62,82))
lb('RFVDD',55.5,67,'n');lb('PAVDD',55.5,74,'n')
# names for the remaining nets, so that KiCad and the board use the same ones
for n,x,y in(('SW1',78.5,14),('SW2',61.5,52),('PROG',25.5,17),('LED_K',137,17),('DEC',58.5,59),('RF_IC',87.5,44),('RF_50',99.2,44),('ANT',107.5,44),('XI',90,52),('XO',90,56)):lb(n,x,y,'n')
w((87,44),(94,44));put('C15','C_V',91,46);gnd((91,48));put('L3','L_H',96,44);w((98,44),(103,44));put('C19','C_V',101,46);gnd((101,48));put('C16','C_H',105,44);w((107,44),(114,44));put('C17','C_V',110,46);gnd((110,48));put('AE1','ANT',114,42);w((116,44),(116,45));gnd((116,45))
w((87,52),(95,52));w((87,56),(95,56));put('Y1','XTAL',95,54);w((97,54),(98,54),(98,56));w((97,55),(98,55));gnd((98,56))
for n,y in(('RESETn',59),('SWCLK',61),('SWDIO',63),('DOCK',66),('PWM',68),('VSEL1',70),('VSEL2',72),('VBAT_S',74),('ISENSE',76)):w((87,y),(89,y));lb(n,89,y,'r')
# 6 programming contacts
tx('6  Programming contacts, 6-pin clamp',112,55,2.6,1)
for j,y in(('J3',60),('J4',62),('J5',67.5),('J6',71.5),('J7',74),('J8',76.5)):put(j,'PAD_R',114,y)
w((116,60),(119,60));pw('VCHG',119,60);w((116,62),(119,62));gnd((119,62))
w((116,67.5),(118,67.5));put('R10','R_H',120,67.5);w((122,67.5),(132,67.5));lb('SWDIO',132,67.5,'r');lb('PRG_DIO',116.2,67.5,'n')
w((116,71.5),(118,71.5));put('R11','R_H',120,71.5);w((122,71.5),(132,71.5));lb('SWCLK',132,71.5,'r');lb('PRG_CLK',116.2,71.5,'n')
w((116,74),(132,74));lb('RESETn',132,74,'r')
put('D1','D_CC',127,62.5);w((126,64.5),(126,67.5));w((128,64.5),(128,71.5));pw('VDD',127,60.5)
# 7 flags
tx('Power flags (no parts)',112,79.5,1.6)
for i,n in enumerate(('VCHG','VBAT','VDD','VDCDC','GND')):
    x=114+7*i;E_.append((f'#FLG{i+1:02d}','PWR_FLAG',x,84,None))
    if n=='GND':w((x,84),(x,85));gnd((x,85))
    else:w((x,84),(x+2.0,84));pw(n,x+2,84)
tx('Notes, v3.0\\n\\n1. VSEL1 and VSEL2 set the supply: 00 = 2.6 V, 01 = 2.7 V, 10 = 2.8 V, 11 = 2.9 V (VSEL2 VSEL1).\\n    R6 and R7 give 2.6 V until the firmware takes over. The LED runs from the same supply.\\n2. PA05 dims the LED with the low-power timer. PD00 measures the LED current across R9 (22 ohm).\\n3. PA04 is high on the dock. It can wake the chip, so leaving the dock starts pairing.\\n4. PC03 measures half the battery voltage. The divider draws about 2 uA.\\n5. The chip makes its own 1.8 V (VDCDC) for the radio and the core.\\n6. C15, L3, C19 and C16 are the matching circuit of the EFR32BG22C112 data sheet. C17 stays empty until the antenna is tuned.\\n7. R10, R11 and D1 let a 3.3 V programmer drive the 2.6 V chip. The clamp also gives 5 V, so a board without battery can be programmed.\\n8. The charger must be the TPOWER version (4.2 V). The dock shows the charging state from its own current.',5,89,1.6)
P2=dict(P);P2['AE1']=('2.4 GHz','ANT_MIFA',{'1':'ANT','2':G},'Printed antenna, TI AN043','',False)
for j,(n,x,y,d) in BP.items():P2[j]=(BPN[j],'PAD_%g'%d+('x%g'%(d+BL[j]) if j in BL else ''),{'1':None if n.startswith('NC_') else n},'Contact pad, bottom side','',False)
def pins(e):
    ref,kind,x,y,_=e;return [(n,x+px,y-py) for n,px,py,a,l,t in SY[kind][1]]
def split():
    """KiCad joins wires only at their ends: cut every wire where a pin or another wire touches it"""
    r=lambda p:(round(p[0],3),round(p[1],3))
    pts={r(z) for w_ in W_ for z in w_}|{r(p[1:]) for e in E_ for p in pins(e)};out=[]
    for a,b in W_:
        a,b=r(a),r(b);on=[p for p in pts if (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]))]
        on.sort(key=lambda p:math.dist(a,p));out+=list(zip(on,on[1:]))
    W_[:]=out
split()
LOCAL={l[0] for l in LB if l[3]=='n'}
def kname(n):
    """net name as KiCad derives it from the schematic: a local label gets the sheet path"""
    return '/'+n if n in LOCAL else n
def open_name(ref,n):
    kind=next(e[1] for e in E_ if e[0]==ref);t=next(p[5] for p in SY[kind][1] if p[0]==n)
    return f'unconnected-({ref}-Pad{n})' if t in('','~',n) else f'unconnected-({ref}-{t}-Pad{n})'
def netlist():
    """nets from the drawing alone: wires, junction points, labels, power symbols"""
    par={};fd=lambda a:a if par.setdefault(a,a)==a else fd(par[a])
    r=lambda p:(round(p[0],3),round(p[1],3))
    pts=set()
    for a,b in W_:pts|={r(a),r(b)};par[fd(r(a))]=fd(r(b))
    for e in E_:pts|={r(p[1:]) for p in pins(e)}
    pts|={r(l[1:3]) for l in LB}
    for a,b in W_:
        a,b=r(a),r(b)
        for p in pts:
            if (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0])):par[fd(p)]=fd(a)
    nm={}
    def tag(p,n):
        z=fd(r(p));assert nm.get(z,n)==n or nm[z]==n,(p,n,nm[z]);nm[z]=n
    for l in LB:tag(l[1:3],l[0])
    for e in E_:
        if SY[e[1]][3] and e[1]!='PWR_FLAG':tag(pins(e)[0][1:],e[1])
    con={}
    for e in E_:
        for n,x,y in pins(e):con.setdefault(fd(r((x,y))),[]).append((e[0],n))
    return con,nm,fd,r
if __name__=='__main__':
    con,nm,fd,r=netlist();got={}
    for z,l in con.items():
        l=[a for a in l if not a[0].startswith('#')]
        for a in l:got[a]=(z,nm.get(z),len(l))
    want={(rf,n):v for rf,p in P2.items() for n,v in p[2].items()}
    bad=[]
    grp={}
    for a,v in want.items():
        if a not in got:bad.append((a,'missing'));continue
        if v is None:
            if got[a][2]!=1:bad.append((a,'should be open'))
        else:grp.setdefault(v,set()).add((got[a][0] if got[a][1] is None else got[a][1]))
    for v,s in grp.items():
        if len(s)>1:bad.append((v,'split',len(s)))
    inv={}
    for v,s in grp.items():
        for z in s:inv.setdefault(z,[]).append(v)
    bad+=[('joined',v) for v in inv.values() if len(v)>1]
    for z,n in nm.items():
        vs={want.get(a) for a in con.get(z,[]) if not a[0].startswith('#')}-{None}
        if vs and vs!={n}:bad.append(('name',n,vs))
    print('symbols',len([e for e in E_ if e[0][0]!='#']),'pins',len(got),'expected',len(want),'extra',[a for a in got if a not in want],'problems',bad)

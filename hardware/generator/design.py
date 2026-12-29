# LED tealight v3.0: single source of truth. Units mm, board centre 0,0, y down (KiCad)
import math
def two(d,w,h): return [('1',-d,0,w,h),('2',d,0,w,h)]
qfn=[(str(i+1),-2.0,-1.4+.4*i,.7,.2) for i in range(8)]+[(str(i+9),-1.4+.4*i,2.0,.2,.7) for i in range(8)]+\
    [(str(i+17),2.0,1.4-.4*i,.7,.2) for i in range(8)]+[(str(i+25),1.4-.4*i,-2.0,.2,.7) for i in range(8)]+[('33',0,0,2.9,2.9)]
son=[(str(i+1),-.95,-1.25+.5*i,.5,.25) for i in range(6)]+[(str(i+7),.95,1.25-.5*i,.5,.25) for i in range(6)]+[('13',0,0,1.0,2.65)]
q4=lambda a,w:[(x,y,w,w) for x in(-a,a) for y in(-a,a)]
# name: pads, courtyard w h, body w h, extra paste windows (replace paste of the last pad)
FP={'0402':(two(.48,.56,.62),1.9,.96,1.0,.5,None),'0603':(two(.775,.9,.95),3.0,1.5,1.6,.8,None),
'0805':(two(1.0,1.15,1.4),3.4,1.75,2.0,1.25,None),'L2520':(two(1.075,1.25,2.2),3.9,2.6,2.5,2.0,None),
'SOT-23':([('1',-1.0,-.95,.9,.8),('2',-1.0,.95,.9,.8),('3',1.0,0,.9,.8)],3.4,3.3,1.3,2.9,None),
'SOT-23-6':([(str(i+1),-1.1375,-.95+.95*i,1.325,.6) for i in range(3)]+[(str(i+4),1.1375,.95-.95*i,1.325,.6) for i in range(3)],4.1,3.3,1.6,2.9,None),
'XTAL3225':([('1',-1.1,.85,1.4,1.2),('2',1.1,.85,1.4,1.2),('3',1.1,-.85,1.4,1.2),('4',-1.1,-.85,1.4,1.2)],4.2,3.5,3.2,2.5,None),
'QFN32_4x4':(qfn,5.2,5.2,4.0,4.0,q4(.725,1.17)),
'WSON12_2x3':(son,2.9,3.5,2.0,3.0,[(0,-.685,.95,1.17),(0,.685,.95,1.17)]),
'WIRE2':(two(1.4,2.0,2.2),5.2,2.6,4.8,2.2,None)}
P={}
def a(ref,val,fp,nets,desc,mpn='',dnp=False):
    if isinstance(nets,(list,tuple)): nets={str(i+1):n for i,n in enumerate(nets)}
    P[ref]=(val,fp,nets,desc,mpn,dnp)
G='GND'
a('U1','TP4057','SOT-23-6',[None,G,'VBAT','VCHG',None,'PROG'],'Li-ion charger 4.2 V','TP4057 (TPOWER)')
a('C1','10u','0805',['VCHG',G],'X5R 25 V','CL21A106KAYNNNE'); a('R1','4.7k','0603',['PROG',G],'Charge current about 213 mA','0603WAF4701T5E')
a('C2','10u','0805',['VBAT',G],'X5R 25 V','CL21A106KAYNNNE')
a('U2','TPS62740','WSON12_2x3',{'1':'VBAT','2':'SW1','3':G,'4':G,'5':'VDD','6':None,'7':None,'8':'VBAT','9':G,'10':'VSEL2','11':'VSEL1','12':'VBAT','13':G},'Step-down converter, 360 nA','TPS62740DSSR')
a('L1','2.2uH','L2520',['SW1','VDD'],'Power inductor 2.5x2.0 mm','FTC252012S2R2MBCA'); a('C3','10u','0805',['VDD',G],'X5R 25 V','CL21A106KAYNNNE')
a('R6','1M','0603',['VSEL1',G],'Start voltage 2.6 V','0603WAF1004T5E'); a('R7','1M','0603',['VSEL2',G],'Start voltage 2.6 V','0603WAF1004T5E')
N={str(i):None for i in range(1,34)}
N.update({'1':'VSEL1','2':'VSEL2','4':'VBAT_S','32':'ISENSE','7':'XI','8':'XO','9':'RESETn','10':'RFVDD','11':G,'12':'RF_IC','13':'PAVDD','18':'SWCLK','19':'SWDIO','21':'DOCK','22':'PWM','24':'DEC','25':'SW2','26':'VDD','27':G,'28':'VDCDC','29':'VDD','30':'VDD','33':G})
a('U3','EFR32BG22C112','QFN32_4x4',N,'Bluetooth LE chip','EFR32BG22C112F352GM32-C')
a('L2','2.2uH','L2520',['SW2','VDCDC'],'Power inductor 2.5x2.0 mm','FTC252012S2R2MBCA')
a('C4','4.7u','0603',['VDD',G],'X5R 16 V','CL10A475KO8NNNC'); a('C5','4.7u','0603',['VDCDC',G],'X5R 16 V','CL10A475KO8NNNC')
a('C6','1u','0402',['DEC',G],'X5R 25 V','CL05A105KA5NQNC')
a('C8','100n','0402',['VDCDC',G],'X7R 16 V','CL05B104KO5NNNC'); a('C9','100n','0402',['VDD',G],'X7R 16 V','CL05B104KO5NNNC')
a('FB1','1k@100MHz','0603',['VDCDC','RFVDD'],'Ferrite bead','BLM18AG102SN1D'); a('C11','100n','0402',['RFVDD',G],'X7R 16 V','CL05B104KO5NNNC'); a('C12','120p','0402',['RFVDD',G],'C0G 50 V','')
a('FB2','1k@100MHz','0603',['VDCDC','PAVDD'],'Ferrite bead','BLM18AG102SN1D'); a('C13','100n','0402',['PAVDD',G],'X7R 16 V','CL05B104KO5NNNC'); a('C14','120p','0402',['PAVDD',G],'C0G 50 V','')
a('Y1','38.4MHz','XTAL3225',['XI',G,'XO',G],'Crystal, 10 pF load, max 60 ohm','')
# antenna matching: figure 5.4 and table 5.1 of the EFR32BG22C112 data sheet
a('C15','1.2p','0402',['RF_IC',G],'C0G +-0.05 pF','GJM1555C1H1R2WB01D'); a('L3','2.6nH','0402',['RF_IC','RF_50'],'RF inductor +-0.1 nH','LQW15AN2N6B80D')
a('C19','1.3p','0402',['RF_50',G],'C0G +-0.1 pF','GCM1555C1H1R3BA16D'); a('C16','18p','0402',['RF_50','ANT'],'C0G','')
a('C17','DNP','0402',['ANT',G],'Antenna tuning, empty at first',dnp=True)
a('R2','1M','0603',['VBAT','VBAT_S'],'Battery voltage divider','0603WAF1004T5E'); a('R3','1M','0603',['VBAT_S',G],'Battery voltage divider','0603WAF1004T5E'); a('C18','100n','0402',['VBAT_S',G],'X7R 16 V','CL05B104KO5NNNC')
a('R4','100k','0603',['VCHG','DOCK'],'Dock sense divider','0603WAF1003T5E'); a('R5','100k','0603',['DOCK',G],'Dock sense divider','0603WAF1003T5E')
a('Q1','AO3400A','SOT-23',['PWM','ISENSE','LED_K'],'N-MOSFET, low gate voltage','AO3400A')
a('R8','1M','0603',['PWM',G],'Keeps the LED off during start-up','0603WAF1004T5E'); a('R9','22','0603',['ISENSE',G],'LED current limit and measurement','0603WAF220JT5E')
a('BT1','LiPo 500 mAh','WIRE2',['VBAT',G],'902030 LiPo with protection, wires: 1=+ 2=-','902030 500mAh with PCM')
a('LED1','1800K CRI90','WIRE2',['VDD','LED_K'],'Flame LED on wires: 1=+ 2=-','L128-1890HA35000B1')
# programming: the programmer gives 3.3 V, the pins of the chip may get 0.3 V more than its 2.6 V supply.
# D1 passes the rest on to VDD (0.24 V at 0.1 mA), R10 and R11 keep that at 0.12 mA. Nothing leaks to ground in sleep.
a('R10','4.7k','0603',['PRG_DIO','SWDIO'],'In series with the programmer','0603WAF4701T5E'); a('R11','4.7k','0603',['PRG_CLK','SWCLK'],'In series with the programmer','0603WAF4701T5E')
a('D1','BAT54C','SOT-23',['SWDIO','SWCLK','VDD'],'Double Schottky diode, common cathode','BAT54C')
# contact pads on the flat bottom: net,x,y,width (seen from the top). BL: extra length in y
# Programming row for a 6-pin clamp, 2.54 mm. J8 is empty on purpose: there the 5 V lands when the clamp is put on backwards.
BP={'J1':('VCHG',-7.5,4.6,6.0),'J2':(G,7.5,4.6,6.0),**{f'J{3+i}':(n,round(-6.35+2.54*i,2),13.5,1.9) for i,n in enumerate(('VCHG',G,'PRG_DIO','PRG_CLK','RESETn','NC_J8'))}}
BL={f'J{i}':1.1 for i in range(3,9)}
BPN={'J1':'5 V','J2':'GND','J3':'5V','J4':'GND','J5':'DIO','J6':'CLK','J7':'RST','J8':'empty'}
FEED=(-4.6,-10.75); GE=-11.0   # antenna feed, ground edge
_ant=[(2.45,-2.51),(4.45,-2.51),(4.45,-5.15),(7.15,-5.15),(7.15,-2.51),(9.15,-2.51),(9.15,-5.15),(11.85,-5.15),(11.85,-.71),(11.35,-.71),(11.35,-4.65),(9.65,-4.65),(9.65,-2.01),(6.65,-2.01),(6.65,-4.65),(4.95,-4.65),(4.95,-2.01),(1.95,-2.01),(1.95,-4.65),(.25,-4.65),(.25,.25),(-.25,.25),(-.25,-4.65),(-1.65,-4.65),(-1.65,.25),(-2.55,.25),(-2.55,-5.15),(2.45,-5.15)]
ANT=[(FEED[0]+x,FEED[1]+y) for x,y in _ant]; ANTVIA=(FEED[0]-2.1,FEED[1])
BR=18.0; NW,ND=2.0,1.5   # board radius; notch width, depth at the bottom edge (y+)
def rot(x,y,r): return {0:(x,y),90:(y,-x),180:(-x,-y),270:(-y,x)}[r]
def pads(ref,pos):
    x,y,r=pos; out=[]
    for n,px,py,w,h in FP[P[ref][1]][0]:
        dx,dy=rot(px,py,r)
        if r in(90,270): w,h=h,w
        out.append((n,x+dx,y+dy,w,h,P[ref][2].get(n)))
    return out
def ext(ref,pos,k=1): # k=1 courtyard, k=3 body
    w,h=FP[P[ref][1]][k:k+2]
    return (h,w) if pos[2] in(90,270) else (w,h)

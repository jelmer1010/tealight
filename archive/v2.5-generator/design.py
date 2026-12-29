# single source of truth: footprints, parts, nets
FP={ # name:(pads[(num,x,y,w,h)], courtyard w,h)
'R_0603':([('1',-.825,0,.95,.95),('2',.825,0,.95,.95)],2.9,1.35),
'C_0805':([('1',-1.0,0,1.15,1.4),('2',1.0,0,1.15,1.4)],3.4,1.75),
'LED_0603':([('1',-.825,0,.95,.95),('2',.825,0,.95,.95)],2.9,1.35),
'SOD-123':([('1',-1.65,0,.95,1.2),('2',1.65,0,.95,1.2)],4.5,1.9),
'SOT-23':([('1',-1.0,-.95,1.3,.6),('2',-1.0,.95,1.3,.6),('3',1.0,0,1.3,.6)],3.5,3.1),
'SOIC-8':([(str(i+1),-2.475,-1.905+1.27*i,1.75,.6) for i in range(4)]+[(str(i+5),2.475,1.905-1.27*i,1.75,.6) for i in range(4)],6.9,5.2),
'XTAL_3225':([('1',-1.3,1.0,1.6,1.4),('2',1.3,1.0,1.6,1.4),('3',1.3,-1.0,1.6,1.4),('4',-1.3,-1.0,1.6,1.4)],4.6,3.8),
'LED_1210_4P':([('1',-1.65,-.75,1.5,.95),('2',-1.65,.75,1.5,.95),('3',1.65,-.75,1.5,.95),('4',1.65,.75,1.5,.95)],5.2,2.9),
'SOT-23-6':([(str(i+1),-1.25,-.95+.95*i,1.2,.6) for i in range(3)]+[(str(i+4),1.25,.95-.95*i,1.2,.6) for i in range(3)],3.9,3.2),
'WirePads':([('1',-1.1,0,1.5,1.7),('2',1.1,0,1.5,1.7)],3.9,1.9),
'TP_1.2':([('1',0,0,1.2,1.2)],1.4,1.4),
}
#=(FP['SOIC-8'][0]+[('9',0,0,2.3,3.1)],6.9,5.2)
R='R_0603';C5='C_0805'
P={} # ref:(value,fp,{pin:net},description,mpn,dnp)
def a(ref,val,fp,nets,desc='',mpn='',dnp=False):
    if isinstance(nets,(list,tuple)): nets={str(i+1):n for i,n in enumerate(nets)}
    P[ref]=(val,fp,nets,desc,mpn,dnp)
G='GND'
a('D1','B5819W','SOD-123',['VCHG_5V','VCHG'],'Schottky 40V 1A','B5819W SL')
a('U1','TP4057','SOT-23-6',['CHRG',G,'VBAT','VCHG_5V','STDBY','PROG_R'],'Li-ion charger, 4.2 V TPOWER version','TP4057 (TPOWER)')
a('C1','10u',C5,['VCHG_5V',G],'X5R 25V','CL21A106KAYNNNE'); a('C2','10u',C5,['VBAT',G],'X5R 25V','CL21A106KAYNNNE')
a('R2','4.3k',R,['PROG_R',G],'Charge current about 233 mA','0603WAF4301T5E')
a('R3','470',R,['CHRG','LED_R'],'Red LED current','0603WAF4700T5E'); a('R4','470',R,['STDBY','LED_G'],'Green LED current','0603WAF4700T5E')
a('DS1','RED/GREEN','LED_1210_4P',['LED_G','LED_R','VCHG_5V','VCHG_5V'],'Bi-colour 1210, red=charging green=full','LTST-C155KGJRKT')
a('BT1','LiPo 500mAh','WirePads',['VBAT',G],'902030 protected LiPo, wire pads: 1=+ 2=-','902030 500mAh with PCM')
a('R5','10k',R,['VCHG','DOCK'],'Dock sense divider','0603WAF1002T5E'); a('R6','15k',R,['DOCK',G],'Dock sense divider','0603WAF1502T5E')
a('U2','XC6206P332MR','SOT-23',[G,'3V3','VBAT'],'3.3 V LDO, 1 uA quiescent','XC6206P332MR-G')
a('C4','10u',C5,['3V3',G],'X5R 25V','CL21A106KAYNNNE')
a('U3','ATtiny412-SSN','SOIC-8',['3V3','DOCK',None,'RF_DATA','RF_VDD','MCU_UPDI','LED_PWM',G],'MCU','ATTINY412-SSN')
a('C5','100n',R,['3V3',G],'MCU bypass X7R','CC0603KRX7R9BB104')
a('R1','470',R,['UPDI','MCU_UPDI'],'UPDI series','0603WAF4700T5E'); a('R7','10k',R,['3V3','VTG'],'Target voltage sense, limits short current','0603WAF1002T5E')
a('U4','CMT2210LB','SOIC-8',['RF_SDA','RF_SCL','RF_DATA','XIN','RFIN',G,'RF_VDD','RF_CSB'],'433.92 MHz OOK receiver','CMT2210LB-ESR')
a('C7','100n',R,['RF_VDD',G],'RF bypass X7R','CC0603KRX7R9BB104'); a('C8','1n',R,['RF_VDD',G],'RF bypass','CL10B102KB8NNNC')
a('R8','10k',R,['RF_VDD','RF_SDA'],'SDA pull-up','0603WAF1002T5E')
a('Y1','27.1383MHz','XTAL_3225',['XIN',G,G,G],'3.2x2.5 mm crystal, 10 ppm','3225-27.1383-20-10-10/A')
a('L3','39nH',R,['RF_M','RFIN'],'RF match, start value','SDCL1608C39NJTDF'); a('C12','10p',R,['RF_M',G],'RF match C0G, start value','CL10C100JB8NNNC')
a('L2','0R',R,['RF_M','ANT_FEED'],'Antenna series match, 0R until tuned','0603WAF0000T5E'); a('C13','DNP',R,['ANT_FEED',G],'Antenna shunt match',dnp=True)
for t,n in(('TP1',G),('TP2','RF_SDA'),('TP3','RF_SCL'),('TP4','RF_CSB'),('TP5','RF_VDD')): a(t,n,'TP_1.2',[n],'Test pad')
a('R11','100',R,['LED_PWM','LED_A'],'Flame LED current, tune on bench','0603WAF1000T5E'); a('LED1','L128-1890HA35000B1','WirePads',[G,'LED_A'],'1800K LED on wick wires: 1=K 2=A','L128-1890HA35000B1')
RINGS={'J1':(G,0,2.5),'J2':('VCHG',4.8,1.8),'J3':('UPDI',7.9,1.8),'J4':('VTG',11.0,1.8)} # net, mean radius, width
RG=13.5
def rot(x,y,r):
    return {0:(x,y),90:(y,-x),180:(-x,-y),270:(-y,x)}[r]
def pads(ref,pos):
    x,y,r=pos; out=[]
    for n,px,py,w,h in FP[P[ref][1]][0]:
        dx,dy=rot(px,py,r)
        if r in(90,270): w,h=h,w
        out.append((n,x+dx,y+dy,w,h,P[ref][2].get(n)))
    return out
def cy(ref,pos):
    w,h=FP[P[ref][1]][1:]
    if pos[2] in(90,270): w,h=h,w
    return w,h

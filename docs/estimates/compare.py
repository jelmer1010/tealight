# Runtime and cost of candidate designs, same basis as v2.5 (4 h/day, 90 % brightness, 400-450 mAh, 3.7 V average cell)
VB=3.7; LED=3.46     # mA average through the LED at the default 90 %
def batt(i,v,eff): return i if v is None else i*v/(VB*eff)      # None = linear regulator
R={ # receiver average uA at its own supply, polling once per second
 'OOK CMT2210LB (v2.5)':33.0,
 'FSK CMT2219A': 4.3*(0.61+1.0)+0.44,                       # wake 0.61 ms + 1 ms listening at 4.3 mA, sleep timer 0.44 uA
 'FSK CMT2300A': 1.45*0.65+5.7*0.35+7.2*0.6+0.8,            # crystal, tuning, 0.6 ms listening, sleep timer
 'LLCC68': 4.2*1.2+0.6}
for k,v in R.items(): print(f'{k:24s}{v:6.1f} uA')
def days(name,radio,mcu_lit,mcu_off,iq,v,eff_led,light=1.0,eff_u=.85):
    led=batt(LED/light,v,eff_led)*1000
    lit=led+batt(radio+mcu_lit,v,eff_u)+iq; off=batt(radio+mcu_off,v,eff_u)+iq
    d=(4*lit+20*off)/1000
    print(f'{name:62s} lit {lit/1000:5.2f} mA  off {off:5.1f} uA  {d:5.1f} mAh/day  {400/d:4.0f}-{450/d:.0f} days  {100*(15.0/d-1):+.0f} %'); return d
o=R['OOK CMT2210LB (v2.5)'];f=R['FSK CMT2219A'];t=R['FSK CMT2300A']
days('v2.5: linear regulator, OOK',o,28,11,1,None,1)
days('only FSK, linear regulator',f,15,1.2,1,None,1)
days('only buck at 2.8 V, OOK',o,28,11,.46,2.8,.90)
for v,e in((2.9,.88),(2.8,.90),(2.7,.90),(2.7,.93)): days(f'buck {v} V, efficiency {e:.0%}, FSK CMT2219A',f,15,1.2,.46,v,e)
days('buck 2.7 V, two-way CMT2300A',t,15,1.2,.46,2.7,.90)
days('buck 2.7 V, FSK, 4 polls per second',4*(f-.44)+.44,15,1.2,.46,2.7,.90)
days('buck 2.7 V, FSK, CRI 80 LED at the same light (x1.30)',f,15,1.2,.46,2.7,.90,140.8/107.9)
days('buck 2.7 V, FSK, 2200K CRI 90 LED at the same light (x1.33)',f,15,1.2,.46,2.7,.90,143.6/107.9)
E=.86;G=1.15
base={'battery':2.0,'charger TP4057':.063,'LED':.225,'10 uF x3':.206,'small resistors, capacitors':.05}
def bom(n,x):
    b={**base,**x};s=sum(b.values());print(f'{n}: EUR {s:.2f}',{k:round(v,2) for k,v in x.items()})
v={'PCB 2 layers (estimate)':.80,'TPS62740 (10+)':.497*E,'inductor 2.2 uH':.05,'crystal 26 MHz':.08,'RF match':.06,'LED switch':.02}
bom('A  ATtiny816 + CMT2219A',{**v,'MCU':.7011*E,'radio':.609*E})
bom('B  STM32L011 QFN + CMT2219A',{**v,'MCU':1.43*E,'radio':.609*E})
bom('C  ATtiny816 + CMT2300A two-way',{**v,'MCU':.7011*E,'radio':1.074*E,'RF match':.12})
bom('D  STM32L011 QFN + CMT2300A',{**v,'MCU':1.43*E,'radio':1.074*E,'RF match':.12})
bom('E  ATtiny816 + LLCC68',{**v,'MCU':.7011*E,'radio':1.6252*E,'RF match':.12})
bom('F  STM32WL3R single chip',{**v,'MCU':4.06*E,'radio':0,'RF match':.12})
bom('G  CMT2380F32 single chip (micros.com.pl 3+)',{**v,'MCU':2.44,'radio':0,'RF match':.12})
bom('H  nPM1100 instead of TP4057+TPS62740, ATtiny816 + CMT2219A',{**v,'TPS62740 (10+)':0,'charger TP4057':0,'nPM1100 (LCSC, lowest price)':1.2589*E,'MCU':.7011*E,'radio':.609*E})
print('spring antenna extra: EUR',round(.2458*E,2))

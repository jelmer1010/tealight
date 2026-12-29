import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('compare.py').read())
A=5.11-.60-.52; X32=.06
def r(n,lit,off,price,v=3.1,e=.92,eu=.88): d=days(n,0,lit,off,.46,v,e,1.0,eu); print(f'     BOM about EUR {A+price:.2f}')
C3=1.9667*E+X32; H2=2.047+X32
# off = sleep current + one radio check per second; lit = the same + flicker updates (about 30 wakes/s, 0.7 ms at 20 mA)
fl=30*0.7*20
print('flicker updates uA',fl)
for n,ev in(('C3 BLE, 32 kHz crystal, low',100),('C3 BLE, 32 kHz crystal, mid',200),('C3 BLE, high',350)): r(n,140+ev+fl,140+ev,C3)
r('C3 BLE without 32 kHz crystal',2300+200+fl,2300+200,C3-X32)
for n,ev in(('C3 ESP-NOW ask once per second (5 ms at 90 mA)',450),('C3 ESP-NOW ask every 5 s',90),('C3 ESP-NOW listen 10+3 ms per second at 84 mA',1100)): r(n,130+ev+fl,130+ev,C3-X32)
r('C3 ESP-NOW receiver always on',84000,84000,C3-X32)
r('C3 plain ESPHome BLE, no light sleep (12 mA)',12000,12000,C3-X32)
r('H2 BLE/Zigbee, 32 kHz crystal, low',24+60+60+fl*.5,24+60,H2)
r('H2 BLE/Zigbee, high',85+100+100+fl,24+120,H2)
r('BG22 at 2.7 V',40,11.5,1.42*E,2.7,.90,.85)

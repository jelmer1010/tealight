# ESP32-C6 as a sleepy Matter-over-Thread device, same basis as the others
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('compare.py').read())
def r(n,off,lit,v=3.1,e=.92,eu=.88): return days(n,0,lit,off,.46,v,e,1.0,eu)
r('BG22 now',11.5,40,2.7,.90,.85)
# off: 127 uA was measured by others (esp-matter issue 1823) when it asks for messages every 15 s.
#      Faster: 50 uA floor + about 290 uA per wake per second, from the same issue.
# lit: the PWM keeps the peripherals on (180 instead of 35 uA, data sheet table 5-11),
#      flicker updates 420 uA as in esp.py
for n,s in (('C6, asks every 15 s',127),('C6, asks every 2 s',230),('C6, asks every second',340)): r(n,s,s+145+420)
print('chip: EUR %.2f more than the BG22'%((2.26-1.42)*E))   # DigiKey and Mouser, 1 piece

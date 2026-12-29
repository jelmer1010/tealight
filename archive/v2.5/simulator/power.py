"""Battery life from simulated timing and typical datasheet currents."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
H = 0x5C; LED_MA = float(sys.argv[1]) if len(sys.argv) > 1 else 5.2; REG = .001   # XC6206 typical 1 uA
def new():
    c = Candle()
    for i, v in enumerate((H, 3, H ^ 3 ^ 0xA5)): L.sim_poke(0x1400 + i, v)
    c.supply(3.3, 0); c.run(17); return c
def avg(c, sec=300):
    c.clear(); c.run(sec); s = c.stats(); T = sec * S
    return dict(led=s['led_hi']/T*LED_MA, mcu=s['q_mcu']/T, rf=s['q_rf']/T, reg=REG, duty=s['led_hi']/T, rf_ms=s['t_rf']/sec/MS)
c = new(); c.send(H, 3, SET, 0, 0); c.run(4); off = avg(c); toff = off['mcu'] + off['rf'] + REG
print(f"off: receiver {off['rf']*1000:.0f} uA + processor {off['mcu']*1000:.0f} uA + regulator 1 uA = {toff*1000:.0f} uA; receiver on {off['rf_ms']:.1f} ms/s")
c.send(H, 0, STORE); c.run(3); st = avg(c, 60); print(f"stored: processor {st['mcu']*1000:.1f} uA + regulator 1 uA -> {450/(st['mcu']+REG)/24/365:.0f} years on paper; self-discharge decides")
print(f'LED peak current {LED_MA} mA; 4 hours lit per day')
for pct, b in ((100, 255), (90, 230), (80, 204), (70, 179), (50, 128), (30, 77)):
    c = new(); c.send(H, 3, SET, b, 128); c.run(4); a = avg(c); lit = a['led'] + a['mcu'] + a['rf'] + REG
    day = 4*lit + 20*toff
    print(f"brightness {pct:3d} %: LED {a['led']:.2f} mA average, total {lit:.2f} mA lit, {day:.1f} mAh/day -> {400/day:.0f}-{450/day:.0f} days (400-450 mAh usable), {400/lit:.0f}-{450/lit:.0f} h continuous")

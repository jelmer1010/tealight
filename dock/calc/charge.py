"""Voltage at the candles and charging time in the dock. Run with numpy.
Each candle: TP4057 (213 mA, 4.2 V, stops at a tenth, 0.8 ohm when fully open) and a 500 mAh cell with 0.2 ohm.
The USB socket is on the second board from the left; short wires link the boards. Resistances of the copper come from copper.py."""
import numpy as np
IC, RON, RB, CAP, STOP = .213, .8, .2, .5, .0213
SOC = [0, .02, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1]; OCV = [3.0, 3.3, 3.45, 3.55, 3.64, 3.70, 3.75, 3.80, 3.87, 3.95, 4.03, 4.11, 4.2]  # typical Li-ion
PIN, SHUNT, PTC, LED = .05, .5, .15, .012   # contact of a spring pin, measuring resistor, fuse (55 to 270 milliohm), LEDs and comparator per board
OUT, FUSE, OWN, THRU = .0082, .0046, .0058, .0036   # USB to the wire pads (5 V and ground), to the fuse, from the resistors to ground, across a board
P5, PS = np.array([.014, .011, .032]), np.array([.053, .021, .011])  # from the fuse to the 5 V pins and from the ground pins to the resistors: front, middle, back
WIRE = 2*(.0172/.5*.018+.001)               # 18 mm of 0.5 mm2 with its solder joints, 5 V and ground
def run(vs, cable, n, start=.05, dt=20):
    """n candles, one candle sits at the back of the board furthest away. Returns times in hours, the lowest voltage at a candle and the current from USB"""
    on = np.arange(12)[::-1].reshape(4, 3) < n; soc = np.full((4, 3), start); I = np.zeros((4, 3)); done = ~on; T = np.zeros((4, 3)); T80 = np.zeros((4, 3)); lowest, most = 9, 0; t = 0
    while not done.all() and t < 12*3600:
        for _ in range(60):
            b = I.sum(1)+LED; u = vs-cable*b.sum(); v = np.zeros(4)     # boards from left to right, the first candles go on board 2
            v[1] = u-(FUSE+OWN)*b[1]; v[0] = u-(OUT+WIRE)*b[0]-(FUSE+OWN)*b[0]; w3 = u-(OUT+WIRE)*(b[2]+b[3]); v[2] = w3-(FUSE+OWN)*b[2]; v[3] = w3-(THRU+WIRE)*b[3]-(FUSE+OWN)*b[3]
            V = v[:, None]-PTC*b[:, None]-(P5+PS+2*PIN+SHUNT)*I     # between the contacts of the candle
            o = np.interp(soc, SOC, OCV); w = np.minimum.reduce([np.full((4, 3), IC), (4.2-o)/RB, (V-o)/(RON+RB)]); w = np.where(done, 0, np.clip(w, 0, None))
            if abs(w-I).max() < 1e-5: break
            I = I+.4*(w-I)
        lowest = min(lowest, V[~done].min()); most = max(most, b.sum())
        soc = soc+I*dt/3600/CAP; t += dt; T80 = np.where((T80 == 0) & on & (soc >= .8), t, T80); new = ~done & (I < STOP); T[new] = t; done |= new; I = np.where(done, 0, I)
    q = on; return T[q].min()/3600, T[q].max()/3600, T80[q].max()/3600, lowest, most, soc[q].min()
if __name__ == '__main__':
    print('charger  cable    candles  full after      80% after  lowest voltage  USB current  cell at the end')
    for vs, c, name in ((5.1, .1, 'good cable'), (5.0, .25, 'worst allowed cable'), (4.75, .25, 'and lowest charger voltage')):
        for n in (1, 12): a, z, e, lo, m, s = run(vs, c, n); print(f'{vs:.2f} V   {c:.2f} ohm {n:4}     {a:.1f} to {z:.1f} h    {e:.1f} h      {lo:.2f} V          {m:.2f} A       {100*s:.0f}%   {name}')

"""Voltage at the candles and charging time in the docks for 12, 6 and 3 candles. Run with numpy.
Each candle: TP4057 (213 mA, 4.2 V, stops at a tenth, 0.8 ohm when fully open) and a 500 mAh cell with 0.2 ohm.
Short wires link the boards. The USB socket is on the second board from the left, or on the left one of a smaller dock. Resistances of the copper come from copper.py."""
import numpy as np
IC, RON, RB, CAP, STOP = .213, .8, .2, .5, .0213
SOC = [0, .02, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1]; OCV = [3.0, 3.3, 3.45, 3.55, 3.64, 3.70, 3.75, 3.80, 3.87, 3.95, 4.03, 4.11, 4.2]  # typical Li-ion
PIN, SHUNT, PTC, LED = .1, .5, .15, .012    # contact of a spring pin, measuring resistor, fuse (55 to 270 milliohm), LEDs and comparator per board
OUT, FUSE, OWN, THRU = .0082, .0046, .0058, .0036   # USB to the wire pads (5 V and ground), to the fuse, from the resistors to ground, across a board
P5, PS = np.array([.014, .011, .032]), np.array([.053, .021, .011])  # from the fuse to the 5 V pins and from the ground pins to the resistors: front, middle, back
WIRE = 2*(.0172/.5*.018+.001)               # 18 mm of 0.5 mm2 with its solder joints, 5 V and ground
def boards(u, b, usb):
    """voltage of every board, u at the USB socket, b the current of every board"""
    v = u-(FUSE+OWN)*b
    for side in (range(usb-1, -1, -1), range(usb+1, len(b))):
        side = list(side); w = u
        for k, i in enumerate(side): w -= ((OUT if k == 0 else THRU)+WIRE)*b[side[k:]].sum(); v[i] = w-(FUSE+OWN)*b[i]
    return v
def run(vs, cable, B, n, pin=PIN, start=.05, dt=20):
    """B boards, n candles. Returns times in hours, the lowest voltage at a candle and the current from USB"""
    on = np.arange(3*B)[::-1].reshape(B, 3) < n; soc = np.full((B, 3), start); I = np.zeros((B, 3)); done = ~on; T = np.zeros((B, 3)); T80 = np.zeros((B, 3)); lowest, most = 9, 0; t = 0
    while not done.all() and t < 12*3600:
        for _ in range(60):
            b = I.sum(1)+LED; v = boards(vs-cable*b.sum(), b, (B-1)//2)
            V = v[:, None]-PTC*b[:, None]-(P5+PS+2*pin+SHUNT)*I     # between the contacts of the candle
            o = np.interp(soc, SOC, OCV); w = np.minimum.reduce([np.full((B, 3), IC), (4.2-o)/RB, (V-o)/(RON+RB)]); w = np.where(done, 0, np.clip(w, 0, None))
            if abs(w-I).max() < 1e-5: break
            I = I+.4*(w-I)
        lowest = min(lowest, V[~done].min()); most = max(most, b.sum())
        soc = soc+I*dt/3600/CAP; t += dt; T80 = np.where((T80 == 0) & on & (soc >= .8), t, T80); new = ~done & (I < STOP); T[new] = t; done |= new; I = np.where(done, 0, I)
    return T[on].max()/3600, T80[on].max()/3600, lowest, most, soc[on].min()
if __name__ == '__main__':
    print('boards  candles  charger  cable     pins       full after  80% after  lowest voltage  USB current')
    for B, n, vs, c, pin in ((4, 12, 5.1, .1, .1), (2, 6, 5.1, .1, .1), (1, 3, 5.1, .1, .1), (4, 1, 5.1, .1, .1), (4, 12, 5.0, .25, .1), (4, 12, 4.75, .25, .1), (4, 12, 5.1, .1, .5), (4, 12, 4.75, .25, .5)):
        z, e, lo, m, s = run(vs, c, B, n, pin); print(f'{B:4} {n:8}     {vs:.2f} V   {c:.2f} ohm  {pin:.1f} ohm  {z:6.1f} h    {e:6.1f} h {lo:12.2f} V {m:12.2f} A')

"""Scenario tests: the real candle firmware in the simulated ATtiny412."""
import sys, subprocess, os
import numpy as np
from harness import *
H = 0x5C; res = []; only = sys.argv[1:]
def check(name, ok, info=''):
    res.append(ok); print(('ok    ' if ok else 'FAILED'), name, ('- ' + str(info)) if info != '' else '', flush=True)
def test(f):
    if not only or any(o in f.__name__ for o in only): f()
    return f
def new(ch=3, sec=17, **k):
    c = Candle(**k)
    if ch:
        for i, v in enumerate((H, ch, H ^ ch ^ 0xA5)): L.sim_poke(0x1400 + i, v)
    c.supply(k.pop('v', 3.3) if False else 3.3, 0); c.run(sec); return c
def duty(c, sec=1.0): return float(c.trace(sec).mean())
def healthy(c, name): h = c.health(); check(name + ': no illegal instruction, address or clock', not any(h.values()), h if any(h.values()) else '')

@test
def first_power_up():
    c = Candle(); c.supply(3.3, 0); d = c.trace(15)
    lo = d.reshape(-1, 32).mean(1); up = np.diff(np.sign(np.diff(lo)))
    check('unpaired candle breathes during the pairing window', (up < 0).sum() in range(5, 10) and d.max() > .3, f'{(up<0).sum()} breaths in 15 s, peak {lo.max():.2f}')
    c.run(3); check('then burns as a normal candle', .5 < duty(c, 4) < .75, f'{duty(c, 4):.2f}'); healthy(c, 'power-up')
@test
def pairing_all_channels():
    good = 0
    for ch in range(1, 8):
        c = Candle(seed=ch); c.supply(3.3, 0); c.run(4 + ch * .13); c.send(H, ch, PAIR); n = 0; prev = 1
        while c.now() < 12:                     # count flashes while the blink effect runs
            c.run(1/128)
            if c.peek('fx') == 1: on = L.sim_led() > 40; n += on and not prev; prev = on
        ok = c.peek('channel') == ch and c.ee(0) == H and c.ee(1) == ch and c.ee(2) == H ^ ch ^ 0xA5 and n == ch
        if not ok: print('   channel', ch, 'got', c.peek('channel'), 'flashes', n)
        good += ok
    check('PAIR stores channels 1-7 and blinks the channel number', good == 7, f'{good}/7')
@test
def pairing_rules():
    c = new(3, 17); c.send(H, 5, PAIR); c.run(4); check('PAIR after the window is ignored', c.peek('channel') == 3)
    c = new(3, 5); c.send(H, 5, PAIR); c.run(4); check('PAIR inside the window changes the channel', c.peek('channel') == 5)
    c = new(3, 5); c.send(H, 0, PAIR); c.run(4); check('PAIR with channel 0 is refused', c.peek('channel') == 3)
    c = new(0, 17); c.send(H, 0, SET, 0); c.run(4); check('an unpaired candle ignores SET', c.st['on'] == 1)
    c = new(3, 5); c.send(H, 5, PAIR); c.run(4); L.sim_power(); c.supply(3.3, 0); c.run(3); check('pairing survives power loss', c.peek('channel') == 5)
@test
def commands():
    c = new(); c.send(H, 3, SET, 120, 0); c.run(3); check('SET brightness 120, flicker 0', (c.st['bri'], c.st['flick']) == (120, 0))
    c.send(H, 4, SET, 10, 10); c.run(3); check('other channel ignored', c.st['bri'] == 120)
    c.send(H ^ 1, 3, SET, 10, 10); c.run(3); check('other house ignored', c.st['bri'] == 120)
    c.send(H, 3, SET, 10, 10, bad=True); c.run(3); check('wrong checksum ignored', c.st['bri'] == 120)
    c.send(H, 0, SET, 200, 50); c.run(3); check('broadcast accepted', c.st['bri'] == 200)
    c.send(H, 3, SET, 0, 50); c.run(4); check('brightness 0 switches the LED off', c.peek('led_on') == 0 and duty(c) == 0 and c.stats()['slp'] == 2)
    c.send(H, 3, SET, 255, 255); c.run(3); check('and on again', c.peek('led_on') == 1 and duty(c, 4) > .6); healthy(c, 'commands')
@test
def steady_light():
    from scipy.signal import butter, sosfiltfilt
    eye = butter(3, 40, fs=4096, output='sos'); worst = 0       # the eye does not follow changes above about 40 Hz
    for b in (40, 60, 90, 120, 160, 200, 230, 255):
        c = new(); c.send(H, 3, SET, b, 0); c.run(3.2); e = sosfiltfilt(eye, c.trace(8, 1/4096).astype(float))[2048:-2048]
        worst = max(worst, np.abs(e/np.median(e) - 1).max())
    check('flicker 0 gives steady light, also while the radio listens', worst < .06, f'largest change below 40 Hz: {100*worst:.1f} %')
@test
def brightness_curve():
    c = new(); v = []
    for b in (1, 15, 30, 45, 60, 90, 128, 160, 200, 230, 255):
        c.send(H, 3, SET, b, 0); c.run(3); v.append(duty(c))
    check('brightness rises evenly', all(b >= a for a, b in zip(v, v[1:])) and .005 < v[0] < .02 and .8 < v[-1] < .87, ' '.join(f'{x:.3f}' for x in v))
@test
def radio_reliability():
    rng = np.random.default_rng(7); lat = []; miss = 0; N = 400
    for i in range(N):
        e20, e32 = rng.uniform(-.03, .03), rng.uniform(-.1, .1)
        c = new(3, 16.5 + rng.uniform(0, 1.2), e20=e20, e32=e32, seed=i)
        b = 40 + i % 200; t0 = c.now(); c.send(H, 3, SET, b, 100, stretch=rng.uniform(-90, 90), jitter=25, terr=rng.uniform(-.002, .002))
        while c.st['bri'] != b and c.now() < t0 + 2: c.run(.005)
        if c.st['bri'] == b: lat.append(c.now() - t0)
        else: miss += 1
    lat = np.array(lat); check(f'{N} commands, clock errors up to 10 %, distorted pulses: all received', miss == 0, f'{miss} missed, reaction {lat.mean():.2f} s average, {lat.max():.2f} s worst')
    miss = 0; N = 150
    for i in range(N):
        c = new(3, 16.5 + rng.uniform(0, 1.2), seed=i); b = 40 + i % 200
        c.send(H, 3, SET, b, 100, jitter=25, stretch=rng.uniform(-60, 60)); c.add_pulses(1.5, 60000); c.run(2.5); miss += c.st['bri'] != b
    check('same with a foreign pulse about every 60 ms', miss < N * .05, f'{100*(N-miss)/N:.0f} % received from one burst')
@test
def noise():
    c = new(); before = c.st; c.add_noise(300, 150); c.clear(); c.run(300); s = c.stats()
    check('5 minutes of radio noise changes nothing', c.st == before and s['wd_resets'] == 0)
    check('noise hardly lengthens listening', s['t_rf']/300/MS < 20, f"receiver on {s['t_rf']/300/MS:.1f} ms per second"); healthy(c, 'noise')
    rng = np.random.default_rng(3); c = new(); before = c.st
    for i in range(120):
        lv = frame(H, 3, SET, int(rng.integers(256)), 77) * 36; lv = np.array(lv); k = rng.integers(0, len(lv), len(lv)//12); lv[k] ^= 1
        c.send(raw=pulses(list(lv))); c.run(1.5)
        if c.st != before and c.st['flick'] != 77: break
    check('120 badly damaged bursts: only intact messages accepted', c.st['flick'] in (77, before['flick']), 'state ' + str(c.st)); healthy(c, 'damaged bursts')
@test
def docking():
    c = new(); c.supply(dock=1); t = c.now()
    while c.peek('led_on') and c.now() < t + 3: c.run(.01)
    check('LED goes out when docked', not c.peek('led_on'), f'after {c.now()-t:.2f} s'); c.run(3)
    c.send(H, 3, SET, 80, 20); c.run(3); check('settings are received while docked, LED stays off', c.st['bri'] == 80 and duty(c) == 0)
    c.supply(dock=0); c.run(.2); check('undocking opens the pairing window', c.peek('pair_left') > 0 and c.peek('fx') == 1)
    c.run(3); check('then resumes the last setting', abs(duty(c, 2) - .08) < .03, f'{duty(c,2):.3f}')
    c = new(); 
    for i in range(12): c.supply(dock=i % 2); c.run(.004 + .003 * (i % 3))
    c.supply(dock=1); c.run(1); check('bouncing contacts while docking are filtered', c.peek('docked') == 1 and c.peek('pair_left') == 0 and not c.peek('led_on')); healthy(c, 'docking')
    c = new(); c.send(H, 3, SET, 0, 0); c.run(3); c.supply(dock=1); c.run(3); c.supply(dock=0); c.run(6); check('a candle that was off stays off after charging', c.peek('led_on') == 0)
@test
def storage():
    c = new(); c.send(H, 0, STORE); c.run(3); check('STORE: power-down', c.stats()['slp'] == 3 and c.st['stored'] == 1)
    c.clear(); c.send(H, 3, SET, 200, 0); c.run(120); s = c.stats()
    check('stays asleep for 2 minutes, ignores SET', s['t_pdown'] > 119.9 * S and s['wd_resets'] == 0 and s['t_rf'] == 0, f"CPU current {1000*s['q_mcu']/(120*S):.2f} uA")
    c.supply(dock=1); c.run(.01); c.supply(dock=0); c.run(1); check('a touch shorter than 0.1 s does not wake it', c.stats()['slp'] == 3)
    c.supply(dock=1); c.run(3); check('docking wakes it, LED off', c.peek('docked') == 1 and not c.peek('led_on')); c.supply(dock=0); c.run(4)
    check('undocking: burns again', c.peek('led_on') == 1 and duty(c, 2) > .4 and c.st['stored'] == 0); healthy(c, 'storage')
    c = new(3, 5); c.supply(dock=1); c.run(2); c.send(H, 3, STORE); c.run(3); check('STORE is ignored while docked', c.st['stored'] == 0)
@test
def low_battery():
    c = new(); c.supply(3.05); c.run(60); check('3.05 V: keeps burning', c.peek('led_on') == 1)
    c.supply(2.95); t = c.now()
    while c.st['stored'] == 0 and c.now() < t + 90: c.run(.5)
    c.run(1); check('2.95 V: switches off to protect the battery', c.stats()['slp'] == 3, f'after {c.now()-t-1:.0f} s')
    c.run(60); c.supply(3.3, 1); c.run(5); check('charging wakes it', c.peek('docked') == 1); c.supply(3.3, 0); c.run(4); check('burns after charging', duty(c, 2) > .4)
    c = Candle(); c.supply(2.9, 0); c.run(3); check('starting with an empty battery: sleeps at once', c.stats()['slp'] == 3 and duty(c) == 0); healthy(c, 'low battery')
@test
def watchdog():
    c = new(); c.send(H, 3, SET, 99, 33); c.run(3); L.sim_hang(); c.run(3); r = c.stats()['wd_resets']; c.run(1.5); L.sim_unhang(); c.run(2)
    check('a crash is ended by the watchdog within 4.5 s', r == 0 and c.stats()['wd_resets'] == 1)
    check('and the last setting is kept, without a pairing window', c.st['bri'] == 99 and c.st['flick'] == 33 and c.peek('pair_left') == 0 and c.peek('led_on') == 1)
    c.run(120); check('no further resets', c.stats()['wd_resets'] == 1)
@test
def long_run():
    c = new(); c.clear(); c.run(600); s = c.stats()
    check('10 minutes: every tick handled', c.hits('tick') >= s['ovf'] - 2, f"{c.hits('tick')} of {int(s['ovf'])}"); check('no watchdog reset', s['wd_resets'] == 0)
    check('stack never reaches the variables', s['sp_min'] > 0x3F76 + 16, f"{int(s['sp_min'])-0x3F76} bytes free"); check('LED never sticks on or off', s['led_max_on'] < 6*MS, f"longest pulse {s['led_max_on']/MS:.1f} ms"); healthy(c, 'long run')
@test
def full_brightness():
    for b in (240, 255):
        c = new(); c.send(H, 3, SET, b, 255); c.run(3); c.clear(); c.run(240); s = c.stats()
        check(f'brightness {b} with strong flicker: every tick handled', c.hits('tick') >= s['ovf'] - 2 and s['wd_resets'] == 0, f"{c.hits('tick')} of {int(s['ovf'])}")
@test
def esphome_header():
    exe = os.path.join(HERE, 'build/test_queue')
    if not os.path.exists(exe): subprocess.check_call(['g++', '-std=c++20', '-O1', '-o', exe, os.path.join(HERE, 'test_queue.cpp')])
    good = 0; rng = np.random.default_rng(1)
    for i in range(20):
        b, f = int(rng.integers(1, 256)), int(rng.integers(256)); p = [int(x) for x in subprocess.check_output([exe, str(H), str((0, 3)[i % 2]), '1', str(b), str(f)], text=True).split()]
        c = new(3, 16.5 + rng.uniform(0, 1), seed=i); c.send(raw=p * 36); c.run(2); good += (c.st['bri'], c.st['flick']) == (b, f)
    check("pulses from the ESP32's own code are understood by the candle", good == 20, f'{good}/20')
@test
def all_code_used():
    if only: return
    lst = [l.split(':')[0].strip() for l in open(os.path.join(HERE, 'build/candle.lst')) if ':      \t' in l]; tot = len(lst)
    miss = [a for a in lst if int(a, 16) >> 1 not in SEEN and int(a, 16) >= 0x36]
    check('tests ran through all of the code', len(miss) < tot * .03, f'{tot - len(miss)} of {tot} instructions; not run: ' + ' '.join(miss[:40]))
if __name__ == '__main__':
    print(f'\n{sum(res)} of {len(res)} checks passed'); sys.exit(not all(res))


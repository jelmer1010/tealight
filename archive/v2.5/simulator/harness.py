"""Python side of the ATtiny412 simulator: loads the firmware, builds radio
signals and offers simple access to the candle's state."""
import ctypes, subprocess, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
MS = 10**9            # ps
S = 10**12
_so = os.path.join(HERE, 'build/tiny412.so')
if not os.path.exists(_so) or os.path.getmtime(_so) < os.path.getmtime(os.path.join(HERE, 'tiny412.c')):
    subprocess.check_call(['gcc', '-O2', '-w', '-shared', '-fPIC', '-o', _so, os.path.join(HERE, 'tiny412.c')])
L = ctypes.CDLL(_so)
u64 = ctypes.c_uint64; dbl = ctypes.c_double
L.sim_run.argtypes = [u64]; L.sim_init.argtypes = [ctypes.c_char_p, ctypes.c_int, dbl, dbl]
L.sim_set.argtypes = [dbl, ctypes.c_int]; L.sim_time.restype = u64
L.sim_trace.argtypes = [ctypes.c_void_p, ctypes.c_uint32, u64]; L.sim_edges.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
L.sim_peek.restype = ctypes.c_uint8; L.sim_poke.argtypes = [ctypes.c_uint16, ctypes.c_uint8]
KEYS = 'q_mcu q_rf led_hi t_run t_idle t_stdby t_pdown t_fast t_rf sp_min wd_resets bad_op bad_mem ccp_fail overclock ovf bad_pc bad_addr slp led_max_on'.split()
SET, PAIR, STORE = 1, 2, 3
T = 400               # us

def crc8(b):
    c = 0xFF
    for x in b:
        c ^= x
        for _ in range(8): c = ((c << 1) ^ 7) & 255 if c & 128 else (c << 1) & 255
    return c

def frame(house, ch, cmd, bri=0, flick=0, bad=False):
    """One frame as a list of +on / -off times in us."""
    b = [house, cmd << 4 | ch, bri, flick]; b.append(crc8(b) ^ (1 if bad else 0))
    lv = [1]*3 + [0]*3 + [1, 0]
    for x in b:
        for i in range(7, -1, -1): lv += [1, 0] if x >> i & 1 else [0, 1]
    lv += [1, 0]
    return lv

def pulses(levels):
    out = []; p = None
    for l in levels:
        if l == p: out[-1] += T if l else -T
        else: out.append(T if l else -T); p = l
    return out

SEEN = set()
class Candle:
    def __del__(self): self.mark()
    def mark(self): SEEN.update(w for w in range(2048) if L.sim_hits(w))
    def __init__(self, elf='build/candle.elf', e20=0.0, e32=0.0, seed=1):
        self.mark(); elf = os.path.join(HERE, elf)
        self.sym = {p[2]: int(p[0], 16) & 0xFFFF for p in (l.split() for l in subprocess.check_output(['llvm-nm', elf], text=True).split('\n')) if len(p) == 3}
        self.rng = np.random.default_rng(seed)
        ctypes.CDLL(None).srand(seed)
        L.sim_init(open(elf.replace('.elf', '.bin'), 'rb').read(), os.path.getsize(elf.replace('.elf', '.bin')), e20, e32)
        self.vdd, self.dock = 3.3, 0; self.sig = []; self.noise = 0; self.tbuf = None
    def supply(self, v=None, dock=None):
        if v is not None: self.vdd = v
        if dock is not None: self.dock = dock
        L.sim_set(self.vdd, self.dock); return self
    def now(self): return L.sim_time() / S
    def run(self, sec): L.sim_run(int((self.now() + sec) * S)); return self
    def addr(self, name, off=0):
        return self.sym[f'{name}.{off}'] if f'{name}.{off}' in self.sym else self.sym[name] + off
    def peek(self, name, off=0): return L.sim_peek(self.addr(name, off))
    def ee(self, i): return L.sim_peek(0x1400 + i)
    def poke(self, name, v, off=0): L.sim_poke(self.addr(name, off), v)
    @property
    def st(self): return dict(zip(('on', 'bri', 'flick', 'stored', 'check'), (self.peek('st', i) for i in range(5))))
    def send(self, *a, at=None, times=36, stretch=0, jitter=0, terr=0.0, raw=None, **k):
        """Queue a burst. stretch/jitter in us act like a real receiver's slicer."""
        lv = (raw if raw is not None else pulses(frame(*a, **k) * times)); t = (self.now() if at is None else at) * 1e6; e = []
        for p in lv:
            if p > 0:
                e += [(t + self.rng.normal(0, jitter) if jitter else t), (t + p*(1+terr) + stretch + (self.rng.normal(0, jitter) if jitter else 0))]
            t += abs(p)*(1+terr)
        self.sig.append(np.array(e)); self._edges(); return self
    def add_noise(self, sec, mean_us=150, at=None):
        t0 = (self.now() if at is None else at) * 1e6
        w = 30 + self.rng.exponential(mean_us, int(sec*1e6/mean_us)); e = t0 + np.cumsum(w); e = e[e < t0 + sec*1e6]; self.sig.append(e[:len(e)//2*2]); self._edges(); return self
    def add_pulses(self, sec, gap_us, width_us=300):
        t = self.now()*1e6; end = t + sec*1e6; e = []
        while True:
            t += self.rng.exponential(gap_us)
            if t > end: break
            e += [t, t + width_us]
        self.sig.append(np.array(e)); self._edges(); return self
    def _edges(self):
        iv = [(e[i], e[i+1]) for e in self.sig for i in range(0, len(e) - 1, 2)]; iv.sort(); m = []
        for a, b in iv:                      # overlapping signals add up
            if m and a <= m[-1][1]: m[-1][1] = max(m[-1][1], b)
            else: m.append([a, b])
        now = self.now() * 1e6
        self._e = np.array([v for x in m for v in x if x[1] > now], dtype=float); self._e = (self._e * 1e6).astype(np.uint64)
        L.sim_edges(self._e.ctypes.data, len(self._e))
    def trace(self, sec, step=1/128):
        n = int(round(sec/step)); self.tbuf = np.zeros(n, np.float32); L.sim_trace(self.tbuf.ctypes.data, n, int(step*S)); self.run(sec)
        d = self.tbuf[:L.sim_traced()].copy(); L.sim_trace(None, 0, S); return d
    def stats(self):
        a = (dbl*20)(); L.sim_stats(a); return dict(zip(KEYS, a))
    def clear(self): self.mark(); L.sim_clear()
    def hits(self, name): return L.sim_hits(self.sym[name] >> 1)
    def health(self):
        s = self.stats(); return {k: int(s[k]) for k in ('bad_op', 'bad_mem', 'ccp_fail', 'overclock')}

import numpy as np, pickle, sys, wave, math
m = pickle.load(open(sys.argv[1], 'rb')); FPS = 30
fr = m['frames']; NF = len(fr); T_OUT = NF / FPS; TX = m['texts']; SLOW = TX['slow']
SR = 48000; n = int(T_OUT * SR); out = np.zeros(n); tt = np.arange(n) / SR
rng = np.random.default_rng(11)
def add(t, sig, pan=0.0):
    i = int(t * SR); j = min(n, i + len(sig))
    if 0 <= i < n: out[i:j] += sig[:j - i]
def lp(x, a):
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)
def slow(t): return SLOW[0] <= t < SLOW[0] + SLOW[1]
def clack(amp, pitch):
    d = 0.09; t = np.arange(int(d * SR)) / SR
    f = pitch * rng.uniform(0.85, 1.2)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 70) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t) * np.exp(-t * 110)
    s += 0.6 * lp(rng.standard_normal(len(t)), 0.35) * np.exp(-t * 160)
    return amp * s
# block impacts, capped per frame
by = {}
for (T, kind, imp, x) in m['events']:
    if kind == 'ball': continue
    by.setdefault(int(T * FPS), []).append(imp)
for f, imps in by.items():
    imps = sorted(imps, reverse=True)[:10]
    T = f / FPS
    for k, imp in enumerate(imps):
        a = min(0.32, 0.035 * math.log1p(imp / 20)) * (0.8 if k else 1)
        p = 900 if not slow(T) else 520
        add(T + rng.uniform(0, 1 / FPS), clack(a, p))
# heavy hits
for i, (T, amp) in enumerate(m['hits']):
    big = (0.45, 0.7, 1.0)[i]; tb = np.arange(int((1.2 + 1.6 * i) * SR)) / SR
    f0 = (110, 75, 48)[i] * (0.7 if slow(T) else 1)
    s = big * np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-tb * 1.5) + 25) / SR) * np.exp(-tb * (5 - 1.3 * i))
    s += big * 0.7 * lp(rng.standard_normal(len(tb)), 0.06) * np.exp(-tb * (4 - i))
    s += big * 0.35 * np.sin(2 * np.pi * (620 - 140 * i) * tb) * np.exp(-tb * 9)   # metallic clang
    add(T, s)
# swing whoosh from ball speed + chain jingle
for i in range(3):
    pos = {}
    for f, d in enumerate(fr):
        for (j, x, y, a) in d['balls']:
            if j == i: pos[f] = (x, y)
    if not pos: continue
    fs = sorted(pos); v = np.zeros(NF)
    for a, b in zip(fs[:-1], fs[1:]):
        if b == a + 1: v[a] = math.hypot(pos[b][0] - pos[a][0], pos[b][1] - pos[a][1]) * FPS
    env = np.interp(tt, np.arange(NF) / FPS, v) / 1500
    nz = lp(rng.standard_normal(n), 0.04 + 0.02 * i)
    out += 0.25 * (1 + 0.4 * i) * np.clip(env, 0, 1.5) ** 2 * nz
# swing announce dings
for (t0, t1, msg, y, size, col) in TX['pops']:
    tc = np.arange(int(0.9 * SR)) / SR
    if msg.startswith('SWING') or msg.startswith('FINAL'):
        f = 660 if '1 TON' in msg else (520 if '10' in msg else 392)
        add(t0, 0.12 * (np.sin(2 * np.pi * f * tc) + 0.4 * np.sin(2 * np.pi * f * 1.5 * tc)) * np.exp(-tc * 4))
q = [p for p in TX['pops'] if 'SURVIVE?' in p[2]][0]
env = np.clip((tt - q[0]) / (q[1] - q[0]), 0, 1) * (tt < SLOW[0] + 0.3)
out += 0.06 * env * (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * (82.4 + 8 * env) * tt))
# survivors reveal arpeggio
tc = np.arange(int(2.6 * SR)) / SR
for k, f in enumerate([523.25, 659.25, 783.99, 1046.5, 1318.5]):
    add(TX['surv'] + 0.1 * k, 0.11 * np.sin(2 * np.pi * f * tc) * np.exp(-tc * 2.0) * np.minimum(1, tc * 300))
out *= np.clip((T_OUT - tt) / 1.0, 0, 1)
out = np.tanh(out * 1.2); out *= 0.9 / np.abs(out).max()
st = np.stack([out, out], 1)
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

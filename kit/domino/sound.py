import numpy as np, sys, wave
from sim import *
from render import T_OUT, T_FIN, R0
SR = 48000; n = int(T_OUT * SR); out = np.zeros(n); tt = np.arange(n) / SR
rng = np.random.default_rng(3)
def add(t, sig):
    i = int(t * SR); j = min(n, i + len(sig))
    if 0 <= i < n: out[i:j] += sig[:j - i]
def lp(x, a):  # one-pole lowpass
    y = np.empty_like(x); acc = 0.0
    for k in range(len(x)): acc += a * (x[k] - acc); y[k] = acc
    return y
def click(hh, amp):
    f = 2600 / hh ** 0.42; d = 0.06 + 0.10 * np.log1p(hh) / 5.5
    t = np.arange(int(d * SR)) / SR
    tone = np.sin(2 * np.pi * f * t) * np.exp(-t * (60 / (1 + hh ** 0.3)))
    nz = rng.standard_normal(len(t)) * np.exp(-t * 180)
    sig = 0.6 * tone + 0.5 * lp(nz, min(0.9, 0.15 + 2.0 / hh ** 0.5))
    if hh > 15:   # body thud
        ft = 90 / (hh / 15) ** 0.25 * np.exp(-t * 3)
        sig += (min(1.0, hh / 120)) * 0.9 * np.sin(2 * np.pi * np.cumsum(ft) / SR) * np.exp(-t * 9)
    return amp * sig
# marble roll
t1 = np.arange(int(T_HIT0 * SR)) / SR
roll = lp(rng.standard_normal(len(t1)), 0.05) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t1))
add(0, roll * np.minimum(1, t1 / 0.1))
for i in range(N):
    add(start[i], click(h[i], 0.18 + 0.55 * i / (N - 1)))
# rising tension drone from the question onward
q0 = start[N - 4]
env = np.clip((tt - q0) / (T_END - q0), 0, 1) * (tt < T_END)
dr = 0.07 * env * (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * (82.4 + 6 * env) * tt))
out += dr
# whoosh during the giant's fall
s0 = start[N - 1]; seg = int((T_END - s0) * SR)
wz = lp(rng.standard_normal(seg), 0.08) * np.linspace(0, 1, seg) ** 3 * 0.9
add(s0, wz)
# reveal swoosh
seg2 = int(1.0 * SR); add(R0, lp(rng.standard_normal(seg2), 0.12) * np.sin(np.linspace(0, np.pi, seg2)) ** 2 * 0.35)
# giant impact
tb = np.arange(int(3.5 * SR)) / SR
boom = 1.0 * np.sin(2 * np.pi * np.cumsum(55 * np.exp(-tb * 0.8) + 30) / SR) * np.exp(-tb * 2.2)
boom += 0.8 * lp(rng.standard_normal(len(tb)), 0.05) * np.exp(-tb * 1.4)
boom += 0.5 * rng.standard_normal(len(tb)) * np.exp(-tb * 40)
add(T_END, boom)
# reward chime with final text
tc = np.arange(int(2.5 * SR)) / SR
for k, f in enumerate([523.25, 659.25, 783.99, 1046.5]):
    add(T_FIN + 0.9 + 0.08 * k, 0.12 * np.sin(2 * np.pi * f * tc) * np.exp(-tc * 2.2) * np.minimum(1, tc * 300))
fade = np.clip((T_OUT - tt) / 0.9, 0, 1)
out *= fade
out = np.tanh(out * 1.3); out *= 0.9 / np.abs(out).max()
st = np.stack([out, out], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

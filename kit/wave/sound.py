import numpy as np, sys, wave
from sim import *
SR = 48000
TEND_SIM = T0 + TCYC; DUR = TEND_SIM + 3.3
n = int(DUR * SR); out = np.zeros(n)
PENTA = [0, 2, 4, 7, 9]
def note(k):  # longest pendulum = lowest note
    o, s = divmod(k, 5); return 220.0 * 2 ** ((12 * o + PENTA[s]) / 12)
def add(t, sig):
    i = int(t * SR); j = min(n, i + len(sig))
    if i < n: out[i:j] += sig[:j - i]
def bell(f, d=0.45, a=0.11):
    t = np.arange(int(d * SR)) / SR
    env = np.exp(-t * 9) * np.minimum(1, t * 400)
    return a * env * (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 12))
cache = {k: bell(note(k)) for k in range(N)}
for t, k in right_turns():
    if abs(t - TEND_SIM) < 1e-3: continue
    add(t, cache[k])
# soft drone that brightens toward the end
tt = np.arange(n) / SR
dr = 0.035 * (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.5 * tt)) * np.minimum(1, tt / 1.5)
out += dr * (1 + 0.8 * np.clip((tt - 18) / 8, 0, 1)) * (tt < TEND_SIM)
# countdown ticks
for i in range(3): add(TEND_SIM - 3 + i, bell(880, 0.25, 0.18))
# final: whole chord rings long + shimmer
for k in range(N): add(TEND_SIM, bell(note(k), 3.0, 0.09))
t3 = np.arange(int(3 * SR)) / SR
add(TEND_SIM, 0.12 * np.exp(-t3 * 1.2) * np.sin(2 * np.pi * 110 * t3))
fade = np.clip((DUR - 0.8 - tt) / 0.8, 0, 1) ** 1.5
out *= np.where(tt > DUR - 1.6, fade, 1)
out = np.tanh(out * 1.2); out *= 0.9 / np.abs(out).max()
st = np.stack([out, out], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())

# uso: python3 sound.py sim.pkl out.wav — plips por bola nueva, clics de pared, crujidos, estallido, acorde
import numpy as np, pickle, sys, math, wave, random
SR = 44100; m = pickle.load(open(sys.argv[1], 'rb')); fr = m['frames']; TB = m['T_BURST']
N = int(len(fr) / 30 * SR) + SR; out = np.zeros(N); rnd = np.random.default_rng(4)
# display time of a sim time
simT = np.array([d["T"] for d in fr])
def disp(t): return np.interp(t, simT, np.arange(len(fr)) / 30)
def add(sig, t, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: out[i:j] += g * sig[:j - i]
PENTA = [0, 2, 4, 7, 9]
def note(k): return 220 * 2 ** ((12 * (k // 5) + PENTA[k % 5]) / 12)
def pluck(f, dur=0.35):
    t = np.arange(int(dur * SR)) / SR; return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 14)
last = -1; cnt = 0
for T, n in m['spawns']:
    td = disp(T)
    if int(td * 40) == last: cnt += 1
    else: cnt = 0; last = int(td * 40)
    if cnt > 1: continue
    k = min(24, int(3 * math.log(n + 1, 2))) + random.Random(n).randint(0, 2)
    add(pluck(note(k)), td, 0.22 / (1 + n / 200) ** 0.4)
tick = rnd.normal(0, 1, 600) * np.exp(-np.arange(600) / 70)
for f, d in enumerate(fr):
    if d['nh'] and d['T'] < TB: add(tick, f / 30 + rnd.uniform(0, 0.03), 0.10 * min(4, math.sqrt(d['nh'])))
# strain rumble 15.5 -> TB
t0 = disp(15.5); t1 = disp(TB); L = int((t1 - t0) * SR); t = np.arange(L) / SR
env = (t / t.max()) ** 1.5; rum = np.sin(2 * np.pi * (45 + 25 * env) * t) * env * 0.35 + np.convolve(rnd.normal(0, 1, L), np.ones(60) / 60, 'same') * env * 0.6
add(rum, t0)
for i in range(16):
    tc = disp(16.4 + i * 0.24)
    cr = rnd.normal(0, 1, 5000) * np.exp(-np.arange(5000) / 900) * np.sin(np.arange(5000) / 3.0)
    add(cr, tc, 0.35)
# burst
tb = disp(TB); L = int(2.5 * SR); t = np.arange(L) / SR
boom = np.sin(2 * np.pi * (90 * np.exp(-t * 2) + 30) * t) * np.exp(-t * 2.2) * 1.2 + rnd.normal(0, 1, L) * np.exp(-t * 4) * 0.7
add(boom, tb)
for k in range(30):
    add(pluck(note(10 + k % 12), 0.6), tb + 0.1 + k * 0.08 + rnd.uniform(0, 0.04), 0.12)
# final chord
tf = disp(23.4); L = int(4.5 * SR); t = np.arange(L) / SR
ch = sum(np.sin(2 * np.pi * note(k) * t) for k in [5, 7, 9, 12, 14]) * np.minimum(1, t / 0.3) * np.exp(-t * 0.7) * 0.18
add(ch, tf)
fade = len(fr) / 30 - 1.0; i = int(fade * SR); out[i:] *= np.linspace(1, 0, N - i) ** 2
out = np.tanh(out * 1.2); out = out / np.abs(out).max() * 0.9
pcm = (out * 32767).astype(np.int16); st = np.stack([pcm, pcm], 1)
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()

"""Sound for the magnetic pendulum Short. usage: sound.py DATA_DIR OUT.wav"""
import numpy as np, sys, json, wave
D, OUT = sys.argv[1], sys.argv[2]
E = json.load(open(f'{D}/events.json'))
SR = 48000; FPS = 30
n = int(E['T_END'] * SR); L = np.zeros(n); R = np.zeros(n); tt = np.arange(n) / SR
rng = np.random.default_rng(11)
NOTES = [659.25, 783.99, 987.77]   # E5 G5 B5 per magnet (pink, lime, blue)
PAN = [0.0, -0.6, 0.6]


def add(t, sig, pan=0.0):
    i = int(t * SR); j = min(n, i + len(sig))
    if 0 <= i < n:
        L[i:j] += sig[:j - i] * np.sqrt((1 - pan) / 2) * 1.41
        R[i:j] += sig[:j - i] * np.sqrt((1 + pan) / 2) * 1.41


def env_t(d):
    return np.arange(int(d * SR)) / SR


def ping(f, amp, d=1.2, decay=4.0):
    t = env_t(d)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.01 * f * t) * np.exp(-t * 6) + 0.15 * np.sin(2 * np.pi * 3.98 * f * t) * np.exp(-t * 10)
    return amp * s * np.exp(-t * decay) * np.minimum(1, t * 400)


def zing(f, amp):  # magnetic swoosh on close call: quick upward-bent tone
    t = env_t(0.35)
    fr = f * (0.7 + 0.3 * np.minimum(1, t / 0.08))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 9) * np.minimum(1, t * 200)
    return amp * s


def hum(speed_frames, t0, base, amp):
    sp = np.array(speed_frames)
    ts = t0 + np.arange(len(sp)) / FPS
    i0 = int(t0 * SR); i1 = min(n, int((t0 + len(sp) / FPS) * SR))
    tl = tt[i0:i1]
    v = np.interp(tl, ts, sp)
    vn = v / (sp.max() + 1e-9)
    f = base * (1 + 0.9 * vn)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * (0.25 + 0.75 * vn) * amp
    s *= np.minimum(1, (tl - t0) / 0.05)
    return i0, s


# act 1: hum follows bob speed until settle
i0, s = hum(E['speed1'], 0.0, 110, 0.10)
s[int(E['T1S'] * SR) - i0:] *= np.exp(-np.arange(len(s) - int(E['T1S'] * SR) + i0) / SR * 6)
L[i0:i0 + len(s)] += s; R[i0:i0 + len(s)] += s
for tc, m in E['cc1']:
    add(tc, zing(NOTES[m] / 2, 0.22), PAN[m])
m1 = E['m1']; T1S = E['T1S']
add(T1S, ping(NOTES[m1] / 4, 0.35, 1.0, 5) + 0.0, PAN[m1])          # clack
for k, mul in enumerate([1, 1.25, 1.5, 2]):
    add(T1S + 0.06 * k, ping(NOTES[m1] * mul / 2, 0.14, 1.6, 2.5), PAN[m1])
# act 2
i0, s = hum(E['speed2'], E['A2_0'], 82.4, 0.08)
fade2 = np.clip((max(E['T2S']) + 0.4 - tt[i0:i0 + len(s)]) / 0.6, 0, 1)
s *= fade2
L[i0:i0 + len(s)] += s; R[i0:i0 + len(s)] += s
for ts, m in zip(E['T2S'], E['m2']):
    add(ts, ping(NOTES[m], 0.16, 1.4, 3.5), PAN[m])
tl = max(E['T2S'])
for k, f in enumerate([329.63, 392.0, 493.88]):
    add(tl + 0.15 + 0.07 * k, ping(f, 0.12, 1.5, 2.5), PAN[k])
# act 3: reveal shimmer (granular plinks dense in the middle) + rising pad
REV0, REV1 = E['REV0'], E['REV1']
scale = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5]
tg = REV0
while tg < REV1:
    u = (tg - REV0) / (REV1 - REV0)
    dens = 6 + 30 * np.sin(np.pi * u)
    f = scale[rng.integers(len(scale))] * (1 + 0.5 * u)
    add(tg, ping(f, 0.035 + 0.03 * np.sin(np.pi * u), 0.5, 9), rng.uniform(-0.8, 0.8))
    tg += rng.exponential(1 / dens)
pad_i0 = int((REV0 - 0.4) * SR); pad_i1 = int(E['Z0'] * SR)
tp = tt[pad_i0:pad_i1] - tt[pad_i0]
pe = np.minimum(1, tp / 2.0) * np.minimum(1, (tp[-1] - tp) / 0.6)
pad = sum(np.sin(2 * np.pi * f * tp + p) for f, p in [(130.81, 0), (196.0, 1), (261.63, 2), (329.63, 3)]) * 0.035 * pe
L[pad_i0:pad_i1] += pad; R[pad_i0:pad_i1] += pad * 0.97
# zoom: falling-into whoosh + deep descending tone
Z0, Z1 = E['Z0'], E['Z1']
dz = Z1 - Z0 + 0.4
t = env_t(dz)
nz = rng.standard_normal(len(t))
from scipy.signal import lfilter
fc = np.linspace(0.02, 0.25, len(t))
b = np.zeros(len(t)); acc = 0.0
nzl = lfilter([0.06], [1, -0.94], nz)
wh = nzl * np.sin(np.pi * t / dz) ** 2 * 0.6
tone = np.sin(2 * np.pi * np.cumsum(220 * (0.25 ** (t / dz))) / SR) * np.sin(np.pi * t / dz) * 0.12
add(Z0, wh + tone)
# finale: zoom back out + chord
FIN = E['FIN']
t = env_t(1.4)
add(FIN + 0.2, lfilter([0.08], [1, -0.92], rng.standard_normal(len(t))) * np.sin(np.pi * t / 1.4) ** 2 * 0.45)
for k, f in enumerate([261.63, 329.63, 392.0, 493.88, 659.25]):
    add(FIN + 1.2 + 0.05 * k, ping(f, 0.13, 2.0, 1.3), (k - 2) * 0.3)
fade = np.clip((E['T_END'] - tt) / 0.9, 0, 1)
st = np.stack([L, R], 1) * fade[:, None]
st = np.tanh(st * 1.4)
st *= 0.9 / np.abs(st).max()
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())

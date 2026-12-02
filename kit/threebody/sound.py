"""Sound for the 3-body Short. usage: sound.py DATA_DIR OUT.wav"""
import numpy as np, sys, json, wave
D, OUT = sys.argv[1], sys.argv[2]
E = json.load(open(f'{D}/events.json'))
SR = 48000; FPS = 30
n = int(E['T_END'] * SR); L = np.zeros(n); R = np.zeros(n); tt = np.arange(n) / SR
rng = np.random.default_rng(3)
BASE = [220.0, 277.18, 329.63]      # A3, C#4, E4 per star (gold, ice, rose)
PAN = [-0.5, 0.5, 0.0]


def add(t, sig, pan=0.0):
    i = int(t * SR); j = min(n, i + len(sig))
    if 0 <= i < n:
        L[i:j] += sig[:j - i] * np.sqrt((1 - pan) / 2) * 1.41
        R[i:j] += sig[:j - i] * np.sqrt((1 + pan) / 2) * 1.41


def et(d):
    return np.arange(int(d * SR)) / SR


def ping(f, amp, d=1.4, dec=3.5):
    t = et(d)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-t * 5) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 9)
    return amp * s * np.exp(-t * dec) * np.minimum(1, t * 300)


# continuous star hums: pitch & loudness follow speed
spd = np.array(E['speed'])                       # per frame, video-rate speed
fi = np.arange(len(spd)) / FPS
for i in range(3):
    sp = np.interp(tt, fi, spd[:, i])
    sp = np.convolve(sp, np.ones(2400) / 2400, mode='same')
    f = BASE[i] * (1 + 0.25 * np.tanh(sp / 6))
    ph = 2 * np.pi * np.cumsum(f) / SR
    amp = 0.035 + 0.06 * np.tanh(sp / 5)
    ch = E['eight_start'] - 0.8
    amp *= np.clip((ch - tt) / 0.8, 0, 1)
    sig = amp * (np.sin(ph) + 0.25 * np.sin(2 * ph + 0.3) + 0.08 * np.sin(3 * ph))
    sig *= np.minimum(1, tt / 0.1)
    L += sig * np.sqrt((1 - PAN[i]) / 2) * 1.41; R += sig * np.sqrt((1 + PAN[i]) / 2) * 1.41

# soft space bed
noise = rng.normal(0, 1, n)
k = np.ones(800) / 800
bed = np.convolve(noise, k, mode='same') * 0.6
L += bed * 0.5; R += np.roll(bed, 900) * 0.5

# encounter pings (pair chord tones, pentatonic)
PENT = [440, 554.37, 659.25, 739.99, 880, 1108.73]
for v, i, j in E['enc']:
    f = PENT[(i + j * 2) % len(PENT)]
    add(v, ping(f, 0.16, 1.0, 4.5), (PAN[i] + PAN[j]) / 2)
    add(v, ping(f * 1.5, 0.05, 0.6, 7), (PAN[i] + PAN[j]) / 2)

# tension riser before the kick
kv = E['kick']
t = et(2.6)
rise = np.sin(2 * np.pi * np.cumsum(120 + 500 * (t / 2.6) ** 2) / SR) * (t / 2.6) ** 2 * 0.10
nz = np.convolve(rng.normal(0, 1, len(t)), np.ones(30) / 30, mode='same') * (t / 2.6) ** 3 * 0.35
add(kv - 2.6, rise + nz)
# kick: boom + whoosh upward
t = et(2.5)
boom = (np.sin(2 * np.pi * (55 * t + 30 * (1 - np.exp(-t * 8)) / 8)) * np.exp(-t * 2.2)) * 0.55
add(kv, boom)
t = et(2.2)
wn = rng.normal(0, 1, len(t)); out = np.zeros_like(wn); y = 0
for q in range(len(t)):
    a = 0.02 + 0.25 * (q / len(t)); y += a * (wn[q] - y); out[q] = y
wh = out * np.sin(np.pi * np.minimum(1, t / 2.2)) * 0.6
add(kv + 0.05, wh, 0.0)
add(kv + 1.0, ping(329.63 * 2, 0.12, 2.0, 1.8))
add(kv + 1.0, ping(329.63 * 3, 0.06, 2.0, 2.2))

# figure-8: calm arpeggio on each half-period, pad, final chord
es = E['eight_start']
period = 6.3259 / 1.25
ARP = [440, 554.37, 659.25, 880, 659.25, 554.37]
for q in range(40):
    v = es + 0.2 + q * period / 6
    if v > E['T_END'] - 1.4:
        break
    add(v, ping(ARP[q % 6], 0.11, 1.6, 2.5), [-0.5, 0.5, 0][q % 3])
t = et(E['T_END'] - es)
env = np.minimum(1, t / 1.5) * np.minimum(1, (E['T_END'] - es - t) / 1.2)
pad = sum(np.sin(2 * np.pi * f * t + p) for f, p in [(110, 0), (164.81, 1), (220, 2), (277.18, 3)]) * 0.045 * env
add(es, pad)
add(E['T_END'] - 3.0, ping(220, 0.1, 3.0, 1.3)); add(E['T_END'] - 3.0, ping(277.18, 0.08, 3.0, 1.3)); add(E['T_END'] - 3.0, ping(329.63, 0.08, 3.0, 1.3))

st = np.stack([L, R], 1)
st = np.tanh(st * 1.2)
st *= 0.9 / np.abs(st).max()
fo = np.clip((E['T_END'] - tt) / 0.8, 0, 1)[:, None]; st *= fo
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())

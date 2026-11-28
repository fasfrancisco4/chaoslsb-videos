import numpy as np, wave, sys
from scipy.signal import butter, lfilter
from render import S, TEND, T_WIN, Q_T, done, order
SR = 48000; n = int(TEND * SR); out = np.zeros(n)
rng = np.random.default_rng(7)
penta = [0, 3, 5, 7, 10]                 # minor pentatonic: marimba feel
BASE = [261.6, 293.7, 329.6, 349.2]     # each colour has its own key centre
def add(sig, t, pan=0.0):
    i = int(t * SR); j = min(n, i + len(sig))
    if 0 <= i < n: out[i:j] += sig[:j - i]
def env(d, k, att=600):
    tt = np.arange(int(d * SR)) / SR
    return tt, np.exp(-tt * k) * np.minimum(1, tt * att)
for (t, kind, i, sp, h) in S['events']:
    vol = min(1, sp / 700)
    if kind == 'peg':
        f = BASE[i] * 2 ** (penta[h % 5] / 12 + (h // 5 % 2))
        tt, e = env(0.3, 16)
        add(0.16 * vol * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-tt * 40)) * e, t)
    elif kind == 'wall':
        tt, e = env(0.12, 35)
        add(0.22 * vol * np.sin(2 * np.pi * (140 - 60 * tt) * tt) * e, t)
    elif kind == 'bar':
        tt, e = env(0.08, 60, 2000)
        b, a = butter(2, [1200 / (SR / 2), 4000 / (SR / 2)], 'band')
        add(0.25 * vol * lfilter(b, a, rng.normal(0, 1, len(tt))) * e, t)
    elif kind == 'bump':
        tt, e = env(0.35, 9)
        add(0.2 * np.sin(2 * np.pi * np.cumsum(500 - 300 * tt) / SR) * e, t)
    elif kind == 'ball':
        tt, e = env(0.06, 70, 3000)
        add(0.18 * vol * np.sin(2 * np.pi * 1800 * tt) * e, t)
    elif kind == 'finish':
        rank = h; tt, e = env(1.2, 3.5)
        f = [784, 659, 587, 523][rank]
        add((0.22 if rank else 0.3) * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2.76 * f * tt) * np.exp(-tt * 6)) * e, t)
# start gate click + whoosh
tt, e = env(0.1, 50, 3000); add(0.3 * np.sin(2 * np.pi * 900 * tt) * e, 0.05)
# tension heartbeat from the question until the win, speeding up
tb = Q_T
while tb < T_WIN:
    tt, e = env(0.25, 18, 900); add(0.32 * np.sin(2 * np.pi * (70 - 25 * tt) * tt) * e, tb)
    tb += max(0.22, 0.55 - 0.08 * (tb - Q_T))
# winner fanfare arpeggio
for k, f in enumerate([523.3, 659.3, 784.0, 1046.5, 1318.5]):
    tt, e = env(1.6 if k == 4 else 0.5, 2.5 if k == 4 else 6)
    add(0.16 * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * e, T_WIN + 0.25 + 0.09 * k)
for k in range(40):
    f = rng.uniform(2000, 4500); tt, e = env(0.12, 35)
    add(0.04 * np.sin(2 * np.pi * f * tt) * e, T_WIN + rng.uniform(0, 2.5))
# soft rhythmic bed (generated): quiet pulse
t = np.arange(n) / SR
bed = 0.03 * np.sin(2 * np.pi * 110 * t) * (0.5 + 0.5 * np.cos(2 * np.pi * 2 * t)) ** 4
bed *= np.minimum(1, t / 1.0) * (t < T_WIN)
out += bed
out *= np.clip((TEND - t) / 1.0, 0, 1)
out = np.tanh(out * 1.4); out *= 0.9 / np.abs(out).max()
st = np.stack([out, out], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

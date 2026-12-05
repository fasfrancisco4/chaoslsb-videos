"""Sonido: zumbido de rodadura por bola (tono según velocidad), golpes de entrada, cuenta atrás, dings de meta,
acordes sincronizados en la ronda 2 y acorde final."""
import json, sys, math, numpy as np, wave
sys.path.insert(0, '.')
from sim import build, tauto_pos, G
SR = 48000
tl = json.load(open('timeline.json')); T = tl['total']; N = int(T * SR) + SR
out = np.zeros(N); rng = np.random.default_rng(3)
def add(sig, t, a):
    i = int(t * SR); j = min(N, i + len(sig))
    if 0 <= i < N: out[i:j] += a * sig[:j - i]
def tone(f, dur, a, t0, dec=0.6, harm=(1, .4, .2)):
    t = np.arange(int(dur * SR)) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm)) * np.exp(-t / dec)
    add(s * np.minimum(1, t / 0.008), t0, a)
def thud(t0, a, f=140):
    t = np.arange(int(0.25 * SR)) / SR
    add(np.sin(2 * np.pi * (f + 120 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.06), t0, a)
def whoosh(t0, dur, a):
    n = int(dur * SR); x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(40) / 40, 'same')
    env = np.sin(np.linspace(0, np.pi, n)) ** 2; add(x * env, t0, a)
TR = build(); go1, slow1 = tl['go1'], tl['slow1']
BASE = [196.0, 246.9, 293.7, 392.0]
# intro: tracks drawing whoosh + balls landing
whoosh(0.0, 0.9, 0.6)
for i in range(4):
    thud(0.25 + 0.14 * i + 0.35, 0.5, 160 + 30 * i); thud(0.25 + 0.14 * i + 0.6, 0.25, 180 + 30 * i)
# countdown
for k in range(3): tone(660, 0.25, 0.3, go1 - 2.1 + k * 0.7, dec=0.08)
tone(1320, 0.5, 0.35, go1, dec=0.15)
# rolling hum per ball (round 1)
def hum(speed_fn, t_start, t_end, f0, a, slow, real_fn=None):
    n = int((t_end - t_start) * SR); tt = t_start + np.arange(n) / SR
    rt = (tt - t_start) * slow if real_fn is None else real_fn(tt)
    v = np.array([speed_fn(x) for x in rt[::200]]); v = np.interp(np.arange(n), np.arange(0, n, 200)[:len(v)], v)
    f = f0 * (1 + v / 6.0); ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.15 * np.sign(np.sin(ph))) * np.clip(v / 6, 0, 1) ** 0.8
    s *= np.minimum(1, np.arange(n) / 2000)
    add(s, t_start, a)
for i, tr in enumerate(TR):
    hum(tr.speed, go1, tl['fin'][i] + 0.01, BASE[i] * 0.5, 0.09, slow1)
# finish dings by place
notes = [1046.5, 880.0, 784.0, 659.3]
for place, i in enumerate(tl['order']):
    tf = tl['fin'][i]; tone(notes[place], 1.0, 0.32 if place == 0 else 0.2, tf, dec=0.35); thud(tf, 0.3, 200)
w = tl['fin'][tl['order'][0]]
for k, f in enumerate([523.3, 659.3, 784.0]): tone(f, 0.8, 0.18, w + 0.08 + k * 0.08, dec=0.4)
last = tl['fin'][tl['order'][-1]]
thud(last + 0.45, 0.4, 90); tone(392, 1.2, 0.2, last + 1.9, dec=0.5)
# transition
whoosh(13.9, 0.9, 0.55)
r2 = tl['r2start']
for j in range(4): thud(r2 + 0.5 + 0.18 * j + 0.3, 0.4, 150 + 25 * j)
go2 = tl['go2']; arr = tl['arr']; tau = tl['tauto']
for k in range(3): tone(660, 0.25, 0.3, go2 - 2.1 + k * 0.7, dec=0.08)
tone(1320, 0.5, 0.35, go2, dec=0.15)
ts2 = np.array([a for a, b in tl['r2']]); rr2 = np.array([b for a, b in tl['r2']])
real_fn = lambda tt: np.interp(tt, ts2, rr2)
TH0 = [0.12 * math.pi, 0.38 * math.pi, 0.62 * math.pi, 0.86 * math.pi]
w0 = math.sqrt(G / 4)
for j in range(4):
    u0 = 4 * math.cos(TH0[j] / 2)
    sp = lambda r, u0=u0: abs(u0 * w0 * math.sin(w0 * r))
    hum(sp, go2, tl['outro'] + 0.5, BASE[j] * 0.5, 0.07, None, real_fn)
# tension riser before arrival
n = int((arr - go2) * SR); tt = np.arange(n) / SR; x = tt / tt[-1]
add(np.sin(2 * np.pi * np.cumsum(110 + 220 * x ** 2) / SR) * x ** 2 * 0.25, go2, 1.0)
# synchronized chord on every bottom pass
k = 0
while True:
    rp = tau * (1 + 2 * k); 
    if rp > rr2[-1]: break
    tp = float(np.interp(rp, rr2, ts2))
    if tp > tl['outro']: break
    a = 0.3 if k == 0 else 0.16
    for f in [523.3, 659.3, 784.0, 1046.5]: tone(f, 1.2, a * 0.5, tp, dec=0.45)
    if k == 0: thud(tp, 0.6, 80)
    k += 1
# outro
to = tl['outro']
for kk, f in enumerate([261.6, 329.6, 392.0, 523.3]): tone(f, 2.2, 0.22, to + 0.2 + kk * 0.22, dec=0.8)
for f in [261.6, 392.0, 493.9, 587.3, 659.3]: tone(f, 2.8, 0.13, to + 1.0, dec=1.3, harm=(1, .3, .1))
out = out[:int(T * SR)]
nf = int(0.8 * SR); out[-nf:] *= np.linspace(1, 0, nf)
out = np.tanh(out * 1.3); out *= 0.9 / np.max(np.abs(out))
st = (np.column_stack([out, out]) * 32767).astype(np.int16)
with wave.open('audio.wav', 'wb') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(st.tobytes())

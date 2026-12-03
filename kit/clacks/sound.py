"""Sonido sintetizado: clacs de madera por cada choque, riser de tensión, golpe de revelación y acorde final."""
import json, sys, numpy as np, wave
SR = 48000
tl = json.load(open('timeline.json')); T = tl['total']; N = int(T * SR) + SR
out = np.zeros(N); rng = np.random.default_rng(7)

def clack(f, dur=0.05):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2*np.pi*f*t)*np.exp(-t/0.012) + 0.5*np.sin(2*np.pi*f*2.71*t)*np.exp(-t/0.006)
    s[:150] += rng.normal(0, 0.6, 150) * np.exp(-np.arange(150)/40)
    return s
CB = clack(1900); CW = clack(1350)

def add(sig, t, a):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: out[i:j] += a * sig[:j - i]

def tone(f, dur, a, t0, dec=0.6, harm=(1, .4, .2)):
    t = np.arange(int(dur*SR))/SR
    s = sum(h*np.sin(2*np.pi*f*(k+1)*t) for k, h in enumerate(harm)) * np.exp(-t/dec)
    s *= np.minimum(1, t/0.01); add(s, t0, a)

for ri, r in enumerate(tl['rounds']):
    ts = np.array([e[0] for e in r['ev']]) + r['start']; kinds = [e[1] for e in r['ev']]
    for k, (t, kd) in enumerate(zip(ts, kinds)):
        dens = np.sum(np.abs(ts - t) < 0.02)
        a = 0.75 / np.sqrt(dens)
        add(CB if kd == 'b' else CW, t, a * rng.uniform(0.85, 1.1))
    # ding al terminar la ronda
    tone(880 * (1, 1.122, 1.26, 1.5)[ri], 0.8, 0.25, ts[-1] + 0.25 + r['start']*0 , dec=0.3)
    if ri == 3:
        # riser de tensión mientras se acerca el bloque gigante
        t0 = r['start'] + 1.0; t1 = ts[0]
        n = int((t1 - t0) * SR); tt = np.arange(n) / SR
        f = 80 + 160 * (tt / tt[-1]) ** 2
        s = np.sin(2*np.pi*np.cumsum(f)/SR) * (tt / tt[-1]) ** 1.5 * 0.35
        s += np.convolve(rng.normal(0, 1, n), np.ones(30)/30, 'same') * (tt/tt[-1])**2 * 0.25
        add(s, t0, 1.0)
        # golpe grave en la revelación
        tb = ts[-1] + 0.3; t = np.arange(int(0.8*SR))/SR
        add(np.sin(2*np.pi*(55 + 60*np.exp(-t/0.05))*t) * np.exp(-t/0.25), tb, 0.9)
# final: arpegio y acorde
to = tl['outro']
for k, f in enumerate([261.6, 329.6, 392.0, 523.3]):
    tone(f, 2.5, 0.22, to + 0.2 + k * 0.25, dec=0.9)
for f in [261.6, 329.6, 392.0, 493.9, 587.3]:
    tone(f, 3.0, 0.14, to + 1.5, dec=1.4, harm=(1, .3, .1))
out = out[:int(T * SR)]
fade = np.ones_like(out); nf = int(0.8*SR); fade[-nf:] = np.linspace(1, 0, nf); out *= fade
out = np.tanh(out * 1.2); out *= 0.9 / np.max(np.abs(out))
st = (np.column_stack([out, out]) * 32767).astype(np.int16)
with wave.open('audio.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

# Builds the ambient soundtrack from events: python3 audio.py <out_dir> <n_scenes>
import numpy as np, json, sys, wave, os
from scipy.signal import oaconvolve
SR = 48000; DUR = int(os.environ.get('DUR', 270))
OUT = sys.argv[1]; NS = int(sys.argv[2])
TOT = DUR * NS
mix = np.zeros(TOT * SR + SR, np.float32)
PENT = [0, 2, 4, 7, 9]
# scene roots (Hz) and instrument
ROOTS = [220.0, 196.0, 233.08, 207.65, 220.0, 246.94, 196.0, 185.0, 207.65, 220.0]
INSTR = ['bell', 'bell', 'marimba', 'bell', 'marimba', 'bell', 'bell', 'marimba', 'marimba', 'bell']
GAP = [0.9, 0.8, 0.6, 1.2, 1.2, 0.9, 1.0, 1.2, 1.1, 1.0]
rng = np.random.default_rng(1)
# optional per-video override: AUDIO_CFG=cfg.json with ROOTS/INSTR/GAP lists
if os.environ.get('AUDIO_CFG'):
    _c = json.load(open(os.environ['AUDIO_CFG']))
    ROOTS = _c.get('ROOTS', ROOTS); INSTR = _c.get('INSTR', INSTR); GAP = _c.get('GAP', GAP)
    PENT = _c.get('SCALE', PENT)          # any scale (semitones within an octave)
    PADR = _c.get('PAD', None)            # optional pad partials [[ratio, amp], ...]
else:
    _c = {}
PADR = _c.get('PAD', None) if _c else None
NS_ = len(PENT)


def freq(root, idx):
    semi = PENT[idx % NS_] + 12 * (idx // NS_)
    return root * 2 ** (semi / 12)


def note(f, instr, vel):
    if instr == 'bell':
        parts = [(1, 1, 3.6), (2.0, 0.3, 2.2), (2.76, 0.18, 1.5), (5.4, 0.05, 0.6)]; L = 5.0
    elif instr == 'kalimba':
        parts = [(1, 1, 1.9), (2.0, 0.08, 0.5), (5.95, 0.10, 0.12), (8.9, 0.03, 0.05)]; L = 3.2
    elif instr == 'harp':
        parts = [(1, 1, 2.4), (2.0, 0.35, 1.3), (3.0, 0.14, 0.7), (4.0, 0.06, 0.4)]; L = 4.0
    elif instr == 'celesta':
        parts = [(1, 1, 1.7), (2.0, 0.10, 1.0), (4.0, 0.22, 0.7), (6.0, 0.05, 0.3)]; L = 3.6
    elif instr == 'bowed':                       # soft swelling string/bowl tone
        parts = [(1, 1, 2.6), (2.0, 0.30, 2.0), (3.0, 0.12, 1.4), (1.004, 0.6, 2.6)]; L = 6.0
    elif instr == 'vibes':                       # soft vibraphone with slow tremolo
        parts = [(1, 1, 2.8), (4.0, 0.22, 0.9), (10.0, 0.04, 0.25)]; L = 4.5
    elif instr == 'glass':
        parts = [(1, 1, 4.5), (2.0, 0.22, 3.0), (3.0, 0.07, 2.0)]; L = 6.0
    else:
        parts = [(1, 1, 1.5), (3.93, 0.12, 0.35), (9.2, 0.03, 0.1)]; L = 2.5
    t = np.arange(int(L * SR)) / SR
    y = np.zeros_like(t)
    for r, a, d in parts:
        if f * r < 9000:
            y += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d)
    if instr == 'vibes':
        y *= 0.8 + 0.2 * np.sin(2 * np.pi * 4.6 * t)
    att = np.minimum(t / (0.6 if instr == 'bowed' else 0.09 if instr == 'glass' else (0.02 if instr == 'harp' else 0.012)), 1)
    rel = np.minimum((L - t) / 0.3, 1)
    return (y * att * rel * vel).astype(np.float32)


def pad(root, n):
    t = np.arange(n) / SR
    y = np.zeros(n)
    for k, (r, a) in enumerate(PADR or [(0.5, 0.5), (0.75, 0.35), (1.0, 0.3), (1.25, 0.18), (1.5, 0.12)]):
        f = root * r
        lfo = 0.65 + 0.35 * np.sin(2 * np.pi * t / (17 + 6 * k) + k)
        y += a * lfo * (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * (f + 0.18) * t + k)
                        + 0.12 * np.sin(2 * np.pi * 2 * f * t))
    return y


# reverb IR
irl = int(2.8 * SR)
ti = np.arange(irl) / SR
ir = (rng.normal(0, 1, irl) * np.exp(-ti / 0.8)).astype(np.float32)
ir[0] = 0; ir /= np.sqrt((ir ** 2).sum()) * 1.0

for s in range(NS):
    root = ROOTS[s % len(ROOTS)]
    ev = json.load(open(f"{OUT}/events{s:02d}.json"))
    ev.sort(key=lambda e: e[1])
    buf = np.zeros((DUR + 6) * SR, np.float32)
    last = -10
    lastc = -10
    for kind, t, idx, vel in ev:
        if t < 2 or t > DUR - 3: continue
        if kind == 'c':
            if t - lastc < 4: continue
            lastc = t; last = t
            for j, d in enumerate([0, 2, 4]):
                y = note(freq(root, idx % NS_ + d), 'bell', 0.22 * vel)
                i0 = int((t + 0.09 * j) * SR); buf[i0:i0 + len(y)] += y[:len(buf) - i0]
            continue
        if t - last < GAP[s]: continue
        last = t
        y = note(freq(root, idx), INSTR[s], 0.26 * vel * (0.85 if INSTR[s] == 'marimba' else 0.75))
        i0 = int(t * SR); buf[i0:i0 + len(y)] += y[:len(buf) - i0]
    wet = oaconvolve(buf, ir)[:len(buf)].astype(np.float32)
    notes = 0.75 * buf + 0.55 * wet
    i0 = s * DUR * SR
    seg = notes[:min(len(notes), len(mix) - i0)]
    mix[i0:i0 + len(seg)] += seg
    # pad with crossfade edges: spans [start-4, end+4]
    ps = max(0, s * DUR - 4); pe = min(TOT, (s + 1) * DUR + 4)
    n = (pe - ps) * SR
    p = pad(root, n) * 0.05
    edge = 8 * SR
    env = np.ones(n)
    up = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, edge))
    if s > 0: env[:edge] = up
    else: env[:4 * SR] = up[::2][:4 * SR]
    if s < NS - 1: env[-edge:] = up[::-1]
    else: env[-6 * SR:] = up[::-1][::int(8 / 6)][:6 * SR] if False else np.linspace(1, 0, 6 * SR)
    mix[ps * SR:ps * SR + n] += (p * env).astype(np.float32)
    print('scene', s, len(ev), 'events', flush=True)

mix = mix[:TOT * SR]
if _c.get('WIND'):                            # very soft filtered-noise breeze, swelling slowly
    from scipy.signal import butter, sosfilt
    nz = sosfilt(butter(2, [160, 620], 'band', fs=SR, output='sos'), rng.normal(0, 1, len(mix)).astype(np.float32))
    tw = np.arange(len(mix)) / SR
    nz *= 0.55 + 0.3 * np.sin(2 * np.pi * tw / 23) + 0.15 * np.sin(2 * np.pi * tw / 9.7 + 1)
    nz *= np.minimum(1, tw / 6) * np.minimum(1, (tw[-1] - tw) / 8)
    mix += (nz / nz.std() * _c['WIND']).astype(np.float32); del nz, tw
# gentle soft clip then normalise to peak 0.8
mix = np.tanh(mix * 1.2) / 1.2
mix *= 0.8 / np.abs(mix).max()
pcm = (mix * 32767).astype(np.int16)
with wave.open(f"{OUT}/audio.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('rms', float(np.sqrt((mix ** 2).mean())))

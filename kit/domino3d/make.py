"""Monta el Short: python3 make.py cfg.json OUT salida.mp4  (tras scene.py ... render)
Sonido sintetizado (numpy) sincronizado con events.json + rótulos + 1080x1920."""
import json, sys, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
C = json.load(open(sys.argv[1])); OUT = sys.argv[2]; DST = sys.argv[3]
E = json.load(open(f'{OUT}/events.json')); FPS = E['fps']; NF = E['nf']; N = E['N']; h = E['h']; st = E['start']; TL = st[-1]; H = E['H']
NFR = NF; NF += int(round(C.get('hold', 0) * FPS))   # hold: congela el último fotograma (s) para que se vea el rótulo final
rg = np.random.default_rng(C.get('seed', 1)); SR = 48000; n = int(NF / FPS * SR); L = np.zeros((n + SR * 3, 2))
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def add(t, x, g=1., pan=0.):
    i = int(t * SR)
    if i < 0 or i >= n: return
    x = x[:len(L) - i]; L[i:i + len(x), 0] += x * g * math.sqrt((1 - pan) / 2) * 1.41; L[i:i + len(x), 1] += x * g * math.sqrt((1 + pan) / 2) * 1.41
MODES = dict(marble=([1, 2.76, 5.4, 8.9], .6, 1.25), black=([1, 2.76, 5.4, 8.9], .6, 1.25), concrete=([1, 1.9, 2.8], .5, .7)).get(C.get('material'), ([1, 2.42, 3.9, 5.7], .75, 1.))
def knock(sz, hard=1.):
    r, dk, fm = MODES; f = 2300 * fm * (sz / .005) ** -.40; d = dk * (.05 + .10 * (sz / .005) ** .22); t = np.arange(int(SR * min(2.5, d * 6))) / SR; y = 0
    for k, q in enumerate(r):
        fq = f * q * rg.uniform(.985, 1.015)
        if fq < 15000: y = y + np.sin(2 * np.pi * fq * t + rg.uniform(0, 6)) * np.exp(-t / d * (1 + k * .9)) / (1 + k * .8)
    c = rg.normal(size=len(t)) * np.exp(-t / (.004 + .012 * min(1, sz)))
    return y * .5 + lp(c, min(12000, max(700, f * 5))) * .9 * hard
for i in range(1, N): add(st[i], knock(math.sqrt(h[i] * h[i - 1])), .30 + .42 * i / N, -.25 + .4 * i / N)
# bola: rueda y golpea
t = np.arange(int(st[0] * SR)) / SR; add(0, bp(rg.normal(size=len(t)), 500, 2600) * (.4 + .6 * t / st[0]) * (1 + .5 * np.sin(2 * np.pi * 17 * t)), .16, -.5)
tt = np.arange(int(.5 * SR)) / SR; add(st[0], sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * k) for f, k in ((3100, 22), (5230, 30), (7900, 45))) * .3 + knock(.006)[:len(tt)] if len(knock(.006)) >= len(tt) else knock(.006), .5, -.3)
# crujido + aire de la ficha gigante
la = np.array(E['last']); f0 = E['f0']; w = np.gradient(la) * FPS
env = np.interp(np.arange(n) / SR, np.arange(len(w)) / FPS, np.clip(w, 0, None)); env[:int(TL * SR)] = 0; env /= env.max() + 1e-9
air = bp(rg.normal(size=n), 90, 700) * env ** 2; L[:n, 0] += air * .5; L[:n, 1] += air * .5
# objetos
kind = E['prop']; pv = np.array(E['pv']); dv = np.abs(np.diff(pv, axis=0)); last = np.full(pv.shape[1], -99)
def clank(v):
    base = {'cans': rg.uniform(900, 2100), 'barrels': rg.uniform(170, 420), 'blocks': rg.uniform(280, 700), 'wall': rg.uniform(380, 900)}[kind]; dk = {'cans': 16, 'barrels': 7, 'blocks': 30, 'wall': 38}[kind]
    t = np.arange(int(SR * 6 / dk)) / SR; q = [1, 1.51, 2.32, 3.13, 4.4] if kind not in ('blocks', 'wall') else [1, 2.4, 3.9]
    return sum(np.sin(2 * np.pi * base * r * t + rg.uniform(0, 6)) * np.exp(-t * dk * (1 + .5 * k)) for k, r in enumerate(q)) * .22 + bp(rg.normal(size=len(t)), base, base * 5) * np.exp(-t * 90) * .8
if len(dv):
    ref = np.percentile(dv[dv > 0], 97) + 1e-9
    for j in range(len(dv)):
        for k in np.argsort(-dv[j])[:5]:
            if dv[j, k] > .22 * ref and j - last[k] > 2: last[k] = j; a = min(1, dv[j, k] / ref); add((f0 + j + rg.random()) / FPS, clank(a), .34 * a ** .7, rg.uniform(-.2, .7))
# golpe final
hit = next((i for i in range(f0, len(la)) if la[i] > 1.25 and w[i] < .6 * w[f0:].max()), f0 + int(1.8 * FPS)) / FPS
t = np.arange(int(2.6 * SR)) / SR; ph = 2 * np.pi * np.cumsum(34 + 60 * np.exp(-t * 9)) / SR
add(hit, np.sin(ph) * np.exp(-t * 2.2) * 1.0 + lp(rg.normal(size=len(t)), 260) * np.exp(-t * 4) * 2.2 + bp(rg.normal(size=len(t)), 300, 2500) * np.exp(-t * 14) * .5, 1.0)
add(hit, knock(H), .9)
# opcional: subida grave antes del golpe y acorde tras él (cambia el diseño de sonido en cada vídeo)
if C.get('swell'):
    d0 = max(.5, hit - st[max(0, N - 5)]); t = np.arange(int(d0 * SR)) / SR; u = t / d0
    add(hit - d0, np.sin(2 * np.pi * np.cumsum(C['swell'][0] + (C['swell'][1] - C['swell'][0]) * u ** 2) / SR) * u ** 3 * .35 + bp(rg.normal(size=len(t)), 200, 1800) * u ** 4 * .12, 1.)
if C.get('chord'):
    t = np.arange(int(3.2 * SR)) / SR; envc = (1 - np.exp(-t * 25)) * np.exp(-t * .9)
    for k, fq in enumerate(C['chord']):
        y = sum(np.sin(2 * np.pi * fq * m_ * t * (1 + .0007 * m_ * m_) + rg.uniform(0, 6)) * np.exp(-t * (.6 + m_ * .5)) / m_ for m_ in (1, 2, 3, 4))
        add(hit + .12 + .05 * k, y * envc, .16, -.4 + .8 * k / max(1, len(C['chord']) - 1))
# sala
room = C.get('room', 1.6); t = np.arange(int(room * SR)) / SR
wet = np.stack([fftconvolve(L[:, c], bp(rg.normal(size=len(t)), 160, 5200) * np.exp(-t * 6.9 / room))[:len(L)] for c in (0, 1)], 1); wet *= .30 * np.sqrt((L ** 2).mean() / ((wet ** 2).mean() + 1e-12)) * C.get('wet', 1.3)
bed = lp(rg.normal(size=len(L)), 220); bed *= .006 / bed.std()
y = (L + wet)[:n] + bed[:n, None]; y = np.tanh(y / (np.percentile(np.abs(y), 99.9) + 1e-9) * 1.5); y *= .9 / np.abs(y).max()
fo = int(.35 * SR); y[-fo:] *= np.linspace(1, 0, fo)[:, None]; wavfile.write(f'{OUT}/a.wav', SR, (y * 32767).astype(np.int16))
# ---------- rótulos ----------
G = '/usr/share/fonts/truetype/google-fonts/ofl/'
def F(kind, s):
    f = ImageFont.truetype(G + ('anton/Anton-Regular.ttf' if kind == 'A' else 'montserrat/Montserrat[wght].ttf'), s)
    if kind == 'M': f.set_variation_by_axes([800])
    return f
W0, H0 = 1080, 1920; YE = tuple(C.get('accent', [255, 196, 38]))
def fit(kind, s, txt, mx=980):
    while F(kind, s).getlength(txt) > mx: s -= 2
    return F(kind, s)
def text(d, y, s, f, col, sw): d.text((W0 / 2, y), s, font=f, fill=col, anchor='mm', stroke_width=sw, stroke_fill=(12, 12, 12))
def size(v): return f'{v * 1000:.0f} mm' if v < .0095 else f'{v * 100:.0f} cm' if v < .995 else f'{v:.1f} m' if v < 9.95 else f'{v:.0f} m'
from functools import lru_cache
@lru_cache(None)
def head(k):
    im = Image.new('RGBA', (W0, H0)); d = ImageDraw.Draw(im)
    text(d, 212, C['line1'], fit('M', 74, C['line1']), 'white', 7); text(d, 308, C['line2'], fit('M', 66, C['line2']), YE, 7)
    if k: text(d, 442, f'#{k}', F('A', 112), 'white', 8); text(d, 540, size(h[k - 1]), F('M', 50), YE, 6)
    return im
@lru_cache(None)
def fin():
    im = Image.new('RGBA', (W0, H0)); d = ImageDraw.Draw(im); s = f'{N} DOMINOES'
    text(d, 330, s, fit('A', 176, s), YE, 10); s2 = C.get('endline', f"each one only {C.get('ratio', 1.5):g}× bigger"); text(d, 462, s2, fit('M', 58, s2), 'white', 6); return im
def fade(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a))); return im
TF = max(hit + .9, TL + 2.0)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', f'{OUT}/a.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', DST], stdin=subprocess.PIPE)
from PIL import ImageFilter
grain = [rg.normal(0, 1.6, (H0, W0, 1)).astype(np.float32) for _ in range(6)]
for f in range(1, NF + 1):
    T = (f - 1) / FPS; im = Image.open(f'{OUT}/f_{min(f, NFR):04d}.png').convert('RGB').resize((W0, H0), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2, 70, 2))
    im = Image.fromarray(np.clip(np.asarray(im, np.float32) + grain[f % 6], 0, 255).astype(np.uint8))
    k = sum(1 for s in st if T >= s); a = 1 - min(max((T - (TL + .9)) / .3, 0), 1)
    if a > 0: o = fade(head(k), a); im.paste(o, (0, 0), o)
    a = min(max((T - TF) / .18, 0), 1)
    if a > 0: o = fade(fin(), a); im.paste(o, (0, 0), o)
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print('ok', DST, 'golpe', round(hit, 2), 'final', round(TF, 2))

"""Black hole + REWIND, landscape extended (1280x720): 3 rounds (1 / 2 orbiting / 3 orbiting holes),
grid / hex / sunflower start patterns, soft glow instead of flash.
usage: horizontal.py keys OUTDIR t... | video OUT.mp4 | audio OUT.wav"""
import numpy as np, cairo, subprocess, sys, math, wave
from sim_h import *

CFG = [  # kind, holes, k0, k1, T_EAT, palette, title, sub, question
    ('grid', 1, 0.008, 0.0035, 19.5, [(0.55, 0.92, 1.0), (0.25, 0.85, 0.75), (1.0, 0.85, 0.40), (1.0, 0.45, 0.40)],
     "4,600 DOTS", "vs one hungry black hole", ("WHAT HAPPENS", "AFTER THE LAST ONE?")),
    ('hex', 2, 0.022, 0.013, 27.0, [(1.0, 0.50, 0.75), (0.70, 0.45, 1.0), (0.35, 0.60, 1.0), (0.45, 0.95, 1.0)],
     "ROUND 2 · 4,928 DOTS", "vs TWO black holes in orbit", ("CAN REWIND", "SAVE THEM AGAIN?")),
    ('sun', 3, 0.022, 0.013, 27.0, [(1.0, 0.95, 0.60), (1.0, 0.70, 0.30), (1.0, 0.42, 0.35), (0.85, 0.30, 0.60)],
     "ROUND 3 · 5,200 DOTS", "vs THREE black holes", ("NOTHING CAN", "UNDO THIS... RIGHT?")),
]
INTRO, PAUSE, REW, HOLD = 2.5, 1.6, 5.0, 3.0
OUTRO = 3.5
R = []; t = 0.5
for i, (kind, nh, k0, k1, te, pal, ti, su, q) in enumerate(CFG):
    S = simulate(kind, nh, T_EAT=te, k0=k0, k1=k1)
    TL = float(S['eat_t'][np.isfinite(S['eat_t'])].max())
    ts = t + (0 if i == 0 else INTRO)          # eating starts
    seg = dict(S=S, t0=t, ts=ts, TL=ts + TL, TR=ts + TL + PAUSE, TH=ts + TL + PAUSE + REW, TE=ts + TL + PAUSE + REW + HOLD,
               pal=pal, title=ti, sub=su, q=q, FL=len(S['frames']) - 1, TLs=TL)
    Q = 20; u = S['u']
    def grad(x, pal=pal):
        x = min(max(x, 0), 0.9999) * (len(pal) - 1); k = int(x); f = x - k
        return tuple(pal[k][j] * (1 - f) + pal[k + 1][j] * f for j in range(3))
    seg['qi'] = np.minimum((u * Q).astype(int), Q - 1); seg['qcol'] = [grad((q_ + 0.5) / Q) for q_ in range(Q)]
    seg['eatcum'] = np.cumsum(S['eats'])
    R.append(seg); t = seg['TE']
TEND = t + OUTRO
NF = int(round(TEND * FPS))

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
out = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); o = cairo.Context(out)
bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, 0.03, 0.08, 0.11); bg.add_color_stop_rgb(1, 0.01, 0.02, 0.04)
CREAM = (1, 0.96, 0.88); GOLD = (1, 0.85, 0.45); MINT = (0.6, 1, 0.9)
c.set_source(bg); c.paint()


def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


def text(s, x, y, size, rgba, weight=1, anchor='c'):
    o.select_font_face("Fira Sans", 0, weight); o.set_font_size(size); e = o.text_extents(s)
    if e.width > W - 100: size *= (W - 100) / e.width; o.set_font_size(size); e = o.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    o.move_to(x - ox - e.x_bearing, y); o.text_path(s)
    o.set_source_rgba(0, 0, 0, 0.6 * rgba[3]); o.set_line_width(7); o.set_line_join(1); o.stroke_preserve()
    o.set_source_rgba(*rgba); o.fill()


def seg_at(T):
    for s in R:
        if T < s['TE']: return s
    return R[-1]


def state(s, T):
    if T < s['ts']: return 0.0, 'intro'
    if T <= s['TL']: return min((T - s['ts']) * FPS, s['FL']), 'eat'
    if T < s['TR']: return min(s['TLs'] * FPS, s['FL']), 'pause'
    if T < s['TH']:
        u = ease((T - s['TR']) / REW); return s['TLs'] * FPS * (1 - u), 'rewind'
    return 0.0, 'hold'


last_seg = [None]


def frame(f):
    T = f / FPS; s = seg_at(T); S = s['S']; N = S['N']
    fi, ph = state(s, T); i0 = int(round(fi))
    if last_seg[0] is not s:
        c.set_source(bg); c.paint(); last_seg[0] = s
    P = S['frames'][min(i0, s['FL'])]
    dead = S['eat_t'] < fi / FPS - 1e-6
    if ph == 'pause': dead = np.isfinite(S['eat_t'])
    left = N - int(dead.sum())
    c.set_source(bg); c.paint_with_alpha(0.45 if ph in ('eat', 'pause', 'rewind') else 0.7)
    for q in range(len(s['qcol'])):
        m = (s['qi'] == q) & ~dead
        if not m.any(): continue
        c.set_source_rgb(*s['qcol'][q])
        for x, y in P[m]:
            c.arc(x, y, 3.0, 0, 6.2832); c.new_sub_path()
        c.fill()
    o.set_source_surface(surf); o.paint()
    # holes
    HP = S['holes'][min(i0, s['FL'])]; rh = S['rh'][min(i0, s['FL'])]
    gl = 0.3
    if ph == 'eat':
        rate = S['eats'][max(0, i0 - 6):i0 + 1].sum() / 7; gl = min(1, 0.3 + rate / 15)
    if ph == 'intro': rh *= ease((T - s['t0']) / 1.2) if s is not R[0] else ease(T / 1.0)
    if ph == 'pause':   # soft glow instead of a flash: the hole swells a little and glows warm
        u = (T - s['TL']) / PAUSE; gl = 0.4 + 0.6 * math.sin(u * math.pi); rh *= 1 + 0.2 * math.sin(u * math.pi)
    if ph == 'rewind': rh *= min(1, (1 - (T - s['TR']) / REW) * 5)
    if ph == 'hold': rh = 0
    if rh > 1:
        for hx, hy in HP:
            g = cairo.RadialGradient(hx, hy, rh * 0.8, hx, hy, rh * 5)
            g.add_color_stop_rgba(0, *GOLD, 0.5 * gl); g.add_color_stop_rgba(0.35, 1.0, 0.5, 0.4, 0.18 * gl); g.add_color_stop_rgba(1, 0.6, 0.2, 0.5, 0)
            o.set_source(g); o.arc(hx, hy, rh * 5, 0, 6.2832); o.fill()
        for hx, hy in HP:
            o.set_source_rgb(0, 0, 0); o.arc(hx, hy, rh, 0, 6.2832); o.fill()
            o.set_source_rgba(1, 0.92, 0.75, 0.9); o.set_line_width(3); o.arc(hx, hy, rh + 1.5, 0, 6.2832); o.stroke()
    # texts
    if T < s['ts'] + 3.0:
        a = ease((T - s['t0']) / 0.4) * ease((s['ts'] + 3.0 - T) / 0.4)
        text(s['title'], W / 2, 82, 58, (*CREAM, a)); text(s['sub'], W / 2, 124, 30, (*MINT, a * 0.95), 0)
    thr = int(0.03 * N)
    if ph == 'eat' and left <= thr:
        tq = T - s['ts'] - (s['eatcum'] <= N - thr - 1).sum() / FPS; a = ease(tq * 4)
        text(s['q'][0], W / 2, 80, 52, (*GOLD, a)); text(s['q'][1], W / 2, 136, 46, (*GOLD, a))
    if ph == 'rewind':
        a = ease((T - s['TR']) * 5) * ease((s['TH'] - T) / 0.4)
        o.set_source_rgba(1, 1, 1, a)
        for dx in (0, 46):
            x0 = W / 2 - 60 + 40 - dx; o.move_to(x0, 56); o.line_to(x0 - 40, 82); o.line_to(x0, 108); o.close_path(); o.fill()
        text("REWIND", W / 2 + 70, 100, 56, (1, 1, 1, a))
    if ph == 'hold':
        a = ease((T - s['TH']) * 4) * ease((s['TE'] - T) / 0.4)
        text("NOTHING LOST.", W / 2, 84, 58, (*GOLD, a)); text("every single dot is back", W / 2, 126, 30, (*MINT, a * 0.95), 0)
    if s is R[-1] and T > s['TE'] - 0.01:
        a = ease((T - s['TE']) / 0.5)
        text("14,728 DOTS · 6 BLACK HOLES", W / 2, 300, 44, (*CREAM, a))
        text("ZERO LOST", W / 2, 380, 70, (*GOLD, a))
    # counter
    if ph != 'hold' and T < s['TE']:
        recent = S['eats'][max(0, i0 - 3):i0 + 1].sum() if ph == 'eat' else 0
        col = (1, 1, 1, 1) if left > thr else (*GOLD, 1)
        text("DOTS LEFT", W / 2, 640, 22, (*MINT, 0.85), 0)
        text(f"{left:,}", W / 2, 694, int(48 * (1 + min(0.15, recent * 0.006))), col)
    if T < 0.5: o.set_source_rgba(0, 0, 0, 1 - T / 0.5); o.paint()
    fo = (T - (TEND - 1.0)) / 1.0
    if fo > 0: o.set_source_rgba(0, 0, 0, min(1, fo)); o.paint()
    return out.get_data()


def audio(path):
    SR = 48000; n = int(round(TEND * SR)); L = np.zeros(n); Rr = np.zeros(n); tt = np.arange(n) / SR
    rng = np.random.default_rng(5)
    HM = [0, 2, 3, 5, 7, 8, 11]  # harmonic minor, round-dependent root

    def add(buf, t0, sig):
        i = int(t0 * SR); j = min(len(buf), i + len(sig))
        if 0 <= i < len(buf): buf[i:j] += sig[:j - i]

    def tone(f, a, d, dec):  # soft vibraphone-like: sine + octave, tremolo
        t = np.arange(int(d * SR)) / SR
        return a * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 8)) * np.exp(-t * dec) * np.minimum(1, t * 500) * (1 + 0.15 * np.sin(2 * np.pi * 5 * t))

    roots = [146.83, 130.81, 164.81]
    for si, s in enumerate(R):
        S = s['S']; N = S['N']; root = roots[si]
        notes = [root * 2 ** ((HM[k % 7] + 12 * (k // 7)) / 12) for k in range(22)]
        cache = {k: tone(notes[k], 1.0, 0.35, 11) for k in range(22)}
        # eat sound buffer in sim time (so we can tape-rewind it)
        TLs = s['TLs']; m = int((TLs + 0.5) * SR); eb = np.zeros(m)
        eats = S['eats']; cum = np.cumsum(eats)
        for fr in range(len(eats)):
            if eats[fr] == 0: continue
            k = int(cum[fr] / N * 21)
            g = 0.03 * min(1.0, math.sqrt(eats[fr]) / 3)
            add(eb, fr / FPS + rng.uniform(0, 1 / FPS), g * cache[k])
        # rumble that follows eat rate
        rate = np.convolve(eats.astype(float), np.ones(10) / 10, 'same')
        te = np.arange(m) / SR; rr = np.interp(te, np.arange(len(rate)) / FPS, rate)
        rr = np.minimum(1, rr / (N / 300))
        eb += 0.05 * (0.3 + rr) * np.sin(2 * np.pi * (root / 4) * te + 2 * np.sin(2 * np.pi * 0.3 * te)) * np.minimum(1, te / 1.0)
        mono = np.zeros(n)
        i0 = int(s['ts'] * SR); i1 = min(n, i0 + m); mono[i0:i1] += eb[:i1 - i0]
        # pause: soft swell (no burst)
        tp = np.arange(int(PAUSE * SR)) / SR
        add(mono, s['TL'], 0.08 * np.sin(np.pi * tp / PAUSE) * (np.sin(2 * np.pi * root * tp) + 0.5 * np.sin(2 * np.pi * root * 1.5 * tp)))
        # rewind: tape-rewind of the eat buffer
        j0 = int(s['TR'] * SR); j1 = int(s['TH'] * SR)
        u = (np.arange(j1 - j0) / SR) / REW; e = u * u * (3 - 2 * u)
        src = TLs * (1 - e) * SR
        rw = np.interp(src, np.arange(m), eb) * 0.7 * np.minimum(1, u * 20) * np.minimum(1, (1 - u) * 20)
        mono[j0:j1] += rw
        tw = np.arange(j1 - j0) / SR
        mono[j0:j1] += 0.05 * np.sin(2 * np.pi * np.cumsum(root * 2 * (2 - e)) / SR) * np.minimum(1, (1 - u) * 10) * np.minimum(1, tw * 10)
        # hold chord
        for k in (0, 2, 4, 7):
            add(mono, s['TH'], tone(notes[k], 0.08, 3.0, 1.2))
        # intro note
        add(mono, s['t0'] + 0.1, tone(notes[7], 0.08, 1.5, 2.5))
        pan = [0.0, -0.3, 0.3][si]
        L += mono * math.sqrt((1 - pan) / 2) * 1.41; Rr += mono * math.sqrt((1 + pan) / 2) * 1.41
    # final chord
    T5 = R[-1]['TE']
    for k, f in enumerate((110, 164.81, 220, 277.18, 329.63)):
        tt5 = np.arange(int(3.5 * SR)) / SR
        sig = 0.06 * np.sin(2 * np.pi * f * tt5) * np.exp(-tt5 * 0.8) * np.minimum(1, tt5 * 50)
        add(L, T5, sig * (1 + 0.1 * k)); add(Rr, T5, sig * (1.4 - 0.1 * k))
    pad = 0.02 * (np.sin(2 * np.pi * 73.42 * tt) + 0.5 * np.sin(2 * np.pi * 110 * tt + 1))
    L += pad; Rr += pad
    fade = np.clip(tt / 0.5, 0, 1) * np.clip((TEND - tt) / 1.0, 0, 1)
    st = np.stack([L, Rr], 1) * fade[:, None]
    st = st / np.abs(st).max(); st = np.tanh(st * 1.5); st *= 0.85 / np.abs(st).max()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    if sys.argv[1] == "keys":
        for tk in map(float, sys.argv[3:]):
            f = int(tk * FPS)
            for ff in range(max(0, f - 12), f + 1): frame(ff)
            out.write_to_png(f"{sys.argv[2]}/key_{tk}.png")
    elif sys.argv[1] == 'audio':
        audio(sys.argv[2])
    else:
        pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for f in range(NF): pr.stdin.write(bytes(frame(f)))
        pr.stdin.close(); pr.wait(); print("frames", NF, TEND)

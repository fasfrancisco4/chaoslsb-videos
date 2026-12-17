"""Loop-the-loop: how high must a frictionless ball start? 0.75x / 1.0x / 1.1x fail, 1.25x loop height (2.5 R) just makes it, any size or mass; 6 g at the bottom.
usage: render.py keys OUTDIR t1 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
from scipy.signal import butter, sosfilt
W, H, FPS = 1080, 1920, 30; SR = 48000; FONT = "Inter"
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def seg(T, a, b): return ease((T - a) / (b - a))
def fade(T, a, b=None, d=0.2): return seg(T, a, a + d) * (1 - seg(T, b - d, b) if b else 1)
def mix(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))
def text(s, x, y, size, rgb, a=1, anchor='c', maxw=W - 110, out=None):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    if out: c.set_source_rgba(*out, a); c.set_line_width(size * 0.22); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
def rr(x, y, w, h, r):
    r = min(r, w / 2, h / 2); c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def label(s, cx, cy, size, bg, fg, a=1, pad=34):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); w = min(c.text_extents(s).width, W - 170)
    rr(cx - w / 2 - pad, cy - size * 0.8, w + 2 * pad, size * 1.6, size * .8); c.set_source_rgba(*bg, a); c.fill()
    text(s, cx, cy + size * 0.36, size, fg, a, maxw=w)
def countdown(T, t0, n, x, y, r, rgb, fg):
    u = (T - t0) / n
    if not 0 <= u < 1: return
    c.set_source_rgba(*rgb, .25); c.set_line_width(14); c.new_sub_path(); c.arc(x, y, r, 0, 7); c.stroke()
    c.set_source_rgb(*rgb); c.new_sub_path(); c.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - u)); c.stroke()
    text(str(n - int(u * n)), x, y + r * .36, r, fg)
# ---- audio helpers ----
rg = np.random.default_rng(3)
def tt(d): return np.arange(int(d * SR)) / SR
def bp(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
class Mix:
    def __init__(s, dur): s.N = int(dur * SR); s.L = np.zeros(s.N); s.R = np.zeros(s.N)
    def add(s, x, t, g=1., pan=0.):
        i = int(t * SR); x = x[:max(0, s.N - i)]
        if len(x) == 0 or i < 0: return
        s.L[i:i + len(x)] += x * g * math.cos((pan + 1) * math.pi / 4); s.R[i:i + len(x)] += x * g * math.sin((pan + 1) * math.pi / 4)
    def save(s, path, fo=.7):
        S = np.stack([s.L, s.R], 1); d = int(.11 * SR); S[d:] += .16 * S[:-d, ::-1]
        S /= np.percentile(np.abs(S), 99.8); S = np.tanh(S * 1.1); S *= .84 / np.abs(S).max(); k = int(fo * SR); S[-k:] *= np.linspace(1, 0, k)[:, None]
        with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32767).astype(np.int16).tobytes())
# ================= LOOP =================
TEND = 31.3
YEL = (1., .80, .24); YEL2 = (1., .67, .20); BLUE = (.11, .22, .72); NAVY = (.07, .09, .30); WHITE = (1, 1, 1)
RED = (.90, .16, .20); PUR = (.55, .16, .72); GRN = (.02, .58, .34); BLK = (.13, .13, .16); ORG = (1, 1, 1); CREAM = (1, .95, .82)
SL = math.radians(62); G = 1500.
class Track:
    """ball-centre path: straight 62-deg ramp, fillet, flat, circular loop, flat exit (no friction, point mass)"""
    def __init__(s, R, cx, yb, rb, rho=.73):
        s.R, s.cx, s.yb, s.rb = R, cx, yb, rb; s.rho = rho * R; tl = s.rho * math.tan(SL / 2); s.xc = cx - 1.0 * R; s.f1 = s.xc + tl; s.hf = s.rho * (1 - math.cos(SL))
        s.x0 = s.xc - tl * math.cos(SL); s.Lf = s.rho * SL; s.L1 = cx - s.f1; s.L2 = 2 * math.pi * R
    def pos(s, u):           # u=0 at ramp/fillet joint; u<0 on ramp -> x, y, h, curvature, tangent angle (up positive)
        if u < 0: return s.x0 + u * math.cos(SL), s.yb - s.hf + u * math.sin(SL), -SL, 0
        if u < s.Lf: a = SL - u / s.rho; return s.f1 - s.rho * math.sin(a), s.yb - s.rho * (1 - math.cos(a)), -a, 1 / s.rho
        u -= s.Lf
        if u < s.L1: return s.f1 + u, s.yb, 0., 0
        u -= s.L1
        if u < s.L2: a = u / s.R; return s.cx + s.R * math.sin(a), s.yb - s.R * (1 - math.cos(a)), a, 1 / s.R
        u -= s.L2; return s.cx + u, s.yb, 0., 0
    def start(s, hf): return -(hf * 2 * s.R - s.hf) / math.sin(SL)
def simulate(tr, hf, dur=5.):
    """returns list of (x, y, v, N/mg, mode) at 600 Hz plus events"""
    dt = 1 / 2400; u = tr.start(hf); v = 0.; out = []; ev = []; mode = 0; cx, cy = tr.cx, tr.yb - tr.R; h0 = hf * 2 * tr.R
    for i in range(int(dur / dt)):
        if mode == 0:
            x, y, a, k = tr.pos(u); v = math.sqrt(max(0, 2 * G * (h0 - (tr.yb - y)))) if u > tr.start(hf) + 1e-6 else v
            v += -G * math.sin(a) * dt if v < 5 else 0; u += v * dt; N = v * v * k / G + math.cos(a)
            if N < 0 and u > tr.Lf + tr.L1: mode = 1; p = [x, y]; w = [v * math.cos(a), -v * math.sin(a)]; ev.append((i * dt, 'off', x, y, 0))
        else:
            w[1] += G * dt; p[0] += w[0] * dt; p[1] += w[1] * dt; dx, dy = p[0] - cx, p[1] - cy; r = math.hypot(dx, dy); N = 0
            if r > tr.R:
                nx, ny = dx / r, dy / r; vn = w[0] * nx + w[1] * ny
                if vn > 0:
                    if vn > 60: ev.append((i * dt, 'hit', p[0], p[1], vn))
                    w[0] -= 1.45 * vn * nx; w[1] -= 1.45 * vn * ny; N = 1
                p[0], p[1] = cx + nx * tr.R, cy + ny * tr.R; w[0] *= 1 - 2.2 * dt; w[1] *= 1 - 2.2 * dt
            x, y = p; v = math.hypot(*w)
        if i % 4 == 0: out.append((x, y, v, N, mode))
    return out, ev
MAIN = Track(220, 690, 1370, 28)
S75, E75 = simulate(MAIN, .75); S100, E100 = simulate(MAIN, 1.0); S110, E110 = simulate(MAIN, 1.10); S125, E125 = simulate(MAIN, 1.2505)
TOPT = min(range(len(S125)), key=lambda i: abs(S125[i][0] - 690) + abs(S125[i][1] - 930)) / 600
MINI = [Track(70, 640, 690, 13), Track(125, 640, 1075, 20), Track(155, 640, 1555, 25)]
SM = [simulate(t, 1.2505, 4)[0] for t in MINI]
def warp(t, a, b, k):            # real time -> sim time with slow-mo factor k between sim times a and b
    if t < a: return t
    if t < a + (b - a) / k: return a + (t - a) * k
    return b + t - a - (b - a) / k
R1, R2, Q, R3, R4, R5, R6 = .25, 4.5, 8.6, 12.55, 15.7, 21.2, 25.1
def at(S, t): return S[max(0, min(len(S) - 1, int(t * 600)))]
def rail(tr, hmax, lw=14, post=True):
    o = tr.rb + lw / 2; u0 = tr.start(hmax) - 20
    def path():
        x, y, a, _ = tr.pos(u0); c.move_to(x - o * math.sin(SL), y + o * math.cos(SL))
        for u in np.linspace(0, tr.Lf + tr.L1, 30): x, y, a, _ = tr.pos(u); c.line_to(x + o * math.sin(a), y + o * math.cos(a))
        c.line_to(1100, tr.yb + o)
    if post:
        c.set_source_rgba(*NAVY, .28); c.set_line_width(lw * .7)
        for f in (.25, .5, .75, .97):
            x, y, *_ = tr.pos(u0 * f); c.move_to(x - o, y + o * .5); c.line_to(x - o, tr.yb + o + 4 * lw); c.stroke()
        c.move_to(tr.cx + tr.R + o + lw, tr.yb - tr.R); c.line_to(tr.cx + tr.R + o + lw, tr.yb + o + 4 * lw); c.stroke()
    c.set_source_rgb(*NAVY); c.rectangle(0, tr.yb + o + 4 * lw, W, 5); c.fill()
    c.set_line_join(1)
    for col, w in ((BLUE, lw), ((.45, .58, 1), lw * .28)):
        c.set_source_rgb(*col); c.set_line_width(w); path(); c.stroke(); c.new_sub_path(); c.arc(tr.cx, tr.yb - tr.R, tr.R + o, 0, 7); c.stroke()
def ball(x, y, r, col, a=1, face=0):
    c.set_source_rgba(*col, a); c.new_sub_path(); c.arc(x, y, r, 0, 7); c.fill_preserve(); c.set_source_rgba(*NAVY, a); c.set_line_width(r * .16); c.stroke()
    c.set_source_rgba(1, 1, 1, .75 * a); c.new_sub_path(); c.arc(x - r * .32, y - r * .35, r * .24, 0, 7); c.fill()
def trail(S, t, r, col, n=26, a=1):
    for k in range(n, 0, -1):
        if t - k * .013 > 0: x, y, *_ = at(S, t - k * .013); c.set_source_rgba(*col, .30 * a * (1 - k / n)); c.arc(x, y, r * (1 - .6 * k / n), 0, 7); c.fill()
def hmark(hf, s, col, a=1, big=True):
    if a <= .01: return
    y = MAIN.yb - hf * 440; x, *_ = MAIN.pos(MAIN.start(hf)); c.set_source_rgba(*col, .75 * a); c.set_line_width(5); c.set_dash([16, 12]); c.move_to(x + 45, y); c.line_to(900, y); c.stroke(); c.set_dash([])
    ty = {.75: (690, y - 18, 'c'), 1.: (905, y - 62, 'r')}.get(hf, (905, y - 16, 'r')); text(s, ty[0], ty[1], 44, col, a, ty[2], out=NAVY if col == WHITE else None)
def sim_t(k, T):
    if k == 1: return S75, warp(T - R1, 1.15, 1.6, .5)
    if k == 2: return S100, warp(T - R2 - .5, 1.35, 1.75, .7)
    if k == 3: return S110, warp(T - R3, 1.5, 1.8, .6)
    if k == 4: return S125, warp(T - R4 - .3, TOPT - .25, TOPT + .22, .22)
    if k == 6: return S125, warp(T - R6 - .3, 1.0, 2.2, .33)
def frame(T):
    g = cairo.RadialGradient(W / 2, 900, 100, W / 2, 900, 1250); g.add_color_stop_rgb(0, *YEL); g.add_color_stop_rgb(1, *YEL2); c.set_source(g); c.paint()
    c.save(); c.translate(W / 2, 1000)       # faint sun-ray wedges
    for i in range(12):
        a = i * math.pi / 6 + T * .03; c.move_to(0, 0); c.arc(0, 0, 1700, a, a + math.pi / 12); c.close_path(); c.set_source_rgba(1, 1, 1, .07); c.fill()
    c.restore()
    if T >= R5 and T < R6:
        t = T - R5; tt0 = t - 1.1
        text("BIGGER LOOP? HEAVIER BALL?", W / 2, 225, 66, NAVY); a = fade(t, 3.15, None)
        if a: label("SAME 1.25×. EVERY TIME.", W / 2, 320, 58, GRN, WHITE, a)
        else: text("ALL START AT 1.25× THE LOOP", W / 2, 320, 48, RED)
        for tr, S, col, s, kg in zip(MINI, SM, (RED, PUR, BLK), ("1 m LOOP", "10 m LOOP", "100 m LOOP"), ("1 GRAM", "1 KG", "1 TON")):
            rail(tr, 1.26, max(7, tr.R * .06)); x, y, v, N, m = at(S, tt0 if tt0 > 0 else 0)
            trail(S, tt0, tr.rb, col); ball(x, y, tr.rb, col)
            text(s, 45, tr.yb - 30, 34, NAVY, 1, 'l'); text(kg, 45, tr.yb + 12, 32, RED, 1, 'l')
        text("playback speed adjusted per loop · ideal track, no friction", W / 2, 1700, 30, NAVY, .7); fadeout(T); return
    k = 1 if T < R2 else 2 if T < Q else 0 if T < R3 else 3 if T < R4 else 4 if T < R5 else 6
    rail(MAIN, 1.52); hf = {1: .75, 2: 1., 3: 1.1, 4: 1.25, 6: 1.25}.get(k)
    cols = {1: RED, 2: PUR, 3: ORG, 4: GRN, 6: GRN}
    if k in (1, 2, 3, 4): hmark(hf, {1: "0.75×", 2: "1.00× = LOOP HEIGHT", 3: "1.10×", 4: "1.25×"}[k], cols[k], 1, True)
    if k == 0:
        for i, (h, col) in enumerate(((1.10, ORG), (1.25, GRN), (1.5, BLK))):
            a = fade(T, Q + .2 + .2 * i); hmark(h, f"{'ABC'[i]}  {h:.2f}×", col, a); x, y, *_ = MAIN.pos(MAIN.start(h)); ball(x, y, 28, col, a)
        countdown(T, Q + .95, 3, MAIN.cx, MAIN.yb - 220, 90, RED, NAVY)
    if k:
        S, t = sim_t(k, T); t = max(0, t); x, y, v, N, m = at(S, t)
        if k == 4 or k == 6: trail(S, t, 28, cols[k], 40)
        else: trail(S, t, 28, cols[k])
        if x < 1150: ball(x, y, 28, cols[k])
        if k == 3 and T < R3 + .5 or k == 3:
            for h, col in ((1.25, GRN), (1.5, BLK)): X, Y, *_ = MAIN.pos(MAIN.start(h)); ball(X, Y, 28, col)
        # force arrow (track pushing the ball) in the g-force round
        if k == 6 and 0 < x < 1060 and N > .15:
            ang = math.atan2(MAIN.yb - 220 - y, 690 - x) if abs(x - 690) < 260 and y < MAIN.yb - 1 or abs(x - 690) < 12 else -math.pi / 2
            L = 11 * N; c.set_source_rgb(*RED); c.set_line_width(13); x2, y2 = x + (34 + L) * math.cos(ang), y + (34 + L) * math.sin(ang); c.move_to(x + 30 * math.cos(ang), y + 30 * math.sin(ang)); c.line_to(x2, y2); c.stroke()
            c.move_to(x2 + 30 * math.cos(ang), y2 + 30 * math.sin(ang))
            for s in (-1, 1): c.line_to(x2 + 20 * math.cos(ang + s * math.pi / 2), y2 + 20 * math.sin(ang + s * math.pi / 2))
            c.fill()
    # texts
    if k in (1, 2):
        text("HOW HIGH MUST IT START", W / 2, 225, 72, NAVY); text("TO MAKE THE LOOP?", W / 2, 315, 80, RED)
    if k == 1: label("NOT EVEN CLOSE", W / 2, 450, 56, RED, WHITE, fade(T, R1 + 2.1, R2))
    if k == 2: label("SAME HEIGHT AS THE LOOP… EASY?", W / 2, 450, 48, WHITE, NAVY, fade(T, R2 + .05, R2 + 2.45)); label("NOPE! IT FALLS OFF", W / 2, 450, 60, PUR, WHITE, fade(T, R2 + 2.5, Q))
    if k == 0: text("LOWEST START THAT", W / 2, 225, 84, NAVY); text("MAKES IT? PICK ONE", W / 2, 320, 84, RED)
    if k == 3: text("A  ·  1.10×", W / 2, 240, 100, ORG, 1, out=NAVY); label("SO CLOSE… NO!", W / 2, 345, 58, RED, WHITE, fade(T, R3 + 1.95, R4))
    if k == 4:
        text("B  ·  1.25×", W / 2, 240, 100, GRN, 1); a = fade(T, R4 + .3 + TOPT + 1.75)
        label("IT MAKES IT!", W / 2, 350, 72, GRN, WHITE, a); text("with zero to spare at the top", W / 2, 455, 44, NAVY, a)
    if k == 6:
        text("AND WHAT WOULD YOU FEEL?", W / 2, 225, 70, NAVY, 1 - seg(T, 28.3, 28.5)); a = seg(T, 28.4, 28.6)
        text("6 G, THEN WEIGHTLESS", W / 2, 225, 82, RED, a); text("REAL COASTERS USE TEARDROP LOOPS", W / 2, 310, 50, NAVY, a); text("TO STAY WAY BELOW THAT", W / 2, 375, 50, NAVY, a)
        S, t = sim_t(6, T); x, y, v, N, m = at(S, max(0, t)); n = max(0, N) if t > 0 else 1.
        text(f"{n:.1f} G", 690, MAIN.yb - 195, 104, mix(BLUE, RED, (n - 1) / 4 if n > 1 else 0))
        c.set_source_rgba(*NAVY, .2); rr(560, MAIN.yb - 165, 260, 26, 13); c.fill(); c.set_source_rgb(*mix(BLUE, RED, min(1, n / 6))); rr(560, MAIN.yb - 165, max(26, 260 * min(1, n / 6)), 26, 13); c.fill()
    # bottom panel: start height + speed + verdict dots
    if k != 6:
        rr(110, 1520, W - 220, 130, 65); c.set_source_rgb(*NAVY); c.fill(); text("TRIES", 180, 1600, 42, CREAM, 1, 'l')
        for i, (tv, h, col) in enumerate(((R1 + 2.1, ".75×", RED), (R2 + 2.5, "1.0×", PUR), (R3 + 1.95, "1.1×", ORG), (R4 + 2.05 + TOPT, "1.25×", GRN))):
            X = 410 + i * 160; a = seg(T, tv, tv + .2); c.set_source_rgba(1, 1, 1, .18); c.arc(X, 1570, 34, 0, 7); c.fill(); text(h, X, 1634, 28, CREAM, 1)
            if a > 0:
                c.set_source_rgba(*(GRN if i == 3 else RED), a); c.arc(X, 1570, 34 * (1 + .4 * (1 - a)), 0, 7); c.fill(); c.set_source_rgba(1, 1, 1, a); c.set_line_width(8)
                if i == 3: c.move_to(X - 15, 1571); c.line_to(X - 4, 1583); c.line_to(X + 16, 1558); c.stroke()
                else:
                    for s in (-1, 1): c.move_to(X - 12, 1570 - 12 * s); c.line_to(X + 12, 1570 + 12 * s); c.stroke()
    else: text("G-FORCE = 1 + v² ÷ (g × R) at the bottom", W / 2, 1590, 40, NAVY, .85)
    text("ideal track · no friction", W / 2, 1700, 30, NAVY, .7); fadeout(T)
def fadeout(T): c.set_source_rgba(0, 0, 0, seg(T, 30.6, 31.2)); c.paint()
def audio(path):
    M = Mix(TEND); A = 110.; mx = [0, 2, 4, 5, 7, 9, 10]
    def nt(k): return A * 2 ** ((mx[k % 7] + 12 * (k // 7)) / 12)
    def ks(f, d, br=.5):
        n = int(SR / f); b = rg.uniform(-1, 1, n); N = int(d * SR); o = np.empty(N); cur = b - b.mean()
        for i in range(0, N, n):
            m = min(n, N - i); o[i:i + m] = cur[:m]; cur = .996 * (br * cur + (1 - br) * np.roll(cur, 1))
        return o * np.minimum(1, (d - tt(d)[:N]) / .03)
    def twang(f, d): s = ks(f, d, .7); t = tt(d)[:len(s)]; return np.tanh(2 * s) * (1 + .5 * np.sin(2 * np.pi * 7.5 * t)) * .6      # surf guitar w/ tremolo
    def kick(): t = tt(.3); return np.sin(2 * np.pi * (50 * t + 5 * (1 - np.exp(-t * 30)))) * np.exp(-t * 13)
    def snare(): t = tt(.2); return bp(rg.normal(0, 1, len(t)), 900, 7000) * np.exp(-t * 24) + .4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    def hat(): t = tt(.05); return bp(rg.normal(0, 1, len(t)), 6000, 11000) * np.exp(-t * 80)
    def bonk(v): t = tt(.35); f = 210; return (np.sin(2 * np.pi * (f * t + 2 * (1 - np.exp(-t * 40)))) + .5 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 20)) * np.exp(-t * 13) * min(1, v / 500)
    def womp(): t = tt(.8); f = np.where(t < .28, 233, 175) * (1 - .08 * t); return np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * .5 * np.exp(-t * 2.5) * np.minimum(1, t / .02)
    e = 60 / 168 / 2 * 2 / 2; riff = [0, 0, 2, 4, 5, 4, 2, 0, 0, 0, 2, 4, 6, 5, 4, 2]; i = 0; t = 0.
    while t < 30.2:
        quiet = Q + .9 <= t < R3; bar = (i // 16) % 4; tr = (0, 0, 3, 4)[bar]
        if not quiet:
            s = i % 16
            if s % 2 == 0 or s in (3, 11): M.add(twang(nt(riff[s] + tr + (7 if t > R5 else 0)), .24), t, .20, -.25)
            if s % 4 == 0: M.add(ks(nt(tr) / 2, .4, .5), t, .5); 
            if s in (0, 6, 8): M.add(kick(), t, .8)
            if s in (4, 12): M.add(snare(), t, .32, .1)
            if s % 2 == 0: M.add(hat(), t, .12, .4)
        i += 1; t += e
    # rolling noise + whirring pitch that follow the ball's speed
    def roll(fn, a, b, g, pan=0):
        n = int((b - a) * 100); v = np.array([fn(a + j / 100) for j in range(n)]); V = np.interp(np.arange(n * SR // 100) * 100 / SR, np.arange(n), v); nz = bp(rg.normal(0, 1, len(V)), 250, 1800)
        M.add(nz * (V / 1300) ** 1.3 * 1.1 * g + .22 * g * np.sin(2 * np.pi * np.cumsum(90 + V * .42) / SR) * (V / 1300), a, 1., pan)
    def sp(k):
        def f(T): S, t = sim_t(k, T); s = at(S, t); return s[2] * (1 if t > 0 and s[0] < 1150 and (s[4] == 0) else .0)
        return f
    for k, a, b in ((1, R1, R2), (2, R2 + .5, Q), (3, R3, R4), (4, R4 + .3, R5), (6, R6 + .3, 30.4)): roll(sp(k), a, b, .8)
    for j, S in enumerate(SM): roll(lambda T, S=S: at(S, T - R5 - 1.1)[2] * (at(S, T - R5 - 1.1)[0] < 1100), R5 + 1.1, R6, .55, -.5 + .5 * j)
    def inv(k, ts, a, b):
        for T in np.arange(a, b, .005):
            if sim_t(k, T)[1] >= ts: return T
    for k, E, a, b, tw in ((1, E75, R1, R2, R1 + 2.1), (2, E100, R2 + .5, Q, R2 + 2.5), (3, E110, R3, R4, R3 + 1.95)):
        for ev in E[:9]:
            T = inv(k, ev[0], a, b)
            if T and ev[1] == 'hit': M.add(bonk(ev[4]), T, 1., .3)
        M.add(womp(), tw, .5)
    for j in range(3): M.add(snare(), Q + .95 + j, .5); M.add(kick(), Q + .95 + j, 1.); M.add(twang(nt(7 + j * 2), .5), Q + .95 + j, .35)
    for j in range(24): M.add(snare(), Q + .95 + 2 + j / 24, .06 + .3 * j / 24)
    tw = R4 + 2.05 + TOPT
    for t0 in (tw, R5 + 3.15):
        for j, k in enumerate((7, 9, 11, 14, 16, 18)): M.add(twang(nt(k), 1.2), t0 + .06 * j, .3, -.5 + .2 * j)
        M.add(kick(), t0, 1.3); x = tt(1.4); M.add(bp(rg.normal(0, 1, len(x)), 4000, 11000) * np.exp(-x * 3), t0, .35)
    for j, k in enumerate((14, 13, 11, 9, 7, 4, 2, 0)): M.add(twang(nt(k), .3 if j < 7 else 1.6), 28.4 + .12 * j, .35)
    M.save(path)
def main():
    if sys.argv[1] == 'keys':
        od = sys.argv[2]; os.makedirs(od, exist_ok=True)
        for ts in sys.argv[3:]: frame(float(ts)); surf.write_to_png(f"{od}/k_{float(ts):05.2f}.png")
        return
    out = sys.argv[2]; wav = out + '.wav'; audio(wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(int(TEND * FPS)): frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait(); os.remove(wav)
if __name__ == '__main__': main()

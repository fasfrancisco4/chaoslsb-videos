"""Doubling microbes in a jar: full at minute 60 -> when is it half full?
usage: render.py keys OUTDIR t1 t2 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"
KEYS = [(0.0, 0), (0.6, 0), (8.6, 10), (14.6, 50), (19.6, 55), (26.0, 60), (27.6, 60), (29.6, 62), (40, 62)]
def minute(T):
    for (t0, m0), (t1, m1) in zip(KEYS, KEYS[1:]):
        if T <= t1:
            u = (T - t0) / (t1 - t0) if t1 > t0 else 1
            if (t0, m0) == (8.6, 10): u = u ** 0.8
            return m0 + (m1 - m0) * u
    return 62
Q0, Q1 = 15.0, 25.7
T59, T60 = 24.72, 26.0
O0 = 26.8
TEND = 32.4
NF = int(round(TEND * FPS))
# palette: dark slate lab with chartreuse culture, tangerine accents
BG0, BG1 = (0.10, 0.12, 0.14), (0.05, 0.06, 0.08)
WHITE = (0.96, 0.97, 0.95); LIME = (0.72, 0.96, 0.28); ORANGE = (1.0, 0.55, 0.20); SKY = (0.55, 0.80, 1.0); GOLD = (1.0, 0.84, 0.30)
DARK = (0.07, 0.08, 0.10)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def fade(T, a, b, d=0.35): return ease((T - a) / d) * (1 - ease((T - b) / d)) if b else ease((T - a) / d)
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)

def text(s, x, y, size, rgb, a=1, weight=1, anchor='c', maxw=W - 90):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.55 * a); c.set_line_width(size * 0.14); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
def rrect(x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def pill(cx, cy, w, h, rgb, a):
    if a <= 0.01: return
    rrect(cx - w / 2, cy - h / 2, w, h, h / 2); c.set_source_rgba(*rgb, a); c.fill()

def background():
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(1, *BG1); c.set_source(g); c.paint()
    c.set_line_width(1)
    for x in range(0, W, 60):
        c.move_to(x + .5, 0); c.line_to(x + .5, H)
    for y in range(0, H, 60):
        c.move_to(0, y + .5); c.line_to(W, y + .5)
    c.set_source_rgba(1, 1, 1, 0.035); c.stroke()

BUB = np.random.default_rng(4).uniform(0, 1, (260, 3))
def jar(cx, top, w, h, frac, T, a=1, glow=0):
    if a <= 0.01: return
    s = w / 560
    x0 = cx - w / 2
    # lid
    rrect(cx - w * 0.36, top - 46 * s, w * 0.72, 50 * s, 10 * s); c.set_source_rgba(0.55, 0.60, 0.66, a); c.fill()
    for k in range(6):
        c.rectangle(cx - w * 0.33 + k * w * 0.12, top - 40 * s, 4 * s, 38 * s); c.set_source_rgba(0.40, 0.44, 0.50, a); c.fill()
    # body
    rrect(x0, top, w, h, 60 * s); c.set_source_rgba(1, 1, 1, 0.05 * a); c.fill_preserve()
    fh = h * min(frac, 1)
    if fh > 0.6:
        c.save(); rrect(x0, top, w, h, 60 * s); c.clip()
        ytop = top + h - fh
        c.move_to(x0, top + h)
        for i in range(41):
            xx = x0 + w * i / 40
            c.line_to(xx, ytop + (5 * s * math.sin(xx / 40 + T * 3) if fh > 12 else 0))
        c.line_to(x0 + w, top + h); c.close_path()
        g = cairo.LinearGradient(0, ytop, 0, top + h); g.add_color_stop_rgba(0, *LIME, a); g.add_color_stop_rgba(1, 0.30, 0.62, 0.12, a)
        c.set_source(g); c.fill()
        for bx, by, br in BUB:
            yy = top + h - by * fh
            if yy < ytop + 8 * s: continue
            c.arc(x0 + 20 * s + bx * (w - 40 * s), yy, (3 + 9 * br) * s, 0, 6.3); c.set_source_rgba(0.9, 1, 0.6, 0.35 * a); c.fill()
        c.restore()
    if glow > 0:
        rrect(x0 - 10, top - 10, w + 20, h + 20, 70 * s); c.set_source_rgba(*LIME, 0.5 * glow * a); c.set_line_width(14); c.stroke()
    rrect(x0, top, w, h, 60 * s); c.set_source_rgba(*WHITE, 0.75 * a); c.set_line_width(6 * s); c.stroke()
    # glass highlight
    rrect(x0 + 30 * s, top + 60 * s, 22 * s, h * 0.55, 11 * s); c.set_source_rgba(1, 1, 1, 0.12 * a); c.fill()

def sunflower(N, R):
    k = np.arange(N); r = R * np.sqrt((k + 0.5) / N); th = k * 2.399963
    return np.stack([r * np.cos(th), r * np.sin(th)], 1)
MX, MY, MR = 540, 1000, 300
def magnifier(T, a):
    if a <= 0.01: return
    m = minute(T); mi = int(min(m, 10)); ph = m - mi if m < 10 else 0
    c.save(); c.arc(MX, MY, MR, 0, 6.3); c.set_source_rgba(0.12, 0.16, 0.14, 0.96 * a); c.fill_preserve(); c.clip()
    N = 2 ** mi; Rin = MR * 0.82
    new = sunflower(N, Rin); rn = Rin / math.sqrt(N) * 0.86
    u = ease(ph / 0.45) if ph > 0 and mi < 10 else 0
    if u > 0:
        new2 = sunflower(2 * N, Rin); r2 = Rin / math.sqrt(2 * N) * 0.86
        P = np.repeat(new, 2, 0) * (1 - u) + new2 * u
        off = np.tile([[-1, 0], [1, 0]], (N, 1)) * rn * 0.5 * math.sin(u * math.pi)
        P = P + off; r = rn * (1 - u) * 0.75 + r2 * u if u < 1 else r2
    else:
        P, r = new, rn
    for x, y in P:
        c.arc(MX + x, MY + y, r, 0, 6.3)
    c.set_source_rgba(*LIME, a); c.fill()
    for x, y in P:
        c.arc(MX + x - r * 0.3, MY + y - r * 0.3, r * 0.3, 0, 6.3)
    c.set_source_rgba(1, 1, 0.8, 0.45 * a); c.fill()
    c.restore()
    c.arc(MX, MY, MR, 0, 6.3); c.set_source_rgba(0.85, 0.88, 0.9, a); c.set_line_width(16); c.stroke()
    c.save(); c.translate(MX, MY); c.rotate(0.8); rrect(MR + 8, -22, 170, 44, 18); c.set_source_rgba(0.55, 0.40, 0.30, a); c.fill(); c.restore()
    text("ZOOM ×1,000,000", MX, MY - MR - 30, 40, SKY, a, 1)
    n = 2 ** mi
    text(f"{n:,} MICROBE" + ("" if n == 1 else "S"), MX, MY + MR + 80, 58, LIME, a, 1)

def fracstr(m):
    f = 2.0 ** (m - 60)
    if m >= 60.0: return "FULL: 100%" if m < 60.5 else f"FULL: {int(round(f))} JARS"
    if f >= 0.01: return f"FULL: {100 * f:.1f}%"
    return f"FULL: 1/{int(round(2 ** (60 - m))):,} of the jar"

def frame(T):
    background()
    m = minute(T); mi = int(math.floor(m + 1e-6))
    ph = m - mi
    frac = 2.0 ** (mi - 1 + ease(ph / 0.35) - 60) if m > 10 else 0
    # ---- jar(s) ----
    o = ease((T - O0) / 0.7)
    big = (540, 560, 560, 940); small = (172, 760, 200, 336)
    cx, top, w, h = [b + (s - b) * o for b, s in zip(big, small)]
    glow = math.exp(-(T - T60) * 2.5) if T >= T60 else 0
    jar(cx, top, w, h, min(frac, 1), T, 1, glow)
    if T >= O0:
        for k in range(1, 4):
            ja = fade(T, O0 + 0.3 + 0.12 * k, None)
            jar(172 + 245.3 * k, 760, 200, 336, max(0, min(frac - k, 1)), T + k, ja,
                math.exp(-(T - (27.6 + (0.9 if k == 1 else 1.95))) * 3) if T > 27.6 + (0.9 if k == 1 else 1.95) else 0)
    # ---- magnifier act 1 ----
    ma = fade(T, -1, 9.6, 0.5)
    magnifier(T, ma)
    if 8.9 < T < 10.4:
        text("STILL INVISIBLE", 540, 1470, 52, WHITE, fade(T, 8.9, 10.1), 1)
    if 10.6 < T < 15.0:
        a = fade(T, 10.6, 14.6)
        text("THE JAR LOOKS EMPTY…", 540, 1000, 56, WHITE, a, 1)
        text("for 50 minutes", 540, 1066, 42, SKY, a, 0)
    # ---- top text ----
    ta = 1 - ease((T - O0) / 0.4)
    text("1 MICROBE · DOUBLES EVERY MINUTE", 540, 140, 56, WHITE, ta, 1)
    if T < Q0 - 0.1 or T >= Q1:
        pa = ta * (fade(T, -1, Q0 - 0.4, 0.3) if T < Q0 else fade(T, Q1, None, 0.3))
        pill(540, 245, 860, 92, LIME, 0.95 * pa)
        text("THE JAR IS FULL AT MINUTE 60", 540, 268, 50, DARK, pa, 1)
    qa = fade(T, Q0, Q1, 0.3)
    if qa > 0.01:
        pill(540, 250, 900, 100, ORANGE, 0.97 * qa)
        text("WHEN WAS IT HALF FULL?", 540, 274, 58, DARK, qa, 1)
        for k, (lab, x) in enumerate([("A · MIN 30", 210), ("B · MIN 45", 540), ("C · MIN 59", 870)]):
            b = qa * fade(T, Q0 + 0.25 + 0.15 * k, None, 0.2)
            pill(x, 380, 300, 76, (0.2, 0.23, 0.27), 0.95 * b)
            text(lab, x, 398, 40, WHITE, b, 1)
        cd = 3 - int((T - (Q0 + 1.2)) / 1.0)
        if 1 <= cd <= 3 and T > Q0 + 1.2:
            text(f"GUESS NOW… {cd}", 540, 478, 40, ORANGE, qa, 1)
    if T >= T59 - 0.05 and T < O0 + 0.2:
        # highlight C and reveal
        a = fade(T, T59, O0 - 0.1, 0.15)
        if T < Q1: pill(870, 380, 300, 76, GOLD, a * qa); text("C · MIN 59", 870, 398, 40, DARK, a * qa, 1)
        s = 1 + 0.25 * math.exp(-(T - T59) * 6)
        pill(540, 1000, 760, 150, GOLD, 0.95 * a)
        text("HALF FULL AT 59!" if T < T60 else "FULL AT 60!", 540, 1028, 66 * s, DARK, a, 1)
        text("…just 1 minute before full" if T < T60 else "", 540, 1130, 44, WHITE, a, 0)
    if 19.6 <= T < T59 - 0.05:
        a = fade(T, 19.7, T59 - 0.2, 0.2)
        text("MINUTE 55: 97% EMPTY", 540, 1000, 54, WHITE, a * (1 - ease((T - 22.2) / 0.3)), 1)
    # ---- outro ----
    if T >= O0:
        a = fade(T, O0 + 0.2, None)
        text("THEY FIND 3 MORE JARS…", 540, 260, 64, WHITE, a, 1)
        text("how much time does that buy?", 540, 340, 44, SKY, a * fade(T, O0 + 0.5, None), 0)
        b = fade(T, 29.75, None, 0.25); s = 1 + 0.2 * math.exp(-(T - 29.75) * 6) if T > 29.75 else 1
        pill(540, 1300, 820, 130, GOLD, 0.95 * b)
        text("JUST 2 MINUTES!", 540, 1325, 70 * s, DARK, b, 1)
        text("DOUBLING: NOTHING… NOTHING… EVERYTHING", 540, 1460, 40, LIME, fade(T, 30.4, None), 1)
    # ---- bottom counter ----
    c.set_source_rgba(0, 0, 0, 0.35); rrect(90, 1620, 900, 200, 30); c.fill()
    text(f"MINUTE {mi}", 540, 1712, 84, WHITE, 1, 1)
    text(fracstr(float(mi)), 540, 1782, 46, LIME if 2.0 ** (mi - 60) >= 0.01 else SKY, 1, 1)
    fb = ease((T - (TEND - 0.8)) / 0.8)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()

# ---------------- audio: whole-tone bubble bloops, woodblock ticks, E major resolve ----------------
SR = 48000
def audio(path):
    N = int(TEND * SR); L = np.zeros(N); R_ = np.zeros(N)
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR)
        if i >= N: return
        sig = sig[:N - i]
        L[i:i + len(sig)] += sig * g * (1 - pan) / 1.4; R_[i:i + len(sig)] += sig * g * (1 + pan) / 1.4
    def tt(d): return np.arange(int(d * SR)) / SR
    def bloop(f, d=0.22):
        t = tt(d); fr = f * (1 + 1.2 * t / d)
        return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.sin(np.pi * t / d) ** 2
    def wood(f=900):
        t = tt(0.07); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.3 * t)) * np.exp(-t * 70)
    def bell(f, d=2.5):
        t = tt(d); return (np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * f * 3.5 * t) * np.exp(-t * 4)) * np.exp(-t * 2.2)) * np.minimum(t / 0.003, 1)
    # minute crossings
    prev = 0; ts = np.arange(0, 31, 1 / 240)
    cross = []
    for t in ts:
        mm = int(math.floor(minute(t) + 1e-6))
        if mm > prev:
            for k in range(prev + 1, mm + 1): cross.append((t, k))
            prev = mm
    for t, k in cross:
        add(wood(820 if k % 2 else 1040), t, pan=0.3 if k % 2 else -0.3, g=0.35 if k <= 50 else 0.5)
        if k <= 10:
            f = 196 * 2 ** ((2 * k) / 12)
            add(bloop(f), t + 0.02, pan=np.sin(k), g=0.55)
            for j in range(min(2 ** (k - 1), 6) - 1):
                add(bloop(f * 1.5), t + 0.05 + 0.03 * j, pan=np.cos(k + j), g=0.12)
        elif k <= 50:
            add(bloop(400 + 9 * k, 0.09), t, pan=np.sin(k * 1.7) * 0.6, g=0.15)
        elif k < 60:
            f = 98 * 2 ** ((2 * (k - 50)) / 12)
            add(bloop(f, 0.5), t, g=0.6 + 0.05 * (k - 50))
    # tension pulse during the question
    t = Q0
    while t < T59 - 0.1:
        x = tt(0.35); add(np.sin(2 * np.pi * 55 * x) * np.exp(-x * 9) + 0.3 * np.sin(2 * np.pi * 110 * x) * np.exp(-x * 14), t, g=0.6)
        t += 0.62 - 0.25 * (t - Q0) / (T59 - Q0)
    x = tt(T59 - Q0); u = x / x[-1]
    add(sum(np.sin(2 * np.pi * f * (1 + 0.3 * u ** 2) * x) for f in (82.4, 123.5, 164.8)) * u ** 2 * 0.06, Q0)
    # reveal at 59: bell chord ; full at 60: boom + E major
    for k, f in enumerate([330, 415, 494, 659]): add(bell(f), T59 + 0.03 * k, g=0.32)
    x = tt(0.8); add(np.sin(2 * np.pi * (40 + 50 * np.exp(-x * 18)) * x) * np.exp(-x * 5), T60, g=1.0)
    add(np.random.default_rng(1).normal(0, 1, len(tt(0.6))) * np.exp(-tt(0.6) * 7) * 0.15, T60)
    for k, f in enumerate([164.8, 247, 330, 415, 494, 659]): add(bell(f, 3.0), T60 + 0.02 * k, g=0.3)
    # outro: two glugs (61, 62), final pad
    for t, k in cross:
        if k > 60:
            for j in range(3): add(bloop(130 + 40 * j + 30 * (k - 60), 0.16), t + 0.08 * j, pan=-0.3 + 0.3 * j, g=0.5)
    for k, f in enumerate([494, 622, 740, 988]): add(bell(f, 2.2), 29.75 + 0.04 * k, g=0.3)
    x = tt(3.0); add(sum(np.sin(2 * np.pi * f * x) for f in (164.8, 247, 311, 415)) * np.minimum(x / 0.4, 1) * np.exp(-x * 0.8) * 0.08, 30.0)
    S = np.stack([L, R_], 1); S /= np.abs(S).max() + 1e-9
    S = np.tanh(S * 1.4) / np.tanh(1.4) * 0.9
    fo = int(0.8 * SR); S[-fo:] *= np.linspace(1, 0, fo)[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'keys':
        od = sys.argv[2]; os.makedirs(od, exist_ok=True)
        for ts in sys.argv[3:]:
            T = float(ts); frame(T); surf.write_to_png(f"{od}/k_{T:05.1f}.png")
    else:
        out = sys.argv[2]; wav = out + '.wav'; audio(wav)
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                              '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        for f in range(NF):
            frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
        p.stdin.close(); p.wait(); os.remove(wav)
        print('TEND', TEND)

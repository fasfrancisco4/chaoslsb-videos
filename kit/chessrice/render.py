"""Rice on the chessboard Short: 1 grain, doubled on every square, 64 squares.
usage: render.py keys OUTDIR t1 t2 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"
# ---- timeline: square n (1..64) lands at LAND[n-1]
d = np.concatenate([np.linspace(0.85, 0.5, 6), np.linspace(0.42, 0.16, 26), np.full(17, 0.17)])  # squares 1..49
L49 = 0.6 + np.cumsum(d)
Q0 = L49[-1] + 0.5            # question
Q1 = Q0 + 3.6                 # countdown ends
d2 = np.linspace(0.16, 0.30, 14)   # squares 50..63
L63 = Q1 + 0.2 + np.cumsum(d2)
T64 = L63[-1] + 0.9           # big last square
LAND = np.concatenate([L49, L63, [T64]])
REV = T64 + 0.5               # reveal of last square
TOT = REV + 3.6               # total reveal
TEND = TOT + 5.0
NF = int(round(TEND * FPS))

BG0, BG1 = (0.05, 0.13, 0.11), (0.03, 0.07, 0.08)
IVORY = (0.93, 0.88, 0.76); WAL = (0.42, 0.27, 0.18); RICE = (1, 0.98, 0.92)
GOLD = (1, 0.80, 0.32); CORAL = (1, 0.45, 0.42); MINT = (0.45, 0.95, 0.75); CREAM = (1, 0.95, 0.86)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def fade(T, a, b=None, d=0.35): return ease((T - a) / d) * (1 - ease((T - b) / d)) if b else ease((T - a) / d)

BX, BY, SQ = 80, 560, 115
def sqpos(n):  # n 1..64, snake from bottom-left like a chess notation a1..
    r = (n - 1) // 8; k = (n - 1) % 8
    if r % 2: k = 7 - k
    return BX + k * SQ, BY + (7 - r) * SQ

def heat(n):
    u = (n - 1) / 63
    stops = [(0, RICE), (0.35, GOLD), (0.7, CORAL), (1.0, (0.85, 0.35, 1.0))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if u <= b:
            v = (u - a) / (b - a); return tuple(ca[i] + (cb[i] - ca[i]) * v for i in range(3))
    return stops[-1][1]

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)

def text(s, x, y, size, rgb, a=1, weight=1, anchor='c', maxw=W - 90):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.6 * a); c.set_line_width(size * 0.14); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()

def rrect(x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def pill(cx, cy, w, h, rgb, a):
    rrect(cx - w / 2, cy - h / 2, w, h, h / 2); c.set_source_rgba(*rgb, a); c.fill()

GR = np.random.default_rng(4)
GRAIN = [(GR.uniform(10, SQ - 10, 2048), GR.uniform(10, SQ - 10, 2048), GR.uniform(0, math.pi, 2048))]
def grain(x, y, ang, s, a=1):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s * 0.45); c.new_sub_path(); c.arc(0, 0, 1, 0, 6.3); c.close_path(); c.restore()

def fmt(n): return f"{n:,}"
COMP = {8: "A PINCH", 14: "A BOWL", 20: "A SACK", 27: "A CAR'S WEIGHT", 33: "A BLUE WHALE", 40: "A CARGO SHIP", 47: "A SMALL COUNTRY'S HARVEST"}

def board(T, glow64=0):
    # frame
    rrect(BX - 22, BY - 22, 8 * SQ + 44, 8 * SQ + 44, 18); c.set_source_rgb(0.24, 0.14, 0.09); c.fill()
    for n in range(1, 65):
        x, y = sqpos(n); r = (n - 1) // 8; k = round((x - BX) / SQ)
        c.rectangle(x, y, SQ, SQ); c.set_source_rgb(*(IVORY if (r + k) % 2 else WAL)); c.fill()
    gx, gy, ga = GRAIN[0]
    for n in range(1, 65):
        if T < LAND[n - 1] - 0.0: continue
        x, y = sqpos(n); age = T - LAND[n - 1]; cnt = 2 ** (n - 1)
        if cnt <= 512:
            m = cnt; s = 4.5 if n < 6 else (3.6 if n < 8 else 2.6)
            for i in range(m):
                grain(x + gx[i], y + gy[i], ga[i], s)
            c.set_source_rgb(*RICE); c.fill()
        else:
            col = heat(n); a = min(1, 0.55 + 0.45 * (n - 10) / 20)
            rrect(x + 5, y + 5, SQ - 10, SQ - 10, 10); c.set_source_rgba(*col, a); c.fill()
            # mound highlight
            g = cairo.RadialGradient(x + SQ * .45, y + SQ * .4, 4, x + SQ / 2, y + SQ / 2, SQ * .6)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.55); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            rrect(x + 5, y + 5, SQ - 10, SQ - 10, 10); c.set_source(g); c.fill()
        pop = math.exp(-age * 7)
        if pop > 0.02:
            c.rectangle(x + 2, y + 2, SQ - 4, SQ - 4); c.set_source_rgba(*GOLD, 0.9 * pop); c.set_line_width(5); c.stroke()
    # square numbers small
    for n in (1, 64):
        x, y = sqpos(n); text(str(n), x + 14, y + 26, 20, (0.2, 0.15, 0.1) if n == 1 else CREAM, 0.7, 1, 'l')
    if glow64 > 0:
        x, y = sqpos(64)
        for k in range(6):
            c.rectangle(x - k * 6, y - k * 6, SQ + k * 12, SQ + k * 12); c.set_source_rgba(0.85, 0.35, 1, 0.12 * glow64); c.set_line_width(6); c.stroke()

def falling(T):
    # stream of grains from the top into the square currently filling
    n = int(np.searchsorted(LAND, T)) + 1
    if n > 64 or T > T64: return
    t0 = LAND[n - 2] if n > 1 else 0.0; t1 = LAND[n - 1]
    x, y = sqpos(n); cx = x + SQ / 2
    k = min(2 ** (n - 1), 40); r = np.random.default_rng(n)
    for i in range(k):
        ph = (i / k) * 0.8
        u = (T - t0) / max(t1 - t0, 1e-3) - ph * (1 - 1 / (k + 1))
        if 0 <= u <= 1:
            yy = 380 + (y + SQ / 2 - 380) * u * u; xx = cx + r.uniform(-14, 14) * u
            grain(xx, yy, r.uniform(0, 3), 4.2); c.set_source_rgba(*RICE, 0.95); c.fill()

def current(T):
    return int(np.searchsorted(LAND, T, side='right'))

def frame(T):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(1, *BG1); c.set_source(g); c.paint()
    n = current(T)
    shake = 0
    if REV - 0.6 < T < REV + 0.4: shake = 8 * math.exp(-(T - (T64)) * 4) * math.sin(T * 70)
    c.save(); c.translate(shake, 0)
    board(T, glow64=fade(T, T64, TOT + 0.2, 0.3))
    falling(T)
    c.restore()
    # header
    a = 1 - fade(T, Q0 - 0.3, None, 0.3)
    text("1 GRAIN OF RICE", W / 2, 170, 84, CREAM, a, 1)
    text("DOUBLE IT ON EVERY SQUARE", W / 2, 260, 54, GOLD, a, 1)
    text("1 → 2 → 4 → 8 → …", W / 2, 340, 46, MINT, a * fade(T, 1.2), 1)
    # comparisons
    ks = list(COMP)
    for j, sq in enumerate(ks):
        lab = COMP[sq]; tl = LAND[sq - 1]; te = min(tl + 1.5, LAND[ks[j + 1] - 1] - 0.15) if j + 1 < len(ks) else tl + 1.5
        aa = fade(T, tl, te, 0.15)
        if aa > 0.01 and T < Q0:
            x, y = sqpos(sq); yy = max(y - 40, 420)
            pill(W / 2, 445, 820, 92, (0.08, 0.06, 0.05), 0.85 * aa)
            text(f"SQUARE {sq} = {lab}", W / 2, 465, 50, GOLD, aa, 1)
    # question
    qa = fade(T, Q0, Q1 + 0.1, 0.3)
    if qa > 0.01:
        c.set_source_rgba(0, 0, 0, 0.78 * qa); c.rectangle(0, 0, W, H); c.fill()
        text("ONLY 15 SQUARES LEFT…", W / 2, 640, 62, CREAM, qa, 1)
        text("HOW MUCH RICE", W / 2, 760, 92, GOLD, qa, 1)
        text("ON THE LAST SQUARE?", W / 2, 865, 92, GOLD, qa, 1)
        opts = ["A  ·  A MOUNTAIN", "B  ·  A YEAR OF WORLD HARVEST", "C  ·  MORE THAN 250 YEARS OF IT"]
        for i, o in enumerate(opts):
            ai = qa * fade(T, Q0 + 0.3 + 0.25 * i)
            pill(W / 2, 1010 + i * 130, 900, 100, (1, 1, 1), 0.12 * ai)
            text(o, W / 2, 1030 + i * 130, 46, CREAM, ai, 1)
        cd = 3 - int((T - Q0 - 0.5) / 1.0) if T > Q0 + 0.5 else 3
        if 1 <= cd <= 3: text(str(cd), W / 2, 1490, 120, MINT, qa, 1)
    # last square reveal
    ra = fade(T, REV, TOT - 0.1, 0.3)
    if ra > 0.01:
        pill(W / 2, 360, 1000, 330, (0.06, 0.03, 0.08), 0.88 * ra)
        text("SQUARE 64 ALONE:", W / 2, 265, 54, CREAM, ra, 1)
        text("9,223,372,036,854,775,808", W / 2, 355, 76, (0.95, 0.6, 1), ra, 1)
        text("GRAINS ≈ 230 BILLION TONNES", W / 2, 425, 50, GOLD, ra, 1)
        text("≈ 290 YEARS OF WORLD RICE HARVEST", W / 2, 490, 44, MINT, ra * fade(T, REV + 1.0), 1)
    # final total
    fa = fade(T, TOT, None, 0.4)
    if fa > 0.01:
        c.set_source_rgba(0, 0, 0, 0.72 * fa); c.rectangle(0, 0, W, H); c.fill()
        text("ALL 64 SQUARES", W / 2, 640, 70, CREAM, fa, 1)
        text("18,446,744,073,709,551,615", W / 2, 760, 80, GOLD, fa, 1)
        text("GRAINS", W / 2, 840, 56, GOLD, fa, 1)
        text("≈ 580 YEARS OF THE WORLD'S RICE", W / 2, 960, 52, MINT, fa * fade(T, TOT + 0.9), 1)
        text("AND IT STARTED WITH 1 GRAIN.", W / 2, 1110, 58, CREAM, fa * fade(T, TOT + 1.9), 1)
        x, y = W / 2, 1230
        grain(x, y, 0.4, 16); c.set_source_rgba(*RICE, fa * fade(T, TOT + 1.9)); c.fill()
        text("(1 grain ≈ 25 mg · world harvest ≈ 800 Mt/yr)", W / 2, 1720, 30, (0.7, 0.75, 0.7), fa * fade(T, TOT + 2.4), 0)
    # bottom counter
    if T < TOT:
        n = max(n, 0)
        cnt = 2 ** (n - 1) if n >= 1 else 0
        tot = 2 ** n - 1
        pill(W / 2, 1620, 960, 210, (0, 0, 0), 0.45)
        text(f"SQUARE  {n}/64", W / 2, 1580, 58, CREAM, 1, 1)
        text(f"ON IT: {fmt(cnt)}", W / 2, 1660, 46 if cnt < 10**15 else 40, GOLD, 1, 1)
        text(f"TOTAL: {fmt(tot)} GRAINS", W / 2, 1715, 32, MINT, 0.9, 0)
    fb = ease((T - (TEND - 0.8)) / 0.8)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()

# ---------------- audio ----------------
SR = 48000
def audio(path):
    N = int(TEND * SR); L = np.zeros(N); R_ = np.zeros(N)
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR); sig = sig[:max(0, N - i)]
        L[i:i + len(sig)] += sig * g * (1 - pan) / 1.4; R_[i:i + len(sig)] += sig * g * (1 + pan) / 1.4
    def bowl(f, dur=2.0):  # singing-bowl-ish strike: inharmonic partials, slow decay
        t = np.arange(int(dur * SR)) / SR
        s = (np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) + 0.5 * np.sin(2 * np.pi * f * 2.71 * t + 0.3) * np.exp(-t * 4)
             + 0.25 * np.sin(2 * np.pi * f * 5.15 * t) * np.exp(-t * 7)) * (1 + 0.08 * np.sin(2 * np.pi * 4.5 * t))
        return s * np.minimum(t / 0.004, 1)
    rng = np.random.default_rng(9)
    def tick(n=1):
        t = np.arange(int(0.025 * SR)) / SR
        return rng.normal(0, 1, len(t)) * np.exp(-t * 260) * 0.6
    # hirajoshi-ish scale on A
    sc = [0, 2, 3, 7, 8]
    for n in range(1, 65):
        tl = LAND[n - 1]; deg = (n - 1) % 5; octv = min((n - 1) // 10, 3)
        f = 220 * 2 ** ((sc[deg] + 12 * octv) / 12) * (1 if n < 64 else 0.5)
        add(bowl(f, 1.6 if n < 64 else 4.0), tl, pan=((sqpos(n)[0] - BX) / (8 * SQ) - 0.5) * 1.2, g=0.32 if n < 64 else 0.8)
        for k in range(min(2 ** (n - 1), 16)):  # grains landing
            add(tick(), tl - 0.12 + 0.12 * k / 16 + rng.uniform(0, 0.01), pan=rng.uniform(-.5, .5), g=0.25)
    # pouring hiss grows with log of count
    t = np.arange(N) / SR; hiss = rng.normal(0, 1, N)
    k = np.ones(40) / 40; hiss = np.convolve(hiss, k, 'same') * 4
    lvl = np.zeros(N)
    for n in range(8, 65):
        a = int(LAND[n - 2] * SR); b = int(LAND[n - 1] * SR); lvl[a:b] = min(1, (n - 7) / 50)
    lvl[int(Q0 * SR):int(Q1 * SR)] = 0.05; lvl[int((T64 + 0.6) * SR):] = 0
    lvl = np.convolve(lvl, np.ones(4800) / 4800, 'same')
    L += hiss * lvl * 0.10; R_ += np.roll(hiss, 900) * lvl * 0.10
    # question: soft heartbeat-like low pulses
    for i in range(4):
        tt = np.arange(int(0.3 * SR)) / SR
        add(np.sin(2 * np.pi * (60 + 30 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 10), Q0 + 0.5 + i, g=0.7)
        add(bowl(880 * 2 ** (-i / 12), 0.5) * 0.3, Q0 + 0.5 + i)
    # riser into 64
    tt = np.arange(int((T64 - Q1) * SR)) / SR; u = tt / tt[-1]
    add(np.sin(2 * np.pi * (110 + 330 * u ** 2) * tt) * u ** 2 * 0.25, Q1)
    tt = np.arange(int(1.2 * SR)) / SR
    add(np.sin(2 * np.pi * (40 + 50 * np.exp(-tt * 15)) * tt) * np.exp(-tt * 4), T64, g=1.0)
    for j, f in enumerate([220, 261.6, 329.6, 440, 523.3]):
        add(bowl(f, 3.5), REV + 0.05 * j, g=0.35)
    for j, f in enumerate([220, 277.2, 329.6, 415.3, 440, 554.4]):
        add(bowl(f, 4.5), TOT + 0.06 * j, g=0.33)
    add(bowl(880, 2.5), TOT + 1.9, g=0.4)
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
        print('TEND', TEND, 'Q0', Q0, 'T64', T64, 'TOT', TOT)
    else:
        out = sys.argv[2]; wav = out + '.wav'; audio(wav)
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                              '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        for f in range(NF):
            frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
        p.stdin.close(); p.wait(); os.remove(wav)
        print('TEND', TEND)

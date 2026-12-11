"""Stacked ball drop Short: 1, 2, 3, 4 stacked elastic balls dropped from 1 m -> top ball reaches 1, 9, 49, 225 m.
Ideal limit (each ball much heavier than the one above): v_top = (2^n - 1) v  ->  H = (2^n - 1)^2 h.
usage: render.py keys OUTDIR t... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"
GROUND = 1600
COLS = [(1.0, 0.45, 0.38), (1.0, 0.78, 0.30), (0.45, 0.92, 0.72), (0.72, 0.58, 1.0)]
RPX = [74, 50, 35, 25]
CREAM = (1, 0.96, 0.88); GOLD = (1, 0.82, 0.32); INK = (0.10, 0.07, 0.15)
# rounds: n, title time, drop start, rise start, rise end, hold end
DROP = 0.8
ROUNDS = []
spec = [(1, 0.0, 0.25, 0.9, 2.6), (2, 2.6, 3.4, 1.5, 6.9), (3, 6.9, 8.4, 2.2, 13.0), (4, 13.0, 16.2, 4.6, 23.6)]
for n, tt, td, rise, he in spec:
    Hn = (2 ** n - 1) ** 2
    ROUNDS.append(dict(n=n, tt=tt, td=td, tr=td + DROP, te=td + DROP + rise, he=he, Hn=Hn))
FIN = 23.6; TEND = 30.0; NF = int(round(TEND * FPS))
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def fade(T, a, b=None, d=0.3): return ease((T - a) / d) * ((1 - ease((T - b) / d)) if b is not None else 1)

def rnd_at(T):
    for r in ROUNDS:
        if T < r['he']: return r
    return ROUNDS[-1]

def top_height(r, T):
    """height (m) of the bottom of the stack (pre-impact) or of the top ball (post)"""
    if T < r['td']: return 1.0
    if T < r['tr']: u = (T - r['td']) / DROP; return 1.0 * (1 - u * u)
    u = min((T - r['tr']) / (r['te'] - r['tr']), 1); return r['Hn'] * (1 - (1 - u) ** 2)

def view_h(T):
    if T >= FIN: return 300 * (1 - ease((T - FIN - 4.0) / 1.5)) + 3 * ease((T - FIN - 4.0) / 1.5)
    r = rnd_at(T)
    if T < r['tr']: vh = 3.0
    else: vh = max(3.0, 1.3 * top_height(r, T) + 1.5)
    if r['n'] == 4 and T > r['te']: vh = max(vh, 1.3 * 225 + 1.5)
    # round start: come back down smoothly from previous round's view
    i = ROUNDS.index(r)
    if i > 0 and T < r['td']:
        prev = 1.3 * ROUNDS[i - 1]['Hn'] + 1.5; u = ease((T - r['tt']) / 0.6)
        vh = math.exp(math.log(prev) * (1 - u) + math.log(3.0) * u)
    return vh

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
STARS = np.random.default_rng(4).uniform(0, 1, (160, 3))

def text(s, x, y, size, rgb, a=1, weight=1, anchor='c', maxw=W - 90):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.5 * a); c.set_line_width(size * 0.14); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()

def rrect(x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def pill(cx, cy, w, h, rgb, a):
    if a <= 0.01: return
    rrect(cx - w / 2, cy - h / 2, w, h, h / 2); c.set_source_rgba(*rgb, a); c.fill()

def scene(T, vh):
    sp = (GROUND - 330) / vh  # px per metre
    k = min(1, math.log(vh / 3) / math.log(100))
    g = cairo.LinearGradient(0, 0, 0, GROUND)
    g.add_color_stop_rgb(0, 0.10 * (1 - k) + 0.02 * k, 0.22 * (1 - k) + 0.03 * k, 0.30 * (1 - k) + 0.10 * k)
    g.add_color_stop_rgb(1, 0.95 * (1 - k) + 0.20 * k, 0.55 * (1 - k) + 0.20 * k, 0.42 * (1 - k) + 0.40 * k)
    c.set_source(g); c.paint()
    for x, y, s in STARS:
        c.arc(x * W, y * GROUND * 0.8, 1 + 2 * s, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.8 * k * s); c.fill()
    # scale silhouettes (left side)
    for (hm, wm, lab) in [(1.8, 0.5, "PERSON"), (10, 9, "HOUSE"), (50, 18, "TOWER"), (200, 40, "SKYSCRAPER")]:
        hp = hm * sp; wp = max(wm * sp, 6)
        if hp < 8: continue
        x0 = 90 if lab != "PERSON" else 150
        c.set_source_rgba(0.05, 0.05, 0.12, 0.55)
        if lab == "PERSON":
            c.arc(x0, GROUND - hp + hp * 0.11, hp * 0.11, 0, 6.3); c.fill()
            rrect(x0 - hp * 0.12, GROUND - hp * 0.76, hp * 0.24, hp * 0.76, hp * 0.05); c.fill()
        elif lab == "HOUSE":
            c.rectangle(x0, GROUND - hp * 0.65, wp, hp * 0.65); c.fill()
            c.move_to(x0 - wp * 0.08, GROUND - hp * 0.65); c.line_to(x0 + wp / 2, GROUND - hp); c.line_to(x0 + wp * 1.08, GROUND - hp * 0.65); c.fill()
        else:
            c.rectangle(x0, GROUND - hp, wp, hp); c.fill()
            if lab == "SKYSCRAPER": c.rectangle(x0 + wp * 0.45, GROUND - hp - hp * 0.08, wp * 0.1, hp * 0.08); c.fill()
        if hp > 60 and hp < 1500:
            text(lab, x0 + (wp if lab != "PERSON" else hp * 0.15) + 12, GROUND - hp + 26, 26, CREAM, 0.7, 1, 'l')
    # ruler on the right
    step = [1, 2, 5, 10, 20, 50, 100, 200, 500][int(np.searchsorted([4, 8, 20, 40, 80, 200, 400, 800], vh))]
    m = step
    while m < vh * 1.05:
        y = GROUND - m * sp
        c.set_source_rgba(1, 1, 1, 0.22); c.set_line_width(2); c.set_dash([10, 10]); c.move_to(560, y); c.line_to(W - 20, y); c.stroke(); c.set_dash([])
        text(f"{m} m", W - 30, y - 10, 30, CREAM, 0.75, 1, 'r'); m += step
    # floor
    c.rectangle(0, GROUND, W, H - GROUND); c.set_source_rgb(0.42, 0.26, 0.17); c.fill()
    for i in range(0, W, 120):
        c.rectangle(i, GROUND, 3, H - GROUND); c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    c.rectangle(0, GROUND, W, 8); c.set_source_rgb(0.62, 0.40, 0.25); c.fill()
    return sp

def ball(x, y, r, col):
    c.arc(x, y, r, 0, 6.3); c.set_source_rgb(*col); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(max(2, r * 0.07)); c.stroke()
    c.arc(x - r * 0.35, y - r * 0.35, r * 0.28, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.35); c.fill()

def balls(T, r, sp, vh):
    n = r['n']; sc = max(0.45, min(1, (3 / vh) ** 0.35))
    rp = [RPX[i] * sc for i in range(n)]; X = 760
    if T < r['tr']:
        y = GROUND - top_height(r, T) * sp
        for i in range(n):
            y -= rp[i]; ball(X, y, rp[i], COLS[i]); y -= rp[i]
        # squash flash
        return
    ag = T - r['tr']
    # lower balls: small damped hops
    y = GROUND
    for i in range(n - 1):
        hop = (0.10 / (i + 1)) * sp * abs(math.sin(ag * 6)) * math.exp(-ag * 2.5)
        ball(X, y - rp[i] - hop, rp[i], COLS[i]); y -= 2 * rp[i]
    h = top_height(r, T); yt = y - rp[-1] - h * sp
    i = n - 1
    if n > 1:  # motion trail
        for k in range(1, 7):
            hh = top_height(r, T - 0.03 * k); yy = y - rp[-1] - hh * sp
            c.arc(X, yy, rp[-1] * (1 - k * 0.1), 0, 6.3); c.set_source_rgba(*COLS[i], 0.12 * (7 - k) / 6); c.fill()
    ball(X, yt, rp[-1], COLS[i])
    if ag < 0.25:  # impact burst
        a = 1 - ag / 0.25
        for j in range(10):
            th = math.pi + j * math.pi / 9; d = 30 + 260 * ag
            c.move_to(X + math.cos(th) * d * 0.6, GROUND + math.sin(th) * d * 0.4); c.line_to(X + math.cos(th) * (d + 30), GROUND + math.sin(th) * (d + 30) * 0.6)
            c.set_source_rgba(1, 1, 1, 0.7 * a); c.set_line_width(5); c.stroke()

def frame(T):
    vh = view_h(T); sp = scene(T, vh)
    if T < FIN:
        r = rnd_at(T); n = r['n']; balls(T, r, sp, vh)
        a = fade(T, r['tt'] - 0.01, r['he'] - 0.25, 0.2)
        text(f"DROP {n} STACKED BALL{'S' if n > 1 else ''}" if n > 1 else "DROP 1 BALL FROM 1 METER", W / 2, 140, 66, CREAM, a, 1)
        text("from 1 meter" if n > 1 else "it bounces back to...", W / 2, 205, 42, GOLD, a, 0)
        # questions
        if n in (2, 3) and T < r['tr'] + 0.3:
            q = "HOW HIGH WILL THE TOP ONE GO?" if n == 2 else "3 BALLS... HOW HIGH NOW?"
            pill(W / 2, 300, 900, 92, (1, 0.45, 0.6), 0.95 * fade(T, r['tt'] + 0.1, r['tr'] + 0.2))
            text(q, W / 2, 322, 48, INK, fade(T, r['tt'] + 0.1, r['tr'] + 0.2), 1, maxw=900)
        if n == 4 and T < r['tr'] + 0.4:
            fa = fade(T, r['tt'] + 0.1, r['tr'] + 0.3)
            pill(W / 2, 300, 900, 92, (1, 0.45, 0.6), 0.95 * fa)
            text("4 BALLS: GUESS THE HEIGHT!", W / 2, 322, 52, INK, fa, 1)
            for j, opt in enumerate(["30 m?", "100 m?", "225 m?"]):
                b = fa * fade(T, r['tt'] + 0.5 + j * 0.3)
                pill(220 + j * 320, 430, 270, 84, CREAM, 0.9 * b); text(opt, 220 + j * 320, 452, 46, INK, b, 1)
            if r['tt'] + 1.5 < T < r['td']:
                cd = 3 - int((T - (r['td'] - 1.5)) / 0.5) if T > r['td'] - 1.5 else None
                if cd: text(str(cd), W / 2, 700, 200, CREAM, 0.9, 1)
        # live height counter (bottom)
        h = top_height(r, T) if T >= r['tr'] else 0.0
        if T >= r['tr']:
            text(f"TOP BALL  {h:5.1f} m", W / 2, 1745, 70, CREAM, 1, 1)
        else:
            text(f"ROUND {n} of 4", W / 2, 1745, 56, CREAM, 0.85, 1)
        if T >= r['te']:
            u = T - r['te']; s = 1 + 0.3 * math.exp(-u * 7)
            lab = {1: "1 m. NORMAL.", 2: "9 m! 9× HIGHER!", 3: "49 m!! 49× HIGHER!", 4: "225 m!!! 225× HIGHER!"}[n]
            pill(W / 2, 470 if n < 4 else 560, 960, 120 * min(s, 1.15), GOLD, 0.95 * fade(T, r['te'], r['he'] - 0.25, 0.12))
            text(lab, W / 2, (470 if n < 4 else 560) + 24, 64 * s, INK, fade(T, r['te'], r['he'] - 0.25, 0.12), 1, maxw=900)
            if n == 4: text("taller than a skyscraper", W / 2, 680, 44, CREAM, fade(T, r['te'] + 0.5, r['he'] - 0.25), 0)
        text("same 1 m drop every time", W / 2, 1830, 36, (0.95, 0.85, 0.75), 0.8, 0)
    else:
        # finale
        a = fade(T, FIN, None, 0.3)
        c.set_source_rgba(0.04, 0.03, 0.10, 0.8 * a); c.paint()
        text("SAME 1 m DROP", W / 2, 260, 80, CREAM, a, 1)
        rows = [(1, 1), (2, 9), (3, 49), (4, 225)]
        for j, (n, hm) in enumerate(rows):
            tj = FIN + 0.4 + j * 0.45; b = a * fade(T, tj, None, 0.25); y = 470 + j * 200
            for i in range(n):
                c.arc(130 + i * 0, y + 40 - i * 34, 17 - i * 2, 0, 6.3); c.set_source_rgba(*COLS[i], b); c.fill()
            text(f"{n} ball{'s' if n > 1 else ''}", 190, y + 30, 50, CREAM, b, 1, 'l')
            bw = 470 * math.log10(1 + hm * 9) / math.log10(1 + 225 * 9) * ease((T - tj) / 0.5)
            c.set_source_rgba(*COLS[n - 1], b); rrect(420, y - 10, max(bw, 24), 56, 14); c.fill()
            text(f"{hm} m", 1000, y + 30, 48, GOLD if n == 4 else CREAM, b, 1, 'r')
        e = fade(T, FIN + 2.6, None)
        text("EACH BALL DOUBLES THE SPEED", W / 2, 1360, 56, GOLD, e, 1)
        text("height = (2ⁿ − 1)² × drop", W / 2, 1440, 50, CREAM, e, 0)
        text("ideal bouncy balls, each much heavier than the next", W / 2, 1510, 32, (0.85, 0.8, 0.9), e * 0.9, 0)
        text("(real balls lose energy — a basketball + tennis ball still flies!)", W / 2, 1555, 30, (0.85, 0.8, 0.9), e * 0.9, 0)
    fb = ease((T - (TEND - 0.8)) / 0.8)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()

SR = 48000
def audio(path):
    N = int(TEND * SR); L = np.zeros(N); R_ = np.zeros(N)
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR)
        if i >= N: return
        sig = sig[:N - i]; L[i:i + len(sig)] += sig * g * (1 - pan) / 1.4; R_[i:i + len(sig)] += sig * g * (1 + pan) / 1.4
    def sq(f, d, decay=3.0):  # soft chiptune square (odd harmonics)
        t = np.arange(int(d * SR)) / SR
        s = sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 3, 5, 7))
        return s * np.exp(-t * decay) * np.minimum(t / 0.004, 1)
    def thock(size):
        t = np.arange(int(0.5 * SR)) / SR
        body = np.sin(2 * np.pi * (70 + 120 * np.exp(-t * 25)) * t) * np.exp(-t * (9 - size))
        nz = np.random.default_rng(int(size * 10)).normal(0, 1, len(t)); nz = np.convolve(nz, np.ones(12) / 12, 'same') * np.exp(-t * 40)
        return body + 0.6 * nz
    Eb = 311.13
    for r in ROUNDS:
        n = r['n']
        # falling whistle
        t = np.arange(int(DROP * SR)) / SR; f = 900 - 500 * (t / DROP) ** 2
        add(np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12 * np.minimum(t / 0.1, 1), r['td'])
        add(thock(n), r['tr'], g=0.9)
        for i in range(n - 1): add(thock(n - i) * 0.5, r['tr'] + 0.03 * (i + 1), pan=0.2)
        # rising tone that follows height
        d = r['te'] - r['tr']; t = np.arange(int(d * SR)) / SR; u = t / d
        h = r['Hn'] * (1 - (1 - u) ** 2); f = 220 * (1 + h) ** (0.55 if n > 1 else 0.3)
        f = np.minimum(f, 2400)
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t))
        add(tone * 0.10 * np.minimum(t / 0.05, 1) * (1 - u ** 4 * 0.6), r['tr'])
        # reveal stab, bigger each round (Eb major, rising)
        root = Eb * 2 ** ([0, 4, 7, 12][n - 1] / 12)
        for k, iv in enumerate([0, 4, 7, 12][:n + 1] if n > 1 else [0]):
            add(sq(root * 2 ** (iv / 12), 1.2, 2.5), r['te'] + 0.02 * k, pan=(k - 1.5) / 4, g=0.18)
    # countdown ticks round 4
    r4 = ROUNDS[3]
    for j in range(3):
        t = np.arange(int(0.12 * SR)) / SR
        add(np.sin(2 * np.pi * (1200 if j < 2 else 1600) * t) * np.exp(-t * 40), r4['td'] - 1.5 + j * 0.5, g=0.35)
    # tension drum roll during round 4 rise
    t0 = r4['tr']; k = 0
    while t0 + k * 0.09 < r4['te']:
        tt = np.arange(int(0.08 * SR)) / SR
        nz = np.random.default_rng(k).normal(0, 1, len(tt)) * np.exp(-tt * 50)
        add(nz * (0.05 + 0.15 * k * 0.09 / (r4['te'] - t0)), t0 + k * 0.09, pan=0.3 * ((k % 2) * 2 - 1)); k += 1
    t = np.arange(int(1.0 * SR)) / SR
    add(np.sin(2 * np.pi * (40 + 60 * np.exp(-t * 15)) * t) * np.exp(-t * 4), r4['te'], g=0.9)
    # finale arpeggio
    for j, iv in enumerate([0, 4, 7, 12]):
        add(sq(Eb * 2 ** (iv / 12), 1.0, 3), FIN + 0.4 + j * 0.45, g=0.2)
    t = np.arange(int(3.6 * SR)) / SR
    pad = sum(np.sin(2 * np.pi * Eb / 2 * 2 ** (iv / 12) * t) for iv in (0, 7, 16, 19)) * np.minimum(t / 0.6, 1) * np.exp(-t * 0.6)
    add(pad * 0.12, FIN + 2.6)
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

"""Birthday paradox Short: 23 people drop into a 365-day calendar, then 10,000 rooms.
usage: render.py keys OUTDIR t1 t2 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"
rng = np.random.default_rng(11)
DAYS = rng.integers(0, 365, 23)          # person 23 matches person 10 (day 53 = Feb 23)
MATCH_A, MATCH_B = 9, 22
RM = np.random.default_rng(7).integers(0, 365, (10000, 23))
ROOM_HIT = (np.diff(np.sort(RM, 1), 1) == 0).any(1)
MLEN = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MNAME = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
CUM = np.cumsum([0] + MLEN)
def day_md(d):
    m = int(np.searchsorted(CUM, d, side='right') - 1); return m, d - CUM[m]
# calendar geometry
CX0, CW, CY0, CH = 72, 78, 470, 29
def cell(d):
    m, k = day_md(d); return CX0 + m * CW, CY0 + k * CH
# person drop schedule
gaps = np.linspace(0.52, 0.24, 23); LAND = 0.9 + np.cumsum(gaps); FALL = 0.42
T_MATCH = LAND[-1]
A2 = T_MATCH + 2.6          # act 2 start (rooms)
GUESS0, GUESS1 = A2 - 0.2, A2 + 2.0
R0, R1 = A2 + 2.2, A2 + 12.8   # rooms fill
T_FIN = R1 + 0.3
A3 = T_FIN + 3.0
TEND = A3 + 5.2
NF = int(round(TEND * FPS))
def rooms_done(T):
    if T < R0: return 0
    u = min((T - R0) / (R1 - R0), 1)
    return int(round(10000 * (math.expm1(4.2 * u) / math.expm1(4.2))))
BG0, BG1 = (0.07, 0.06, 0.16), (0.16, 0.07, 0.20)
CREAM = (1, 0.95, 0.86); GOLD = (1, 0.80, 0.30); PINK = (1, 0.42, 0.62); TEAL = (0.30, 0.90, 0.82); GREY = (0.33, 0.30, 0.45)
PCOL = [(1, .55, .45), (1, .75, .35), (.95, .9, .4), (.55, .9, .5), (.35, .85, .85), (.45, .65, 1), (.7, .55, 1), (1, .55, .85)]
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def fade(T, a, b, d=0.35): return ease((T - a) / d) * (1 - ease((T - b) / d)) if b else ease((T - a) / d)

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
roomsurf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1000, 1000); rc = cairo.Context(roomsurf); rdone = [0]
GX, GY, GS = 40, 560, 10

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
    rrect(cx - w / 2, cy - h / 2, w, h, h / 2); c.set_source_rgba(*rgb, a); c.fill()

def background():
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(1, *BG1); c.set_source(g); c.paint()
    # soft confetti dots in background
    r = np.random.default_rng(3)
    for i in range(60):
        x, y = r.uniform(0, W), r.uniform(0, H); c.arc(x, y, r.uniform(2, 5), 0, 6.3)
        c.set_source_rgba(*PCOL[i % 8], 0.10); c.fill()

def calendar(T, a):
    if a <= 0.01: return
    for m in range(12):
        x = CX0 + m * CW
        text(MNAME[m], x + CW / 2 - 2, CY0 - 14, 24, CREAM, 0.85 * a, 1)
        for k in range(31):
            y = CY0 + k * CH
            rrect(x + 4, y + 3, CW - 12, CH - 6, 5)
            c.set_source_rgba(1, 1, 1, (0.09 if k < MLEN[m] else 0.025) * a); c.fill()
    for i in range(23):
        if T < LAND[i]: break
        x, y = cell(DAYS[i]); col = PCOL[i % 8]; ag = T - LAND[i]
        pop = 1 + 0.5 * math.exp(-ag * 9)
        hit = i in (MATCH_A, MATCH_B) and T >= T_MATCH
        if hit:
            col = GOLD; pul = 0.5 + 0.5 * math.sin((T - T_MATCH) * 12)
            c.arc(x + CW / 2 - 2, y + CH / 2, 26 + 8 * pul, 0, 6.3); c.set_source_rgba(*GOLD, 0.35 * a); c.fill()
        rrect(x + 4 - 3 * (pop - 1) * 4, y + 3 - (pop - 1) * 4, CW - 12 + 6 * (pop - 1) * 4, CH - 6 + (pop - 1) * 8, 6)
        c.set_source_rgba(*col, a); c.fill()
    # falling balls
    for i in range(23):
        t0 = LAND[i] - FALL
        if t0 <= T < LAND[i]:
            u = (T - t0) / FALL; x, y = cell(DAYS[i]); sx, sy = W / 2, 330
            px = sx + (x + CW / 2 - 2 - sx) * u; py = sy + (y + CH / 2 - sy) * u * u
            c.arc(px, py, 15, 0, 6.3); c.set_source_rgba(*PCOL[i % 8], a); c.fill()

def rooms(T, a):
    n = rooms_done(T)
    while rdone[0] < n:
        i = rdone[0]; x, y = (i % 100) * GS, (i // 100) * GS
        rc.rectangle(x + 1, y + 1, GS - 2, GS - 2); rc.set_source_rgba(*(TEAL if ROOM_HIT[i] else GREY), 1); rc.fill(); rdone[0] += 1
    rrect(GX - 8, GY - 8, 1016, 1016, 14); c.set_source_rgba(1, 1, 1, 0.05 * a); c.fill()
    c.set_source_surface(roomsurf, GX, GY); c.paint_with_alpha(a)
    return n

def frame(T):
    background()
    # ---------- top title / question ----------
    if T < A2 - 0.3:
        text("23 PEOPLE · 365 DAYS", W / 2, 150, 74, CREAM, fade(T, -1, A2 - 0.6), 1)
        q = "WILL 2 SHARE A BIRTHDAY?" if T < T_MATCH else "#23 MATCHES #10 · FEB 23!"
        pill(W / 2, 255, 900, 92, PINK if T < T_MATCH else GOLD, 0.95 * fade(T, -1, A2 - 0.6))
        text(q, W / 2, 278, 54, (0.08, 0.05, 0.14), fade(T, -1, A2 - 0.6), 1)
    ca = 1 - ease((T - (A2 - 0.6)) / 0.5)
    calendar(T, ca)
    k = int((LAND <= T).sum())
    text(f"PEOPLE  {k}/23", W / 2, 1760, 64, CREAM, ca, 1)
    if T < T_MATCH: text("no match yet...", W / 2, 1830, 40, TEAL, ca * fade(T, 1.5, None), 0)
    if T_MATCH <= T < A2:
        u = T - T_MATCH; s = 1 + 0.25 * math.exp(-u * 6)
        text("MATCH!", W / 2, 1490, 120 * s, GOLD, fade(T, T_MATCH, A2 - 0.5, 0.15), 1)
        text("...with only 23 people", W / 2, 1570, 46, CREAM, fade(T, T_MATCH + 0.4, A2 - 0.5), 0)
    # ---------- act 2 ----------
    if T >= A2 - 0.2:
        a = fade(T, A2 - 0.2, A3 - 0.1, 0.4)
        text("LUCKY? LET'S TEST", W / 2, 150, 70, CREAM, a, 1)
        text("10,000 ROOMS of 23 people", W / 2, 228, 50, TEAL, a, 0)
        ga = fade(T, GUESS0, None) * (1 - ease((T - R1 + 0.6) / 0.4))
        if T < R1:
            pill(W / 2, 360, 880, 140, PINK, 0.95 * ga)
            text("GUESS: HOW MANY ROOMS", W / 2, 345, 50, (0.08, 0.05, 0.14), ga, 1)
            text("HAVE A SHARED BIRTHDAY?", W / 2, 402, 50, (0.08, 0.05, 0.14), ga, 1)
            if GUESS0 < T < R0 + 2.2:
                text("most people guess: ~5%", W / 2, 490, 40, CREAM, ga * fade(T, GUESS0 + 0.8, R0 + 1.9), 0)
        n = rooms(T, a)
        hits = int(ROOM_HIT[:n].sum()) if n else 0
        pct = 100 * hits / n if n else 0
        # bottom counter
        text(f"ROOMS  {n:,}/10,000", W / 2, 1650, 46, CREAM, a, 1)
        if n:
            col = GOLD if T >= T_FIN else TEAL
            s = 1 + (0.22 * math.exp(-(T - T_FIN) * 5) if T >= T_FIN else 0)
            text(f"{pct:.1f}%", W / 2, 1790, 120 * s, col, a, 1)
            text("have a match", W / 2, 1850, 38, CREAM, a * 0.9, 0)
        if T >= T_FIN:
            b = fade(T, T_FIN, A3 - 0.1, 0.2)
            pill(W / 2, 400, 900, 130, GOLD, 0.97 * b)
            text("HALF OF ALL ROOMS!", W / 2, 425, 70 * (1 + 0.15 * math.exp(-(T - T_FIN) * 6)), (0.08, 0.05, 0.14), b, 1)
            r = np.random.default_rng(int(T_FIN))
            for i in range(90):  # confetti
                ag = T - T_FIN; x = r.uniform(0, W) + 40 * math.sin(ag * 3 + i); y = -40 + ag * r.uniform(350, 750)
                c.save(); c.translate(x, y); c.rotate(ag * r.uniform(-6, 6)); c.rectangle(-7, -4, 14, 8)
                c.set_source_rgba(*PCOL[i % 8], b); c.fill(); c.restore()
    # ---------- act 3: why ----------
    if T >= A3 - 0.3:
        a = fade(T, A3 - 0.3, None, 0.4)
        text("WHY SO HIGH?", W / 2, 260, 78, CREAM, a, 1)
        text("23 people make 253 pairs", W / 2, 350, 50, TEAL, a * fade(T, A3 + 0.2, None), 0)
        rows = [(10, 11.7), (23, 50.7), (40, 89.1), (57, 99.0), (70, 99.9)]
        for j, (np_, p) in enumerate(rows):
            tj = A3 + 0.6 + j * 0.45; b = a * fade(T, tj, None, 0.25)
            y = 560 + j * 175
            text(f"{np_} people", 90, y + 22, 50, CREAM, b, 1, 'l')
            bw = 560 * p / 100 * ease((T - tj) / 0.6)
            rrect(400, y - 26, 580, 64, 14); c.set_source_rgba(1, 1, 1, 0.08 * b); c.fill()
            if bw > 20:
                rrect(400, y - 26, bw + 20, 64, 14); c.set_source_rgba(*(GOLD if np_ == 23 else TEAL), b); c.fill()
            text(f"{p}%", 990, y + 82, 38, GOLD if np_ == 23 else CREAM, b, 1, 'r')
        e = fade(T, A3 + 3.0, None)
        text("23 PEOPLE = A COIN FLIP", W / 2, 1520, 66, GOLD, e, 1)
        text("Try it in your class or office", W / 2, 1600, 42, CREAM, e, 0)
    # fade to black
    fb = ease((T - (TEND - 0.8)) / 0.8)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()

# ---------------- audio ----------------
SR = 48000
def audio(path):
    N = int(TEND * SR); L = np.zeros(N); R_ = np.zeros(N)
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR); sig = sig[:max(0, N - i)]
        L[i:i + len(sig)] += sig * g * (1 - pan) / 1.4; R_[i:i + len(sig)] += sig * g * (1 + pan) / 1.4
    def musicbox(f, d=1.4):
        t = np.arange(int(d * SR)) / SR
        return (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.5) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 7)
                + 0.15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)) * np.minimum(t / 0.002, 1)
    # G mixolydian pentatonic-ish music box, pitch by month
    scale = [0, 2, 4, 7, 9, 10, 12, 14, 16, 19, 21, 22]
    for i in range(23):
        m, _ = day_md(DAYS[i]); f = 392 * 2 ** (scale[m] / 12)
        add(musicbox(f), LAND[i], pan=(m - 5.5) / 7, g=0.5)
        t = np.arange(int(0.12 * SR)) / SR  # little whoosh of the fall
        add(np.random.default_rng(i).normal(0, 1, len(t)) * np.sin(np.pi * t / 0.12) * 0.04, LAND[i] - 0.12)
    # match: bright chord + shimmer
    for k, f in enumerate([392, 494, 587, 784, 988]):
        add(musicbox(f, 2.5), T_MATCH + 0.03 * k, g=0.45)
    # act 2: heartbeat that accelerates + ticks with rooms
    t = A2 + 0.3
    while t < R1:
        u = (t - A2) / (R1 - A2); tt = np.arange(int(0.25 * SR)) / SR
        kick = np.sin(2 * np.pi * (55 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
        add(kick, t, g=0.55); add(kick * 0.6, t + 0.18, g=0.45)
        t += 0.8 - 0.45 * u
    rng_ = np.random.default_rng(5); last = 0
    for k in range(int((R1 - R0) * 60)):
        tk = R0 + k / 60; n = rooms_done(tk)
        if n > last:
            hit = ROOM_HIT[last:n].mean(); tt = np.arange(int(0.04 * SR)) / SR
            f = 2400 if hit > 0.5 else 1700
            add(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 120) * min(1, 0.25 + 0.03 * (n - last) ** 0.5), tk, pan=rng_.uniform(-.6, .6), g=0.18)
        last = n
    # rising pad during rooms
    tt = np.arange(int((R1 - R0 + 0.3) * SR)) / SR; u = tt / tt[-1]
    pad = sum(np.sin(2 * np.pi * f * (1 + 0.5 * u ** 2) * tt + 0.3 * np.sin(2 * np.pi * 0.2 * tt)) for f in (98, 147, 196.5))
    add(pad * (u ** 1.5) * 0.08, R0)
    # final reveal chord (G major add9) + soft hit
    for k, f in enumerate([196, 247, 294, 392, 440, 587]):
        add(musicbox(f, 3.0), T_FIN + 0.02 * k, g=0.4)
    tt = np.arange(int(0.6 * SR)) / SR; add(np.sin(2 * np.pi * (45 + 40 * np.exp(-tt * 20)) * tt) * np.exp(-tt * 6), T_FIN, g=0.9)
    # act 3: bar notes
    for j in range(5):
        add(musicbox(392 * 2 ** ([0, 4, 7, 12, 16][j] / 12), 1.6), A3 + 0.6 + j * 0.45, g=0.45)
    tt = np.arange(int(4.5 * SR)) / SR
    end = sum(np.sin(2 * np.pi * f * tt) for f in (196, 294, 392, 494)) * np.minimum(tt / 0.5, 1) * np.exp(-tt * 0.7)
    add(end * 0.09, A3 + 3.0)
    S = np.stack([L, R_], 1); S /= np.abs(S).max() + 1e-9
    S = np.tanh(S * 1.4) / np.tanh(1.4) * 0.9
    fo = int(0.8 * SR); S[-fo:] *= np.linspace(1, 0, fo)[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32767).astype(np.int16).tobytes())

def run_until(T):
    pass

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

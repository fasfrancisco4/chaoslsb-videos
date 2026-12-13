"""Gravity train: fall through the Earth (42 min), then 4 straight tunnels race -> all tie.
usage: render.py keys OUTDIR t1 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"
EX, EY, ER = 540, 1010, 420
HALF = 2532.0   # seconds: half period = pi*sqrt(R/g), R=6371 km
VMAX = 6371 * math.pi / HALF   # km/s at centre
D1, A1 = 1.2, 7.2            # round 1 drop/arrive (video time)
R2 = 11.0
CD0 = 11.9; D2 = 15.3; A2 = 21.3
F0 = 23.4; TEND = 30.0
NF = int(round(TEND * FPS))
BG0, BG1 = (0.09, 0.06, 0.17), (0.03, 0.09, 0.16)
WHITE = (0.97, 0.96, 0.98); PINK = (1, 0.45, 0.62); GOLD = (1, 0.83, 0.32); MINT = (0.45, 0.95, 0.80); DARK = (0.06, 0.05, 0.10)
# tunnels: (offset d/R, angle of normal, colour, name)
TUN = [(0.0, math.pi / 2, (1.0, 0.36, 0.36), "RED"), (-0.55, math.pi / 2, (1.0, 0.85, 0.25), "YELLOW"),
       (0.72, math.pi / 2, (0.35, 0.85, 1.0), "BLUE"), (-0.90, math.pi / 2, (0.78, 0.55, 1.0), "PURPLE")]
def chord(d, phi):
    nx, ny = math.cos(phi), math.sin(phi); tx, ty = -ny, nx
    hl = ER * math.sqrt(1 - d * d); cx, cy = EX + nx * d * ER, EY + ny * d * ER
    return (cx + tx * hl, cy + ty * hl), (cx - tx * hl, cy - ty * hl), hl
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def fade(T, a, b, d=0.35): return ease((T - a) / d) * (1 - ease((T - b) / d)) if b else ease((T - a) / d)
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
    if a <= 0.01: return
    rrect(cx - w / 2, cy - h / 2, w, h, h / 2); c.set_source_rgba(*rgb, a); c.fill()
STARS = np.random.default_rng(2).uniform(0, 1, (140, 3))
def background(T):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(1, *BG1); c.set_source(g); c.paint()
    for x, y, s in STARS:
        tw = 0.5 + 0.5 * math.sin(T * 2 + s * 40)
        c.arc(x * W, y * H, 1 + 2 * s, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.15 + 0.35 * tw * s); c.fill()
LAYERS = [(1.0, (0.22, 0.48, 0.80)), (0.97, (0.36, 0.62, 0.42)), (0.93, (0.86, 0.42, 0.24)), (0.55, (0.98, 0.62, 0.22)), (0.20, (1.0, 0.88, 0.55))]
def earth(T):
    # glow
    g = cairo.RadialGradient(EX, EY, ER * 0.9, EX, EY, ER * 1.25); g.add_color_stop_rgba(0, 0.4, 0.7, 1, 0.25); g.add_color_stop_rgba(1, 0.4, 0.7, 1, 0)
    c.set_source(g); c.arc(EX, EY, ER * 1.25, 0, 6.3); c.fill()
    for r, col in LAYERS:
        c.arc(EX, EY, ER * r, 0, 6.3); c.set_source_rgb(*col); c.fill()
    c.arc(EX, EY, ER, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(3); c.stroke()
def tunnel(p, q, col, a):
    c.set_line_cap(1)
    c.move_to(*p); c.line_to(*q); c.set_source_rgba(0.04, 0.03, 0.06, a); c.set_line_width(30); c.stroke()
    c.move_to(*p); c.line_to(*q); c.set_source_rgba(*col, 0.35 * a); c.set_line_width(4); c.stroke()
def ball(x, y, col, a, r=19):
    g = cairo.RadialGradient(x, y, 0, x, y, r * 2.6); g.add_color_stop_rgba(0, *col, 0.6 * a); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(x, y, r * 2.6, 0, 6.3); c.fill()
    c.arc(x, y, r, 0, 6.3); c.set_source_rgba(*col, a); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.9 * a); c.set_line_width(3); c.stroke()
    c.arc(x - r * 0.3, y - r * 0.3, r * 0.3, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.6 * a); c.fill()
def phase(T, d0, a0):
    """returns omega*tau in [0, ...] ; reaches pi at arrival"""
    if T < d0: return 0.0
    return math.pi * (T - d0) / (a0 - d0)
def clock(sec):
    sec = max(0, sec); return f"{int(sec // 60):02d}:{int(sec % 60):02d}"

def frame(T):
    background(T); earth(T)
    # ---------- round 1 ----------
    r1 = 1 - ease((T - (R2 - 0.6)) / 0.5)
    if r1 > 0.01:
        p, q = (EX, EY - ER - 6), (EX, EY + ER + 6)
        tunnel(p, q, WHITE, r1)
        th = phase(T, D1, A1)
        if T > A1 + 0.9: th = math.pi + math.pi * (T - A1 - 0.9) / (A1 - D1)   # falls back after a pause
        elif T > A1: th = math.pi
        y = EY - (ER - 4) * math.cos(th)
        ball(EX, y, PINK, r1)
        text("DROP A BALL THROUGH THE EARTH", W / 2, 140, 58, WHITE, r1, 1)
        qa = r1 * fade(T, -1, A1 - 0.05, 0.2)
        pill(W / 2, 250, 920, 96, PINK, 0.96 * qa)
        text("HOW LONG TO THE OTHER SIDE?", W / 2, 273, 52, DARK, qa, 1)
        for k, (lab, x) in enumerate([("A · 42 MIN", 210), ("B · 6 HOURS", 540), ("C · 2 DAYS", 870)]):
            b = qa * fade(T, 0.3 + 0.15 * k, None, 0.2)
            pill(x, 380, 300, 74, (0.22, 0.2, 0.32), 0.95 * b); text(lab, x, 397, 38, WHITE, b, 1)
        if T >= A1:
            a = r1 * fade(T, A1, None, 0.12); s = 1 + 0.25 * math.exp(-(T - A1) * 6)
            pill(W / 2, 250, 920, 110, GOLD, 0.96 * a)
            text("ONLY 42 MINUTES!", W / 2, 277, 66 * s, DARK, a, 1)
            text("…then it falls back. Forever.", W / 2, 380, 44, MINT, a * fade(T, A1 + 0.9, None), 0)
        sim = HALF * th / math.pi; v = VMAX * abs(math.sin(th))
        text(f"TRAVEL TIME  {clock(min(sim, HALF) if T < A1 + 0.9 else sim - HALF)}", W / 2, 1712, 64, WHITE, r1, 1)
        text(f"SPEED  {v:.1f} km/s", W / 2, 1790, 48, MINT if v < 7.5 else GOLD, r1, 1)
        if D1 + 2.4 < T < D1 + 4.0:
            text("7.9 km/s AT THE CENTRE!", W / 2, 1530, 46, GOLD, fade(T, D1 + 2.5, D1 + 3.8, 0.2), 1)
    # ---------- round 2 ----------
    if T >= R2 - 0.4:
        a = fade(T, R2 - 0.4, None, 0.5)
        fa = 1 - ease((T - F0) / 0.5)
        th = phase(T, D2, A2); th = min(th, math.pi)
        maxv = 0
        for i, (d, phi, col, name) in enumerate(TUN):
            p, q, hl = chord(d, phi)
            tunnel(p, q, col, a)
            x = p[0] + (q[0] - p[0]) * (1 - math.cos(th)) / 2; y = p[1] + (q[1] - p[1]) * (1 - math.cos(th)) / 2
            ball(x, y, col, a, 17)
            maxv = max(maxv, VMAX * math.sqrt(1 - d * d) * abs(math.sin(th)))
            km = int(round(12742 * math.sqrt(1 - d * d), -2))
            # label near start point, pushed outward
            text(f"{km:,} km", EX, (p[1] + q[1]) / 2 - 26, 32, col, a * fa * (1 - fade(T, A2 + 0.2, None)), 1)
        text("4 STRAIGHT TUNNELS", W / 2, 140, 64, WHITE, a * fa, 1)
        if T < A2:
            qa = a * fade(T, R2, A2 - 0.05, 0.2)
            pill(W / 2, 250, 860, 96, PINK, 0.96 * qa)
            text("WHICH BALL ARRIVES FIRST?", W / 2, 273, 54, DARK, qa, 1)
            for k, (d, phi, col, name) in enumerate(TUN):
                x = 150 + k * 260; b = qa * fade(T, R2 + 0.3 + 0.12 * k, None, 0.2)
                pill(x, 380, 230, 70, col, 0.95 * b); text(name, x, 396, 34, DARK, b, 1)
            if CD0 <= T < D2:
                cd = 3 - int((T - CD0) / ((D2 - CD0) / 3))
                text(f"PICK YOUR COLOR… {cd}", W / 2, 480, 44, GOLD, a, 1)
        else:
            b = a * fa * fade(T, A2, None, 0.12); s = 1 + 0.25 * math.exp(-(T - A2) * 6)
            pill(W / 2, 255, 900, 112, GOLD, 0.96 * b)
            text("IT'S A 4-WAY TIE!", W / 2, 282, 68 * s, DARK, b, 1)
            text("all arrive at 42 min 12 s", W / 2, 385, 46, WHITE, b * fade(T, A2 + 0.5, None), 0)
            if T > A2 + 0.9:
                e = fade(T, A2 + 0.9, None)
                text("short tunnel = gentle slope, slow", W / 2, 1520, 40, MINT, e * fa, 0)
                text("long tunnel = steep drop, fast", W / 2, 1572, 40, MINT, e * fa, 0)
        sim = HALF * th / math.pi
        text(f"TRAVEL TIME  {clock(sim)}", W / 2, 1712, 64, WHITE, a * fa, 1)
        text(f"FASTEST BALL  {maxv:.1f} km/s", W / 2, 1790, 48, MINT, a * fa, 1)
        if T >= F0:
            e = fade(T, F0 + 0.1, None)
            pill(W / 2, 220, 940, 190, GOLD, 0.96 * e)
            text("ANY STRAIGHT TUNNEL", W / 2, 205, 66, DARK, e, 1)
            text("= 42 MINUTES", W / 2, 285, 66, DARK, e, 1)
            text("ROUND TRIP? 84 MIN, FOREVER", W / 2, 1640, 54, WHITE, fade(T, F0 + 1.0, None), 1)
            text("ideal: no air, no friction, uniform-density Earth", W / 2, 1730, 34, (0.75, 0.72, 0.85), fade(T, F0 + 1.6, None), 0)
    fb = ease((T - (TEND - 0.8)) / 0.8)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()

# ------------- audio: Db major FM e-piano, speed-tracking sub drone, filtered wind -------------
SR = 48000
def audio(path):
    N = int(TEND * SR); L = np.zeros(N); R_ = np.zeros(N)
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR)
        if i >= N: return
        sig = sig[:N - i]; L[i:i + len(sig)] += sig * g * (1 - pan) / 1.4; R_[i:i + len(sig)] += sig * g * (1 + pan) / 1.4
    def tt(d): return np.arange(int(d * SR)) / SR
    def ep(f, d=1.8):
        t = tt(d); return np.sin(2 * np.pi * f * t + 0.9 * np.exp(-t * 3) * np.sin(2 * np.pi * f * t)) * np.exp(-t * 1.8) * np.minimum(t / 0.004, 1)
    DB = 277.18
    def note(k): return DB * 2 ** ([0, 2, 4, 5, 7, 9, 11][k % 7] / 12 + k // 7)
    # continuous speed signal
    ts = np.arange(N) / SR
    v = np.zeros(N)
    for i, T in enumerate(ts[::100]):
        if T < R2 - 0.5:
            if D1 <= T < A1: th = math.pi * (T - D1) / (A1 - D1)
            elif T > A1 + 0.9: th = math.pi * (T - A1 - 0.9) / (A1 - D1)
            else: th = 0
            v[i * 100:(i + 1) * 100] = abs(math.sin(th))
        elif D2 <= T < A2:
            v[i * 100:(i + 1) * 100] = abs(math.sin(math.pi * (T - D2) / (A2 - D2)))
    from scipy.ndimage import uniform_filter1d
    v = uniform_filter1d(v, 2000)
    f = 45 + 70 * v; ph = 2 * np.pi * np.cumsum(f) / SR
    drone = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * (0.15 + 0.85 * v)
    noise = np.random.default_rng(3).normal(0, 1, N)
    from scipy.signal import butter, lfilter
    b, a_ = butter(2, [300 / (SR / 2), 1800 / (SR / 2)], 'band'); wind = lfilter(b, a_, noise) * v ** 2
    fo = np.minimum(1, (TEND - ts) / 1.0).clip(0, 1)
    L += (drone * 0.22 + wind * 0.10) * fo; R_ += (drone * 0.22 + wind * 0.10) * fo
    # intro: e-piano arpeggio
    for k in range(4): add(ep(note(k * 2)), 0.05 + 0.25 * k, pan=-0.4 + 0.27 * k, g=0.3)
    # option pops
    for k in range(3): add(ep(note(7 + k * 2), 0.5), 0.3 + 0.15 * k, g=0.18)
    # drop "fwoop"
    x = tt(0.4); add(np.sin(2 * np.pi * np.cumsum(600 - 900 * x) / SR) * np.exp(-x * 6), D1, g=0.3)
    # arrival round 1: chord
    for k, n in enumerate([7, 9, 11, 14]): add(ep(note(n), 2.5), A1 + 0.03 * k, g=0.32)
    x = tt(0.6); add(np.sin(2 * np.pi * (50 + 40 * np.exp(-x * 20)) * x) * np.exp(-x * 6), A1, g=0.7)
    # round 2 colour pops
    for k in range(4): add(ep(note(3 + k * 2), 0.6), R2 + 0.3 + 0.12 * k, pan=-0.6 + 0.4 * k, g=0.22)
    # countdown ticks
    for k in range(3):
        x = tt(0.12); add(np.sin(2 * np.pi * 1320 * x) * np.exp(-x * 30), CD0 + k * (D2 - CD0) / 3, g=0.3)
    x = tt(0.3); add(np.sin(2 * np.pi * 1760 * x) * np.exp(-x * 10), D2, g=0.35)
    # race: rising arpeggio pulses on the e-piano
    for j in range(12):
        t = D2 + j * (A2 - D2) / 12; add(ep(note(j), 0.6), t, pan=math.sin(j), g=0.13)
    # tie: 4 notes at once + boom
    for k, n in enumerate([0, 4, 7, 9, 14, 16]): add(ep(note(n) / 2 if n < 7 else note(n), 3.0), A2 + 0.01 * k, pan=-0.5 + 0.2 * k, g=0.3)
    x = tt(0.8); add(np.sin(2 * np.pi * (42 + 45 * np.exp(-x * 18)) * x) * np.exp(-x * 5), A2, g=0.9)
    # final: soft pad Db maj9
    x = tt(TEND - F0); add(sum(np.sin(2 * np.pi * note(n) / 2 * x) for n in (0, 2, 4, 8)) * np.minimum(x / 0.6, 1) * 0.06, F0)
    for k, n in enumerate([7, 11, 14]): add(ep(note(n), 2.5), F0 + 0.2 + 0.3 * k, g=0.25)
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

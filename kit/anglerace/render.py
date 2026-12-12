"""Launch-angle race Short: same speed, different angles. Round 1 flat ground, round 2 from a 40 m cliff.
usage: render.py keys OUTDIR t1 t2 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"
G, V = 9.81, 20.0
COLS = [(0.86, 0.16, 0.30), (1.0, 0.52, 0.10), (0.10, 0.62, 0.42), (0.20, 0.38, 0.85), (0.55, 0.25, 0.80)]
NAMES = ["RED", "ORANGE", "GREEN", "BLUE", "PURPLE"]
R1A = [15, 30, 45, 60, 75]; R1C = [0, 1, 2, 3, 4]
R2A = [15, 30, 45, 60]; R2C = [0, 1, 2, 3]; HC = 40.0
SLOW1, SLOW2 = 1.35, 1.15
L1 = 1.7                                   # launch round 1
def flight(a, h): s = V * math.sin(math.radians(a)); return (s + math.sqrt(s * s + 2 * G * h)) / G
def rng_(a, h): return V * math.cos(math.radians(a)) * flight(a, h)
E1 = L1 + max(flight(a, 0) for a in R1A) * SLOW1 + 0.1
RES1 = E1
S2 = RES1 + 3.9                            # round 2 setup
L2 = S2 + 3.0
E2 = L2 + max(flight(a, HC) for a in R2A) * SLOW2 + 0.1
FIN = E2 + 3.6
TEND = FIN + 4.6
NF = int(round(TEND * FPS))
WIN2 = int(np.argmax([rng_(a, HC) for a in R2A]))

SKY0, SKY1 = (0.55, 0.78, 0.95), (0.93, 0.96, 0.98)
GRASS0, GRASS1 = (0.36, 0.66, 0.30), (0.30, 0.58, 0.26)
INK = (0.08, 0.12, 0.25); WHITE = (1, 1, 1); GOLD = (1, 0.82, 0.25)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def fade(T, a, b=None, d=0.3): return ease((T - a) / d) * (1 - ease((T - b) / d)) if b else ease((T - a) / d)

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
def text(s, x, y, size, rgb, a=1, weight=1, anchor='c', maxw=W - 80, stroke=(0.05, 0.08, 0.18)):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(*stroke, 0.85 * a); c.set_line_width(size * 0.16); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
def rrect(x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def pill(cx, cy, w, h, rgb, a):
    rrect(cx - w / 2, cy - h / 2, w, h, h / 2); c.set_source_rgba(*rgb, a); c.fill()

# camera per round: world (m) -> screen
CAM1 = dict(x0=70, s=21.0, gy=1330, h=0.0, xmax=45)
CAM2 = dict(x0=60, s=12.6, gy=1420, h=HC, xmax=75)
def scr(cam, x, y): return cam['x0'] + x * cam['s'], cam['gy'] - y * cam['s']

def scene(T, cam, angles, cols, L, slow, alpha):
    h = cam['h']
    # ground
    c.rectangle(0, cam['gy'], W, H - cam['gy']); c.set_source_rgb(*GRASS0); c.fill()
    for k in range(0, 90, 10):
        x, _ = scr(cam, k + h * 0 + (0 if h == 0 else 0), 0)
        c.rectangle(x, cam['gy'], 5 * cam['s'], H - cam['gy']); c.set_source_rgb(*GRASS1); c.fill()
    # distance markers
    for k in range(10, cam['xmax'] + 1, 10):
        x, y = scr(cam, k, 0)
        c.rectangle(x - 2, y, 4, 26); c.set_source_rgba(1, 1, 1, 0.9); c.fill()
        text(f"{k} m", x, y + 62, 30, WHITE, 0.95, 1)
    # cliff
    if h > 0:
        x0, y0 = scr(cam, 0, h); xg, yg = scr(cam, 0, 0)
        c.move_to(0, y0); c.line_to(x0 + 14, y0); c.line_to(x0 + 4, yg); c.line_to(0, yg); c.close_path()
        c.set_source_rgb(0.62, 0.48, 0.36); c.fill()
        c.rectangle(0, y0 - 10, x0 + 14, 12); c.set_source_rgb(*GRASS0); c.fill()
        for i in range(5):
            c.move_to(0, y0 + 60 + i * 95); c.line_to(x0 - 10 - i * 3, y0 + 80 + i * 95); c.set_source_rgba(0.4, 0.3, 0.22, 0.6); c.set_line_width(4); c.stroke()
        text(f"{int(h)} m", x0 + 75, (y0 + yg) / 2, 36, WHITE, 0.95, 1)
    # trajectories
    tw = (T - L) / slow
    res = []
    for j, (a, ci) in enumerate(zip(angles, cols)):
        col = COLS[ci]; ar = math.radians(a); vx, vy = V * math.cos(ar), V * math.sin(ar)
        tf = flight(a, h); t = min(max(tw, 0), tf)
        ts = np.linspace(0, t, 80)
        px = vx * ts; py = h + vy * ts - 0.5 * G * ts * ts
        if t > 0:
            for k in range(len(ts)):
                X, Y = scr(cam, px[k], py[k])
                if k == 0: c.move_to(X, Y)
                else: c.line_to(X, Y)
            c.set_source_rgba(*col, 0.85 * alpha); c.set_line_width(7); c.set_dash([16, 10]); c.stroke(); c.set_dash([])
        # launcher
        X0, Y0 = scr(cam, 0, h)
        c.save(); c.translate(X0, Y0 - 4); c.rotate(-ar)
        rrect(-10, -9, 70, 18, 8); c.set_source_rgba(*col, alpha); c.fill_preserve(); c.set_source_rgba(0, 0, 0, 0.3 * alpha); c.set_line_width(2); c.stroke()
        c.restore()
        # ball
        X, Y = scr(cam, px[-1] if t > 0 else 0, py[-1] if t > 0 else h)
        landed = tw >= tf
        c.new_sub_path(); c.arc(X, Y - (0 if landed else 0), 17, 0, 6.3); c.set_source_rgba(*col, alpha); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.9 * alpha); c.set_line_width(4); c.stroke()
        res.append((a, ci, rng_(a, h), tf, landed, X, Y))
    # angle labels at launch
    X0, Y0 = scr(cam, 0, h)
    if tw < 0.6:
        for j, (a, ci) in enumerate(zip(angles, cols)):
            ar = math.radians(a)
            text(f"{a}°", X0 + 120 * math.cos(ar), Y0 - 120 * math.sin(ar) - 6, 34, COLS[ci], alpha * (1 - ease(tw / 0.6)), 1, stroke=WHITE)
    return res

def results_panel(T, res, t0, y, title):
    a = fade(T, t0, None, 0.3)
    if a < 0.01: return
    order = sorted(res, key=lambda r: -r[2])
    pill(W / 2, y + 30 + 46 * len(order) / 2, 900, 120 + 70 * len(order), (0.05, 0.08, 0.18), 0.78 * a)
    text(title, W / 2, y + 10, 52, GOLD, a, 1)
    for i, r in enumerate(order):
        ai = a * fade(T, t0 + 0.15 * i)
        yy = y + 80 + i * 68
        c.new_sub_path(); c.arc(220, yy - 14, 16, 0, 6.3); c.set_source_rgba(*COLS[r[1]], ai); c.fill()
        text(f"{NAMES[r[1]]}  {r[0]}°", 260, yy, 40, WHITE, ai, 1, 'l')
        text(f"{r[2]:.1f} m", 860, yy, 40, WHITE, ai, 1, 'r')

def frame(T):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *SKY0); g.add_color_stop_rgb(1, *SKY1); c.set_source(g); c.paint()
    # soft clouds
    for i, (cx, cy, r) in enumerate([(200, 560, 60), (820, 470, 75), (560, 700, 45)]):
        x = (cx + T * (6 + i * 3)) % (W + 300) - 150
        for dx, dy, rr in [(0, 0, 1), (-0.9, 0.25, 0.7), (0.9, 0.25, 0.75)]:
            c.new_sub_path(); c.arc(x + dx * r, cy + dy * r, r * rr, 0, 6.3)
        c.set_source_rgba(1, 1, 1, 0.55); c.fill()
    r2 = T >= S2 - 0.4
    if not r2:
        res = scene(T, CAM1, R1A, R1C, L1, SLOW1, 1)
        text("SAME SPEED · 5 ANGLES", W / 2, 150, 56, WHITE, 1, 1)
        text("WHICH FLIES FARTHEST?", W / 2, 245, 76, GOLD, 1 - fade(T, RES1, None), 1)
        text("PICK YOUR COLOR", W / 2, 330, 50, WHITE, (1 - fade(T, L1 - 0.2, None)), 1)
        if T < L1:
            k = 3 - int(T / ((L1 - 0.2) / 3))
            if 1 <= k <= 3: text(str(k), W / 2, 520, 150, WHITE, 1, 1)
        if T >= L1 and T < RES1:
            text("GO!", W / 2, 520, 130, GOLD, 1 - fade(T, L1 + 0.5, None), 1)
        # landing flags
        for (a, ci, R, tf, landed, X, Y) in res:
            if landed:
                tl = L1 + tf * SLOW1
                c.rectangle(X - 2, Y - 70, 4, 70); c.set_source_rgb(*INK); c.fill()
                c.move_to(X + 2, Y - 70); c.line_to(X + 46, Y - 58); c.line_to(X + 2, Y - 46); c.close_path(); c.set_source_rgb(*COLS[ci]); c.fill()
        results_panel(T, res, RES1, 420, "45° WINS!")
        ta = fade(T, RES1 + 1.3, S2 - 0.5)
        if ta > 0:
            pill(W / 2, 1600, 960, 190, (0.05, 0.08, 0.18), 0.8 * ta)
            text("30° & 60° TIE!", W / 2, 1585, 60, WHITE, ta, 1)
            text("15° & 75° TIE TOO 🤯".replace(" 🤯", ""), W / 2, 1660, 50, GOLD, ta * fade(T, RES1 + 2.0), 1)
    else:
        a2 = fade(T, S2 - 0.4, None, 0.4)
        res = scene(T, CAM2, R2A, R2C, L2, SLOW2, 1)
        if T < L2 + 0.3:
            pill(W / 2, 330, 1000, 360, (0.05, 0.08, 0.18), 0.8 * (1 - fade(T, L2, None)))
            aa = a2 * (1 - fade(T, L2, None))
            text("NOW FROM A 40 m CLIFF…", W / 2, 230, 58, WHITE, aa, 1)
            text("IS 45° STILL THE BEST?", W / 2, 330, 70, GOLD, aa, 1)
            k = 3 - int((T - S2) / 0.95) if T > S2 else 3
            if 1 <= k <= 3: text(str(k), W / 2, 450, 90, WHITE, aa, 1)
        for (a, ci, R, tf, landed, X, Y) in res:
            if landed:
                c.rectangle(X - 2, Y - 60, 4, 60); c.set_source_rgb(*INK); c.fill()
                c.move_to(X + 2, Y - 60); c.line_to(X + 40, Y - 50); c.line_to(X + 2, Y - 40); c.close_path(); c.set_source_rgb(*COLS[ci]); c.fill()
        results_panel(T, res, E2, 230, "NOPE! 30° WINS")
        # final
        fa = fade(T, FIN, None, 0.4)
        if fa > 0.01:
            c.set_source_rgba(0.04, 0.06, 0.15, 0.82 * fa); c.rectangle(0, 0, W, H); c.fill()
            text("FLAT GROUND → 45°", W / 2, 720, 76, WHITE, fa, 1)
            text("FROM HIGHER UP → AIM LOWER", W / 2, 840, 64, GOLD, fa * fade(T, FIN + 0.7), 1)
            text("a lower angle keeps more forward speed", W / 2, 990, 44, (0.8, 0.88, 1), fa * fade(T, FIN + 1.4), 0)
            text("and the long drop gives it the airtime", W / 2, 1050, 44, (0.8, 0.88, 1), fa * fade(T, FIN + 1.4), 0)
            text("(no air resistance)", W / 2, 1700, 30, (0.7, 0.75, 0.85), fa * fade(T, FIN + 1.8), 0)
    # bottom counter: flight timer
    if T < FIN:
        if T < S2 - 0.4: tw = min(max((T - L1) / SLOW1, 0), max(flight(a, 0) for a in R1A)); rd = "ROUND 1/2 · FLAT"
        else: tw = min(max((T - L2) / SLOW2, 0), max(flight(a, HC) for a in R2A)); rd = "ROUND 2/2 · CLIFF"
        yb = 1800
        text(f"FLIGHT TIME  {tw:4.2f} s", W / 2, yb, 52, WHITE, 1, 1)
        text(rd + (" · SLOW-MO" if tw > 0 else ""), W / 2, yb + 60, 32, (0.9, 0.95, 1), 0.9, 1)
    fb = ease((T - (TEND - 0.8)) / 0.8)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()

# ---------------- audio ----------------
SR = 48000
def audio(path):
    N = int(TEND * SR); L = np.zeros(N); R_ = np.zeros(N)
    def add(sig, t, pan=0.0, g=1.0):
        i = int(t * SR); sig = sig[:max(0, N - i)]
        L[i:i + len(sig)] += sig * g * (1 - pan) / 1.4; R_[i:i + len(sig)] += sig * g * (1 + pan) / 1.4
    def steel(f, d=1.5):  # FM steel-drum-ish
        t = np.arange(int(d * SR)) / SR
        mod = 2.2 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 1.5 * t)
        return np.sin(2 * np.pi * f * t + mod) * np.exp(-t * 3.2) * np.minimum(t / 0.003, 1)
    rng = np.random.default_rng(12)
    def clap():
        t = np.arange(int(0.12 * SR)) / SR; n = rng.normal(0, 1, len(t))
        env = np.exp(-t * 40) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) * 50) * (t > 0.012)
        return np.diff(np.concatenate([[0], n])) * env * 0.5
    def fwip():
        t = np.arange(int(0.25 * SR)) / SR; n = np.convolve(rng.normal(0, 1, len(t)), np.ones(6) / 6, 'same')
        return (n * 2 + 0.6 * np.sin(2 * np.pi * (300 + 1500 * t) * t)) * np.exp(-t * 14)
    def thud():
        t = np.arange(int(0.35 * SR)) / SR
        return np.sin(2 * np.pi * (70 + 80 * np.exp(-t * 30)) * t) * np.exp(-t * 12) + 0.3 * rng.normal(0, 1, len(t)) * np.exp(-t * 60)
    F = [349.2, 392, 440, 523.3, 587.3, 698.5, 784, 880]   # F major pentatonic-ish
    def round_audio(L0, slow, angles, cols, h, cd0, cdstep):
        for k in range(3):
            add(clap(), cd0 + k * cdstep, g=0.8); add(steel(F[0] * (1 if k < 2 else 1), 0.4), cd0 + k * cdstep, g=0.25)
        add(steel(F[3], 0.8), L0, g=0.4)
        for j, (a, ci) in enumerate(zip(angles, cols)):
            pan = (j - (len(angles) - 1) / 2) / 3
            add(fwip(), L0 + 0.01 * j, pan=pan, g=0.45)
            tf = flight(a, h); n = int(tf * slow * SR); t = np.arange(n) / SR; tw = t / slow
            y = h + V * math.sin(math.radians(a)) * tw - 0.5 * G * tw * tw
            f = 260 + 22 * (y - h) + 60 * j
            ph = 2 * np.pi * np.cumsum(f) / SR
            tone = np.sin(ph + 0.4 * np.sin(2 * np.pi * 5.5 * t)) * 0.05 * np.minimum(t / 0.1, 1) * np.minimum((n - np.arange(n)) / 2400, 1)
            add(tone, L0, pan=pan)
            tl = L0 + tf * slow
            add(thud(), tl, pan=pan, g=0.6); add(steel(F[j + 2], 1.2), tl + 0.02, pan=pan, g=0.4)
    round_audio(L1, SLOW1, R1A, R1C, 0, 0.0, (L1 - 0.2) / 3)
    for k, f in enumerate([349.2, 440, 523.3, 698.5]): add(steel(f, 2.0), RES1 + 0.05 * k, g=0.35)
    add(steel(880, 0.8), RES1 + 1.3, g=0.3); add(steel(1046.5, 0.8), RES1 + 2.0, g=0.3)
    # whoosh transition
    t = np.arange(int(0.8 * SR)) / SR; add(np.convolve(rng.normal(0, 1, len(t)), np.ones(30) / 30, 'same') * np.sin(np.pi * t / 0.8) * 2, S2 - 0.6, g=0.5)
    round_audio(L2, SLOW2, R2A, R2C, HC, S2, 0.95)
    for k, f in enumerate([392, 493.9, 587.3, 784]): add(steel(f, 2.0), E2 + 0.05 * k, g=0.35)
    for k, f in enumerate([349.2, 440, 523.3, 659.3, 784]): add(steel(f, 3.5), FIN + 0.08 * k, g=0.33)
    tt = np.arange(int(4 * SR)) / SR
    add(sum(np.sin(2 * np.pi * f * tt) for f in (174.6, 261.6, 349.2)) * np.minimum(tt / 0.4, 1) * np.exp(-tt * 0.8) * 0.08, FIN + 0.5)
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
        print('TEND', TEND, 'RES1', RES1, 'S2', S2, 'L2', L2, 'E2', E2, 'FIN', FIN, [round(rng_(a, HC), 1) for a in R2A])
    else:
        out = sys.argv[2]; wav = out + '.wav'; audio(wav)
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                              '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        for f in range(NF):
            frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
        p.stdin.close(); p.wait(); os.remove(wav)
        print('TEND', TEND)

"""Newton's cannon: throw a ball sideways from a 400 km tower, faster and faster, until it never lands.
Real point-mass gravity (GM Earth, no air, no rotation), tower top at r = 6771 km: circular 7.67 km/s, escape 10.85 km/s.
usage: render.py keys OUTDIR t1 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"; TEND = 31.0; NF = int(TEND * FPS); SR = 48000
GM, RE, HT = 398600.0, 6371.0, 400.0; R0 = RE + HT
VC = math.sqrt(GM / R0)
CX, CY, PR = 540, 1000, 330           # planet on screen
K = PR / RE
NAVY = (0.05, 0.16, 0.20); CREAM = (1, 0.94, 0.82); CORAL = (1, 0.42, 0.33); GOLD = (1, 0.77, 0.28); MINT = (0.50, 0.92, 0.76); PINK = (1, 0.62, 0.74); SKY = (0.45, 0.80, 1.0); DARK = (0.04, 0.10, 0.13)
def simulate(v, tmax=40000):
    x, y, vx, vy = 0., R0, v, 0.; dt = 4.; P = [(x, y)]; t = 0
    def acc(x, y): r3 = (x * x + y * y) ** 1.5; return -GM * x / r3, -GM * y / r3
    ax, ay = acc(x, y); land = None; ang = 0; pa = 0
    while t < tmax:
        vx += ax * dt / 2; vy += ay * dt / 2; x += vx * dt; y += vy * dt; ax, ay = acc(x, y); vx += ax * dt / 2; vy += ay * dt / 2; t += dt; P.append((x, y))
        a = math.atan2(x, y) % (2 * math.pi)
        if math.hypot(x, y) <= RE: land = a * RE; break
        if t > 600 and a < pa and v < 10.9: break          # one full lap
        pa = a
    return np.array(P), t, land
# speed, launch video time, flight video duration, colour
SH = [(2.0, 0.45, 0.9, CORAL), (4.0, 3.3, 1.3, GOLD), (6.0, 6.1, 1.9, MINT), (7.0, 9.6, 2.4, PINK), (VC, 15.0, 6.0, CREAM), (11.0, 23.6, 3.6, SKY)]
SIM = [simulate(s[0]) for s in SH]
QT = 12.9; BACK = 21.0; ESC = 23.0; FIN = 27.1
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def seg(T, a, b): return ease((T - a) / (b - a))
def fade(T, a, b=None, d=0.2): return seg(T, a, a + d) * (1 - seg(T, b, b + d) if b else 1)
def text(s, x, y, size, rgb, a=1, anchor='c', maxw=W - 90, o=True):
    if a <= .01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    c.move_to(x - {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor] - e.x_bearing, y); c.text_path(s)
    if o: c.set_source_rgba(*DARK, .8 * a); c.set_line_width(size * .16); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
rg = np.random.default_rng(12); ST = rg.uniform(0, 1, (110, 3))
def blob(lat_r, ang, size, seed, squash=1.):
    r = np.random.default_rng(seed); n = 11; pts = []
    for k in range(n):
        a = 2 * math.pi * k / n; q = size * r.uniform(.6, 1.15); pts.append((lat_r * math.cos(ang) + q * math.cos(a), lat_r * math.sin(ang) + q * math.sin(a) * squash))
    c.move_to(*[(pts[-1][i] + pts[0][i]) / 2 for i in (0, 1)])
    for k in range(n):
        p = pts[k]; q = pts[(k + 1) % n]; m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); x0, y0 = c.get_current_point()
        c.curve_to(x0 + (p[0] - x0) * .66, y0 + (p[1] - y0) * .66, m[0] + (p[0] - m[0]) * .66, m[1] + (p[1] - m[1]) * .66, *m)
    c.close_path(); c.fill()
def background(T):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.04, 0.12, 0.17); g.add_color_stop_rgb(.55, 0.07, 0.27, 0.31); g.add_color_stop_rgb(1, 0.30, 0.20, 0.27); c.set_source(g); c.paint()
    for k in range(5, 0, -1):                                 # poster rings
        c.arc(CX, CY, 330 + k * 125, 0, 6.3); c.set_source_rgba(0.6, 0.95, 0.9, .035); c.fill()
    for x, y, s in ST:
        r = 2 + 4 * s; a = .25 + .5 * (.5 + .5 * math.sin(T * 1.7 + s * 50)); X, Y = x * W, y * H
        c.move_to(X, Y - r * 2); c.line_to(X + r * .5, Y); c.line_to(X, Y + r * 2); c.line_to(X - r * .5, Y); c.close_path(); c.set_source_rgba(*CREAM, a * s); c.fill()
def planet(T):
    g = cairo.RadialGradient(0, 0, PR * .9, 0, 0, PR * 1.16); g.add_color_stop_rgba(0, .5, 1, .9, .40); g.add_color_stop_rgba(1, .5, 1, .9, 0); c.set_source(g); c.arc(0, 0, PR * 1.16, 0, 6.3); c.fill()
    c.save(); c.arc(0, 0, PR, 0, 6.3); c.set_source_rgb(0.13, 0.50, 0.62); c.fill_preserve(); c.clip()
    c.set_source_rgb(0.98, 0.72, 0.42)
    for a, r, s, sd in ((.5, 205, 110, 3), (2.2, 215, 100, 5), (3.6, 190, 85, 8), (4.9, 225, 95, 11), (5.8, 250, 60, 14), (1.4, 270, 55, 17)): blob(r, a, s, sd)
    c.set_source_rgb(0.97, 0.97, 0.93); blob(0, 0, 78, 21)
    c.set_source_rgba(0.02, 0.08, 0.14, .28); c.arc(0, 0, PR, 0, 6.3); c.arc_negative(-85, -60, PR * 1.02, 6.3, 0); c.fill()
    c.restore()
def tower():
    top = R0 * K; c.move_to(-17, -PR + 4); c.line_to(-6, -top + 3); c.line_to(6, -top + 3); c.line_to(17, -PR + 4); c.close_path(); c.set_source_rgb(*CREAM); c.fill()
def thrower(T, rec, z):   # small round catapult robot sitting on tower, recoil rec, constant-ish size
    c.save(); c.translate(-20 - 16 * rec, -R0 * K - 12); c.rotate(0)
    c.rectangle(-22, -13, 52, 26); c.set_source_rgb(*CORAL); c.fill_preserve(); c.set_source_rgb(*DARK); c.set_line_width(3); c.stroke()
    c.rectangle(24, -17, 9, 34); c.set_source_rgb(*CREAM); c.fill_preserve(); c.set_source_rgb(*DARK); c.stroke()
    c.arc(-22, 0, 17, 0, 6.3); c.set_source_rgb(*GOLD); c.fill_preserve(); c.set_source_rgb(*DARK); c.stroke()
    c.restore()
def cam(T):
    """zoom, focus x, focus y (planet coords px)"""
    top = -R0 * K
    z0 = 2.9 - .9 * seg(T, 3.0, 3.8) - .62 * seg(T, 5.9, 7.2) - .20 * seg(T, 9.3, 10.5) - .07 * seg(T, 13, 15)
    w = 1 - seg(T, 5.9, 7.2); fx, fy = 95 * w, (top + 60) * w
    if T > ESC: z0 = 1.11 * math.exp(math.log(.27 / 1.11) * seg(T, 23.7, 26.6)); fx = 560 * seg(T, 23.7, 26.6)
    if T > FIN - .3: u = seg(T, FIN - .3, FIN + 1.0); z0 = .27 + (1.0 - .27) * u; fx = 560 * (1 - u)
    return z0, fx, fy
def prog(i, T):
    s = SH[i]; return min(max((T - s[1]) / s[2], 0), 1) if T >= s[1] else -1
def trail(i, T, a=1, z=1.):
    u = prog(i, T)
    if u < 0: return
    P = SIM[i][0]; n = int(u * (len(P) - 1)); col = SH[i][3]
    st = max(1, n // 260); Q = list(P[:n + 1:st]) + [P[n]]
    c.move_to(Q[0][0] * K, -Q[0][1] * K); [c.line_to(x * K, -y * K) for x, y in Q[1:]]
    c.set_line_cap(1); c.set_source_rgba(*col, .25 * a); c.set_line_width(16 / z ** .7); c.stroke_preserve(); c.set_source_rgba(*col, .95 * a); c.set_line_width(5.5 / z ** .85); c.stroke()
    x, y = P[n][0] * K, -P[n][1] * K
    if SIM[i][2] and u >= 1:
        t = T - SH[i][1] - SH[i][2]; r = 9 / z ** .6
        if t < .7: c.arc(x, y, r * (1 + 7 * t), 0, 6.3); c.set_source_rgba(*CREAM, (1 - t / .7)); c.set_line_width(5 / z); c.stroke()
        c.arc(x, y, r, 0, 6.3); c.set_source_rgba(*col, a); c.fill_preserve(); c.set_source_rgba(*DARK, a); c.set_line_width(2.5 / z); c.stroke()
        return
    if i == 4 and T > SH[4][1] + SH[4][2]:
        th = 2 * math.pi * (T - SH[4][1] - SH[4][2]) / SH[4][2]; x, y = R0 * K * math.sin(th), -R0 * K * math.cos(th)
    r = 15 / z ** .75; g = cairo.RadialGradient(x, y, 0, x, y, r * 2.8); g.add_color_stop_rgba(0, *col, .8 * a); g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.arc(x, y, r * 2.8, 0, 6.3); c.fill()
    c.arc(x, y, r, 0, 6.3); c.set_source_rgba(*CREAM, a); c.fill_preserve(); c.set_source_rgba(*col, a); c.set_line_width(4 / z ** .7); c.stroke()
def frame(T):
    background(T); z, fx, fy = cam(T)
    c.save(); sh = sum(14 * math.exp(-(T - s[1]) * 9) * math.sin((T - s[1]) * 80) for s in SH if 0 < T - s[1] < .6)
    c.translate(CX, CY + sh); c.scale(z, z); c.translate(-fx, -fy)
    planet(T); tower()
    fa = fade(T, FIN + .2, None, .6)
    for i in range(6):
        a = 1.0
        if i < 4 and T > SH[4][1]: a = .45 + .5 * fa
        if i == 5 and T > FIN: a = 1
        trail(i, T, a, z)
    rec = sum(math.exp(-(T - s[1]) * 6) for s in SH if T >= s[1]); thrower(T, min(rec, 1), z)
    for s in SH:
        t = T - s[1]
        if 0 <= t < .35:
            c.arc(22 + 40 * t, -R0 * K - 12, 10 + 60 * t, 0, 6.3); c.set_source_rgba(*CREAM, .8 * (1 - t / .35)); c.fill()
    c.restore()
    # ----- headline -----
    if T < QT:
        text("THROW A BALL", W / 2, 180, 104, CREAM, fade(T, -1, 2.9)); text("SO FAST IT NEVER LANDS", W / 2, 282, 74, GOLD, fade(T, -1, 2.9))
        for i in range(4):
            s = SH[i]; nx = SH[i + 1][1] if i < 3 else QT; tl = s[1] + s[2]; km = int(round(SIM[i][2] / 10) * 10)
            if i: a = fade(T, s[1] - .25, nx - .45, .15); text(("FASTER.", "", "EVEN FASTER…", "ALMOST…")[i] if i != 1 else "FASTER.", W / 2, 180, 100, CREAM, a)
            b = fade(T, tl, nx - .45, .1); zz = 1 + .3 * math.exp(-max(T - tl, 0) * 8)
            text(f"LANDS {km:,} km AWAY", W / 2, 400 if i == 0 else 300, 72 * zz, s[3], b)
    elif T < BACK:
        text("SLOWEST SPEED", W / 2, 170, 88, CREAM, fade(T, QT, 17.0)); text("THAT NEVER LANDS?", W / 2, 268, 84, GOLD, fade(T, QT, 17.0))
        for k, s in enumerate(("7.7 km/s", "9 km/s", "11 km/s")):
            a = fade(T, QT + .25 + .13 * k, 14.9); x = 200 + 340 * k
            c.rectangle(x - 150, 1480, 300, 100); c.set_source_rgba(*(CORAL, GOLD, SKY)[k], a); c.fill(); text(s, x, 1548, 52, DARK, a, o=False)
        text("falling…", W / 2, 180, 84, CREAM, fade(T, 17.2, 18.5)); text("…and missing the ground", W / 2, 280, 70, GOLD, fade(T, 17.8, 20.7))
        text("STILL FALLING…", W / 2, 180, 84, CREAM, fade(T, 18.7, 20.7))
    elif T < ESC:
        p = 1 + .3 * math.exp(-(T - BACK) * 8); a = fade(T, BACK, ESC - .2, .08)
        text("IT CAME BACK!", W / 2, 180, 112 * p, GOLD, a); text(f"around the world in {SIM[4][1] / 60:.0f} minutes", W / 2, 285, 60, CREAM, a)
    elif T < FIN:
        a = fade(T, ESC, FIN - .2); text("AND AT 11 km/s?", W / 2, 180, 100, CREAM, a); text("GONE. FOREVER.", W / 2, 295, 88, SKY, fade(T, 25.3, FIN - .2, .12))
    else:
        text("AN ORBIT IS JUST", W / 2, 170, 88, CREAM, fade(T, FIN + .2)); text("FALLING AND MISSING", W / 2, 275, 84, GOLD, fade(T, FIN + .7))
        text("the Moon is doing it right now", W / 2, 1640, 58, MINT, fade(T, FIN + 1.6)); text("no air, no spin · thrown from 400 km up", W / 2, 1715, 34, (.75, .8, .82), fade(T, FIN + 1.9))
    # ----- speedometer -----
    if T < FIN:
        a = fade(T, -1, FIN - .25); i = max([k for k in range(6) if T >= SH[k][1] - .9] or [0]); tgt = SH[i][0]; prv = SH[i - 1][0] if i else 2.0
        v = prv + (tgt - prv) * seg(T, SH[i][1] - .9, SH[i][1] - .1); col = SH[i][3]
        if QT < T < SH[4][1] - .9: lab = "? km/s"
        else: lab = f"{v:.1f} km/s"
        x0, w = 120, 840; y = 1760
        c.rectangle(70, y - 100, 940, 190); c.set_source_rgba(*DARK, .78 * a); c.fill()
        c.set_line_cap(1); c.move_to(x0, y + 45); c.line_to(x0 + w, y + 45); c.set_source_rgba(*DARK, .8 * a); c.set_line_width(26); c.stroke()
        c.move_to(x0, y + 45); c.line_to(x0 + w * v / 11.5, y + 45); c.set_source_rgba(*col, a); c.set_line_width(18); c.stroke()
        text("THROW SPEED", x0 - 8, y - 5, 40, CREAM, a, 'l'); text(lab, x0 + w + 8, y, 84, col, a, 'r')
    fb = ease((T - (TEND - .6)) / .6)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()
# ---------- audio: space-age theremin gliding with altitude + vibraphone in B-flat lydian, soft cannon "poomp" ----------
def audio(path):
    from scipy.signal import butter, lfilter, fftconvolve
    N = int(TEND * SR); L = np.zeros(N); Rr = np.zeros(N); rn = np.random.default_rng(2)
    def add(s, t, g=1., pan=0.):
        i = int(t * SR); s = s[:max(0, N - i)]; L[i:i + len(s)] += s * g * (1 - pan * .6); Rr[i:i + len(s)] += s * g * (1 + pan * .6)
    def tt(d): return np.arange(int(d * SR)) / SR
    BB = 116.54; sc = [0, 2, 4, 6, 7, 9, 11]
    def nt(k): return BB * 2 ** ((sc[k % 7] + 12 * (k // 7)) / 12)
    def vib(f, d=2.2): t = tt(d); return (np.sin(2 * np.pi * f * t) + .25 * np.sin(8 * np.pi * f * t) * np.exp(-t * 9)) * np.exp(-t * 1.7) * (1 + .25 * np.sin(2 * np.pi * 5.5 * t)) * np.minimum(t / .003, 1)
    def bp(s, a, b): q, w = butter(2, [a / (SR / 2), b / (SR / 2)], 'band'); return lfilter(q, w, s)
    def ther(fs_, d):
        n = int(d * SR); f = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(fs_)), fs_); t = np.arange(n) / SR; f = f * (1 + .012 * np.sin(2 * np.pi * 6 * t) * np.minimum(t / .5, 1))
        ph = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(ph) + .28 * np.sin(2 * ph) + .1 * np.sin(3 * ph)) * np.minimum(1, t / .05) * np.minimum(1, (d - t) / .08)
    # walking swing vibes; phrase order changes per section
    prog_ = [(0, 2, 4, 6), (3, 5, 7, 9), (1, 3, 5, 7), (4, 6, 8, 10)]; b = .5; j = 0; t = .45
    while t < FIN - .3:
        ch = prog_[(j // 4) % 4]; quiet = QT < t < SH[4][1]
        add(vib(nt(ch[j % 4] + 7), 1.5), t, .10 if quiet else .17, .5 - (j % 4) * .33)
        if j % 2 == 0: x = tt(.4); add(np.sin(2 * np.pi * nt(ch[0]) / 2 * x * 1.) * np.exp(-x * 6), t, .30)
        if j % 2 and not quiet: x = tt(.07); add(bp(rn.normal(0, 1, len(x)), 5000, 11000) * np.exp(-x * 70), t + b * .0, .16, .3)
        j += 1; t += b
    for i, (v, t0, d, col) in enumerate(SH):
        x = tt(.9); add(np.sin(2 * np.pi * (60 * x + 9 * (1 - np.exp(-x * 14)))) * np.exp(-x * 6) + .5 * bp(rn.normal(0, 1, len(x)), 200, 1800) * np.exp(-x * 11), t0, .9)
        x = tt(.75); add(np.sin(2 * np.pi * np.cumsum(180 + 260 * (x / .75) ** 2) / SR * (1 + .1 * i)) * (x / .75) ** 2, max(t0 - .75, 0) if t0 > .75 else 0, .22 if t0 > .75 else 0)
        P = SIM[i][0]; al = np.hypot(P[:, 0], P[:, 1]) - RE
        if i < 4:
            add(ther(260 + 420 * np.clip(al / HT, 0, 1) + 30 * i, d), t0, .20, .2)
            q = tt(.5); add(bp(rn.normal(0, 1, len(q)), 400, 3000) * np.exp(-q * 9), t0 + d, .7, .3); add(vib(nt(14 - i), 1.2), t0 + d, .3)
        elif i == 4:
            add(ther(nt(14) * (1 + .10 * np.sin(np.linspace(0, 6 * np.pi, 400))), d), t0, .17)
            for k in range(12): add(vib(nt(7 + k), 1.), t0 + k * d / 12, .13, math.sin(k))
        else: add(ther(np.geomspace(300, 2100, 100), d) * np.linspace(1, 0, int(d * SR)), t0, .24, .5)
    for k, n in enumerate((0, 4, 7, 9, 11, 14, 18)): add(vib(nt(n + 7) if n else nt(0), 2.8), BACK + .03 * k, .30, -.6 + .2 * k)
    for k in range(3): add(vib(nt(21 + k), .5), QT + .25 + .13 * k, .25)
    x = tt(TEND - FIN); add(sum(np.sin(2 * np.pi * nt(n) * x * (1 + .0007 * n)) for n in (0, 4, 9, 11)) * np.minimum(x / .7, 1) * .09, FIN)
    for k, n in enumerate((7, 10, 11, 14, 17, 21)): add(vib(nt(n), 3), FIN + .2 + .28 * k, .28, -.5 + .2 * k)
    ir = rn.normal(0, 1, int(1.6 * SR)) * np.exp(-np.arange(int(1.6 * SR)) / SR * 4); ir /= np.sqrt((ir ** 2).sum())
    L = L + .22 * fftconvolve(L, ir)[:N]; Rr = Rr + .22 * fftconvolve(Rr, np.roll(ir, 700))[:N]
    S = np.stack([L, Rr], 1); S /= np.percentile(np.abs(S), 99.8); S = np.tanh(S * 1.1); S *= .9 / np.abs(S).max(); S[-int(.7 * SR):] *= np.linspace(1, 0, int(.7 * SR))[:, None]
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32767).astype(np.int16).tobytes())
def main():
    if sys.argv[1] == 'keys':
        for s, m in zip(SH, SIM): print(s[0], m[1] / 60, m[2])
        od = sys.argv[2]; os.makedirs(od, exist_ok=True)
        for ts in sys.argv[3:]: frame(float(ts)); surf.write_to_png(f"{od}/k_{float(ts):05.1f}.png")
        return
    out = sys.argv[2]; wav = out + '.wav'; audio(wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF): frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait(); os.remove(wav)
if __name__ == '__main__': main()

"""Horizontal 'stacked ball drop' for the Friday best-of (1280x720, 30 fps, ~110 s).
2..6 stacked balls dropped from 1 m; guess how high the top ball flies; slow motion at the impact,
camera zooms out to follow the top ball. Ideal sequential elastic collisions (restitution E on the floor).
Usage: python3 recop_stack.py OUTDIR [--stills]"""
import sys, os, math, numpy as np, cairo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'domino'))
from hv_h import *
TAU = 2 * math.pi
G = 9.81; E = 0.92; MR = 0.12; HD = 1.0
RAD = [0.13, 0.085, 0.058, 0.040, 0.028, 0.020]
GY = 650
ROUNDS = [2, 3, 4, 5, 6]
PAL = [(0.98, 0.62, 0.42), (0.55, 0.85, 0.78), (1.0, 0.85, 0.45), (0.72, 0.62, 1.0), (1.0, 0.55, 0.70), (0.60, 0.80, 1.0)]
CREAM = (0.99, 0.95, 0.88); ACC = (1.0, 0.80, 0.45)


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def sim(n):
    r = RAD[:n]
    z0 = [r[i] + sum(2 * x for x in r[:i]) for i in range(n)]      # resting centre heights
    v0 = math.sqrt(2 * G * HD); tdrop = v0 / G
    vel = [-v0] * n; vel[0] = v0 * E
    m = [MR ** i for i in range(n)]
    for i in range(n - 1):
        m1, m2, u1, u2 = m[i], m[i + 1], vel[i], vel[i + 1]
        vel[i] = ((m1 - m2) * u1 + 2 * m2 * u2) / (m1 + m2)
        vel[i + 1] = ((m2 - m1) * u2 + 2 * m1 * u1) / (m1 + m2)
    top = vel[-1] ** 2 / (2 * G)
    return dict(n=n, r=r, z0=z0, vel=vel, tdrop=tdrop, top=top, tup=vel[-1] / G)


SIMS = [sim(n) for n in ROUNDS]
for s in SIMS: print(s['n'], 'balls: top ball rises', round(s['top'], 2), 'm above its start, v', round(s['vel'][-1], 2))


def zball(s, i, tl):
    """centre height of ball i at physical time tl after release"""
    base = s['z0'][i] + HD
    if tl <= s['tdrop']: return base - 0.5 * G * max(tl, 0) ** 2
    t = tl - s['tdrop']; z = s['z0'][i]; v = s['vel'][i]; r = s['r'][i]
    if i == s['n'] - 1:
        return z + v * t - 0.5 * G * t * t if v * t - 0.5 * G * t * t > -z + r else r + 0.0
    # lower balls: bounce on the floor with restitution, lightly
    zz = z - r; vv = v
    while True:
        disc = vv * vv + 2 * G * zz
        tg = (vv + math.sqrt(max(disc, 0))) / G
        if t < tg: return r + zz + vv * t - 0.5 * G * t * t
        t -= tg; vv = math.sqrt(max(disc, 0)) * 0.6; zz = 0.0
        if vv < 0.3: return r


# ---------------- timeline: physical time mapped through a slow-motion curve
INTRO = 3.2; GUESS = 4.2; OUT_ = 4.2
rounds = []; T = 4.5   # 4.5 s hook card
for k, s in enumerate(SIMS):
    tphys_end = s['tdrop'] + 2 * s['tup'] + 0.3
    # time warp: real seconds per physical second: 2.5x slow before impact, 10x around impact, 2x for the flight
    ph = np.linspace(0, tphys_end, 4000)
    rate = 2.5 + 7.5 * np.exp(-((ph - s['tdrop']) / 0.05) ** 2)
    fr = min(1.6, 2.8 / s['tup'])
    rate = np.where(ph > s['tdrop'] + 0.05, np.maximum(fr + 7.5 * np.exp(-((ph - s['tdrop']) / 0.05) ** 2), fr + 0.9 * np.exp(-(ph - s['tdrop']) / (0.4 * max(1, s['tup'] / 2)))), rate)
    real = np.concatenate([[0], np.cumsum(rate[1:] * np.diff(ph))])
    s.update(ph=ph, real=real)
    t0 = T; ts = t0 + INTRO + GUESS; te = ts + real[-1] + OUT_
    s.update(t0=t0, ts=ts, te=te, k=k); rounds.append(s); T = te
FIN0 = T; DUR = round(FIN0 + 9.0, 2); NF = int(round(DUR * FPS))
print('dur', DUR)


def phys(s, t):
    return float(np.interp(t - s['ts'], s['real'], s['ph'])) if t > s['ts'] else 0.0


def guesses(s):
    x = s['top'] / HD
    opts = [max(1.5, x * 0.35), x, x * 2.6]
    rot = s['k'] % 3
    opts = opts[rot:] + opts[:rot]
    return opts


def fx(x): return f'×{x:.0f}' if x >= 10 else f'×{x:.1f}'


BG = [rgb('#102028'), rgb('#0a1620'), rgb('#050a12')]
BG2 = [rgb('#2a4048'), rgb('#18283a'), rgb('#0a1222')]
rs0 = np.random.default_rng(3)
STARS = [(rs0.uniform(0, W), rs0.uniform(0, GY), rs0.uniform(0.15, 0.55), rs0.uniform(1, 2)) for _ in range(120)]


def lerpc(cols, u):
    u = min(max(u, 0), 1) * (len(cols) - 1); i = min(int(u), len(cols) - 2); f = u - i
    return tuple(cols[i][j] + (cols[i + 1][j] - cols[i][j]) * f for j in range(3))


CAM = {}


def frame(c, f):
    t = f / FPS
    if t < 4.5:
        c.set_source_rgb(*BG2[0]); c.paint()
        text(c, 'STACK BALLS. DROP THEM.', 640, 300, 60, (*CREAM, ease((t - 0.3) / 0.5)), font='Archivo Black')
        text(c, 'the smallest one on top gets a huge kick', 640, 370, 32, (*ACC, ease((t - 1.0) / 0.5)), weight=1)
        text(c, 'each ball ~8× lighter than the one below · dropped from 1 m', 640, 420, 24, (*CREAM, 0.75 * ease((t - 1.6) / 0.5)), weight=0)
        if t > 3.9: c.set_source_rgba(0, 0, 0, ease((t - 3.9) / 0.6)); c.paint()
        return
    if t >= FIN0:
        u = t - FIN0
        c.set_source_rgb(*BG2[1]); c.paint()
        text(c, 'THE STACKED BALL DROP', 640, 150, 50, (*CREAM, ease(u / 0.5)), font='Archivo Black')
        for i, s in enumerate(rounds):
            y = 240 + i * 66; a = ease((u - 0.6 - 0.5 * i) / 0.4)
            for j in range(s['n']):
                rr = 8 + 14 * (s['n'] - j) / s['n']
                c.arc(330 + j * 42, y - 12, rr * 0.8, 0, TAU); c.set_source_rgba(*PAL[j], a); c.fill()
            text(c, f"{s['n']} BALLS", 640, y, 32, (*CREAM, a), font='Archivo Black')
            text(c, f"{fx(s['top'] / HD)} higher  ·  {s['top']:.1f} m", 930, y, 30, (*ACC, a), weight=1)
        text(c, 'ideal elastic collisions · real balls lose some energy', 640, 650, 20, (*CREAM, 0.6 * ease((u - 3.5) / 0.5)), weight=0)
        if DUR - t < 0.8: c.set_source_rgba(0, 0, 0, ease((0.8 - (DUR - t)) / 0.8)); c.paint()
        return
    s = next(x for x in rounds if t < x['te'])
    n = s['n']; tl = phys(s, t)
    zs = [zball(s, i, tl) for i in range(n)]
    ztop = zs[-1] + s['r'][-1]
    need = max(ztop + 0.4, 3.3)
    target = min(300.0, 540 / need)
    key = s['k']
    if key not in CAM or t - CAM[key][1] > 0.2 or t < s['t0'] + 0.05: CAM[key] = [math.log(target), t]
    cl = CAM[key][0]; cl += (math.log(target) - cl) * (1 - math.exp(-(t - CAM[key][1]) / 0.35)); CAM[key] = [cl, t]
    sc = math.exp(cl)
    hh = math.log10(max(ztop, 1)); u = min(hh / 1.6, 1)
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, *lerpc(BG, u)); g.add_color_stop_rgb(1, *lerpc(BG2, u)); c.set_source(g); c.paint()
    sa = ease((hh - 0.9) / 0.8)
    for x, y, a, r in STARS:
        if sa > 0: c.set_source_rgba(0.9, 0.93, 1, a * sa); c.arc(x, y, r, 0, TAU); c.fill()
    # height rulers
    for step in (0.5, 1, 5, 10, 50):
        px = step * sc
        if px < 40 or px > 400: continue
        al = min(1, (px - 40) / 40) * 0.5
        k = 1
        while GY - k * step * sc > 115 and k < 80:
            y = GY - k * step * sc
            c.set_source_rgba(*CREAM, 0.10 * al); c.rectangle(0, y - 1, W, 2); c.fill()
            lbl = f'{k * step:g} m'
            text(c, lbl, 24, y - 6, 18, (*CREAM, 0.7 * al), align='l', weight=0)
            k += 1
    c.set_source_rgb(*rgb('#1a2a30')); c.rectangle(0, GY, W, H - GY); c.fill()
    c.set_source_rgba(*CREAM, 0.15); c.rectangle(0, GY, W, 3); c.fill()
    # peak marker line
    tpk = s['tdrop'] + s['tup']
    if tl > tpk - 0.05:
        zp = s['z0'][-1] + s['top']; y = GY - (zp + s['r'][-1]) * sc
        a = ease((tl - tpk + 0.05) / 0.2) * (1 - ease((t - s['te'] + 0.8) / 0.5))
        c.set_source_rgba(*ACC, 0.8 * a); c.set_line_width(3); c.set_dash([12, 10]); c.move_to(300, y); c.line_to(980, y); c.stroke(); c.set_dash([])
        text(c, f"{zp + s['r'][-1]:.1f} m", 1000, y + 8, 26, (*ACC, a), align='l', font='Archivo Black')
    # balls
    for i in range(n):
        r = s['r'][i] * sc; rr = max(r, 3.5); y = GY - zs[i] * sc
        col = PAL[(i + s['k']) % len(PAL)]
        sh = max(0, 1 - (zs[i] - s['r'][i]) / 3)
        c.save(); c.translate(640, GY + 3); c.scale(1, 0.25); c.arc(0, 0, rr * 1.2, 0, TAU); c.restore(); c.set_source_rgba(0, 0, 0, 0.35 * sh); c.fill()
        gr = cairo.RadialGradient(640 - rr * 0.35, y - rr * 0.35, rr * 0.1, 640, y, rr)
        gr.add_color_stop_rgb(0, 1, 0.98, 0.94); gr.add_color_stop_rgb(1, col[0] * 0.7, col[1] * 0.7, col[2] * 0.72)
        c.set_source(gr); c.arc(640, y, rr, 0, TAU); c.fill()
        if i == n - 1 and r < 8:
            c.set_source_rgba(*col, 0.5); c.set_line_width(3); c.arc(640, y, rr + 6, 0, TAU); c.stroke()
    # HUD
    tlr = t - s['t0']
    text(c, f"ROUND {s['k'] + 1} / {len(rounds)}  ·  {n} BALLS", 40, 50, 30, (*CREAM, 0.85), align='l', font='Archivo Black')
    text(c, 'dropped from 1 m', 40, 84, 22, (*ACC, 0.8), align='l', weight=1)
    if s['ts'] < t < s['te']:
        text(c, f'TOP BALL  {max(ztop, 0):.1f} m', 1240, 50, 30, (*CREAM, 0.85), align='r', font='Archivo Black')
    q = popup_alpha(tlr, 0.2, INTRO + GUESS + 0.3)
    if q > 0:
        text(c, f'{n} BALLS: HOW HIGH WILL THE TOP ONE FLY?', 640, 170, 44, (*CREAM, q), font='Archivo Black', stroke=(0.03, 0.05, 0.08, 0.7 * q))
    if INTRO < tlr < INTRO + GUESS + 0.3:
        ga = popup_alpha(tlr, INTRO, INTRO + GUESS + 0.3)
        for i, x in enumerate(guesses(s)):
            xx = 640 + (i - 1) * 240
            c.set_source_rgba(0.03, 0.05, 0.08, 0.6 * ga); rrect(c, xx - 95, 200, 190, 70, 16); c.fill()
            c.set_source_rgba(*ACC, 0.85 * ga); c.set_line_width(3); rrect(c, xx - 95, 200, 190, 70, 16); c.stroke()
            text(c, fx(x), xx, 252, 40, (*CREAM, ga), font='Archivo Black')
        cd = 3 - int((tlr - INTRO - 1.0) // 1.0)
        if 1 <= cd <= 3 and tlr > INTRO + 1.0: text(c, str(cd), 640, 335, 50, (*CREAM, 0.85 * ga), font='Archivo Black')
    if tl > tpk:
        a = popup_alpha(t, s['ts'] + np.interp(tpk, s['ph'], s['real']), s['te'] - 0.6)
        text(c, f"{fx(s['top'] / HD)} HIGHER!", 640, 170, 64, (*ACC, a), font='Archivo Black', stroke=(0.03, 0.05, 0.08, 0.7 * a))
    if t > s['te'] - 0.5: c.set_source_rgba(0, 0, 0, ease((t - s['te'] + 0.5) / 0.5)); c.paint()
    if t < s['t0'] + 0.4: c.set_source_rgba(0, 0, 0, 1 - ease((t - s['t0']) / 0.4)); c.paint()


def audio(path):
    A = Audio(DUR); rg = np.random.default_rng(5)
    root = 52; SC = [0, 2, 4, 6, 7, 9, 11]   # E lydian

    def nt(i): return nfreq(root + SC[i % 7] + 12 * (i // 7))
    A.add(pad([nt(0) / 2, nt(4) / 2, nt(2)], 4.6, 0.07), 0, 1)
    for j in range(3): A.add(bell(nt(7 + 2 * j), 1.5, 0.6, ratio=2.0), 0.4 + 0.35 * j, 0.25)
    for s in rounds:
        A.add(pad([nt(s['k']) / 2, nt(s['k'] + 4) / 2], s['te'] - s['t0'], 0.06, att=1.5), s['t0'], 1)
        for j in range(3): A.add(bell(1400, 0.15, 0.04, ratio=1.41, idx=1.0), s['t0'] + INTRO + 1.0 + j, 0.32)
        tim = s['ts'] + float(np.interp(s['tdrop'], s['ph'], s['real']))
        for i in range(s['n']):
            f = 300 * (RAD[0] / RAD[i]) ** 0.7
            tt = env_t(0.25); sig = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.05) + rg.normal(0, 1, len(tt)) * np.exp(-tt / 0.004) * 0.4
            A.add(sig, tim + 0.09 * i, 0.5, pan=-0.2 + 0.1 * i)
        A.add(thump(60, 0.6, 0.2), tim, 0.5)
        # rising whoosh while the top ball climbs
        tpk = s['tdrop'] + s['tup']; tp = s['ts'] + float(np.interp(tpk, s['ph'], s['real']))
        d = max(tp - tim, 0.3); tt = env_t(d); fs = 200 * 2 ** (2.2 * tt / d)
        sig = np.sin(2 * np.pi * np.cumsum(fs) / SR) * np.sin(np.pi * tt / d) ** 2
        A.add(sig, tim, 0.12)
        for j in range(3): A.add(bell(nt(7 + s['k'] + 2 * j), 2.0, 0.8, ratio=3.5), tp + 0.12 * j, 0.24, pan=-0.3 + 0.3 * j)
        tl = s['ts'] + float(s['real'][-1]) - 0.3
        A.add(bell(nt(2), 1.0, 0.3, ratio=4.0), tl, 0.2)
    for i in range(len(rounds) + 1): A.add(bell(nt(4 + i), 2.0, 0.8, ratio=2.0), FIN0 + 0.6 + 0.5 * i, 0.22)
    A.add(pad([nt(0) / 2, nt(2) / 2, nt(4) / 2, nt(6)], DUR - FIN0, 0.08, att=2), FIN0, 1)
    A.master(path)


if __name__ == '__main__':
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    if '--stills' in sys.argv:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
        r = rounds[3]
        tim = r['ts'] + float(np.interp(r['tdrop'], r['ph'], r['real']))
        tpk = r['ts'] + float(np.interp(r['tdrop'] + r['tup'], r['ph'], r['real']))
        for T in [2.0, r['t0'] + INTRO + 2.0, tim - 0.5, tim + 1.0, tpk + 0.5, FIN0 + 5]:
            CAM.clear(); frame(c, int(T * FPS)); surf.write_to_png(os.path.join(OUT, f'still_{T:06.1f}.png'))
        sys.exit()
    audio(os.path.join(OUT, 'clip.wav'))
    v = Video(os.path.join(OUT, 'clip.mp4'), NF)
    for f in range(NF):
        frame(v.c, f); v.push(f)
    v.close(); print('done', DUR)

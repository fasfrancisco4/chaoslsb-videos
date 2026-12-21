# "The Longest Night" (winter solstice) scene set for the long relaxing format (reuses largo.py engine).
# Short hits seen anew (sled brachistochrone, clacks that count pi with 4x masses, pendulum wave in depth)
# plus snowfall with accumulation, frost by diffusion-limited aggregation, skating curves and star trails.
# python3 solsticio.py <scene_index> [preview_seconds_csv]     env OUT=<dir>   (needs numba for the frost)
import math, sys, os
import numpy as np, cairo
import largo as L
from largo import rgb, lerp_col, ss, glow, W, H, TAU
os.environ.setdefault('DUR', '215')
import gravedad as G
from gravedad import vgrad, starfield, draw_stars, soft, cached
from juguetes import clack_sim

DUR = int(os.environ['DUR'])
L.DUR = DUR; L.NF = DUR * L.FPS
FPS = L.FPS; DT = 1.0 / FPS


def pine(c, x, y, h, col, snow=None, sa=0.8):
    w = h * 0.42
    c.set_source_rgb(col[0] * 0.7, col[1] * 0.7, col[2] * 0.7); c.rectangle(x - h * 0.03, y - h * 0.12, h * 0.06, h * 0.12); c.fill()
    for k in range(4):
        yt = y - h + k * h * 0.2; yb = yt + h * 0.32; ww = w * (0.34 + 0.22 * k) * 0.9
        c.set_source_rgb(*col); c.move_to(x, yt); c.line_to(x + ww, yb); c.line_to(x - ww, yb); c.close_path(); c.fill()
        if snow:
            c.set_source_rgba(*snow, sa); c.move_to(x, yt); c.line_to(x + ww * 0.55, yt + h * 0.32 * 0.55)
            c.curve_to(x + ww * 0.2, yt + h * 0.13, x - ww * 0.1, yt + h * 0.2, x - ww * 0.5, yt + h * 0.32 * 0.5)
            c.close_path(); c.fill()


# ------------------------------------------------------------------ I. snowfall with accumulation
def s_village(ev):
    rng = np.random.default_rng(5)
    CW = 4; NC = W // CW
    xs = (np.arange(NC) + 0.5) * CW
    ground = 610 + 14 * np.sin(xs / 170) + 9 * np.sin(xs / 71 + 1)
    base = ground.copy(); seg = np.zeros(NC, int)
    houses = [(150, 190, 120, rgb('#3b3558')), (405, 150, 165, rgb('#33405f')), (640, 210, 110, rgb('#433656')),
              (900, 150, 150, rgb('#2f3d5c')), (1120, 200, 118, rgb('#3c3656'))]      # x centre, width, wall height, colour
    roofs = []
    for i, (hx, hw, hh, _) in enumerate(houses):
        gy = np.interp(hx, xs, ground) + 8
        ov = hw / 2 + 16; pk = hw * 0.36
        m = np.abs(xs - hx) < ov
        base[m] = gy - hh - pk * (1 - np.abs(xs[m] - hx) / ov); seg[m] = i + 1
        roofs.append((gy, ov, pk))
    segid = np.cumsum(np.concatenate([[0], np.diff(seg) != 0]))
    same = segid[1:] == segid[:-1]
    snow = np.full(NC, 3.0); gm = seg == 0; cap = np.full(NC, 1e9)
    for (hx, *_), (_, ov, _) in zip(houses, roofs):
        m = np.abs(xs - hx) < ov; cap[m] = 4 + 40 * np.sqrt(np.clip((ov - np.abs(xs[m] - hx)) / 55, 0, 1))
    NF_ = 270
    fx = rng.uniform(-40, W + 40, NF_); fy = rng.uniform(-H, H * 0.7, NF_); dep = rng.uniform(0, 1, NF_)
    vy = 34 + 34 * dep; rad = 1.7 + 1.7 * dep; phs = rng.uniform(0, TAU, NF_)
    wins = []
    for i, (hx, hw, hh, _) in enumerate(houses):
        gy = roofs[i][0]; cols = 3 if hw > 180 else 2; rows = 2 if hh > 140 else 1
        for a in range(cols):
            for b in range(rows):
                wins.append([hx + (a - (cols - 1) / 2) * hw * 0.29, gy - hh + 26 + b * 58])
    order = rng.permutation(len(wins)); toff = np.zeros(len(wins))
    for k, j in enumerate(order): toff[j] = 60 + k * (135 / len(wins))     # the village goes to bed
    toff[order[-1]] = 1e9
    said = set(); smoke = []; land = [0]
    stars = starfield(3, 60, ymax=330, amax=0.35)

    def bgf(c):
        g = cairo.LinearGradient(0, 0, 0, H)
        for o, h in ((0, '#0b1230'), (0.55, '#1e2a55'), (0.85, '#3a3f72'), (1, '#4a4a78')): g.add_color_stop_rgb(o, *rgb(h))
        c.set_source(g); c.paint(); draw_stars(c, stars)
        soft(c, 1010, 130, 170, rgb('#cfd8ff'), 0.22); c.set_source_rgb(*rgb('#dfe5fb')); c.arc(1010, 130, 34, 0, TAU); c.fill()
        for amp, by, col, sd in ((60, 440, '#2a3365', 1), (46, 510, '#242c58', 2)):
            c.set_source_rgb(*rgb(col)); c.move_to(0, H)
            for x in range(0, W + 9, 8): c.line_to(x, by - amp * math.sin(x / 210 + sd * 2.2) - amp * 0.45 * math.sin(x / 97 + sd))
            c.line_to(W, H); c.fill()
        r = np.random.default_rng(9)
        for x in np.linspace(20, 1260, 17):
            x += r.uniform(-25, 25); pine(c, x, 585 + r.uniform(-15, 10), r.uniform(80, 150), rgb('#1c2447'), rgb('#7f8cc4'), 0.35)
        for i, (hx, hw, hh, col) in enumerate(houses):
            gy = roofs[i][0]
            c.set_source_rgb(*col); c.rectangle(hx - hw / 2, gy - hh, hw, hh + 30); c.fill()
            ov, pk = roofs[i][1:]
            c.rectangle(hx + hw * 0.2, gy - hh - pk * 0.98, 20, pk * 0.7); c.fill()
            c.set_source_rgb(*rgb('#1a1c36')); c.move_to(hx - ov, gy - hh + 7); c.line_to(hx, gy - hh - pk); c.line_to(hx + ov, gy - hh + 7); c.close_path(); c.fill()
    bgs = cached(bgf)

    def draw(ctx, t):
        wind = 16 * math.sin(t / 13) + 9 * math.sin(t / 5.3 + 1)
        surf_y = base - snow
        if t > 0:
            fx[:] += (wind * (0.5 + 0.7 * dep) + 9 * np.sin(t * 0.8 + phs)) * DT; fy[:] += vy * DT
            ix = np.clip((fx / CW).astype(int), 0, NC - 1)
            hit = np.where((fy > surf_y[ix]) & (dep > 0.25))[0]
            for i in hit:
                if 0 <= fx[i] < W:
                    k = np.exp(-0.5 * ((xs - fx[i]) / 12) ** 2) * (segid == segid[ix[i]])
                    snow[:] += k / (12 * 2.5066 / CW) * 3.6
                    if seg[ix[i]]:
                        land[0] += 1
                        if land[0] % 9 == 0: ev.append(('n', t, int((seg[ix[i]] * 2 + land[0] // 9) % 9), 0.45))
            far = np.where((dep <= 0.25) & (fy > 560))[0]
            for i in np.concatenate([hit, far]):
                fy[i] = rng.uniform(-50, -6); fx[i] = rng.uniform(-80, W + 80)
            # angle-of-repose relaxation inside each surface
            for _ in range(2):
                s = base - snow; d = s[1:] - s[:-1]; lim = CW * 1.05
                mv = np.where(same, np.sign(d) * np.maximum(np.abs(d) - lim, 0) * 0.25, 0)
                mv = np.where(d > 0, np.minimum(mv, snow[:-1] * 0.4), np.maximum(mv, -snow[1:] * 0.4))
                snow[:-1] -= mv; snow[1:] += mv
            np.minimum(snow, cap, out=snow)                                  # eaves shed what they cannot hold
        ctx.set_source_surface(bgs); ctx.paint()
        # chimney smoke
        for i, (hx, hw, hh, _) in enumerate(houses):
            gy, ov, pk = roofs[i]
            if i % 2 == 0:
                cx = hx + hw * 0.2 + 10; cy = gy - hh - pk * 1.0
                for k in range(7):
                    u = ((t / 13 + k / 7 + i * 0.21) % 1)
                    a = 0.13 * min(1, u * 6) * (1 - u)
                    soft(ctx, cx + 60 * u * (wind / 18) + 9 * math.sin(u * 6 + i), cy - 150 * u, 10 + 32 * u, rgb('#c3c9ea'), a)
        for j, (x, y) in enumerate(wins):
            on = 1 - ss((t - toff[j]) / 3.5)
            if t > toff[j] and j not in said: said.add(j); ev.append(('c', t, j % 5, 0.45))
            c = lerp_col([rgb('#1d2140'), rgb('#ffcf7d')], on)
            if on > 0.02: soft(ctx, x, y + 14, 62, rgb('#ffb860'), 0.20 * on)
            ctx.set_source_rgb(*c); ctx.rectangle(x - 13, y, 26, 32); ctx.fill()
            ctx.set_source_rgba(0.12, 0.12, 0.25, 0.8); ctx.set_line_width(3); ctx.move_to(x, y); ctx.line_to(x, y + 32); ctx.move_to(x - 13, y + 15); ctx.line_to(x + 13, y + 15); ctx.stroke()
        # snow bodies
        sm = np.convolve(np.pad(snow, 2, mode='edge'), np.ones(5) / 5, 'valid'); sm = np.where(np.convolve(np.pad(~same, (3, 3)), np.ones(5), 'valid')[:NC] > 0, snow, sm)
        s = base - sm
        for g in range(segid[-1] + 1):
            m = np.where(segid == g)[0]; roof = seg[m[0]] > 0
            if not roof: continue
            ctx.set_source_rgb(*(rgb('#cdd6f5') if roof else rgb('#b9c4ea')))
            ctx.move_to(xs[m[0]] - 2, base[m[0]] + (2 if roof else 0))
            for i in m: ctx.line_to(xs[i], s[i])
            ctx.line_to(xs[m[-1]] + 2, s[m[-1]]); ctx.line_to(xs[m[-1]] + 2, base[m[-1]] + 2)
            if roof:
                for i in m[::-1]: ctx.line_to(xs[i], base[i] + 2)
            else: ctx.line_to(xs[m[-1]] + 2, H); ctx.line_to(xs[m[0]] - 2, H)
            ctx.close_path(); ctx.fill()
        # ground in front of the houses
        gs = ground + 14 - (np.mean(snow[gm]) - 3) * 0.8
        gr = cairo.LinearGradient(0, 590, 0, H); gr.add_color_stop_rgb(0, *rgb('#bcc7ec')); gr.add_color_stop_rgb(1, *rgb('#7f8bc0'))
        ctx.set_source(gr); ctx.move_to(0, H)
        for i in range(0, NC, 4): ctx.line_to(xs[i] - 2, gs[i])
        ctx.line_to(W, gs[-1]); ctx.line_to(W, H); ctx.fill()
        for i in range(NF_):
            ctx.set_source_rgba(0.93, 0.95, 1, 0.45 + 0.45 * dep[i]); ctx.arc(fx[i], fy[i], rad[i], 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------------ II. sled race
def s_sleds(ev):
    X0, LX, YD = 130, 900, 270
    u = np.linspace(0, 1, 900)

    def cyc():
        lo, hi = 0.5, 6.0
        for _ in range(60):
            m = (lo + hi) / 2
            if (m - math.sin(m)) / (1 - math.cos(m)) < LX / YD: lo = m
            else: hi = m
        th = np.linspace(0, lo, 3000); r = YD / (1 - math.cos(lo))
        return np.interp(u * LX, r * (th - np.sin(th)), r * (1 - np.cos(th)))
    C = cyc()
    st = YD * u; par = YD * (1 - (1 - u) ** 2.0)
    deep = np.where(u < 0.30, 395 * np.sin(np.clip(u / 0.30, 0, 1) * math.pi / 2) ** 1.0, 0) + 0
    deep = np.where(u >= 0.30, 395 - (395 - YD) * (0.5 - 0.5 * np.cos(math.pi * (u - 0.30) / 0.70)), deep)
    bell = lambda c, w: np.exp(-0.5 * ((u - c) / w) ** 2)
    flat = 40 * u
    bowl = 290 * (1 - (1 - np.clip(u / 0.8, 0, 1)) ** 2)  # placeholder shape for tautochrone, replaced below
    th = math.pi - 2 * math.pi * 0  # half cycloid: LX = pi r -> scaled
    rr = LX / math.pi * 0.62; tt = np.linspace(0, math.pi, 3000)
    taut = np.interp(u * LX, np.concatenate([[0], LX - rr * math.pi + rr * (tt - np.sin(tt))]), np.concatenate([[0], rr * (1 - np.cos(tt))]))
    sx0 = LX - rr * math.pi
    sets = [  # curves, start fractions, initial speed, lane count
        dict(c=[st, par, C, deep], s=[0, 0, 0, 0], v0=0, off=[0, 55, 108, 168], y0=92),
        dict(c=[flat, flat + 95 * bell(0.5, 0.14), flat + 190 * bell(0.5, 0.17)], s=[0, 0, 0], v0=62, off=[0, 95, 190], y0=185),
        dict(c=[taut] * 4, s=None, v0=0, off=[0, 52, 104, 156], y0=95),
    ]
    order = [0, 1, 2, 0, 1, 2]; SEG = DUR / len(order)
    LEN = {0: 11.0, 1: 0, 2: 9.0}
    sims = []
    X = u * LX
    for si, S in enumerate(sets):
        lanes = []
        for j, y in enumerate(S['c']):
            if S['s'] is None: i0 = int(np.searchsorted(X, sx0 + rr * [1.6, 0.25, 1.15, 0.7][j]))
            else: i0 = 0
            gg = {0: 46.0, 1: 46.0, 2: 40.0}[si]
            yy = y[i0:]; xx = X[i0:]
            ds = np.hypot(np.diff(xx), np.diff(yy))
            E = S['v0'] ** 2 + 2 * gg * (yy - yy[0]); v = np.sqrt(np.maximum(E, 0))
            dt = 2 * ds / np.maximum(v[1:] + v[:-1], 1e-6)
            T = np.concatenate([[0], np.cumsum(dt)])
            lanes.append((T, xx, i0, v[-1]))
        sims.append(lanes)
    print('sled times', [[round(l[0][-1], 2) for l in s] for s in sims])
    cols = [rgb('#ff8f7a'), rgb('#ffd27a'), rgb('#8fe0c0'), rgb('#a9b8ff')]
    stars = starfield(14, 80, ymax=360, amax=0.4)
    scol = [rgb('#33407a'), rgb('#4a5a9c'), rgb('#6b7dbd'), rgb('#94a5da')]

    def mk(S):
        def f(c):
            g = cairo.LinearGradient(0, 0, 0, H)
            g.add_color_stop_rgb(0, *rgb('#0a1030')); g.add_color_stop_rgb(1, *rgb('#33346a'))
            c.set_source(g); c.paint(); draw_stars(c, stars)
            soft(c, 1080, 120, 150, rgb('#dfe6ff'), 0.2); c.set_source_rgb(*rgb('#e9edff')); c.arc(1080, 120, 28, 0, TAU); c.fill()
            c.set_source_rgb(*rgb('#1f2858')); c.move_to(0, H)
            for x in range(0, W + 9, 8): c.line_to(x, 330 - 80 * math.sin(x / 260 + 1) - 34 * math.sin(x / 90))
            c.line_to(W, H); c.fill()
            n = len(S['c'])
            for j, y in enumerate(S['c']):
                oy = S['y0'] + S['off'][j]; k = j + (4 - n)
                g = cairo.LinearGradient(0, oy, 0, oy + 430)
                a = scol[k]; g.add_color_stop_rgb(0, *a); g.add_color_stop_rgb(1, *[v * 0.62 for v in a])
                c.set_source(g); c.move_to(-10, H + 5); c.line_to(-10, oy + y[0])
                c.line_to(X0, oy + y[0])
                for i in range(0, 900, 4): c.line_to(X0 + X[i], oy + y[i])
                c.line_to(X0 + LX, oy + y[-1]); c.line_to(W + 10, oy + y[-1]); c.line_to(W + 10, H + 5); c.close_path(); c.fill()
                c.set_source_rgba(0.92, 0.95, 1, 0.55); c.set_line_width(4); c.set_line_join(cairo.LINE_JOIN_ROUND)
                c.move_to(-10, oy + y[0]); c.line_to(X0, oy + y[0])
                for i in range(0, 900, 4): c.line_to(X0 + X[i], oy + y[i])
                c.line_to(W + 10, oy + y[-1]); c.stroke()
                # finish lantern post
                fx, fy = X0 + LX, oy + y[-1]
                c.set_source_rgb(*rgb('#1a1f45')); c.set_line_width(4); c.move_to(fx, fy); c.line_to(fx, fy - 40); c.stroke()
                soft(c, fx, fy - 44, 30, rgb('#ffcf80'), 0.35); c.set_source_rgb(*rgb('#ffe0a0')); c.arc(fx, fy - 44, 5.5, 0, TAU); c.fill()
        return cached(f)
    bgs = [mk(S) for S in sets]
    fired = set()

    def sled(ctx, x, y, ang, c, a):
        soft(ctx, x, y - 14, 44, c, 0.30 * a)
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(0.10, 0.10, 0.22, a); ctx.set_line_width(3.5)
        ctx.move_to(-19, -3); ctx.line_to(15, -3); ctx.curve_to(22, -3, 24, -9, 21, -14); ctx.stroke()
        ctx.move_to(-10, -4); ctx.line_to(-10, -10); ctx.move_to(8, -4); ctx.line_to(8, -10); ctx.stroke()
        ctx.set_source_rgba(*c, a); ctx.set_line_width(7); ctx.move_to(-16, -11); ctx.line_to(13, -11); ctx.stroke()
        ctx.arc(-3, -22, 9.5, 0, TAU); ctx.fill()                       # lantern ball riding the sled
        ctx.set_source_rgba(1, 1, 1, 0.5 * a); ctx.arc(-6, -25, 3.5, 0, TAU); ctx.fill()
        ctx.restore()

    def draw(ctx, t):
        k = min(int(t / SEG), len(order) - 1); tau = t - k * SEG; si = order[k]; S = sets[si]
        ctx.set_source_surface(bgs[si]); ctx.paint()
        if tau > SEG - 2.5 and k < len(order) - 1:
            ctx.set_source_surface(bgs[order[k + 1]]); ctx.paint_with_alpha(ss((tau - SEG + 2.5) / 2.5))
        fa = min(ss(tau / 2.0), ss((SEG - 2.6 - tau) / 2.0))
        reps = 2; per = (SEG - 2.6) / reps
        rp = min(int(tau / per), reps - 1); tr = tau - rp * per
        fa = min(ss((tr - 0.1) / 1.4), ss((per - tr) / 1.4)) if rp < reps else 0
        tt = max(0, tr - 3.0)
        n = len(S['c'])
        for j, y in enumerate(S['c']):
            T, xx, i0, ve = sims[si][j]; oy = S['y0'] + S['off'][j]
            if tt < T[-1]:
                x = np.interp(tt, T, xx)
            else:
                x = LX + ve * (tt - T[-1]) * 0.8
                if (k, rp, j) not in fired:
                    fired.add((k, rp, j)); m = len([f for f in fired if f[:2] == (k, rp)])
                    ev.append(('n', t, [7, 5, 4, 2][m - 1], 0.8) if si != 2 else ('c', t, 0, 0.7))
            yy = np.interp(x, X, y); sl = (np.interp(x + 12, X, y) - np.interp(x - 12, X, y)) / 24 if x < LX else 0
            if x < W - X0 + 60: sled(ctx, X0 + x, oy + yy - 1, math.atan(sl), cols[(j + (rp + k) * 1) % 4], fa)
    return draw


# ------------------------------------------------------------------ III. ice stones that count pi (mass x4 -> clacks x2)
def s_stones(ev):
    WALL = 130.0; GY = 575
    ratios = [4, 16, 64, 256, 1024]; big = [78, 100, 126, 156, 190]; SEG = DUR / 5
    sims = [clack_sim(r, 62, b, 380.0, 800.0, V, WALL) for r, b, V in zip(ratios, big, (38, 38, 50, 46, 40))]
    print('clacks', [len(s) - 1 for s in sims], 'last t', [round(s[-1, 0], 1) for s in sims])
    c1 = rgb('#bfe6ff'); c2 = [rgb('#f2b98a'), rgb('#e79ab5'), rgb('#b6a0ee'), rgb('#8fb6f5'), rgb('#8fdcc6')]
    stars = starfield(23, 70, ymax=430, amax=0.28)
    AX, AY, AR = 640, 420, 335

    def bgf(c):
        g = cairo.LinearGradient(0, 0, 0, 470)
        g.add_color_stop_rgb(0, *rgb('#050d1c')); g.add_color_stop_rgb(1, *rgb('#17394d'))
        c.set_source(g); c.rectangle(0, 0, W, 470); c.fill(); draw_stars(c, stars)
        c.set_source_rgb(*rgb('#0c2131')); c.move_to(0, 470)
        for x in range(0, W + 9, 8): c.line_to(x, 440 - 18 * math.sin(x / 120) - 12 * math.sin(x / 47 + 2))
        c.line_to(W, 470); c.fill()
        g = cairo.LinearGradient(0, 465, 0, H)
        g.add_color_stop_rgb(0, *rgb('#1d4a5e')); g.add_color_stop_rgb(1, *rgb('#0c2636'))
        c.set_source(g); c.rectangle(0, 465, W, H); c.fill()
        c.set_source_rgba(0.8, 0.95, 1, 0.08); c.set_line_width(3); c.set_line_join(cairo.LINE_JOIN_ROUND)
        r = np.random.default_rng(2)
        for _ in range(9):
            x, y = r.uniform(150, W), r.uniform(490, 700); c.move_to(x, y)
            for _ in range(5): x += r.uniform(20, 90); y += r.uniform(-9, 9); c.line_to(x, y)
            c.stroke()
        # snow bank = the wall
        g = cairo.LinearGradient(0, 380, 0, 620); g.add_color_stop_rgb(0, *rgb('#d5e6f5')); g.add_color_stop_rgb(1, *rgb('#7d9fbd'))
        c.set_source(g); c.move_to(-5, 330); c.curve_to(60, 330, 125, 390, WALL, 470); c.line_to(WALL, GY + 8); c.curve_to(110, GY + 40, 40, GY + 50, -5, GY + 50); c.close_path(); c.fill()
    bgs = cached(bgf)
    seen = {}; rings = []

    def stone(ctx, x, w, c, a):
        h = w * 0.52
        # reflection
        g = cairo.LinearGradient(0, GY, 0, GY + h); g.add_color_stop_rgba(0, *c, 0.25 * a); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.rectangle(x + w * 0.05, GY + 2, w * 0.9, h); ctx.fill()
        r = h * 0.46
        g = cairo.LinearGradient(0, GY - h, 0, GY); d = lambda f: [min(1, v * f) for v in c]
        g.add_color_stop_rgba(0, *d(1.1), a); g.add_color_stop_rgba(0.5, *d(0.85), a); g.add_color_stop_rgba(1, *d(0.5), a)
        ctx.set_source(g); ctx.new_path()
        ctx.arc(x + r, GY - h + r, r, math.pi, 1.5 * math.pi); ctx.arc(x + w - r, GY - h + r, r, -math.pi / 2, 0)
        ctx.arc(x + w - r, GY - r, r, 0, math.pi / 2); ctx.arc(x + r, GY - r, r, math.pi / 2, math.pi); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.28 * a); ctx.set_line_width(4); ctx.move_to(x + r, GY - h + 6); ctx.line_to(x + w - r, GY - h + 6); ctx.stroke()
        ctx.set_source_rgba(0.12, 0.16, 0.28, a); ctx.set_line_width(max(5, w * 0.07)); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.move_to(x + w * 0.36, GY - h - 1); ctx.line_to(x + w * 0.36, GY - h - w * 0.15); ctx.line_to(x + w * 0.68, GY - h - w * 0.15); ctx.stroke()

    def draw(ctx, t):
        k = min(int(t / SEG), 4); tau = t - k * SEG; st = sims[k]; tt = max(0.0, tau - 2.5)
        i = max(0, int(np.searchsorted(st[:, 0], tt, side='right')) - 1); s = st[i]; d = tt - s[0]
        x1, x2 = s[1] + s[2] * d, s[3] + s[4] * d
        fa = min(ss(tau / 2.0), ss((SEG - tau) / 2.2))
        ctx.set_source_surface(bgs); ctx.paint()
        n = seen.get(k, 0); N = len(st) - 1
        for j in range(n + 1, i + 1): ev.append(('n', t, [0, 2, 4, 5, 7, 5, 4, 2][j % 8] + (k % 2), 0.5))
        seen[k] = i
        # every clack turns the motion by the same angle: N of them fill the half circle
        dth = 2 * math.atan(1 / math.sqrt(ratios[k])) / 2
        ctx.set_source_rgba(0.75, 0.92, 1, 0.10 * fa); ctx.set_line_width(3); ctx.arc(AX, AY, AR, math.pi, TAU); ctx.stroke()
        cc = c2[k]; rs = [10, 9, 7.5, 5, 3.6][k]
        for j in range(1, i + 1):
            an = math.pi * j / (N + 0.0) * 1.0 - math.pi / N * 0.5
            x, y = AX + AR * math.cos(an), AY - AR * math.sin(an)
            b = min(1, max(0.0, (tt - st[j, 0]) / 0.8 + 0.2))
            if N < 60: soft(ctx, x, y, rs * 3, cc, 0.35 * fa * b)
            ctx.set_source_rgba(*[v + (1 - v) * 0.4 for v in cc], 0.95 * fa * b); ctx.arc(x, y, rs, 0, TAU); ctx.fill()
        stone(ctx, x1, 62, c1, fa); stone(ctx, x2, big[k], cc, fa)
    return draw


# ------------------------------------------------------------------ IV. pendulum wave of baubles, swinging in depth
def s_baubles(ev):
    N = 21; TC = DUR / 3; N0 = 16
    per = [TC / (N0 + k) for k in range(N)]
    pal = [rgb('#e0574f'), rgb('#f0a04b'), rgb('#f3d27a'), rgb('#62b58a'), rgb('#4f9bd0'), rgb('#9a78d6')]
    cols = [lerp_col(pal, k / (N - 1)) for k in range(N)]
    xs = np.linspace(90, W - 90, N); YB = 54; Y0 = 385; A = 165
    cnt = [0] * N; chords = set()

    def bgf(c):
        vgrad(c, rgb('#0b1a1c'), rgb('#1a3634'))
        soft(c, 640, 330, 620, rgb('#f2c27a'), 0.10)
        g = cairo.LinearGradient(0, 610, 0, H); g.add_color_stop_rgb(0, *rgb('#3a5a5c')); g.add_color_stop_rgb(1, *rgb('#1d3436'))
        c.set_source(g); c.rectangle(0, 612, W, 200); c.fill()
        c.set_source_rgba(0.9, 1, 1, 0.12); c.rectangle(0, 612, W, 3); c.fill()
        r = np.random.default_rng(6); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for lay, col in enumerate(('#123026', '#1a4434', '#245a43')):
            c.set_source_rgb(*rgb(col)); c.set_line_width(5)
            for x in np.arange(-20, W + 30, 9 + lay * 3):
                for s in (-1, 1):
                    ln = r.uniform(26, 46) - lay * 6; an = r.uniform(0.35, 1.0)
                    c.move_to(x, 30 + 4 * math.sin(x / 130)); c.line_to(x + ln * math.cos(an), 30 + 4 * math.sin(x / 130) + s * ln * math.sin(an)); c.stroke()
    bgs = cached(bgf)

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint(); items = []
        for k in range(N):
            ph = TAU * t / per[k]; z = math.cos(ph)               # z = +1 towards the viewer
            n = int(t / per[k] + 0.25)
            if n != cnt[k]: cnt[k] = n; ev.append(('n', t, k % 10, 0.5))
            items.append((z, k))
        m = round(t / TC)
        if m >= 1 and abs(t - m * TC) < 0.03 and m not in chords: chords.add(m); ev.append(('c', t, 0, 0.8))
        items.sort()
        for z, k in items:                                           # soft shadows on the snow
            sc = 1 + 0.30 * z
            ctx.save(); ctx.translate(xs[k], 655 + 38 * z); ctx.scale(1, 0.28); ctx.set_source_rgba(0.02, 0.07, 0.08, 0.35)
            ctx.arc(0, 0, 23 * sc, 0, TAU); ctx.restore(); ctx.fill()
        for z, k in items:
            sc = 1 + 0.30 * z; x = xs[k]; y = Y0 + A * z; r = 24 * sc; c = cols[k]
            ctx.set_source_rgba(0.95, 0.9, 0.75, 0.30); ctx.set_line_width(3); ctx.move_to(x, YB); ctx.line_to(x, y - r - 5); ctx.stroke()
            ctx.set_source_rgb(*rgb('#d9bf7f')); ctx.rectangle(x - 5 * sc, y - r - 6 * sc, 10 * sc, 9 * sc); ctx.fill()
            g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r)
            f = 0.72 + 0.28 * (z + 1) / 2
            g.add_color_stop_rgb(0, *[min(1, (v * 0.5 + 0.5) * f) for v in c]); g.add_color_stop_rgb(0.35, *[v * f for v in c]); g.add_color_stop_rgb(1, *[v * 0.42 * f for v in c])
            ctx.set_source(g); ctx.arc(x, y, r, 0, TAU); ctx.fill()
            ctx.set_source_rgba(1, 0.97, 0.88, 0.30 * f); ctx.set_line_width(4 * sc)
            ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.3); ctx.arc(0, 0, r * 0.97, 0.15, math.pi - 0.15); ctx.restore(); ctx.stroke()
    return draw


# ------------------------------------------------------------------ V. frost on a window (diffusion-limited aggregation)
def _dla(seedpts, n, w, h, step, stick, seed):
    import numba as nb

    @nb.njit
    def go(sx, sy, n, w, h, step, stick, seed):
        np.random.seed(seed)
        cs = step; gw = int(w / cs) + 3; gh = int(h / cs) + 3
        grid = np.full((gw, gh, 6), -1, np.int64); gc = np.zeros((gw, gh), np.int64)
        px = np.zeros(n); py = np.zeros(n); par = np.full(n, -1, np.int64); m = 0

        for i in range(len(sx)):
            px[m] = sx[i]; py[m] = sy[i]; a = int(sx[i] / cs) + 1; b = int(sy[i] / cs) + 1
            if gc[a, b] < 6: grid[a, b, gc[a, b]] = m; gc[a, b] += 1
            m += 1
        tries = 0
        while m < n and tries < n * 60:
            tries += 1
            x = np.random.random() * w; y = np.random.random() * h
            a = int(x / cs) + 1; b = int(y / cs) + 1
            ok = True
            for da in range(-1, 2):
                for db in range(-1, 2):
                    if 0 <= a + da < gw and 0 <= b + db < gh and gc[a + da, b + db] > 0: ok = False
            if not ok: continue
            for _ in range(60000):
                an = np.random.random() * 6.2831853
                x += step * 0.6 * math.cos(an); y += step * 0.6 * math.sin(an)
                if x < 0: x = -x
                if y < 0: y = -y
                if x > w: x = 2 * w - x
                if y > h: y = 2 * h - y
                a = int(x / cs) + 1; b = int(y / cs) + 1; best = -1; bd = step * step
                for da in range(-1, 2):
                    for db in range(-1, 2):
                        if 0 <= a + da < gw and 0 <= b + db < gh:
                            for q in range(gc[a + da, b + db]):
                                j = grid[a + da, b + db, q]; d = (px[j] - x) ** 2 + (py[j] - y) ** 2
                                if d < bd: bd = d; best = j
                if best >= 0 and np.random.random() < stick:
                    d = math.sqrt(bd) + 1e-9
                    # snap the bond towards the six-fold directions of ice
                    an = math.atan2(y - py[best], x - px[best]); sn = round(an / 1.0471975512) * 1.0471975512
                    an = an + 0.55 * (sn - an)
                    x = px[best] + step * math.cos(an); y = py[best] + step * math.sin(an)
                    if x < 0 or y < 0 or x > w or y > h: break
                    a = int(x / cs) + 1; b = int(y / cs) + 1
                    if gc[a, b] >= 6: break
                    px[m] = x; py[m] = y; par[m] = best; grid[a, b, gc[a, b]] = m; gc[a, b] += 1; m += 1
                    break
        return px[:m], py[:m], par[:m]
    sx = np.array([p[0] for p in seedpts], float); sy = np.array([p[1] for p in seedpts], float)
    return go(sx, sy, n, float(w), float(h), float(step), float(stick), seed)


def s_frost(ev):
    PW, PH = 520, 300; ox = [100, 660]; oy = [42, 378]
    ed = lambda n: [(PW * (i + 0.5) / n, PH - 1) for i in range(n)]
    cfg = [((ox[0], oy[1]), ed(9), 0.9, 1), ((ox[1], oy[0]), [(PW - 2, 2), (2, PH - 2), (PW - 2, PH - 2)], 0.9, 2),
           ((ox[1], oy[1]), [(PW * 0.5, PH * 0.52)], 1.0, 3), ((ox[0], oy[0]), [(2, 40 + i * 70) for i in range(4)] + [(PW - 2, 20 + i * 80) for i in range(4)], 0.35, 4)]
    T0 = [3, 52, 101, 150]; TG = 56.0
    panes = []
    for (pos, seeds, stick, sd) in cfg:
        x, y, par = _dla(seeds, 2600, PW, PH, 6.0, stick, sd)
        n = len(x); sz = np.ones(n)
        for i in range(n - 1, -1, -1):
            if par[i] >= 0: sz[par[i]] += sz[i]
        panes.append((pos, x, y, par, sz, n)); print('frost', n)
    rng = np.random.default_rng(17)
    bok = [(rng.uniform(80, 1200), rng.uniform(70, 660), rng.uniform(26, 60), [rgb('#ffb765'), rgb('#ff8d70'), rgb('#ffd999'), rgb('#7fb4ff')][int(rng.integers(0, 4))], rng.uniform(0, TAU)) for _ in range(20)]
    layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); lc = cairo.Context(layer); lc.set_line_cap(cairo.LINE_CAP_ROUND)
    done = [0] * 4

    def frame(c):
        c.set_source_rgb(*rgb('#241b26'))
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.rectangle(0, 0, W, H)
        for a in ox:
            for b in oy: c.rectangle(a, b, PW, PH)
        c.fill(); c.set_source_rgba(0.75, 0.6, 0.6, 0.22); c.set_line_width(4)
        for a in ox:
            for b in oy: c.rectangle(a - 4, b - 4, PW + 8, PH + 8); c.stroke()
    fr = cached(frame); bg = cached(lambda c: vgrad(c, rgb('#0a1026'), rgb('#26244a')))
    recent = []

    def draw(ctx, t):
        ctx.set_source_surface(bg); ctx.paint()
        for x, y, r, c, p in bok:
            a = 0.24 + 0.06 * math.sin(t * 0.35 + p); xx = x + 8 * math.sin(t / 19 + p)
            ctx.set_source_rgba(*c, a * 0.55); ctx.arc(xx, y, r, 0, TAU); ctx.fill()
            ctx.set_source_rgba(*c, a * 0.5); ctx.arc(xx, y, r * 0.82, 0, TAU); ctx.fill()
        for k, ((X, Y), x, y, par, sz, n) in enumerate(panes):
            u = min(max((t - T0[k]) / TG, 0), 1); m = int(n * (0.35 * u + 0.65 * u ** 1.7))
            for i in range(done[k], m):
                j = par[i]
                if j < 0: continue
                wd = min(8.0, 2.6 + 0.42 * sz[i] ** 0.45); b = min(1, 0.5 + 0.1 * math.log(sz[i] + 1))
                lc.set_source_rgba(0.80, 0.90, 1.0, 0.45 + 0.4 * b); lc.set_line_width(wd)
                lc.move_to(X + x[j], Y + y[j]); lc.line_to(X + x[i], Y + y[i]); lc.stroke()
                recent.append((t, X + x[i], Y + y[i]))
                if i % 55 == 0: ev.append(('n', t, int((1 - y[i] / PH) * 9.9), 0.5))
            if m and not done[k]: ev.append(('c', t, k, 0.55))
            done[k] = m
        ctx.set_source_surface(layer); ctx.paint()
        while recent and t - recent[0][0] > 2.5: recent.pop(0)
        for t1, x, y in recent:
            ctx.set_source_rgba(1, 1, 1, 0.5 * (1 - (t - t1) / 2.5)); ctx.arc(x, y, 3.2, 0, TAU); ctx.fill()
        ctx.set_source_surface(fr); ctx.paint()
    return draw


# ------------------------------------------------------------------ VI. skating figures: curvature = lean of the blade
def s_skate(ev):
    # heading(s) = a*s + b*sin(c*s): rosettes, waves, loops; second skater is the mirror image / rotation
    figs = [(1, 2.2, 5, 1, 0), (2, 3.1, 7, 1, 0), (1, 5.6, 4, 1, 0), (3, 1.9, 8, 1, 0), (1, 3.9, 6, 1, 0)]
    SEG = DUR / len(figs); DRAW = SEG - 7.0
    cA = [rgb('#ffd59a'), rgb('#9fe3ff'), rgb('#ffb3a7'), rgb('#c4b5ff'), rgb('#a8efc9')]
    paths = []
    for a, b, c, _, _ in figs:
        s = np.linspace(0, TAU, 6000); hd = a * s + b * np.sin(c * s)
        x = np.cumsum(np.cos(hd)); y = np.cumsum(np.sin(hd)); x -= np.linspace(0, x[-1], 6000); y -= np.linspace(0, y[-1], 6000)
        x -= (x.max() + x.min()) / 2; y -= (y.max() + y.min()) / 2
        k = min(1040 / np.ptp(x), 580 / np.ptp(y)); x = 640 + x * k; y = 355 + y * k
        ds = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); q = np.linspace(0, ds[-1], 6000)
        paths.append((np.interp(q, ds, x), np.interp(q, ds, y), np.gradient(hd)))

    def bgf(c):
        g = cairo.RadialGradient(560, 260, 60, 640, 360, 800)
        g.add_color_stop_rgb(0, *rgb('#24506b')); g.add_color_stop_rgb(1, *rgb('#0a1c30')); c.set_source(g); c.paint()
        c.set_source_rgba(0.85, 0.95, 1, 0.07); c.set_line_width(3); r = np.random.default_rng(12)
        for _ in range(12):
            x, y = r.uniform(0, W), r.uniform(0, H); an = r.uniform(0, TAU); c.move_to(x, y)
            for _ in range(7): an += r.uniform(-0.6, 0.6); x += 46 * math.cos(an); y += 46 * math.sin(an); c.line_to(x, y)
            c.stroke()
        r = np.random.default_rng(3); c.set_source_rgb(*rgb('#c3d3ec'))              # snowy shore from above
        for (cx, cy) in ((0, 0), (W, 0), (0, H), (W, H)):
            for _ in range(7): c.arc(cx + r.uniform(-60, 60), cy + r.uniform(-45, 45), r.uniform(28, 62), 0, TAU); c.fill()
        for (cx, cy, s) in ((44, 40, 30), (1238, 50, 34), (40, 676, 32), (1244, 668, 28)):
            for k in range(3): c.set_source_rgb(*rgb(['#1d3d3c', '#28524c', '#38685c'][k])); c.arc(cx, cy, s * (1 - k * 0.3), 0, TAU); c.fill()
    bgs = cached(bgf)
    lays = {}; last = {}

    def draw(ctx, t):
        k = min(int(t / SEG), len(figs) - 1); tau = t - k * SEG
        ctx.set_source_surface(bgs); ctx.paint()
        x, y, cv = paths[k]; n = len(x)
        if k not in lays:
            lays.clear(); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); lays[k] = (s, cairo.Context(s)); last[k] = 0
            lays[k][1].set_line_cap(cairo.LINE_CAP_ROUND); lays[k][1].set_line_join(cairo.LINE_JOIN_ROUND)
        s, c = lays[k]; u = min(max((tau - 1.0) / DRAW, 0), 1); u = u + 0.03 * math.sin(TAU * u) / TAU * 0
        half = n // 2; i = int(u * (half - 1)); i0 = last[k]
        for z, col in ((0, cA[k]), (1, rgb('#e6f2ff'))):
            if i > i0:
                c.set_source_rgba(*col, 1); c.set_line_width(3.4)
                c.move_to(x[(i0 + z * half) % n], y[(i0 + z * half) % n])
                for q in range(i0 + 1, i + 1): c.line_to(x[(q + z * half) % n], y[(q + z * half) % n])
                c.stroke()
        if i > i0 and np.any(np.sign(np.diff(cv[max(i0 - 1, 0):i + 1])) != np.sign(cv[i] - cv[max(i - 1, 0)])): pass
        if i // 260 != i0 // 260: ev.append(('n', t, int((H - y[i]) / H * 9.9), 0.5))
        last[k] = i
        fa = ss((SEG - tau) / 3.0)
        ctx.set_source_surface(s); ctx.paint_with_alpha(0.82 * fa)
        sa = min(ss(tau / 1.0), ss((DRAW + 3 - tau) / 2.0))
        if sa > 0:
            for z, col in ((0, cA[k]), (1, rgb('#e6f2ff'))):
                q = (i + z * half) % n; soft(ctx, x[q], y[q], 60, col, 0.32 * sa); glow(ctx, x[q], y[q], 9, col, sa)
        if tau >= DRAW + 1 and (k, 'c') not in last: last[(k, 'c')] = 1; ev.append(('c', t, k, 0.7))
    return draw


# ------------------------------------------------------------------ VII. star trails of the longest night
def s_trails(ev):
    rng = np.random.default_rng(77); PX, PY = 640, 262
    S = []
    # real circumpolar stars: RA (h), Dec (deg)
    real = [(11.06, 61.75), (11.03, 56.38), (11.90, 53.69), (12.26, 57.03), (12.90, 55.96), (13.40, 54.93), (13.79, 49.31),   # Big Dipper
            (0.15, 59.15), (0.675, 56.54), (0.945, 60.72), (1.43, 60.24), (1.91, 63.67),                                        # Cassiopeia
            (14.85, 74.16), (15.35, 71.83), (15.73, 77.79), (16.29, 75.76), (16.77, 82.04), (17.54, 86.59)]                       # Little Dipper
    K = 9.6
    for ra, de in real: S.append((K * (90 - de), ra / 24 * TAU, 3.4, rgb('#e6eeff'), 0.62))
    for _ in range(150):
        r = 760 * math.sqrt(rng.uniform(0.0006, 1)); c = [rgb('#bcd0ff'), rgb('#ffffff'), rgb('#ffe3b8'), rgb('#ffc39a')][int(rng.integers(0, 4))]
        S.append((r, rng.uniform(0, TAU), rng.uniform(1.6, 2.6), c, rng.uniform(0.18, 0.42)))
    SPAN = TAU * 14.6 / 24                                                          # ~14.6 h of darkness
    links = [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5), (5, 6), (7, 8), (8, 9), (9, 10), (10, 11), (12, 13), (13, 16 - 1), (15, 14), (14, 12), (14, 16), (16, 17)]
    mets = []; tm = 24.0
    while tm < DUR - 26: mets.append((tm, rng.uniform(0.15, math.pi - 0.15) + math.pi, rng.uniform(90, 160), rng.uniform(190, 300))); tm += rng.uniform(17, 27)
    rung = set(); side = {}

    def sky(top, bot):
        def f(c):
            g = cairo.LinearGradient(0, 0, 0, 640); g.add_color_stop_rgb(0, *rgb(top)); g.add_color_stop_rgb(0.65, *lerp_col([rgb(top), rgb(bot)], 0.45)); g.add_color_stop_rgb(1, *rgb(bot))
            c.set_source(g); c.paint()
        return cached(f)
    night, dawn = sky('#040817', '#14234a'), sky('#14224c', '#e09a86')

    def fg(c):
        c.set_source_rgb(*rgb('#0f1836')); c.move_to(0, H)
        for x in range(0, W + 9, 8): c.line_to(x, 588 - 26 * math.sin(x / 190 + 0.6) - 12 * math.sin(x / 71))
        c.line_to(W, H); c.fill()
        r = np.random.default_rng(21)
        for x in list(np.linspace(-10, 430, 11)) + list(np.linspace(850, 1290, 11)):
            e = abs(x - 640) / 640; pine(c, x + r.uniform(-12, 12), 640 + r.uniform(-8, 16), (90 + 170 * e ** 2) * r.uniform(0.8, 1.15), rgb('#0a1129'), rgb('#4e619c'), 0.35)
        g = cairo.LinearGradient(0, 620, 0, H); g.add_color_stop_rgb(0, *rgb('#46588f')); g.add_color_stop_rgb(1, *rgb('#1b2850')); c.set_source(g)
        c.move_to(0, H)
        for x in range(0, W + 9, 8): c.line_to(x, 640 + 10 * math.sin(x / 230 + 2))
        c.line_to(W, H); c.fill()
        # cabin with one window awake
        c.set_source_rgb(*rgb('#141b38')); c.rectangle(590, 592, 100, 56); c.fill()
        c.set_source_rgb(*rgb('#8d9cce')); c.move_to(576, 596); c.line_to(640, 556); c.line_to(704, 596); c.close_path(); c.fill()
        soft(c, 640, 620, 70, rgb('#ffb860'), 0.3); c.set_source_rgb(*rgb('#ffd287')); c.rectangle(627, 606, 26, 26); c.fill()
        c.set_source_rgb(*rgb('#141b38')); c.rectangle(638.5, 606, 3, 26); c.fill()
    fgs = cached(fg)

    def draw(ctx, t):
        th = -SPAN * t / DUR                                                          # counter-clockwise around Polaris
        dw = ss((t - (DUR - 42)) / 40); sa = 1 - 0.72 * dw
        ctx.set_source_surface(night); ctx.paint()
        if dw > 0: ctx.set_source_surface(dawn); ctx.paint_with_alpha(0.75 * dw)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        pos = []
        for i, (r, p, s, c, a) in enumerate(S):
            an = p + th + 0.4; x, y = PX + r * math.cos(an), PY + r * math.sin(an); pos.append((x, y))
            ctx.set_source_rgba(*c, a * 0.62 * sa); ctx.set_line_width(2.2 if s < 3 else 3)
            ctx.arc(PX, PY, r, an, an - th); ctx.stroke()
            if i < 110:
                up = y < PY and x < PX
                if side.get(i) is False and up: ev.append(('n', t, int(max(0, 9 - r / 40)), 0.5))
                side[i] = up
        la = min(ss((t - 9) / 5), ss((75 - t) / 12)) * 0.20
        if la > 0:
            ctx.set_source_rgba(0.75, 0.85, 1, la); ctx.set_line_width(3)
            for a, b in links: ctx.move_to(*pos[a]); ctx.line_to(*pos[b]); ctx.stroke()
        for (x, y), (r, p, s, c, a) in zip(pos, S):
            ctx.set_source_rgba(*c, min(1, a + 0.4) * sa); ctx.arc(x, y, s, 0, TAU); ctx.fill()
        soft(ctx, PX, PY, 26, rgb('#dfe8ff'), 0.35 * sa); ctx.set_source_rgba(1, 1, 1, 0.95 * sa); ctx.arc(PX, PY, 4, 0, TAU); ctx.fill()
        # Ursid meteors: they stream away from a point next to the pole star
        for (t0, an, r0, ln) in mets:
            u = (t - t0) / 2.6
            if 0 < u < 1:
                if t0 not in rung: rung.add(t0); ev.append(('c', t, len(rung) % 5, 0.6))
                rx, ry = PX - 30, PY + 60; h = r0 + ln * 1.7 * u; tl = max(r0, h - 120)
                ca, sn = math.cos(an), math.sin(an); aa = 0.65 * math.sin(math.pi * u) ** 1.0
                g = cairo.LinearGradient(rx + tl * ca, ry + tl * sn, rx + h * ca, ry + h * sn)
                g.add_color_stop_rgba(0, 0.8, 0.9, 1, 0); g.add_color_stop_rgba(1, 0.95, 0.98, 1, aa)
                ctx.set_source(g); ctx.set_line_width(3.5); ctx.move_to(rx + tl * ca, ry + tl * sn); ctx.line_to(rx + h * ca, ry + h * sn); ctx.stroke()
        ctx.set_source_surface(fgs); ctx.paint()
        if dw > 0: ctx.set_source_rgba(0.95, 0.65, 0.6, 0.12 * dw); ctx.rectangle(0, 560, W, 160); ctx.fill()
    return draw


SCENES = [
    (s_village, "Snowfall on a Sleeping Village"),
    (s_sleds, "The Sled Race"),
    (s_stones, "Ice Stones That Count π"),
    (s_baubles, "Pendulum Wave of Baubles"),
    (s_frost, "Frost on the Window"),
    (s_skate, "Curves on a Frozen Lake"),
    (s_trails, "Star Trails of the Longest Night"),
]
L.SCENES = SCENES
L.TITLE = ("The Longest Night", "25 minutes of winter physics  ·  for sleep  ·  study  ·  relaxation")
L.ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2: L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else: L.run(idx)

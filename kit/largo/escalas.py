# "Impossible Scales" scene set for the long relaxing format (reuses largo.py engine).
# Six calm re-imaginings of the channel's best Shorts: dominoes x1.5 all the way to the Moon (continuous log zoom),
# the harmonic overhang tower, gravity-train tunnels through the Earth, launch angles, the rolling race
# and stacked balls in slow motion.
# python3 escalas.py <scene_index> [preview_seconds_csv]     env OUT=<dir>
import math, sys, os
import numpy as np, cairo
os.environ.setdefault('DUR', '240')
import largo as L
from largo import rgb, lerp_col, ss, glow, W, H, TAU
from gravedad import starfield, draw_stars, soft, cached

DUR = int(os.environ['DUR'])
L.DUR = DUR; L.NF = DUR * L.FPS
FPS = L.FPS


def grad(c, stops, y0=0, y1=H):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, col in stops: g.add_color_stop_rgb(o, *col)
    c.set_source(g); c.paint()


def piece(xs, ys, x):
    return float(np.interp(x, xs, ys))


# ------------------------------------------------------------------ I. dominoes x1.5 to the Moon
def s_dominoes(ev):
    h0, q = 0.005, 1.5
    MOON = 3.844e8; RE = 6.371e6; RM = 1.737e6
    K = math.ceil(math.log(MOON / 0.85 / h0) / math.log(q))
    h = [h0 * q ** k for k in range(K + 1)]
    tk = [0.17 * x for x in h]
    xs = [0.0]
    for k in range(K): xs.append(xs[-1] + 0.62 * h[k])
    T0 = 7.0; STEP = (DUR - 34 - T0) / K
    hit = []
    for k in range(K):
        gap = (xs[k + 1] - tk[k + 1] / 2) - (xs[k] + tk[k] / 2)
        hit.append(math.asin(min(0.99, gap / h[k])))
    hit.append(0.62)
    # the Moon sits where the last domino's top comes to rest
    px = xs[K] + tk[K] / 2; a = hit[K]
    tipx, tipy = px + h[K] * math.sin(a) - tk[K] * math.cos(a), h[K] * math.cos(a) + tk[K] * math.sin(a)
    mx, my = tipx + RM * 1.2 * math.cos(a), tipy + RM * 1.2 * math.sin(a)
    cols = [lerp_col([rgb('#f3e6cf'), rgb('#f2c48d'), rgb('#e69a8a'), rgb('#b9a0e8'), rgb('#9fc7f0')], k / K) for k in range(K + 1)]
    stars = starfield(31, 160, amax=0.55)
    rng = np.random.default_rng(4)
    clouds = [(rng.uniform(-3e3, 6e4), rng.uniform(1.5e3, 9e3), rng.uniform(1.5e3, 6e3)) for _ in range(40)]
    LS = [-2.3, -0.6, 0.6, 2.6, 4.2, 5.6, 9.0]
    TOP = [rgb('#1e1614'), rgb('#1e1a2a'), rgb('#16234e'), rgb('#0f1a44'), rgb('#080d26'), rgb('#03040c'), rgb('#03040c')]
    BOT = [rgb('#3d2a20'), rgb('#3a2c3c'), rgb('#b77060'), rgb('#4b5a9a'), rgb('#1a2050'), rgb('#070916'), rgb('#070916')]
    GND = [rgb('#5b3c26'), rgb('#4a3324'), rgb('#1f2b25'), rgb('#1b2a2c'), rgb('#1f3a5a'), rgb('#2d5f8c'), rgb('#2d5f8c')]
    said = set()
    GY = 560

    def theta(k, t):
        u = (t - (T0 + k * STEP)) / STEP
        if u <= 0: return 0.0
        if u < 1: return hit[k] * u * u
        if k == K: return hit[k]
        return hit[k] + (1.25 - hit[k]) * ss((u - 1) / 2.5)

    def draw(ctx, t):
        c = min(max((t - T0) / STEP, 0), K) + 0.35 * ss((t - (T0 + K * STEP)) / 22)
        hc = h0 * q ** c; s = 175 / hc
        Lg = math.log10(hc)
        i = min(int(c), K - 1); f = c - i
        xc = xs[i] + (xs[i + 1] - xs[i]) * f + 0.4 * hc
        top = tuple(piece(LS, [x[j] for x in TOP], Lg) for j in range(3))
        bot = tuple(piece(LS, [x[j] for x in BOT], Lg) for j in range(3))
        gc = tuple(piece(LS, [x[j] for x in GND], Lg) for j in range(3))
        grad(ctx, [(0, top), (1, bot)], 0, GY)
        sa = ss((Lg - 3.6) / 1.6)
        if sa > 0:
            ctx.save(); ctx.translate(0, 0)
            for x, y, al, r in stars:
                ctx.set_source_rgba(0.9, 0.92, 1, al * sa); ctx.arc(x, y, r, 0, TAU); ctx.fill()
            ctx.restore()
        if Lg < 0.2:                         # warm lamp in the room
            soft(ctx, 1040, 120, 380, rgb('#ffb978'), 0.16 * (1 - ss((Lg + 1.2) / 1.4)))
        X = lambda wx: 640 + (wx - xc) * s
        Y = lambda wy: GY - wy * s
        # clouds (world objects)
        for cx, cy, cw in clouds:
            ww = cw * s
            if 6 < ww < 2600:
                al = 0.10 * min(1, (ww - 6) / 30) * (1 - ss((Lg - 4.2) / 0.8))
                if al > 0.003:
                    ctx.save(); ctx.translate(X(cx), Y(cy)); ctx.scale(1, 0.28)
                    soft(ctx, 0, 0, ww * 0.5, rgb('#e8d8e8'), al * 3); ctx.restore()
        # ground / Earth
        rs = RE * s
        if rs < 2.5e4:
            ex, ey = X(0), GY + rs
            soft(ctx, ex, ey, rs * 1.08 + 6, rgb('#7fb2ff'), 0.35)
            g = cairo.RadialGradient(ex - rs * 0.3, ey - rs * 0.3, 0, ex, ey, rs)
            g.add_color_stop_rgb(0, *rgb('#4f8fc8')); g.add_color_stop_rgb(1, *gc)
            ctx.set_source(g); ctx.arc(ex, ey, max(rs, 5.0), 0, TAU); ctx.fill()
            ra = ss((Lg - 5.2) / 1.0)
            ctx.set_source_rgba(1, 0.85, 0.6, 0.22 * ra); ctx.set_line_width(3)
            ctx.move_to(ex, GY); ctx.line_to(W + 10, GY); ctx.stroke()
        else:
            ctx.set_source_rgb(*gc); ctx.rectangle(0, GY, W, H - GY); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.06); ctx.rectangle(0, GY, W, 3); ctx.fill()
        # the Moon
        ms = RM * s
        if ms < 4000 and Lg > 6.0:
            mxs, mys = X(mx), Y(my)
            r = max(ms, 3.5)
            soft(ctx, mxs, mys, r * 5 + 18, rgb('#f4eedc'), 0.35 * ss((Lg - 6.5) / 1.0))
            ctx.set_source_rgba(0.94, 0.92, 0.86, ss((Lg - 6.2) / 0.8)); ctx.arc(mxs, mys, r, 0, TAU); ctx.fill()
        # dominoes
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for k in range(K + 1):
            hp = h[k] * s
            if hp < 0.7: continue
            pxs = X(xs[k] + tk[k] / 2)
            if pxs < -hp - 20 or pxs - tk[k] * s > W + 20: continue
            th = theta(k, t)
            if k < K and th >= hit[k] - 1e-9 and (T0 + k * STEP + STEP) not in said:
                said.add(T0 + k * STEP + STEP); ev.append(('n', t, [0, 2, 4, 3, 5, 4, 7, 6, 5, 8][k % 10], 0.55))
            if k == K and th >= hit[k] and 'moon' not in said:
                said.add('moon'); ev.append(('c', t, 2, 0.8))
            ctx.save(); ctx.translate(pxs, GY); ctx.rotate(th)
            w = tk[k] * s
            ctx.rectangle(-w, -hp, w, hp)
            g = cairo.LinearGradient(-w, 0, 0, 0)
            cc = cols[k]
            g.add_color_stop_rgb(0, cc[0] * 0.78, cc[1] * 0.78, cc[2] * 0.8); g.add_color_stop_rgb(1, *cc)
            ctx.set_source(g); ctx.fill_preserve()
            if hp > 30:
                ctx.set_source_rgba(0.1, 0.08, 0.12, 0.35); ctx.set_line_width(3); ctx.stroke()
                ctx.set_source_rgba(0.2, 0.15, 0.2, 0.35); ctx.rectangle(-w * 0.62, -hp * 0.52, w * 0.24, hp * 0.04); ctx.fill()
            else:
                ctx.new_path()
            ctx.restore()
    return draw


# ------------------------------------------------------------------ II. the harmonic overhang tower
def s_overhang(ev):
    N = 22; BH = 0.2
    r_end = [0.0] * (N + 2)                   # r_end[j]: right end of block j (1 = top)
    for j in range(1, N + 1): r_end[j] = sum(1 / (2 * k) for k in range(j, N + 1))
    blocks = []                                # bottom first: (centre x, y bottom)
    for i in range(N):
        j = N - i; blocks.append((r_end[j] - 0.5, i * BH))
    T0 = 7.0; STEP = 8.9; SL = 5.0
    cols = [lerp_col([rgb('#d9b98f'), rgb('#e7a98a'), rgb('#c79ad6'), rgb('#8fb4e8'), rgb('#9fe0cf')], i / (N - 1)) for i in range(N)]
    stars = starfield(8, 110, ymax=430, amax=0.45)
    EX = 560; GY = 640

    def bg(c):
        grad(c, [(0, rgb('#060a1e')), (0.6, rgb('#15214a')), (1, rgb('#2b3560'))])
        draw_stars(c, stars)
        soft(c, 1060, 150, 160, rgb('#e6ecff'), 0.2); c.set_source_rgb(*rgb('#eef1ff')); c.arc(1060, 150, 30, 0, TAU); c.fill()
        for amp, by, col, sd in ((70, 520, '#1a2350', 1), (40, 590, '#151d42', 3)):
            c.set_source_rgb(*rgb(col)); c.move_to(0, H)
            for x in range(0, W + 9, 8): c.line_to(x, by - amp * (0.6 + 0.4 * math.sin(x / 230 + sd)) * abs(math.sin(x / 400 + sd)))
            c.line_to(W, H); c.fill()
        c.set_source_rgb(*rgb('#0d1430')); c.rectangle(0, 660, W, 60); c.fill()          # lake
        for k in range(14):
            yy = 668 + k * 4; ww = 60 - k * 3
            c.set_source_rgba(0.9, 0.93, 1, 0.10); c.rectangle(1060 - ww / 2 + (k % 3) * 6, yy, ww, 2); c.fill()
    bgs = cached(bg)
    said = set()

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        n_vis = min(N, max(0, int((t - T0) / STEP) + 1))
        z = ss((t - T0) / (N * STEP))
        s = 230 - 112 * z
        ox = EX - 0.55 * s * z * 0.5
        X = lambda wx: ox + wx * s
        Y = lambda wy: GY - wy * s
        # cliff ledge
        g = cairo.LinearGradient(0, GY, 0, H)
        g.add_color_stop_rgb(0, *rgb('#3a3146')); g.add_color_stop_rgb(1, *rgb('#1a1528'))
        ctx.set_source(g); ctx.move_to(-10, GY); ctx.line_to(X(0), GY); ctx.line_to(X(0) - 18, H); ctx.line_to(-10, H); ctx.fill()
        ctx.set_source_rgba(1, 0.9, 0.8, 0.12); ctx.rectangle(-10, GY, X(0) + 10, 3); ctx.fill()
        # centre of mass guide
        ctx.set_source_rgba(1, 0.9, 0.7, 0.16 + 0.25 * ss((t - (T0 + N * STEP)) / 3)); ctx.set_line_width(3); ctx.set_dash([8, 10])
        ctx.move_to(X(0), GY); ctx.line_to(X(0), Y(N * BH + 0.6)); ctx.stroke(); ctx.set_dash([])
        mass = 0; mxs = 0; mys = 0
        for i in range(n_vis):
            cx, yb = blocks[i]
            u = (t - (T0 + i * STEP)) / SL
            p = 1 - (1 - min(max(u, 0), 1)) ** 3
            al = ss(u * 2.5)
            x = cx - 2.6 * (1 - p)
            yb2 = yb + 0.25 * (1 - p) ** 2
            if u >= 1:
                if i not in said: said.add(i); ev.append(('n', T0 + i * STEP + SL, i % 11, 0.55))
                mass += 1; mxs += cx; mys += yb + BH / 2
            x0, y0 = X(x - 0.5), Y(yb2 + BH)
            ctx.rectangle(x0 + 1.5, y0 + 1.5, s - 3, BH * s - 3)
            g = cairo.LinearGradient(0, y0, 0, y0 + BH * s)
            cc = cols[i]; g.add_color_stop_rgba(0, *cc, al); g.add_color_stop_rgba(1, cc[0] * 0.75, cc[1] * 0.75, cc[2] * 0.8, al)
            ctx.set_source(g); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.12 * al); ctx.rectangle(x0 + 4, y0 + 4, s - 8, 3); ctx.fill()
        if mass:
            fx, fy = mxs / mass, mys / mass
            glow(ctx, X(fx), Y(fy), 6, rgb('#ffe9b8'), 0.85)
            ctx.set_source_rgba(1, 0.92, 0.75, 0.25); ctx.set_line_width(3)
            ctx.move_to(X(fx), Y(fy) + 9); ctx.line_to(X(fx), GY); ctx.stroke()
        if t > T0 + (N - 1) * STEP + SL and 'done' not in said:
            said.add('done'); ev.append(('c', t, 4, 0.8))
        ea = ss((t - (T0 + (N - 1) * STEP + SL + 3)) / 4)
        if ea > 0:                               # overhang span
            yy = Y(N * BH) - 22
            ctx.set_source_rgba(1, 0.9, 0.7, 0.5 * ea); ctx.set_line_width(3)
            ctx.move_to(X(0), yy); ctx.line_to(X(r_end[1]), yy); ctx.stroke()
            for xx in (X(0), X(r_end[1])):
                ctx.move_to(xx, yy - 9); ctx.line_to(xx, yy + 9); ctx.stroke()
    return draw


# ------------------------------------------------------------------ III. gravity-train tunnels through the Earth
def s_tunnels(ev):
    CX, CY, R = 640, 362, 285
    T = 22.0; w = TAU / T
    rng = np.random.default_rng(12)
    stars = starfield(17, 130, amax=0.45)
    # rounds: (start, end, chords [(phi, d)], release offsets, colours)
    r1 = [(0.35, 0.0), (1.2, 0.38), (2.3, 0.62), (2.9, 0.8), (4.3, 0.91), (5.2, 0.5)]
    r2 = [(k * TAU / 9 + 0.3, 0.15 + 0.08 * k) for k in range(9)]
    P = -math.pi / 2                               # common surface point at the top
    r3 = []
    for k in range(13):
        al = -1.25 + 2.5 * k / 12                  # angle from the vertical diameter
        r3.append(('fan', al))
    rounds = [(6, 78, r1, [8.0] * 6), (78, 160, r2, [82 + 2.4 * k for k in range(9)]), (160, DUR, r3, [164.0] * 13)]
    pal = [rgb('#ffcf8a'), rgb('#ff9f8a'), rgb('#e79ad0'), rgb('#ab9cf0'), rgb('#8cc6f2'), rgb('#8fe3c8'), rgb('#e6ef9a')]

    def chord(c):
        if c[0] == 'fan':
            al = c[1]; ux, uy = math.sin(al), math.cos(al)     # downwards from top point
            ax, ay = CX + R * math.cos(P), CY + R * math.sin(P)
            ln = 2 * R * math.cos(al)
            return (ax, ay), (ax + ux * ln, ay + uy * ln)
        phi, d = c
        nx, ny = math.cos(phi), math.sin(phi)
        a = R * math.sqrt(max(0, 1 - d * d))
        mx, my = CX + nx * d * R, CY + ny * d * R
        return (mx - ny * a, my + nx * a), (mx + ny * a, my - nx * a)

    def earth(c):
        grad(c, [(0, rgb('#04050e')), (1, rgb('#0a0c22'))]); draw_stars(c, stars)
        soft(c, CX, CY, R * 1.25, rgb('#6fa8ff'), 0.18)
        for rr, col in ((R, '#2c5d80'), (R - 10, '#4a3a5a'), (R * 0.82, '#6a3f4e'), (R * 0.55, '#b0634a'), (R * 0.36, '#e3a05c'), (R * 0.2, '#f6d79a')):
            g = cairo.RadialGradient(CX, CY, rr * 0.6, CX, CY, rr)
            cc = rgb(col); g.add_color_stop_rgb(0, *[min(1, x * 1.1) for x in cc]); g.add_color_stop_rgb(1, *cc)
            c.set_source(g); c.arc(CX, CY, rr, 0, TAU); c.fill()
        c.set_source_rgba(0.6, 0.85, 1, 0.35); c.set_line_width(3); c.arc(CX, CY, R + 2, 0, TAU); c.stroke()
    bgs = cached(earth)
    said = set()

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ri, (ta, tb, chs, rel) in enumerate(rounds):
            al = min(ss((t - ta) / 3), ss((tb - t) / 3))
            if al <= 0: continue
            pts = []
            for k, c in enumerate(chs):
                (x0, y0), (x1, y1) = chord(c)
                col = pal[k % len(pal)]
                ctx.set_source_rgba(0.02, 0.02, 0.06, 0.75 * al); ctx.set_line_width(9); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
                ctx.set_source_rgba(*col, 0.16 * al); ctx.set_line_width(3); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
                tr = t - rel[k]
                ph = lambda tt: 0.5 - 0.5 * math.cos(w * max(tt, 0))
                for j in range(7, -1, -1):
                    p = ph(tr - j * 0.12)
                    x, y = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
                    if j: ctx.set_source_rgba(*col, 0.10 * al * (1 - j / 8)); ctx.arc(x, y, 7, 0, TAU); ctx.fill()
                p = ph(tr); x, y = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
                pts.append((x, y))
                glow(ctx, x, y, 7, col, al)
                if tr > 0:
                    nh = int(tr / (T / 2))
                    key = (ri, k, nh)
                    if nh >= 1 and key not in said:
                        said.add(key)
                        if ri == 1: ev.append(('n', t, k % 9, 0.55))
                        elif k == 0: ev.append(('c' if nh % 2 == 0 else 'n', t, nh % 5 + 2, 0.6))
            if ri == 2 and t > rel[0]:                  # the balls lie on one circle
                p = 0.5 - 0.5 * math.cos(w * (t - rel[0]))
                rr = R * p
                ctx.set_source_rgba(1, 0.95, 0.8, 0.22 * al); ctx.set_line_width(3)
                ctx.arc(CX, CY - R + rr, max(rr, 0.1), 0, TAU); ctx.stroke()
            if ri == 0 and t > 26:                      # satellite skimming the surface, same period
                sa = al * ss((t - 26) / 4)
                phi, _ = chs[0]; (x0, y0), (x1, y1) = chord(chs[0])
                ang = w * (t - rel[0])
                ux, uy = (x1 - x0) / (2 * R), (y1 - y0) / (2 * R); vx, vy = -uy, ux
                rs = R + 16
                sx = CX - ux * rs * math.cos(ang) + vx * rs * math.sin(ang)
                sy = CY - uy * rs * math.cos(ang) + vy * rs * math.sin(ang)
                ctx.set_source_rgba(1, 1, 1, 0.10 * sa); ctx.set_line_width(3); ctx.arc(CX, CY, rs, 0, TAU); ctx.stroke()
                bx, by = pts[0]
                ctx.set_source_rgba(1, 0.9, 0.7, 0.25 * sa); ctx.set_dash([5, 8]); ctx.move_to(sx, sy); ctx.line_to(bx, by); ctx.stroke(); ctx.set_dash([])
                glow(ctx, sx, sy, 6, rgb('#f4f1ff'), sa)
    return draw


# ------------------------------------------------------------------ IV. launch angles at dusk
def s_angles(ev):
    GY = 600; LX = 150; G = 118.0
    V45 = math.sqrt(960 * G)
    rng = np.random.default_rng(3)
    shots = []                                   # (t_launch, angle_deg, speed)
    t = 8.0
    shots.append((t, 45, V45)); t += 7
    shots += [(t, 30, V45), (t, 60, V45)]; t += 7
    shots += [(t, 15, V45), (t, 75, V45)]; t += 7
    shots += [(t, 20, V45), (t, 70, V45)]; t += 11
    for a in range(15, 80, 10): shots.append((t, a, V45)); t += 1.6
    t += 9
    tb = t
    for a in range(10, 85, 5): shots.append((tb, a, V45))
    env = (tb, tb + 40)
    t = tb + 13
    for v in (0.55, 0.7, 0.85, 1.0): shots.append((t, 45, V45 * v)); t += 2.2
    t += 9
    while t < DUR - 14:
        shots.append((t, float(rng.uniform(12, 78)), V45 * float(rng.uniform(0.75, 1.0)))); t += float(rng.uniform(2.0, 3.6))
    env2 = (t - 50, DUR)
    stars = starfield(5, 70, ymax=300, amax=0.35)

    def bg(c):
        grad(c, [(0, rgb('#101538')), (0.55, rgb('#3b3a6e')), (0.86, rgb('#b5727a')), (1, rgb('#d99a7d'))], 0, GY)
        draw_stars(c, stars)
        for amp, by, col, sd in ((60, 540, '#3a3462', 1), (34, 575, '#2d2a52', 2.5)):
            c.set_source_rgb(*rgb(col)); c.move_to(0, GY)
            for x in range(0, W + 9, 8): c.line_to(x, by - amp * (0.5 + 0.5 * math.sin(x / 190 + sd)) * (0.6 + 0.4 * math.sin(x / 77)))
            c.line_to(W, GY); c.fill()
        grad_g = cairo.LinearGradient(0, GY, 0, H)
        grad_g.add_color_stop_rgb(0, *rgb('#1d2a30')); grad_g.add_color_stop_rgb(1, *rgb('#0f171c'))
        c.set_source(grad_g); c.rectangle(0, GY, W, H - GY); c.fill()
        c.set_source_rgba(1, 0.85, 0.7, 0.12); c.rectangle(0, GY, W, 3); c.fill()
        c.set_source_rgb(*rgb('#2c2440')); c.arc(LX, GY + 6, 26, math.pi, TAU); c.fill()
    bgs = cached(bg)
    said = set()

    def col(a):
        return lerp_col([rgb('#ff9e7a'), rgb('#ffd47a'), rgb('#9fe6b8'), rgb('#8cc8f5'), rgb('#c3a6f2')], (a - 10) / 70)

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        for (ea, eb) in (env, env2):
            al = min(ss((t - ea - 2) / 5), ss((eb - t) / 4)) * 0.4
            if al > 0:
                ctx.set_source_rgba(1, 0.95, 0.85, al); ctx.set_line_width(3); ctx.set_dash([6, 9])
                hmax = V45 ** 2 / (2 * G); xm = V45 ** 2 / G
                for i in range(0, 101):
                    x = -xm + 2 * xm * i / 100
                    if x < 0: continue
                    y = hmax - G * x * x / (2 * V45 ** 2)
                    if i == 0 or x - 2 * xm / 100 < 0: ctx.move_to(LX + x, GY - y)
                    else: ctx.line_to(LX + x, GY - y)
                ctx.stroke(); ctx.set_dash([])
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        aim = None
        for i, (t0, a, v) in enumerate(shots):
            tt = t - t0
            ar = math.radians(a); vx, vy = v * math.cos(ar), v * math.sin(ar)
            tf = 2 * vy / G
            if -1.2 < tt < 0: aim = a
            if tt < 0 or tt > tf + 9: continue
            fa = 1 - ss((tt - tf - 2) / 7)
            te = min(tt, tf)
            cc = col(a)
            n = max(2, int(te * 12))
            ctx.set_source_rgba(*cc, 0.42 * fa); ctx.set_line_width(3)
            for j in range(n + 1):
                u = te * j / n
                x, y = LX + vx * u, GY - (vy * u - 0.5 * G * u * u)
                (ctx.move_to if j == 0 else ctx.line_to)(x, y)
            ctx.stroke()
            x, y = LX + vx * te, GY - (vy * te - 0.5 * G * te * te)
            if tt < tf:
                glow(ctx, x, y, 7, cc)
            else:
                if i not in said:
                    said.add(i); ev.append(('n', t, int((a - 10) / 70 * 9), 0.55 if v == V45 else 0.45))
                u = (tt - tf) / 3.5
                if u < 1:
                    ctx.set_source_rgba(*cc, 0.6 * (1 - u)); ctx.save(); ctx.translate(x, GY); ctx.scale(1, 0.3)
                    ctx.arc(0, 0, 8 + 40 * u, 0, TAU); ctx.restore(); ctx.stroke()
                glow(ctx, x, GY - 5, 5, cc, 0.8 * fa)
        # launcher barrel
        if aim is None:
            prev = [s for s in shots if s[0] <= t]
            aim = prev[-1][1] if prev else 45
        if not hasattr(draw, 'a'): draw.a = 45.0
        draw.a += (aim - draw.a) * 0.12
        ar = math.radians(draw.a)
        ctx.set_source_rgb(*rgb('#d9cbe6')); ctx.set_line_width(10)
        ctx.move_to(LX, GY - 4); ctx.line_to(LX + 38 * math.cos(ar), GY - 4 - 38 * math.sin(ar)); ctx.stroke()
        ctx.set_source_rgb(*rgb('#3d3358')); ctx.arc(LX, GY - 2, 12, 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------------ V. the rolling race
def s_rolling(ev):
    KIND = {'block': 1.0, 'sphere': 5 / 7, 'disk': 2 / 3, 'shell': 3 / 5, 'hoop': 0.5}
    COLS = {'block': rgb('#9fd8f0'), 'sphere': rgb('#ffb27a'), 'disk': rgb('#ffd98a'), 'shell': rgb('#c7a8f0'), 'hoop': rgb('#8fe0b8')}
    races = [
        (['hoop', 'disk', 'sphere', 'block'], [30, 30, 30, 30], 7.5),
        (['sphere', 'sphere', 'hoop', 'hoop'], [18, 34, 18, 34], 7.5),
        (['shell', 'sphere', 'disk', 'hoop'], [30, 30, 30, 30], 9.0),
        (['disk', 'hoop', 'block', 'shell'], [26, 30, 26, 30], 10.0),
        (['hoop', 'disk', 'disk', 'hoop'], [16, 16, 36, 36], 9.0),
        (['block', 'shell', 'hoop', 'sphere'], [30, 30, 30, 30], 11.0),
    ]
    X0, LEN = 150, 960
    TBLOCK = 11.5
    SEG = (DUR - 6) / len(races)
    stars = starfield(22, 60, ymax=250, amax=0.3)

    def bg(c):
        grad(c, [(0, rgb('#0b1a24')), (0.7, rgb('#173240')), (1, rgb('#21414a'))])
        draw_stars(c, stars)
        soft(c, 1100, 110, 240, rgb('#ffd7a0'), 0.10)
    bgs = cached(bg)
    said = set()

    def geom(ang, lane):
        y0 = 120 + lane * 112
        return y0, math.tan(math.radians(ang))

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ri = min(int(max(t - 6, 0) / SEG), len(races) - 1)
        ts = 6 + ri * SEG
        kinds, rad, ang = races[ri]
        al = min(ss((t - ts + 0.5) / 3), ss((ts + SEG - t) / 3)) if t > 4 else ss((t - 1) / 3)
        tr = t - ts - 5.0
        a_block = 2 * LEN / TBLOCK ** 2 * (ang / 9.0)
        fin = []
        for lane, (k, r) in enumerate(zip(kinds, rad)):
            y0, sl = geom(ang, lane)
            ca, sa = math.cos(math.atan(sl)), math.sin(math.atan(sl))
            x1, y1 = X0 + LEN * ca, y0 + LEN * sa
            # ramp
            ctx.set_source_rgba(0.85, 0.75, 0.6, 0.55 * al); ctx.set_line_width(5)
            ctx.move_to(X0 - 20, y0 - 20 * sl); ctx.line_to(x1 + 40 * ca, y1 + 40 * sa); ctx.stroke()
            ctx.set_source_rgba(1, 0.95, 0.85, 0.18 * al); ctx.set_line_width(3)
            ctx.move_to(x1, y1 - 40); ctx.line_to(x1, y1 + 10); ctx.stroke()
            acc = a_block * KIND[k]
            tf = math.sqrt(2 * LEN / acc)
            d = 0.5 * acc * min(max(tr, 0), tf) ** 2
            fin.append(tf)
            if tr > tf and (ri, lane) not in said:
                said.add((ri, lane)); rank = sum(1 for f in fin if f < tf) + sum(1 for kk, rr in zip(kinds, rad) if 0)
                ev.append(('n', t, [7, 5, 4, 2, 0][min(4, len([1 for kk in kinds if KIND[kk] > KIND[k]]))], 0.6))
            nx, ny = sa, -ca                         # normal pointing up-left
            cx, cy = X0 + d * ca + nx * r, y0 + d * sa + ny * r
            cc = COLS[k]
            phi = d / r
            if k == 'block':
                ctx.save(); ctx.translate(cx, cy); ctx.rotate(math.atan(sl))
                ctx.set_source_rgba(*cc, 0.85 * al); ctx.rectangle(-r, -r, 2 * r, 2 * r); ctx.fill()
                ctx.set_source_rgba(1, 1, 1, 0.3 * al); ctx.rectangle(-r + 5, -r + 5, 2 * r - 10, 5); ctx.fill()
                ctx.restore(); continue
            if k == 'hoop':
                ctx.set_source_rgba(*cc, al); ctx.set_line_width(6); ctx.arc(cx, cy, r - 3, 0, TAU); ctx.stroke()
            elif k == 'shell':
                ctx.set_source_rgba(*cc, 0.25 * al); ctx.arc(cx, cy, r, 0, TAU); ctx.fill()
                ctx.set_source_rgba(*cc, al); ctx.set_line_width(4); ctx.arc(cx, cy, r - 2, 0, TAU); ctx.stroke()
            elif k == 'disk':
                ctx.set_source_rgba(*cc, al); ctx.arc(cx, cy, r, 0, TAU); ctx.fill()
                ctx.set_source_rgba(0.3, 0.2, 0.1, 0.35 * al); ctx.set_line_width(3)
                for j in range(3):
                    a = phi + j * TAU / 3; ctx.move_to(cx, cy); ctx.line_to(cx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a)); ctx.stroke()
            else:
                g = cairo.RadialGradient(cx - r * 0.35, cy - r * 0.35, r * 0.1, cx, cy, r)
                g.add_color_stop_rgba(0, 1, 0.95, 0.88, al); g.add_color_stop_rgba(1, cc[0] * 0.7, cc[1] * 0.7, cc[2] * 0.7, al)
                ctx.set_source(g); ctx.arc(cx, cy, r, 0, TAU); ctx.fill()
                ctx.set_source_rgba(1, 1, 1, 0.35 * al); ctx.set_line_width(3)
                ctx.arc(cx, cy, r * 0.62, phi, phi + 1.2); ctx.stroke()
            if k in ('hoop', 'shell'):
                glow(ctx, cx + (r - 3) * math.cos(phi), cy + (r - 3) * math.sin(phi), 4, (1, 1, 1), 0.7 * al)
        if tr > max(fin) + 0.3 and ('c', ri) not in said:
            said.add(('c', ri)); ev.append(('c', t, 3, 0.7))
    return draw


# ------------------------------------------------------------------ VI. stacked balls in slow motion
def s_stack(ev):
    GY = 650; G = 420.0; HD = 120.0; E = 0.78
    rounds = [1, 2, 3, 2, 3, 4]
    RAD = [46, 30, 20, 13, 9]
    MR = 0.13
    pals = [[rgb('#f2c48d'), rgb('#e79ad0'), rgb('#8cc6f2'), rgb('#9fe6b8'), rgb('#fff0b0')],
            [rgb('#ff9e7a'), rgb('#c3a6f2'), rgb('#ffd98a'), rgb('#8fe3d8'), rgb('#ffffff')]]

    def sim(n):
        r = RAD[:n]
        h = [HD + sum(2 * x for x in r[:i]) + r[i] for i in range(n)]       # centre heights
        v0 = math.sqrt(2 * G * HD)
        tdrop = v0 / G
        vel = [-v0] * n
        vel[0] = v0 * E
        m = [MR ** i for i in range(n)]
        for i in range(n - 1):
            m1, m2, u1, u2 = m[i], m[i + 1], vel[i], vel[i + 1]
            vel[i] = ((m1 - m2) * u1 + 2 * m2 * u2) / (m1 + m2)
            vel[i + 1] = ((m2 - m1) * u2 + 2 * m1 * u1) / (m1 + m2)
        base = [r[0] + sum(2 * x for x in r[:i]) + r[i] - r[0] for i in range(n)]
        z0 = [r[i] + sum(2 * x for x in r[:i]) for i in range(n)]
        top = (vel[-1] ** 2) / (2 * G) + z0[-1]
        ln = tdrop + 2 * vel[-1] / G + 6
        return dict(h=h, z0=z0, vel=vel, tdrop=tdrop, top=top, ln=ln, r=r)
    sims = [sim(n) for n in rounds]
    PRE = 6.0
    tot = sum(s['ln'] + PRE for s in sims)
    slow = (DUR - 10) / tot
    starts = []; tt = 5.0
    for s in sims: starts.append(tt); tt += (s['ln'] + PRE) * slow
    print('stack peaks', [round(s['top']) for s in sims], 'slow', round(slow, 3))
    stars = starfield(41, 150, amax=0.45)
    said = set()

    def zpos(z, v, tt):
        # ballistic with bounces on the floor (restitution E), z = height of centre minus radius
        out = z
        while True:
            disc = v * v + 2 * G * z
            tg = (v + math.sqrt(disc)) / G
            if tt < tg: return z + v * tt - 0.5 * G * tt * tt, None
            tt -= tg; v = math.sqrt(disc) * E; z = 0.0
            if v < 25: return 0.0, None

    def draw(ctx, t):
        ri = 0
        for i, s0 in enumerate(starts):
            if t >= s0: ri = i
        S = sims[ri]; n = len(S['r']); ts = starts[ri]
        rl = (t - ts) / slow
        al = min(ss((rl) / 2.0), ss((S['ln'] + PRE - rl) / 2.0))
        tl = rl - PRE                                    # time since release
        zs = []
        for i in range(n):
            base = S['z0'][i] - S['r'][i]
            if tl < S['tdrop']:
                z = base + HD - 0.5 * G * max(tl, 0) ** 2
            else:
                z, _ = zpos(base, S['vel'][i], tl - S['tdrop'])
            zs.append(z + S['r'][i])
        ztop = max(zs[-1] + S['r'][-1], HD + 400)
        sc = min(1.0, 560 / (ztop + 60))
        # sky darkens with height
        hh = math.log10(max(ztop / 500, 1))
        top = lerp_col([rgb('#1a2244'), rgb('#0b1030'), rgb('#04060f')], min(hh / 1.6, 1))
        bot = lerp_col([rgb('#59406a'), rgb('#2a2d5a'), rgb('#141a3a')], min(hh / 1.6, 1))
        grad(ctx, [(0, top), (1, bot)], 0, GY)
        sa = ss(hh / 1.2)
        for x, y, a, r in stars:
            ctx.set_source_rgba(0.9, 0.92, 1, a * (0.25 + 0.75 * sa)); ctx.arc(x, y, r, 0, TAU); ctx.fill()
        # height marks every 100 / 1000 units
        for step, aa in ((100, 0.10), (1000, 0.16)):
            px = step * sc
            if px < 14: continue
            fa = aa * min(1, (px - 14) / 30)
            k = 1
            while GY - k * step * sc > -5:
                y = GY - k * step * sc
                ctx.set_source_rgba(0.8, 0.85, 1, fa); ctx.rectangle(0, y, W, 2); ctx.fill(); k += 1
        ctx.set_source_rgb(*rgb('#141629')); ctx.rectangle(0, GY, W, H - GY); ctx.fill()
        ctx.set_source_rgba(1, 0.85, 0.75, 0.14); ctx.rectangle(0, GY, W, 3); ctx.fill()
        pal = pals[ri % 2]
        for i in range(n):
            r = max(S['r'][i] * sc, 4.5)
            y = GY - zs[i] * sc
            cc = pal[i]
            soft(ctx, 640, GY + 4, r * 1.6, (0, 0, 0), 0.5 * al * max(0, 1 - zs[i] / 1500))
            g = cairo.RadialGradient(640 - r * 0.35, y - r * 0.35, r * 0.1, 640, y, r)
            g.add_color_stop_rgba(0, 1, 0.97, 0.92, al); g.add_color_stop_rgba(1, cc[0] * 0.72, cc[1] * 0.72, cc[2] * 0.75, al)
            ctx.set_source(g); ctx.arc(640, y, r, 0, TAU); ctx.fill()
            if i == n - 1 and sc < 0.6:
                soft(ctx, 640, y, r * 4, cc, 0.35 * al)
        if tl > S['tdrop'] and ('b', ri) not in said:
            said.add(('b', ri)); ev.append(('c' if n > 2 else 'n', t, n + 1, 0.7))
        tp = S['tdrop'] + S['vel'][-1] / G
        if tl > tp and ('p', ri) not in said:
            said.add(('p', ri)); ev.append(('n', t, 4 + n, 0.55))
        if tl > S['tdrop'] + 2 * S['vel'][-1] / G and ('l', ri) not in said:
            said.add(('l', ri)); ev.append(('n', t, 1, 0.5))
    return draw


SCENES = [
    (s_dominoes, "Dominoes, Each 1.5× Bigger, to the Moon"),
    (s_overhang, "The Leaning Tower of Blocks"),
    (s_tunnels, "Tunnels Through the Earth"),
    (s_angles, "Launch Angles at Dusk"),
    (s_rolling, "The Rolling Race"),
    (s_stack, "Stacked Balls in Slow Motion"),
]
L.SCENES = SCENES
L.TITLE = ("Impossible Scales", "24 minutes of surprising physics  ·  for sleep  ·  study  ·  relaxation")
L.ROMAN = ["I", "II", "III", "IV", "V", "VI"]

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2: L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else: L.run(idx)

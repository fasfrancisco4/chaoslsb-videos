# "Gentle Gravity" scene set for the long relaxing format (reuses largo.py engine).
# Slow versions of Short hits (black hole spiral, pendulum wave, Galton board) plus new
# gravity scenes (Kepler comets, shepherd moon in rings, three-body dances, inspiralling binary).
# python3 gravedad.py <scene_index> [preview_seconds_csv]     env OUT=<dir>
import math, sys, os
import numpy as np, cairo
import largo as L
from largo import rgb, lerp_col, ss, glow, W, H, TAU

DUR = int(os.environ.get('DUR', 215))
L.DUR = DUR; L.NF = DUR * L.FPS
FPS = L.FPS
DT = 1.0 / FPS


def vgrad(ctx, top, bot):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    ctx.set_source(g); ctx.paint()


def starfield(seed, n, ymax=H, amax=0.45):
    r = np.random.default_rng(seed)
    return [(r.uniform(0, W), r.uniform(0, ymax), r.uniform(0.12, amax), r.uniform(1.2, 2.0)) for _ in range(n)]


def draw_stars(ctx, stars, tint=(0.88, 0.9, 1.0)):
    for x, y, a, s in stars:
        ctx.set_source_rgba(*tint, a); ctx.arc(x, y, s, 0, TAU); ctx.fill()


def soft(ctx, x, y, r, c, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, TAU); ctx.fill()


def cached(fn):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); fn(c); return s


# ------------------------------------------------------------------ I. black hole stardust spiral
def s_blackhole(ev):
    rng = np.random.default_rng(21)
    N = 240; CX, CY = 640, 372; RH = 44; RMAX = 360; SQ = 0.40
    r = rng.uniform(RH + 20, RMAX, N); th = rng.uniform(0, TAU, N)
    hue = rng.uniform(0, 1, N)
    stars = starfield(4, 90, amax=0.4)
    inner, mid, outer = rgb('#fff1c9'), rgb('#ffb067'), rgb('#d46a9a')
    far = rgb('#7a5cc8')
    bgs = cached(lambda c: (vgrad(c, rgb('#0a0716'), rgb('#140b22')), draw_stars(c, stars)))

    def col(rr, h):
        u = (rr - RH) / (RMAX - RH)
        base = lerp_col([inner, mid, outer, far], u)
        return tuple(min(1, b + 0.08 * (h - 0.5)) for b in base)

    def omega(rr): return 0.075 * (RMAX / rr) ** 1.5

    def draw(ctx, t):
        if t > 0:
            dr = 2.0 * (RMAX / r) ** 0.9 * DT
            th[:] += omega(r) * DT; r[:] -= dr
            dead = np.where(r < RH + 3)[0]
            for i in dead:
                ev.append(('n', t, int(((th[i] % TAU) / TAU) * 10), 0.5))
                r[i] = RMAX + rng.uniform(0, 30); th[i] = rng.uniform(0, TAU); hue[i] = rng.uniform()
        ctx.set_source_surface(bgs); ctx.paint()
        # soft halo of the disk
        soft(ctx, CX, CY, 330, rgb('#ff9a5c'), 0.07)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)

        def parts(front):
            for i in range(N):
                s = math.sin(th[i])
                if (s > 0) != front: continue
                rr = r[i]; a = th[i]; w = omega(rr)
                fa = min(1.0, (RMAX + 30 - rr) / 40.0) * min(1.0, (rr - RH) / 14.0)
                if fa <= 0: continue
                beam = 0.75 + 0.25 * math.cos(a)           # approaching side a little brighter
                c = col(rr, hue[i])
                tl = min(0.9, w * 1.4)
                ctx.set_source_rgba(*c, 0.55 * fa * beam); ctx.set_line_width(3.2 if rr > 120 else 3.8)
                for k in range(4):
                    aa = a - tl * k / 3
                    x = CX + rr * math.cos(aa); y = CY + SQ * rr * math.sin(aa)
                    (ctx.move_to if k == 0 else ctx.line_to)(x, y)
                ctx.stroke()
                ctx.set_source_rgba(*c, 0.9 * fa * beam)
                ctx.arc(CX + rr * math.cos(a), CY + SQ * rr * math.sin(a), 2.6, 0, TAU); ctx.fill()
        parts(False)
        # lensed photon ring + horizon
        for rr, al in ((RH * 2.0, 0.06), (RH * 1.55, 0.10), (RH * 1.25, 0.18)):
            ctx.set_source_rgba(1.0, 0.78, 0.5, al); ctx.arc(CX, CY, rr, 0, TAU); ctx.fill()
        ctx.set_source_rgba(1.0, 0.86, 0.62, 0.55); ctx.set_line_width(4)
        ctx.arc(CX, CY, RH + 5, 0, TAU); ctx.stroke()
        ctx.set_source_rgb(0.01, 0.005, 0.02); ctx.arc(CX, CY, RH, 0, TAU); ctx.fill()
        parts(True)
    return draw


# ------------------------------------------------------------------ II. lantern pendulum wave
def s_lanterns(ev):
    N = 18; TC = 72.0; N0 = 20
    per = [TC / (N0 + k) for k in range(N)]
    Lp = [470 * (p / per[0]) ** 2 for p in per]
    PX, PY = 640, 70; TH0 = 0.42; WL = 640
    warm = [rgb('#ffcf7a'), rgb('#ff9f68'), rgb('#ff7f8a'), rgb('#e88ad6')]
    cols = [lerp_col(warm, k / (N - 1)) for k in range(N)]
    stars = starfield(8, 70, ymax=WL - 40, amax=0.35)

    def bgf(c):
        g = cairo.LinearGradient(0, 0, 0, WL)
        g.add_color_stop_rgb(0, *rgb('#081420')); g.add_color_stop_rgb(1, *rgb('#12303a'))
        c.set_source(g); c.rectangle(0, 0, W, WL); c.fill()
        draw_stars(c, stars)
        g = cairo.LinearGradient(0, WL, 0, H)
        g.add_color_stop_rgb(0, *rgb('#0d2630')); g.add_color_stop_rgb(1, *rgb('#06121a'))
        c.set_source(g); c.rectangle(0, WL, W, H - WL); c.fill()
        c.set_source_rgba(0.6, 0.85, 0.9, 0.18); c.rectangle(0, WL, W, 3); c.fill()
        c.set_line_width(3); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(N):
            yk = 150 + k * 25.5 + 12
            c.set_source_rgba(0.75, 0.9, 1.0, 0.05); c.move_to(300, yk); c.line_to(980, yk); c.stroke()
        c.set_source_rgba(0.75, 0.9, 1.0, 0.07); c.move_to(640, 140); c.line_to(640, 150 + N * 25.5); c.stroke()
    bgs = cached(bgf)
    cnt = [0] * N; chords = set()
    xs = np.linspace(PX - 160, PX + 160, N)

    def lantern(ctx, x, y, c, a, ang):
        soft(ctx, x, y + 6, 46, c, 0.22 * a)
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
        g = cairo.LinearGradient(-11, 0, 11, 0)
        g.add_color_stop_rgba(0, c[0] * 0.6, c[1] * 0.6, c[2] * 0.6, a)
        g.add_color_stop_rgba(0.5, min(1, c[0] + 0.15), min(1, c[1] + 0.15), min(1, c[2] + 0.15), a)
        g.add_color_stop_rgba(1, c[0] * 0.6, c[1] * 0.6, c[2] * 0.6, a)
        ctx.set_source(g)
        ctx.move_to(-7, -2); ctx.curve_to(-14, 4, -14, 20, -7, 26); ctx.line_to(7, 26)
        ctx.curve_to(14, 20, 14, 4, 7, -2); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(0.25, 0.17, 0.12, a); ctx.rectangle(-6, -5, 12, 4); ctx.fill(); ctx.rectangle(-6, 25, 12, 4); ctx.fill()
        ctx.restore()

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        pts = []
        for k in range(N):
            n = int(t / (per[k] / 2))
            if n != cnt[k]:
                cnt[k] = n; ev.append(('n', t, k % 10 + (0 if k < 10 else 2), 0.5))
            th = TH0 * math.cos(TAU * t / per[k])
            yk = 150 + k * 25.5
            px = PX
            x = px + 330 * math.sin(th) / math.sin(TH0); y = yk + 26 * (1 - math.cos(th)) / (1 - math.cos(TH0))
            pts.append((px, x, y, th, yk))
        m = round(t / TC)
        if m >= 1 and abs(t - m * TC) < 0.03 and m not in chords:
            chords.add(m); ev.append(('c', t, 0, 0.8))
        # reflections
        for k, (px, x, y, th, yk) in enumerate(pts):
            ry = 2 * WL - y + 40
            if ry < H + 30:
                ctx.set_source_rgba(*cols[k], 0.08); ctx.save(); ctx.translate(x, ry); ctx.scale(1, 0.45)
                ctx.arc(0, 0, 16, 0, TAU); ctx.restore(); ctx.fill()
        for k, (px, x, y, th, yk) in enumerate(pts):
            dx, dy = px - x, (yk - 260) - y; d = math.hypot(dx, dy)
            ctx.set_source_rgba(0.85, 0.78, 0.65, 0.30); ctx.set_line_width(3)
            ctx.move_to(x, y); ctx.line_to(x + dx / d * 26, y + dy / d * 26); ctx.stroke()
        for k, (px, x, y, th, yk) in enumerate(pts):
            lantern(ctx, x, y, cols[k], 1.0, -th * 0.5)
    return draw


# ------------------------------------------------------------------ III. stardust Galton board
def s_galton(ev):
    rng = np.random.default_rng(33)
    ROWS = 11; DX = 46; DY = 33; TOP = 96; CX = 640
    HOP = 0.24; SPAWN = 0.19; NBEAD = 270; RND = 71.0
    BIN0 = TOP + ROWS * DY + 14; FLOOR = 690; BR = 4.6
    NB = ROWS + 1
    bx = [CX + (j - ROWS / 2) * DX for j in range(NB)]
    pals = [rgb('#8fe8ff'), rgb('#ffd27a'), rgb('#ff9fc4')]
    stars = starfield(12, 60, amax=0.3)

    def bgf(c):
        vgrad(c, rgb('#06121a'), rgb('#0b1a22')); draw_stars(c, stars)
        for i in range(ROWS):
            for j in range(i + 1):
                x = CX + (j - i / 2) * DX; y = TOP + (i + 1) * DY
                soft(c, x, y, 11, rgb('#bff5e6'), 0.25)
                c.set_source_rgba(0.85, 1, 0.95, 0.85); c.arc(x, y, 3.2, 0, TAU); c.fill()
        c.set_source_rgba(0.7, 0.9, 0.95, 0.22); c.set_line_width(3)
        for j in range(NB + 1):
            x = CX + (j - ROWS / 2 - 0.5) * DX
            c.move_to(x, BIN0 + 8); c.line_to(x, FLOOR); c.stroke()
        c.move_to(CX - (ROWS / 2 + 0.5) * DX - 10, FLOOR + 2); c.line_to(CX + (ROWS / 2 + 0.5) * DX + 10, FLOOR + 2); c.stroke()
        # funnel
        c.move_to(CX - 70, 40); c.line_to(CX - 14, TOP - 6); c.move_to(CX + 70, 40); c.line_to(CX + 14, TOP - 6); c.stroke()
    bgs = cached(bgf)
    rounds = []
    for rd in range(int(DUR // RND) + 1):
        beads = []
        fill = [0] * NB
        for b in range(NBEAD):
            dirs = rng.integers(0, 2, ROWS)
            t0 = rd * RND + 2.0 + b * SPAWN
            j = int(dirs.sum()); slot = fill[j]; fill[j] += 1
            beads.append((t0, dirs, j, slot))
        rounds.append(beads)
    landed = set()
    PERROW = 4

    def bead_pos(t, t0, dirs, j, slot):
        u = (t - t0)
        if u < 0: return None
        # drop from funnel to first peg
        if u < 0.35:
            return CX, 50 + (TOP + DY - 9 - 50) * (u / 0.35) ** 2, False
        u -= 0.35
        k = int(u / HOP)
        if k < ROWS:
            f = (u - k * HOP) / HOP
            col = sum(dirs[:k])
            x0 = CX + (col - k / 2) * DX
            x1 = CX + (col + dirs[k] - (k + 1) / 2) * DX
            y0 = TOP + (k + 1) * DY - 9
            x = x0 + (x1 - x0) * f; y = y0 + DY * f * f - 10 * math.sin(math.pi * f)
            return x, y, False
        # fall into bin
        u -= ROWS * HOP
        row = slot // PERROW; cpos = slot % PERROW
        tx = bx[j] + (cpos - (PERROW - 1) / 2) * (2 * BR + 1.6) + (0 if row % 2 == 0 else 0.0)
        ty = FLOOR - BR - 1 - row * (2 * BR + 0.8)
        y0 = TOP + ROWS * DY + DY - 9
        x0 = CX + (j - ROWS / 2) * DX
        fall = math.sqrt(max(ty - y0, 1) / 900.0)
        if u < fall:
            f = u / fall
            return x0 + (tx - x0) * min(1, f * 1.5), y0 + (ty - y0) * f * f, False
        return tx, ty, True

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        rd = min(int(t // RND), len(rounds) - 1); tau = t - rd * RND
        c = pals[rd % 3]
        fade = ss((RND - 0.5 - tau) / 4.0) if rd < len(rounds) - 1 or True else 1.0
        if fade <= 0: return
        # bell curve guide grows with the pile
        done = min(1.0, max(0.0, (tau - 2) / (NBEAD * SPAWN + 4)))
        ctx.set_line_width(3)
        moving = []
        ctx.set_source_rgba(*c, 0.85 * fade)
        for (t0, dirs, j, slot) in rounds[rd]:
            p = bead_pos(t, t0, dirs, j, slot)
            if p is None: break
            x, y, settled = p
            if settled:
                key = (rd, slot, j)
                if key not in landed:
                    landed.add(key); ev.append(('n', t, j % 12, 0.42))
                ctx.arc(x, y, BR, 0, TAU); ctx.new_sub_path()
            else:
                moving.append((x, y))
        ctx.fill()
        for x, y in moving:
            soft(ctx, x, y, 16, c, 0.35 * fade)
            ctx.set_source_rgba(min(1, c[0] + 0.2), min(1, c[1] + 0.2), min(1, c[2] + 0.2), fade)
            ctx.arc(x, y, BR + 0.6, 0, TAU); ctx.fill()
        # gaussian outline
        if done > 0.55:
            a = ss((done - 0.55) / 0.3) * 0.5 * fade
            sig = math.sqrt(ROWS) / 2
            pk = NBEAD * 1 / (sig * math.sqrt(TAU))
            hscale = (2 * BR + 0.8) / PERROW
            ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(3)
            for i in range(121):
                xx = -ROWS / 2 - 0.5 + (ROWS + 1) * i / 120
                yy = pk * math.exp(-0.5 * (xx / sig) ** 2) * hscale
                px = CX + xx * DX; py = FLOOR - yy - 6
                (ctx.move_to if i == 0 else ctx.line_to)(px, py)
            ctx.stroke()
            if a > 0 and tau > NBEAD * SPAWN + 3 and (rd, 'c') not in landed:
                landed.add((rd, 'c')); ev.append(('c', t, rd, 0.7))
    return draw


# ------------------------------------------------------------------ IV. comets around a quiet sun
def s_comets(ev):
    SX, SY = 640, 360
    comets = [  # a, e, omega, M0, colour
        (262, 0.70, 0.30, 0.4, rgb('#9fe0ff')),
        (200, 0.55, 2.40, 2.6, rgb('#c7b0ff')),
        (300, 0.80, 3.00, 4.4, rgb('#a8ffd8')),
        (168, 0.40, 4.30, 1.2, rgb('#ffc6a8')),
    ]
    planets = [(62, rgb('#d9a07a'), 0.9, 5), (104, rgb('#7fa8e8'), 3.7, 7)]
    stars = starfield(19, 110, amax=0.38)

    def bgf(c):
        vgrad(c, rgb('#050a1a'), rgb('#0b0f24')); draw_stars(c, stars)
        c.set_line_width(3)
        for a, e, om, M0, col in comets:
            b = a * math.sqrt(1 - e * e)
            c.save(); c.translate(SX, SY); c.rotate(om); c.translate(-a * e, 0); c.scale(a, b)
            c.arc(0, 0, 1, 0, TAU); c.restore()
            c.set_source_rgba(*col, 0.07); c.stroke()
        for r, col, p0, sz in planets:
            c.set_source_rgba(*col, 0.08); c.arc(SX, SY, r, 0, TAU); c.stroke()
    bgs = cached(bgf)
    T = [110 * (a / 300) ** 1.5 for a, *_ in comets]
    lastq = [None] * len(comets)

    def kepler(M, e):
        E = M if e < 0.8 else math.pi
        for _ in range(12):
            E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        return E

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        # sun
        for rr, al in ((120, 0.04), (70, 0.07), (42, 0.14)):
            ctx.set_source_rgba(1.0, 0.8, 0.45, al); ctx.arc(SX, SY, rr, 0, TAU); ctx.fill()
        ctx.set_source_rgb(1.0, 0.9, 0.66); ctx.arc(SX, SY, 22, 0, TAU); ctx.fill()
        for r, col, p0, sz in planets:
            a = p0 + 0.9 * TAU / 60 * (104 / r) ** 1.5 * t
            glow(ctx, SX + r * math.cos(a), SY + r * math.sin(a), sz, col, 0.9)
        for i, (a, e, om, M0, col) in enumerate(comets):
            M = M0 + TAU * t / T[i]
            q = int(math.floor(M / (math.pi / 2)))
            if lastq[i] is not None and q != lastq[i]:
                ev.append(('n', t, (i * 2 + (q % 4)) % 9 + (3 if q % 4 == 0 else 0), 0.6 if q % 4 == 0 else 0.45))
            lastq[i] = q
            E = kepler(M % TAU, e)
            ox = a * (math.cos(E) - e); oy = a * math.sqrt(1 - e * e) * math.sin(E)
            x = SX + ox * math.cos(om) - oy * math.sin(om)
            y = SY + ox * math.sin(om) + oy * math.cos(om)
            dx, dy = x - SX, y - SY; r = math.hypot(dx, dy); ux, uy = dx / r, dy / r
            Lt = min(190, 22 + 2.6e6 / (r * r))
            wdt = 5 + Lt * 0.08
            ex, ey = x + ux * Lt, y + uy * Lt
            g = cairo.LinearGradient(x, y, ex, ey)
            g.add_color_stop_rgba(0, *col, 0.55); g.add_color_stop_rgba(1, *col, 0)
            ctx.set_source(g)
            ctx.move_to(x - uy * 5, y + ux * 5); ctx.line_to(ex - uy * wdt, ey + ux * wdt)
            ctx.line_to(ex + uy * wdt, ey - ux * wdt); ctx.line_to(x + uy * 5, y - ux * 5); ctx.close_path(); ctx.fill()
            soft(ctx, x, y, 22, col, 0.4)
            ctx.set_source_rgba(0.95, 0.98, 1, 0.95); ctx.arc(x, y, 4.5, 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------------ V. shepherd moon in the rings
def s_rings(ev):
    rng = np.random.default_rng(57)
    CX, CY = 640, 372; PR = 92; SQ = 0.30; RIN, ROUT = 140, 330; GAP = (236, 252); RM = 244
    stars = starfield(23, 90, amax=0.35)
    ringcol = [rgb('#e9c98f'), rgb('#d7a873'), rgb('#f1dcb0'), rgb('#bf9a74')]
    bands = []
    for k in range(70):
        rr = RIN + (ROUT - RIN) * k / 69
        if GAP[0] - 3 < rr < GAP[1] + 3: continue
        bands.append((rr, lerp_col(ringcol, (math.sin(rr * 0.09) * 0.5 + 0.5)), 0.10 + 0.10 * abs(math.sin(rr * 0.21))))

    def ring_half(c, front):
        c.set_line_width(3)
        for rr, col, al in bands:
            c.save(); c.translate(CX, CY); c.scale(rr, rr * SQ)
            if front: c.arc(0, 0, 1, 0, math.pi)
            else: c.arc(0, 0, 1, math.pi, TAU)
            c.restore(); c.set_source_rgba(*col, al); c.stroke()

    def back(c):
        vgrad(c, rgb('#0c0718'), rgb('#170d24')); draw_stars(c, stars); ring_half(c, False)

    def planet(c):
        c.save(); c.arc(CX, CY, PR, 0, TAU); c.clip()
        g = cairo.LinearGradient(0, CY - PR, 0, CY + PR)
        bandc = [rgb('#e8c48e'), rgb('#cf9a6a'), rgb('#efd6a8'), rgb('#c58b62'), rgb('#e4bd8a')]
        for k in range(11):
            g.add_color_stop_rgb(k / 10, *bandc[k % 5])
        c.set_source(g); c.paint()
        sh = cairo.RadialGradient(CX - 30, CY - 34, 10, CX, CY, PR * 1.05)
        sh.add_color_stop_rgba(0, 1, 1, 1, 0.12); sh.add_color_stop_rgba(0.7, 0, 0, 0, 0.0); sh.add_color_stop_rgba(1, 0, 0, 0.05, 0.55)
        c.set_source(sh); c.paint(); c.restore()
    bgs = cached(back); pls = cached(planet); fronts = cached(lambda c: ring_half(c, True))
    NP = 230
    pr = np.concatenate([rng.uniform(RIN + 4, GAP[0] - 4, NP // 2), rng.uniform(GAP[1] + 4, ROUT - 4, NP - NP // 2)])
    pa = rng.uniform(0, TAU, NP)
    bright = set(rng.choice(NP, 10, replace=False).tolist())
    lastside = {}
    W0 = 0.065

    def om(rr): return W0 * (ROUT / rr) ** 1.5
    moon_last = [None]

    def edge(ctx, rr, sign, front, phim):
        ctx.set_line_width(3); ctx.set_source_rgba(1.0, 0.92, 0.75, 0.45)
        a0, a1 = (0, math.pi) if front else (math.pi, TAU)
        for i in range(61):
            a = a0 + (a1 - a0) * i / 60
            d = ((a - phim) * sign) % TAU
            dr = 5.5 * math.exp(-d / 1.6) * math.sin(5.0 * d) * sign
            x = CX + (rr + dr) * math.cos(a); y = CY + (rr + dr) * SQ * math.sin(a)
            (ctx.move_to if i == 0 else ctx.line_to)(x, y)
        ctx.stroke()

    def draw(ctx, t):
        phim = 0.8 + om(RM) * t
        q = int(math.floor((phim - math.pi / 2) / math.pi))
        if moon_last[0] is not None and q != moon_last[0]:
            ev.append(('c', t, q % 3, 0.6))
        moon_last[0] = q
        ang = pa + om(pr) * t
        ctx.set_source_surface(bgs); ctx.paint()

        def dots(front):
            s = np.sin(ang); x = CX + pr * np.cos(ang); y = CY + pr * SQ * s
            m = (s > 0) == front
            ctx.set_source_rgba(1.0, 0.93, 0.78, 0.55)
            for xi, yi in zip(x[m], y[m]):
                ctx.arc(xi, yi, 2.4, 0, TAU); ctx.new_sub_path()
            ctx.fill()
            for i in bright:
                if m[i]:
                    soft(ctx, x[i], y[i], 12, rgb('#fff0c8'), 0.5)

        def moon(front):
            s = math.sin(phim)
            if (s > 0) != front: return
            x = CX + RM * math.cos(phim); y = CY + RM * SQ * s
            soft(ctx, x, y, 24, rgb('#bcd4ff'), 0.35)
            g = cairo.RadialGradient(x - 3, y - 3, 1, x, y, 9)
            g.add_color_stop_rgb(0, *rgb('#e6eeff')); g.add_color_stop_rgb(1, *rgb('#6f86b8'))
            ctx.set_source(g); ctx.arc(x, y, 9, 0, TAU); ctx.fill()
        for i in bright:
            side = math.sin(ang[i]) > 0 and math.cos(ang[i]) > 0
            if lastside.get(i) is False and side:
                ev.append(('n', t, int(pr[i]) % 10, 0.45))
            lastside[i] = side
        dots(False); edge(ctx, GAP[0], -1, False, phim); edge(ctx, GAP[1], 1, False, phim); moon(False)
        ctx.set_source_surface(pls); ctx.paint()
        ctx.set_source_surface(fronts); ctx.paint()
        dots(True); edge(ctx, GAP[0], -1, True, phim); edge(ctx, GAP[1], 1, True, phim); moon(True)
    return draw


# ------------------------------------------------------------------ VI. three-body dances
def s_threebody(ev):
    from scipy.integrate import solve_ivp
    PH = DUR / 3.0
    cols = [rgb('#ff9e8a'), rgb('#8fe8c8'), rgb('#c3a8ff')]
    stars = starfield(31, 70, amax=0.3)
    bgs = cached(lambda c: (vgrad(c, rgb('#071114'), rgb('#0d1a1f')), draw_stars(c, stars)))

    def rhs(_, y, m):
        p = y[:6].reshape(3, 2); v = y[6:].reshape(3, 2); a = np.zeros((3, 2))
        for i in range(3):
            for j in range(3):
                if i != j:
                    d = p[j] - p[i]; a[i] += m[j] * d / (np.dot(d, d) + 1e-6) ** 1.5
        return np.concatenate([v.ravel(), a.ravel()])
    # figure-eight (Chenciner-Montgomery), period 6.3259 -> 30 s on screen
    x1 = np.array([-0.97000436, 0.24308753]); v3 = np.array([-0.93240737, -0.86473146])
    y0 = np.concatenate([x1, -x1, [0, 0], -v3 / 2, -v3 / 2, v3])
    TS1 = 6.3259 / 30.0
    ts = np.arange(0, PH + 8, DT)
    s1 = solve_ivp(rhs, (0, ts[-1] * TS1), y0, t_eval=ts * TS1, args=(np.ones(3),), rtol=1e-10, atol=1e-12, method='DOP853').y
    # circumbinary: two suns (m=1) on a tight orbit + a light planet far out
    a = 0.32; vb = 0.5 / math.sqrt(a)
    Rp = 1.25; vp = math.sqrt(2 / Rp)
    y0 = np.array([-a, 0, a, 0, 0, Rp, 0, -vb, 0, vb, -vp, 0], float)
    TS3 = 2 * math.pi * math.sqrt((2 * a) ** 3 / 2) / 7.0          # binary period -> 7 s
    s3 = solve_ivp(rhs, (0, ts[-1] * TS3), y0, t_eval=ts * TS3, args=(np.array([1, 1, 0.001]),), rtol=1e-10, atol=1e-12, method='DOP853').y
    SC = 270; CX, CY = 640, 360
    TRAIL = int(3.2 * FPS)
    lastc = {}

    def positions(ph, i):
        if ph == 0:
            return s1[:6, i].reshape(3, 2) * np.array([1.0, 1.0]) * SC * 1.05
        if ph == 1:
            ang = TAU * (i * DT) / 24.0
            return np.array([[math.cos(ang + k * TAU / 3), math.sin(ang + k * TAU / 3)] for k in range(3)]) * 0.95 * SC
        return s3[:6, i].reshape(3, 2) * SC

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ph = min(int(t // PH), 2); tau = t - ph * PH; i = int(round(tau * FPS))
        a = min(ss((tau - 0.3) / 4.0), ss((PH - tau) / 4.0)) if ph < 2 else ss((tau - 0.3) / 4.0)
        if a <= 0: return
        if ph == 1:
            ctx.set_source_rgba(0.8, 0.85, 1, 0.06 * a); ctx.set_line_width(3)
            ctx.arc(CX, CY, 0.95 * SC, 0, TAU); ctx.stroke()
        j0 = max(0, i - TRAIL)
        hist = [positions(ph, j) for j in range(j0, i + 1, 2)]
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for b in range(3):
            if ph == 2 and b == 2: c = rgb('#8fd0ff')
            elif ph == 2: c = [rgb('#ffcf80'), rgb('#ff9e8a')][b]
            else: c = cols[b]
            n = len(hist)
            for s in range(1, n):
                ctx.set_source_rgba(*c, 0.5 * a * (s / n) ** 1.5); ctx.set_line_width(4)
                ctx.move_to(CX + hist[s - 1][b][0], CY + hist[s - 1][b][1])
                ctx.line_to(CX + hist[s][b][0], CY + hist[s][b][1]); ctx.stroke()
        p = positions(ph, i)
        for b in range(3):
            if ph == 2 and b == 2: c = rgb('#8fd0ff'); r = 7
            elif ph == 2: c = [rgb('#ffcf80'), rgb('#ff9e8a')][b]; r = 13
            else: c = cols[b]; r = 11
            soft(ctx, CX + p[b][0], CY + p[b][1], r * 3.2, c, 0.3 * a)
            glow(ctx, CX + p[b][0], CY + p[b][1], r, c, a)
            # notes: crossing the vertical line through the centre (moving right)
            key = (ph, b); side = bool(p[b][0] > 0)
            if lastc.get(key) is False and side:
                ev.append(('n', t, (b * 3 + ph * 2) % 10, 0.5))
            lastc[key] = side
        if tau < 0.05 and ph > 0:
            ev.append(('c', t, ph, 0.6))
    return draw


# ------------------------------------------------------------------ VII. two stars, rippling spacetime
def s_ripples(ev):
    TC = 168.0; A0 = 0.62; AMIN = 0.15; CSP = 0.28
    NX, NZ = 27, 17
    X = np.linspace(-2.1, 2.1, NX); Z = np.linspace(-1.1, 1.5, NZ)
    GX, GZ = np.meshgrid(X, Z)
    R = np.hypot(GX, GZ); PHI = np.arctan2(GZ, GX)
    stars = starfield(41, 80, ymax=260, amax=0.3)
    bgs = cached(lambda c: (vgrad(c, rgb('#06081a'), rgb('#0f0d26')), draw_stars(c, stars)))
    hist_ph = []; hist_amp = []
    st = dict(ph=0.0, half=0, merged=False)

    def sep(t):
        if t < TC:
            return AMIN + (A0 - AMIN) * (1 - t / TC) ** 0.55
        return AMIN * (1 - ss((t - TC) / 4.0))

    def proj(x, z, y):
        s = 2.8 / (2.8 + z)
        return 640 + x * 330 * s, 395 - z * 175 * s + y * 150 * s

    def draw(ctx, t):
        a = sep(t)
        Om = 0.42 * (A0 / max(a, AMIN)) ** 1.5
        st['ph'] += Om * DT
        amp = 0.055 * (A0 / max(a, AMIN)) ** 1.1 if t < TC else 0.055 * (A0 / AMIN) ** 1.1 * math.exp(-(t - TC) / 7.0)
        hist_ph.append(st['ph']); hist_amp.append(amp if t > 1 else amp * t)
        n = len(hist_ph)
        half = int(st['ph'] / math.pi)
        if half != st['half']:
            st['half'] = half; ev.append(('n', t, half % 10, 0.45))
        if t >= TC + 2 and not st['merged']:
            st['merged'] = True; ev.append(('c', t, 0, 0.8))
        ph = st['ph']
        p1 = (a / 2 * math.cos(ph), a / 2 * math.sin(ph)); p2 = (-p1[0], -p1[1])
        # wells
        Y = np.zeros_like(GX)
        mw = 1.0 if t < TC + 3 else 1.0 + 0.4 * ss((t - TC - 3) / 4)
        for (px, pz) in (p1, p2):
            Y += 0.34 * mw / np.sqrt((GX - px) ** 2 + (GZ - pz) ** 2 + 0.16)
        Y -= 0.34 * 2 / math.sqrt(4.5)
        # retarded quadrupole waves
        lag = (R / CSP * FPS).astype(int)
        idx = np.clip(n - 1 - lag, 0, n - 1)
        hp = np.array(hist_ph); ha = np.array(hist_amp)
        valid = (n - 1 - lag) >= 0
        wv = ha[idx] * np.cos(2 * (PHI - hp[idx])) * valid / (1 + 1.2 * R) * np.minimum(1, R / 0.5)
        Y += wv
        sx, sy = proj(GX, GZ, Y)
        ctx.set_source_surface(bgs); ctx.paint()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(3)
        for k in range(NZ):
            al = 0.16 + 0.22 * (1 - k / NZ)
            ctx.set_source_rgba(0.62, 0.66, 1.0, al)
            ctx.move_to(sx[k, 0], sy[k, 0])
            for j in range(1, NX): ctx.line_to(sx[k, j], sy[k, j])
            ctx.stroke()
        for j in range(NX):
            ctx.set_source_rgba(0.72, 0.6, 1.0, 0.22)
            ctx.move_to(sx[0, j], sy[0, j])
            for k in range(1, NZ): ctx.line_to(sx[k, j], sy[k, j])
            ctx.stroke()
        # stars sitting in the wells
        for (px, pz), c in ((p1, rgb('#bcd8ff')), (p2, rgb('#ffd59a'))):
            yy = 0.34 * mw * (1 / 0.4 + 1 / math.sqrt(a * a + 0.16)) - 0.34 * 2 / math.sqrt(4.5)
            x, y = proj(px, pz, yy * 0.85)
            soft(ctx, x, y - 14, 46, c, 0.28)
            glow(ctx, x, y - 14, 11, c, 1.0)
    return draw


SCENES = [
    (s_blackhole, "Stardust Spiral · Black Hole"),
    (s_lanterns, "Lantern Pendulum Wave"),
    (s_galton, "Stardust Galton Board"),
    (s_comets, "Comets Around a Quiet Sun"),
    (s_rings, "A Shepherd Moon in the Rings"),
    (s_threebody, "Three-Body Dances"),
    (s_ripples, "Two Stars, Rippling Spacetime"),
]
L.SCENES = SCENES
L.TITLE = ("25 Minutes of Gentle Gravity", "for sleep  ·  study  ·  relaxation")
L.ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2:
        L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else:
        L.run(idx)

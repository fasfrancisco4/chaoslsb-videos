# "Nature at Dusk" scene set for the long relaxing format (reuses largo.py engine).
# python3 anochecer.py <scene_index> [preview_seconds_csv]     env OUT=<dir>
import math, sys, os
import numpy as np, cairo
import largo as L
from largo import rgb, lerp_col, ss, glow, W, H, TAU

DUR = int(os.environ.get('DUR', 215))
L.DUR = DUR; L.NF = DUR * L.FPS
FPS = L.FPS


def vgrad(ctx, stops, y0=0, y1=H):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops:
        g.add_color_stop_rgb(o, *c)
    ctx.set_source(g); ctx.paint()


def hills(ctx, base, amp, seed, col, step=16):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, TAU, 3); fr = [0.004, 0.0093, 0.021]
    ctx.move_to(0, H)
    for x in range(0, W + step, step):
        y = base - amp * (0.6 * math.sin(fr[0] * x + ph[0]) + 0.3 * math.sin(fr[1] * x + ph[1])
                          + 0.1 * math.sin(fr[2] * x + ph[2]))
        ctx.line_to(x, y)
    ctx.line_to(W, H); ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()


# ------------------------------------------------------------ I. murmuration at dusk
def s_murmur(ev):
    rng = np.random.default_rng(21)
    N = 420
    P = np.c_[rng.uniform(500, 780, N), rng.uniform(220, 360, N)]
    ang = rng.uniform(0, TAU, N)
    V = np.c_[np.cos(ang), np.sin(ang)] * 90
    SPD = 115.0
    sky = [(0, rgb('#1d2346')), (0.3, rgb('#3a3560')), (0.55, rgb('#6e4f7c')), (0.78, rgb('#c07a7a')), (1.0, rgb('#f0b27a'))]
    st = {'n': -1}

    def target(t):
        return np.array([640 + 300 * math.sin(TAU * t / 61 + 0.4) + 80 * math.sin(TAU * t / 17),
                         270 + 90 * math.sin(TAU * t / 43 + 1.1) + 30 * math.sin(TAU * t / 13)])

    def step(t, dt):
        D = P[None, :, :] - P[:, None, :]
        d2 = (D ** 2).sum(-1) + np.eye(N) * 1e9
        near = d2 < 45 ** 2; close = d2 < 13 ** 2
        cnt = near.sum(1)[:, None] + 1e-6
        coh = (near[:, :, None] * D).sum(1) / cnt
        ali = (near[:, :, None] * V[None, :, :]).sum(1) / cnt - V
        sep = -(close[:, :, None] * D / np.maximum(d2[:, :, None], 1)).sum(1)
        tg = target(t) - P
        tgn = tg / np.maximum(np.linalg.norm(tg, axis=1)[:, None], 1)
        bnd = np.c_[np.clip(90 - P[:, 0], 0, None) - np.clip(P[:, 0] - 1190, 0, None),
                    np.clip(90 - P[:, 1], 0, None) - np.clip(P[:, 1] - 470, 0, None)] * 2.5
        A = 0.7 * coh + 1.0 * ali + 900 * sep + 85 * tgn + bnd + rng.normal(0, 30, (N, 2))
        V[:] += A * dt
        sp = np.linalg.norm(V, axis=1)[:, None]
        V[:] *= (1 + 0.6 * dt * (SPD / np.maximum(sp, 1) - 1))
        P[:] += V * dt

    for i in range(FPS * 20):
        step(-20 + i / FPS, 1 / FPS)

    def draw(ctx, t):
        step(t, 1 / FPS)
        vgrad(ctx, sky, 0, 560)
        g = cairo.RadialGradient(920, 560, 40, 920, 560, 200)
        g.add_color_stop_rgba(0, 1, 0.86, 0.6, 0.3); g.add_color_stop_rgba(1, 1, 0.86, 0.6, 0)
        ctx.set_source(g); ctx.arc(920, 560, 200, 0, TAU); ctx.fill()
        ctx.set_source_rgba(1, 0.86, 0.62, 0.9); ctx.arc(920, 560, 46, 0, TAU); ctx.fill()
        hills(ctx, 560, 40, 3, rgb('#3a2e4a'))
        hills(ctx, 640, 30, 8, rgb('#221b30'))
        ctx.set_source_rgba(0.09, 0.07, 0.13, 0.92)
        sp = np.linalg.norm(V, axis=1) + 1e-6
        for i in range(N):
            x, y = P[i]; dx, dy = V[i] / sp[i]
            ctx.move_to(x - 4 * dx, y - 4 * dy); ctx.line_to(x + 4 * dx, y + 4 * dy)
        ctx.set_line_width(3.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        n = int(t / 5.5)
        if n != st['n'] and t > 1:
            st['n'] = n
            cy = P[:, 1].mean()
            idx = int(np.clip((520 - cy) / 45, 0, 8))
            ev.append(('c' if n % 9 == 0 else 'n', t, idx, 0.5))
    return draw


# ------------------------------------------------------------ II. leaves on a stream
def s_leaves(ev):
    rng = np.random.default_rng(33)
    U = 42.0
    rocks = [(330, 250, 46), (560, 470, 58), (820, 300, 52), (1040, 500, 40), (690, 150, 30)]
    lcols = [rgb('#e0a04a'), rgb('#d9773e'), rgb('#c9a24f'), rgb('#b5563d'), rgb('#e8c26a')]

    def vel(x, y):
        u = np.full_like(x, U); v = np.zeros_like(y)
        for cx, cy, R in rocks:
            dx = x - cx; dy = y - cy; r2 = dx * dx + dy * dy + 1
            k = U * R * R / (r2 * r2)
            u -= k * (dx * dx - dy * dy); v -= k * (2 * dx * dy)
        v += 6 * np.sin(TAU * x / 700) * np.cos(TAU * y / 500)
        return u, v

    # streamlines (static background)
    lines = []
    for y0 in np.linspace(20, 700, 24):
        x = np.array([-20.0]); y = np.array([y0]); pts = [(x[0], y[0])]
        for _ in range(500):
            u, v = vel(x, y); s = np.hypot(u, v) + 1e-6
            x = x + u / s * 6; y = y + v / s * 6
            if x[0] > W + 20 or y[0] < -20 or y[0] > H + 20: break
            pts.append((x[0], y[0]))
        lines.append(pts)
    leaves = []; t = -26.0
    while t < DUR:
        leaves.append(dict(t0=t, y=rng.uniform(40, 680), c=lcols[int(rng.integers(0, 5))],
                           s=rng.uniform(1.1, 1.6), spin=rng.uniform(-0.4, 0.4)))
        t += rng.uniform(1.6, 3.2)
    for lf in leaves:
        lf.update(x=-30.0, yy=lf['y'], a=0.0, near=set())
    bg = rgb('#0b2228')
    st = {'t': -26.0}

    def adv(lf, dt):
        x = np.array([lf['x']]); y = np.array([lf['yy']])
        u, v = vel(x, y)
        lf['x'] += u[0] * dt; lf['yy'] += v[0] * dt
        tgt = math.atan2(v[0], u[0])
        da = (tgt - lf['a'] + math.pi) % TAU - math.pi
        lf['a'] += da * 0.6 * dt + lf['spin'] * dt
        for k, (cx, cy, R) in enumerate(rocks):
            d = math.hypot(lf['x'] - cx, lf['yy'] - cy)
            if d < R + 6:
                f = (R + 6) / d; lf['x'] = cx + (lf['x'] - cx) * f; lf['yy'] = cy + (lf['yy'] - cy) * f
            if d < R + 34 and k not in lf['near'] and lf['x'] > cx - 10:
                lf['near'].add(k); return k
        return None

    def update(t):
        while st['t'] < t:
            dt = 1 / FPS; st['t'] += dt
            for lf in leaves:
                if lf['t0'] <= st['t'] and lf['x'] < W + 60:
                    k = adv(lf, dt)
                    if k is not None and st['t'] > 1:
                        ev.append(('n', st['t'], (k * 2 + int(lf['yy'] // 140)) % 9, 0.5))

    update(0)

    def draw(ctx, t):
        update(t)
        vgrad(ctx, [(0, rgb('#0e2a30')), (1, rgb('#08181d'))])
        ctx.set_line_width(3)
        off = (t * 14) % 60
        for pts in lines:
            ctx.set_source_rgba(0.6, 0.85, 0.85, 0.06)
            ctx.move_to(*pts[0])
            for p in pts[1::3]: ctx.line_to(*p)
            ctx.stroke()
        ctx.set_dash([18, 42], -off)
        ctx.set_source_rgba(0.7, 0.9, 0.9, 0.08)
        for pts in lines:
            ctx.move_to(*pts[0])
            for p in pts[1::3]: ctx.line_to(*p)
        ctx.stroke(); ctx.set_dash([])
        for cx, cy, R in rocks:
            ctx.set_source_rgba(0.6, 0.85, 0.85, 0.05); ctx.arc(cx, cy, R + 16, 0, TAU); ctx.fill()
            ctx.set_source_rgb(0.17, 0.2, 0.21); ctx.arc(cx, cy, R, 0, TAU); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.06); ctx.arc(cx - R * 0.25, cy - R * 0.25, R * 0.6, 0, TAU); ctx.fill()
        for lf in leaves:
            if lf['t0'] > t or lf['x'] > W + 50: continue
            ctx.save(); ctx.translate(lf['x'], lf['yy']); ctx.rotate(lf['a']); s = lf['s']
            ctx.set_source_rgba(0, 0, 0, 0.25)
            ctx.save(); ctx.translate(4, 5); ctx.scale(17 * s, 7.5 * s); ctx.arc(0, 0, 1, 0, TAU); ctx.restore(); ctx.fill()
            ctx.move_to(-17 * s, 0); ctx.curve_to(-8 * s, -11 * s, 8 * s, -9 * s, 17 * s, 0)
            ctx.curve_to(8 * s, 9 * s, -8 * s, 11 * s, -17 * s, 0); ctx.close_path()
            ctx.set_source_rgb(*lf['c']); ctx.fill()
            ctx.set_source_rgba(0.35, 0.18, 0.08, 0.6); ctx.set_line_width(3)
            ctx.move_to(-22 * s, 0); ctx.line_to(14 * s, 0); ctx.stroke()
            ctx.restore()
    return draw


# ------------------------------------------------------------ III. sunflower spirals
def s_sunflower(ev):
    GOLD = 137.50776
    NMAX = 820; C = 8.6; CX, CY = 640, 360
    FIB = {21, 34, 55, 89, 144, 233, 377, 610}
    st = {'n': 0}

    def nflo(t):
        return NMAX * ss(t / 95) ** 0.8 if t < 95 else NMAX

    def angle(t):
        if t < 95: return GOLD
        u = (t - 95) / 80
        if u < 1: return GOLD + 0.9 * math.sin(math.pi * u) ** 2 * math.sin(TAU * u * 1.5)
        return GOLD

    bg0, bg1 = rgb('#1b1424'), rgb('#0b0a12')

    def draw(ctx, t):
        g = cairo.RadialGradient(CX, CY, 50, CX, CY, 700)
        g.add_color_stop_rgb(0, *bg0); g.add_color_stop_rgb(1, *bg1); ctx.set_source(g); ctx.paint()
        n = nflo(t); ni = int(n); a = math.radians(angle(t)); rot = 0.02 * t
        # petals
        R = C * math.sqrt(max(n, 1))
        pa = ss((n - 120) / 400)
        if pa > 0:
            for k in range(34):
                th = k * math.radians(GOLD) * 1 + rot * 0.5
                ctx.save(); ctx.translate(CX, CY); ctx.rotate(k * TAU / 34 + rot * 0.5)
                ctx.translate(R * 0.9, 0); ctx.scale(70 * pa, 17 * pa); ctx.arc(0.5, 0, 0.5, 0, TAU); ctx.restore()
                ctx.set_source_rgba(0.93, 0.68, 0.22, 0.5 * pa); ctx.fill()
        for i in range(ni):
            age = n - i
            r = C * math.sqrt(age)
            th = i * a + rot
            x = CX + r * math.cos(th); y = CY + r * math.sin(th)
            u = min(r / 250, 1)
            c = lerp_col([rgb('#5a3a1e'), rgb('#9a5f2a'), rgb('#e0a040'), rgb('#ffd27a')], u)
            sz = min(2.5 + 0.22 * math.sqrt(age), 7.5) * min(1, age / 3)
            ctx.set_source_rgb(*c); ctx.arc(x, y, sz, 0, TAU); ctx.fill()
        while st['n'] < ni:
            st['n'] += 1
            if t > 1:
                if st['n'] in FIB: ev.append(('c', t, len([f for f in FIB if f <= st['n']]) % 5, 0.6))
                elif st['n'] % 13 == 0: ev.append(('n', t, (st['n'] // 13) % 8, 0.45))
        if t >= 95:
            m = int((t - 95) / 6.5)
            if m != st.get('m'):
                st['m'] = m; ev.append(('n', t, [2, 4, 3, 5, 1, 3, 6, 4][m % 8], 0.45))
    return draw


# ------------------------------------------------------------ IV. dandelion seeds
def s_dandelion(ev):
    rng = np.random.default_rng(44)
    HX, HY = 230, 560
    NS = 70
    seeds = []
    for k in range(NS):
        th = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)
        seeds.append(dict(th=th, t0=6 + k * (DUR - 34) / NS + rng.uniform(-1, 1), du=rng.uniform(-7, 7), dv=rng.uniform(-9, 5),
                          ph=rng.uniform(0, 400), x=HX + 34 * math.cos(th),
                          y=HY + 34 * math.sin(th), rot=rng.uniform(0, TAU), wob=rng.uniform(0, TAU)))
    attached = list(range(NS))

    def flow(x, y, t):
        a = 0.9 * t
        u = 20 + 22 * math.cos(y / 110 + a * 0.05) * math.sin(x / 160 - a * 0.04) + 10 * math.sin(y / 60 + t * 0.1)
        v = -12 - 18 * math.sin(x / 130 + a * 0.06) * math.cos(y / 170 - a * 0.03)
        return u, v

    def seed_draw(ctx, x, y, rot, al):
        ctx.set_source_rgba(0.96, 0.95, 0.9, 0.55 * al); ctx.set_line_width(3)
        for j in range(7):
            th = rot + j * TAU / 7
            ctx.move_to(x, y); ctx.line_to(x + 13 * math.cos(th), y + 13 * math.sin(th))
        ctx.stroke()
        ctx.set_source_rgba(0.75, 0.68, 0.5, 0.8 * al); ctx.set_line_width(3)
        ctx.move_to(x, y); ctx.line_to(x - 3, y + 16); ctx.stroke()
        ctx.set_source_rgba(0.98, 0.97, 0.93, 0.18 * al); ctx.arc(x, y, 16, 0, TAU); ctx.fill()

    st = {'t': 0.0}
    rng2 = np.random.default_rng(9)
    stars = [(rng2.uniform(0, W), rng2.uniform(0, 330), rng2.uniform(0.12, 0.35)) for _ in range(45)]

    def update(t):
        while st['t'] < t:
            dt = 1 / FPS; st['t'] += dt; tt = st['t']
            for s in seeds:
                if s['t0'] > tt: continue
                if not s.get('free'):
                    s['free'] = True
                    if tt > 1: ev.append(('n', tt, int(rng.integers(0, 9)), 0.5))
                u, v = flow(s['x'], s['y'], tt + s['ph']); u += s['du']; v += s['dv']
                lift = min(1, (tt - s['t0']) / 4)
                s['x'] += u * dt * lift; s['y'] += v * dt * lift
                s['rot'] += 0.15 * dt * math.sin(tt * 0.3 + s['wob'])

    def draw(ctx, t):
        update(t)
        vgrad(ctx, [(0, rgb('#0d1530')), (0.6, rgb('#253058')), (1, rgb('#4a4a72'))])
        for x, y, a in stars:
            ctx.set_source_rgba(0.9, 0.92, 1, a); ctx.arc(x, y, 1.6, 0, TAU); ctx.fill()
        hills(ctx, 640, 26, 12, rgb('#1b2236'))
        # grass blades
        ctx.set_source_rgba(0.13, 0.17, 0.26, 1); ctx.set_line_width(4)
        rg = np.random.default_rng(2)
        for gx in rg.uniform(0, W, 70):
            h = rg.uniform(20, 55); sw = 6 * math.sin(t * 0.4 + gx * 0.01)
            ctx.move_to(gx, H); ctx.curve_to(gx, H - h * 0.5, gx + sw, H - h * 0.8, gx + sw * 1.5, H - h)
        ctx.stroke()
        # stalk + head
        sway = 6 * math.sin(t * 0.35)
        ctx.set_source_rgb(0.28, 0.36, 0.3); ctx.set_line_width(6)
        ctx.move_to(HX - 20, H); ctx.curve_to(HX - 15, 660, HX + sway, 620, HX + sway, HY); ctx.stroke()
        ctx.set_source_rgb(0.55, 0.5, 0.36); ctx.arc(HX + sway, HY, 9, 0, TAU); ctx.fill()
        for s in seeds:
            if not s.get('free'):
                th = s['th']
                seed_draw(ctx, HX + sway + 30 * math.cos(th), HY + 30 * math.sin(th), th - math.pi / 2 + math.pi, 0.95)
        for s in seeds:
            if s.get('free') and -40 < s['x'] < W + 40 and -40 < s['y'] < H + 40:
                seed_draw(ctx, s['x'], s['y'], s['rot'], 1.0)
    return draw


# ------------------------------------------------------------ V. fireflies in sync
def s_fireflies(ev):
    rng = np.random.default_rng(55)
    N = 64
    base = np.c_[rng.uniform(120, 1160, N), rng.uniform(260, 600, N)]
    fq = rng.uniform(0, TAU, (N, 4))
    om = TAU / 4.2 * (1 + rng.normal(0, 0.06, N))
    th = rng.uniform(0, TAU, N)
    col = rgb('#d8ff7a')
    st = {'r': 0, 'last': -10, 'tt': 0.0}

    def K(t):
        if t < 25: return 0.0
        if t < 110: return 0.7 * ss((t - 25) / 60)
        if t < 140: return 0.7 * (1 - ss((t - 110) / 20))
        return 0.9 * ss((t - 150) / 30)

    trees = []
    for k in range(9):
        x = -60 + k * 170 + rng.uniform(-40, 40); trees.append((x, rng.uniform(40, 80), rng.uniform(300, 520)))

    def update(t):
        while st['tt'] < t:
            dt = 1 / (FPS * 2); st['tt'] += dt; tt = st['tt']
            z = np.exp(1j * th).mean(); r = abs(z); psi = np.angle(z)
            old = th % TAU
            th[:] += (om + K(tt) * r * np.sin(psi - th)) * dt * 2.2
            new = th % TAU
            fl = np.where(new < old)[0]
            for k in fl:
                if tt > 1 and tt - st['last'] > 0.35:
                    st['last'] = tt; ev.append(('n', tt, int(base[k, 0] / 160) % 8, 0.4 + 0.3 * r))
            if r > 0.9 and st['r'] < 0.9 and tt > 1: ev.append(('c', tt, 2, 0.6))
            st['r'] = r

    def draw(ctx, t):
        update(t)
        vgrad(ctx, [(0, rgb('#070b14')), (0.7, rgb('#0b1620')), (1, rgb('#0e1d1c'))])
        ctx.set_source_rgba(1, 0.95, 0.82, 0.75); ctx.arc(1100, 90, 20, 0, TAU); ctx.fill()
        g = cairo.RadialGradient(1100, 90, 18, 1100, 90, 90)
        g.add_color_stop_rgba(0, 1, 0.95, 0.82, 0.12); g.add_color_stop_rgba(1, 1, 0.95, 0.82, 0)
        ctx.set_source(g); ctx.arc(1100, 90, 90, 0, TAU); ctx.fill()
        for x, w, h in trees:
            ctx.set_source_rgb(0.04, 0.065, 0.075)
            ctx.move_to(x, H)
            for j in range(6):
                yy = H - h * (j + 1) / 6; ww = w * (1 - j / 6) * 1.6
                ctx.line_to(x - ww, yy + h / 12); ctx.line_to(x - ww * 0.4, yy + h / 12)
            ctx.line_to(x, H - h - 20)
            for j in reversed(range(6)):
                yy = H - h * (j + 1) / 6; ww = w * (1 - j / 6) * 1.6
                ctx.line_to(x + ww * 0.4, yy + h / 12); ctx.line_to(x + ww, yy + h / 12)
            ctx.close_path(); ctx.fill()
        hills(ctx, 650, 18, 5, rgb('#081210'))
        for k in range(N):
            x = base[k, 0] + 40 * math.sin(0.05 * t + fq[k, 0]) + 15 * math.sin(0.13 * t + fq[k, 1])
            y = base[k, 1] + 25 * math.sin(0.04 * t + fq[k, 2]) + 10 * math.sin(0.11 * t + fq[k, 3])
            ph = th[k] % TAU
            b = math.exp(-((ph / 0.95) ** 2)) + math.exp(-(((ph - TAU) / 0.3) ** 2))
            ctx.set_source_rgba(0.6, 0.7, 0.4, 0.38); ctx.arc(x, y, 3, 0, TAU); ctx.fill()
            if b > 0.02:
                ctx.set_source_rgba(*col, 0.06 * min(b, 1)); ctx.arc(x, y, 34, 0, TAU); ctx.fill()
                glow(ctx, x, y, 7.5, col, min(b, 1))
    return draw


# ------------------------------------------------------------ VI. aurora curtains
def s_aurora(ev):
    rng = np.random.default_rng(66)
    SW, SH = 320, 180
    xs = np.arange(SW)[None, :] * 4.0; ys = np.arange(SH)[:, None] * 4.0
    cur = [dict(b=430, a=40, k=rng.uniform(0.004, 0.007), w=0.05, p=rng.uniform(0, TAU), h=190, c=0),
           dict(b=500, a=30, k=rng.uniform(0.006, 0.009), w=-0.04, p=rng.uniform(0, TAU), h=110, c=1),
           dict(b=380, a=50, k=rng.uniform(0.003, 0.005), w=0.03, p=rng.uniform(0, TAU), h=220, c=2)]
    green = np.array([0.35, 1.0, 0.6]); teal = np.array([0.3, 0.8, 0.9]); violet = np.array([0.65, 0.4, 1.0])
    arr = np.zeros((SH, SW, 4), np.uint8)
    surf = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_RGB24, SW, SH, SW * 4)
    bgimg = np.zeros((SH, SW, 3))
    yy = ys / H
    for c in range(3):
        bgimg[:, :, c] = (np.array([0.02, 0.03, 0.07])[c] * (1 - yy) + np.array([0.07, 0.10, 0.17])[c] * yy)[:, 0:1]
    starfield = np.zeros((SH, SW))
    sx = rng.integers(0, SW, 130); sy = rng.integers(0, SH * 6 // 10, 130)
    starfield[sy, sx] = rng.uniform(0.15, 0.4, 130)
    st = {'n': -1}

    def draw(ctx, t):
        img = bgimg.copy() + starfield[:, :, None]
        for c in cur:
            env = 0.6 + 0.4 * math.sin(TAU * t / 70 + c['p'])
            yb = c['b'] + c['a'] * np.sin(c['k'] * xs + c['w'] * t + c['p']) + 14 * np.sin(0.013 * xs - 0.07 * t)
            fold = 0.45 + 0.55 * np.sin(0.021 * xs - 0.11 * t + c['p']) ** 2
            side = np.exp(-((xs - 640 - 300 * math.sin(t / 50 + c['p'])) / 520) ** 2)
            d = yb - ys
            prof = np.where(d > 0, np.exp(-d / c['h']), np.exp(-(d / 10) ** 2))
            I = prof * fold * side * env * 0.85
            hcol = np.clip(d / 220, 0, 1)[:, :, None]
            base = green if c['c'] != 1 else teal
            colr = base * (1 - hcol) + violet * hcol
            img += I[:, :, None] * colr
        img = np.clip(img, 0, 1)
        arr[:, :, 0] = (img[:, :, 2] * 255).astype(np.uint8)
        arr[:, :, 1] = (img[:, :, 1] * 255).astype(np.uint8)
        arr[:, :, 2] = (img[:, :, 0] * 255).astype(np.uint8)
        surf.mark_dirty()
        ctx.save(); ctx.scale(4, 4); ctx.set_source_surface(surf, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint(); ctx.restore()
        hills(ctx, 590, 55, 17, rgb('#04060c'))
        hills(ctx, 665, 25, 19, rgb('#0b1018'))
        n = int(t / 6.0)
        if n != st['n'] and t > 1:
            st['n'] = n
            ev.append(('c' if n % 8 == 0 else 'n', t, [0, 2, 4, 3, 1, 4, 2, 5, 3, 6][n % 10], 0.5))
    return draw


# ------------------------------------------------------------ VII. sky lanterns over a lake
def s_lanterns(ev):
    rng = np.random.default_rng(77)
    SHORE = 540
    lan = []; t = -60.0
    while t < DUR:
        z = rng.uniform(0.35, 1.0)
        lan.append(dict(t0=t, x=rng.uniform(160, 1120), z=z, ph=rng.uniform(0, TAU), sp=rng.uniform(9, 14),
                        dr=rng.uniform(-4, 6), fl=rng.uniform(0, TAU)))
        t += rng.uniform(2.6, 4.5)
    lan.sort(key=lambda l: l['z'])
    done = set()
    rng2 = np.random.default_rng(4)
    stars = [(rng2.uniform(0, W), rng2.uniform(0, 420), rng2.uniform(0.12, 0.35)) for _ in range(60)]
    warm = rgb('#ffb45a')

    def pos(l, t):
        age = t - l['t0']
        y = SHORE - 8 - l['z'] * l['sp'] * age * min(1, age / 6 + 0.3)
        x = l['x'] + l['dr'] * age * l['z'] + 14 * l['z'] * math.sin(0.25 * age + l['ph'])
        return x, y, age

    def lantern(ctx, x, y, s, a, fl):
        g = cairo.RadialGradient(x, y, 4 * s, x, y, 42 * s)
        g.add_color_stop_rgba(0, *warm, 0.35 * a); g.add_color_stop_rgba(1, *warm, 0)
        ctx.set_source(g); ctx.arc(x, y, 42 * s, 0, TAU); ctx.fill()
        w, h = 11 * s, 16 * s
        ctx.move_to(x - w, y - h); ctx.line_to(x + w, y - h); ctx.line_to(x + w * 0.75, y + h)
        ctx.line_to(x - w * 0.75, y + h); ctx.close_path()
        ctx.set_source_rgba(1.0, 0.62 + 0.06 * fl, 0.3, 0.92 * a); ctx.fill()
        ctx.set_source_rgba(1, 0.92, 0.7, 0.8 * a); ctx.arc(x, y + h * 0.65, 3.2 * s, 0, TAU); ctx.fill()

    def draw(ctx, t):
        vgrad(ctx, [(0, rgb('#060914')), (0.6, rgb('#141a36')), (1, rgb('#2a2440'))], 0, SHORE)
        for x, y, a in stars:
            ctx.set_source_rgba(0.9, 0.92, 1, a); ctx.arc(x, y, 1.6, 0, TAU); ctx.fill()
        hills(ctx, SHORE, 30, 23, rgb('#0a0c1a'))
        g = cairo.LinearGradient(0, SHORE, 0, H)
        g.add_color_stop_rgb(0, *rgb('#151a32')); g.add_color_stop_rgb(1, *rgb('#070912'))
        ctx.set_source(g); ctx.rectangle(0, SHORE, W, H - SHORE); ctx.fill()
        vis = []
        for l in lan:
            x, y, age = pos(l, t)
            if age < 0 or y < -60: continue
            if id(l) not in done:
                done.add(id(l))
                if t > 1: ev.append(('n', t, int(l['x'] / 140) % 8, 0.35 + 0.3 * l['z']))
            vis.append((l, x, y, age))
        # reflections
        ctx.save(); ctx.rectangle(0, SHORE + 2, W, H - SHORE); ctx.clip()
        for l, x, y, age in vis:
            ry = 2 * SHORE - y + 10
            fade = math.exp(-(ry - SHORE) / 260)
            wob = 3 * math.sin(t * 1.3 + l['ph'])
            s = 0.55 + 0.6 * l['z']
            ctx.save(); ctx.translate(x + wob, ry); ctx.scale(14 * s, 30 * s)
            g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
            g.add_color_stop_rgba(0, *warm, 0.22 * fade * min(1, age / 3)); g.add_color_stop_rgba(1, *warm, 0)
            ctx.set_source(g); ctx.arc(0, 0, 1, 0, TAU); ctx.fill(); ctx.restore()
        ctx.restore()
        for l, x, y, age in vis:
            s = 0.55 + 0.6 * l['z']
            a = min(1, age / 3) * ss((y + 50) / 160)
            lantern(ctx, x, y, s, max(a, 0), math.sin(t * 2.1 + l['fl']))
    return draw


L.SCENES = [
    (s_murmur, "Starling Murmuration at Dusk"),
    (s_leaves, "Leaves on a Slow Stream"),
    (s_sunflower, "Sunflower Spirals"),
    (s_dandelion, "Dandelion Seeds on the Breeze"),
    (s_fireflies, "Fireflies Falling into Sync"),
    (s_aurora, "Aurora Curtains"),
    (s_lanterns, "Sky Lanterns over a Lake"),
]
L.TITLE = ("25 Minutes of Calm Nature at Dusk", "for sleep  ·  study  ·  relaxation")

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2:
        L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else:
        L.run(idx)

# Long relaxing video renderer: python3 largo.py <scene_index> [preview_seconds]
import cairo, numpy as np, subprocess, json, sys, math, os
W, H, FPS = 1280, 720, 24
DUR = 270
NF = DUR * FPS
FADE = 4.0
TAU = 2 * math.pi
OUT = os.environ.get('OUT', 'out')
os.makedirs(OUT, exist_ok=True)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def lerp_col(cols, u):
    u = min(max(u, 0.0), 1.0) * (len(cols) - 1)
    i = min(int(u), len(cols) - 2); f = u - i
    a, b = cols[i], cols[i + 1]
    return tuple(a[k] + (b[k] - a[k]) * f for k in range(3))


PAL = [rgb('#3a6df0'), rgb('#7b5cff'), rgb('#c86dd7'), rgb('#ffb35c')]


def ss(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def text(ctx, s, x, y, size, alpha, center=False, face="Fira Sans Light", col=(1, 1, 1)):
    ctx.select_font_face(face, 0, 0); ctx.set_font_size(size)
    e = ctx.text_extents(s)
    if center:
        x = x - e.width / 2 - e.x_bearing
    ctx.move_to(x, y); ctx.set_source_rgba(*col, alpha); ctx.show_text(s); ctx.new_path()


def glow(ctx, x, y, r, c, a=1.0):
    ctx.set_source_rgba(*c, 0.10 * a); ctx.arc(x, y, r * 2.3, 0, TAU); ctx.fill()
    ctx.set_source_rgba(*c, 0.18 * a); ctx.arc(x, y, r * 1.5, 0, TAU); ctx.fill()
    ctx.set_source_rgba(*c, 0.95 * a); ctx.arc(x, y, r, 0, TAU); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.35 * a); ctx.arc(x - r * 0.3, y - r * 0.3, r * 0.4, 0, TAU); ctx.fill()


def decay(surf, bg, num):
    """exact integer decay of a surface towards bg colour (converges, no ghosting)."""
    surf.flush()
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    b = np.array([bg[2] * 255, bg[1] * 255, bg[0] * 255], np.int16).round().astype(np.int16)
    d = a[:, :, :3].astype(np.int16) - b
    v = np.sign(d) * ((np.abs(d) * num) >> 8)
    a[:, :, :3] = (v + b).astype(np.uint8)
    surf.mark_dirty()


def new_layer(bg):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    c.set_source_rgb(*bg); c.paint(); return s, c


# ---------------------------------------------------------------- scenes
def s_pendwave(ev):
    N = 15; TC = 90.0; N0 = 16
    per = [TC / (N0 + k) for k in range(N)]
    L = [600 * (p / per[0]) ** 2 for p in per]
    PX, PY = 640, 50; TH = 0.55
    cols = [lerp_col(PAL, k / (N - 1)) for k in range(N)]
    bg = rgb('#070b18'); cnt = [0] * N; chords = set()

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(0.8, 0.85, 1, 0.3); ctx.set_line_width(5)
        ctx.move_to(590, PY); ctx.line_to(690, PY); ctx.stroke()
        pts = []
        for k in range(N):
            n = int(t / per[k])
            if n != cnt[k]:
                cnt[k] = n; ev.append(('n', t, k, 0.55))
            th = TH * math.cos(TAU * t / per[k])
            x = PX + L[k] * math.sin(th); y = PY + L[k] * math.cos(th)
            pts.append((x, y))
        m = round(t / TC)
        if m >= 1 and abs(t - m * TC) < 0.03 and m not in chords:
            chords.add(m); ev.append(('c', t, 0, 0.8))
        # ribbon through bobs
        ctx.set_source_rgba(0.75, 0.7, 1, 0.12); ctx.set_line_width(6)
        ctx.move_to(*pts[0])
        for p in pts[1:]: ctx.line_to(*p)
        ctx.stroke()
        for k in range(N):
            x, y = pts[k]
            ctx.set_source_rgba(*cols[k], 0.32); ctx.set_line_width(3)
            ctx.move_to(PX, PY); ctx.line_to(x, y); ctx.stroke()
        for k in range(N):
            glow(ctx, *pts[k], 13, cols[k])
        ctx.set_source_rgb(0.85, 0.88, 1); ctx.arc(PX, PY, 6, 0, TAU); ctx.fill()
    return draw


def s_orbits(ev):
    R = [75, 115, 155, 195, 240, 285, 330]; sz = [6, 8, 9, 7, 15, 12, 10]
    cols = [rgb('#9fb4c8'), rgb('#e6c08a'), rgb('#5d8cff'), rgb('#e0785a'),
            rgb('#d9a46a'), rgb('#e9d59a'), rgb('#7fd6e0')]
    wo = 1.5 * TAU / DUR
    w = [wo * (330 / r) ** 1.5 for r in R]
    rng = np.random.default_rng(7)
    p0 = rng.uniform(0, TAU, 7)
    stars = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.2, 0.5)) for _ in range(70)]
    bg = rgb('#05060f'); cnt = [None] * 7; CX, CY = 640, 360

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        for x, y, a in stars:
            ctx.set_source_rgba(0.85, 0.88, 1, a); ctx.arc(x, y, 1.6, 0, TAU); ctx.fill()
        ctx.set_line_width(3)
        for r in R:
            ctx.set_source_rgba(0.6, 0.65, 1, 0.07); ctx.arc(CX, CY, r, 0, TAU); ctx.stroke()
        sun = rgb('#ffb35c')
        for rr, a in ((70, 0.05), (48, 0.09), (34, 0.16)):
            ctx.set_source_rgba(*sun, a); ctx.arc(CX, CY, rr, 0, TAU); ctx.fill()
        ctx.set_source_rgb(1.0, 0.82, 0.5); ctx.arc(CX, CY, 24, 0, TAU); ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        for i in range(7):
            th = p0[i] + w[i] * t
            n = int(math.floor(th / math.pi))
            if cnt[i] is not None and n != cnt[i]:
                ev.append(('n', t, 6 - i + 3, 0.6))
            cnt[i] = n
            # tail (counter-clockwise motion in screen = increasing angle)
            seg = 10; span = 0.55 * (75 / R[i]) ** 0.3
            for j in range(seg):
                a0 = th - span * (j + 1) / seg; a1 = th - span * j / seg
                ctx.set_source_rgba(*cols[i], 0.22 * (1 - j / seg))
                ctx.set_line_width(sz[i] * 1.2 * (1 - 0.5 * j / seg))
                ctx.arc(CX, CY, R[i], a0, a1); ctx.stroke()
            glow(ctx, CX + R[i] * math.cos(th), CY + R[i] * math.sin(th), sz[i], cols[i])
    return draw


def s_rain(ev):
    rng = np.random.default_rng(11)
    drops = []; t = 1.5
    while t < DUR - 4:
        x = rng.uniform(140, 1140); y = rng.uniform(170, 660)
        drops.append((t, x, y, int(rng.integers(0, 10)), rng.choice(3, p=[0.55, 0.3, 0.15])))
        t += rng.uniform(1.0, 2.8)
    rcols = [rgb('#8fb0ff'), rgb('#a98bff'), rgb('#ffbf7a')]
    bg = rgb('#06101a'); done = [False] * len(drops)
    rng2 = np.random.default_rng(5)
    stars = [(rng2.uniform(0, W), rng2.uniform(0, 120), rng2.uniform(0.15, 0.4)) for _ in range(30)]

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        ctx.set_source_rgb(0.035, 0.07, 0.11); ctx.rectangle(0, 130, W, H); ctx.fill()
        for x, y, a in stars:
            ctx.set_source_rgba(0.85, 0.9, 1, a); ctx.arc(x, y, 1.6, 0, TAU); ctx.fill()
        ctx.set_source_rgba(1, 0.92, 0.75, 0.85); ctx.arc(1050, 62, 20, 0, TAU); ctx.fill()
        ctx.set_source_rgba(1, 0.92, 0.75, 0.10); ctx.arc(1050, 62, 36, 0, TAU); ctx.fill()
        for i, (t0, x, y, note, ci) in enumerate(drops):
            age = t - t0
            if age < -0.6 or age > 8: continue
            s = 0.45 + 0.55 * (y - 130) / 560
            c = rcols[ci]
            if age < 0:
                fy = y - 160 * s * (-age / 0.6) ** 1.6
                ctx.set_source_rgba(0.85, 0.9, 1, 0.5); ctx.set_line_width(3)
                ctx.move_to(x, fy - 14 * s); ctx.line_to(x, fy); ctx.stroke(); continue
            if not done[i]:
                done[i] = True; ev.append(('n', t, note, 0.5 + 0.1 * ci))
            for j in range(3):
                a = age - j * 0.7
                if a <= 0 or a > 6.5: continue
                r = (8 + 52 * a) * s
                al = 0.55 * (1 - a / 6.5) ** 1.6
                ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.36); ctx.arc(0, 0, r, 0, TAU); ctx.restore()
                ctx.set_source_rgba(*c, al); ctx.set_line_width(3); ctx.stroke()
            if age < 0.5:
                al = 1 - age / 0.5
                for k in (-1, 1):
                    ctx.set_source_rgba(0.85, 0.9, 1, 0.6 * al)
                    ctx.arc(x + k * 10 * s * (age / 0.5), y - 30 * s * math.sin(math.pi * age / 0.5), 2.5, 0, TAU); ctx.fill()
    return draw


def s_harmono(ev):
    rng = np.random.default_rng(3)
    FIG = 54.0; DRAW = 44.0
    ratios = [(2, 3), (3, 4), (1, 2), (3, 5), (4, 5)]
    figs = []
    for (a, b) in ratios:
        figs.append(dict(f1=a + rng.uniform(-0.02, 0.02), f2=b + rng.uniform(-0.02, 0.02),
                         f3=b + rng.uniform(-0.02, 0.02), f4=a + rng.uniform(-0.02, 0.02),
                         p=rng.uniform(0, TAU, 4), d=0.045))
    bg = rgb('#0b0816')
    layer, lc = new_layer(bg)
    st = dict(fig=-1, last=None, lastx=None, dx=0)
    LOOPS = 11.0

    def pos(F, s):
        e = math.exp(-F['d'] * s)
        x = 640 + 250 * e * (math.sin(F['f1'] * s + F['p'][0]) * 0.75 + 0.25 * math.sin(F['f3'] * s + F['p'][2]))
        y = 360 + 250 * e * (math.sin(F['f2'] * s + F['p'][1]) * 0.75 + 0.25 * math.sin(F['f4'] * s + F['p'][3]))
        return x, y

    def draw(ctx, t):
        fi = int(t // FIG); lt = t - fi * FIG
        if fi >= len(figs): fi = len(figs) - 1; lt = FIG
        F = figs[fi]
        smax = LOOPS * TAU / F['f1']
        F['d'] = math.log(4) / smax
        if fi != st['fig']:
            st['fig'] = fi; lc.set_source_rgb(*bg); lc.paint(); st['last'] = None; st['dx'] = 0
            ev.append(('c', t, fi % 5, 0.6))
        if lt <= DRAW:
            s1 = smax * ss(lt / DRAW) if False else smax * (lt / DRAW)
            s0 = st['last'] if st['last'] is not None else 0.0
            n = 12
            lc.set_line_width(3.2); lc.set_line_cap(cairo.LINE_CAP_ROUND); lc.set_line_join(cairo.LINE_JOIN_ROUND)
            lc.set_source_rgba(*lerp_col(PAL, s1 / smax), 0.85)
            x0, y0 = pos(F, s0); lc.move_to(x0, y0)
            for k in range(1, n + 1):
                lc.line_to(*pos(F, s0 + (s1 - s0) * k / n))
            lc.stroke()
            xn, yn = pos(F, s1)
            dx = xn - x0
            if st['dx'] > 0 and dx <= 0: ev.append(('n', t, int((yn - 110) / 50) % 10, 0.5))
            st['dx'] = dx; st['last'] = s1
        elif lt > FIG - 7:
            decay(layer, bg, 236)
        ctx.set_source_surface(layer); ctx.paint()
        if lt <= DRAW:
            glow(ctx, *pos(F, st['last']), 6, (1, 0.93, 0.8))
    return draw


def s_galton(ev):
    rng = np.random.default_rng(21)
    ROWS = 12; SX = 36; SY = 22; Y0 = 78; TR = 0.34; BR = 5.5; YB = 700
    YBIN = Y0 + ROWS * SY + 6
    balls = []; t = 2.0; i = 0
    while t < DUR - 10:
        ch = rng.integers(0, 2, ROWS) * 2 - 1
        xs = [640.0]
        for c in ch: xs.append(xs[-1] + 18 * c)
        balls.append(dict(t0=t, xs=xs, bin=int(round((xs[-1] - 640) / SX)) + 6, col=lerp_col(PAL, 0)))
        t += 0.9; i += 1
    nb = len(balls)
    for k, b in enumerate(balls): b['col'] = lerp_col(PAL, k / (nb - 1))
    # landing order & slots
    counts = [0] * 13
    G = 900.0
    for b in balls:
        b['tend'] = b['t0'] + 0.5 + ROWS * TR
    order = sorted(range(nb), key=lambda k: b_t(balls[k]) if False else balls[k]['tend'])
    for k in order:
        b = balls[k]; c = counts[b['bin']]; counts[b['bin']] += 1
        bx = 640 + (b['bin'] - 6) * SX + ((c % 3) - 1) * 11.2
        by = YB - BR - 1 - (c // 3) * 10.8
        b['dest'] = (bx, by)
        b['tfall'] = math.sqrt(2 * max(by - YBIN, 1) / G)
        b['tland'] = b['tend'] + b['tfall']
    bg = rgb('#0a0a17')
    base, bc = new_layer(bg)
    # static board
    bc.set_line_cap(cairo.LINE_CAP_ROUND)
    bc.set_source_rgba(0.75, 0.78, 1, 0.28); bc.set_line_width(4)
    bc.move_to(560, 20); bc.line_to(628, Y0 - 30); bc.move_to(720, 20); bc.line_to(652, Y0 - 30); bc.stroke()
    for r in range(ROWS):
        for j in range(r + 1):
            x = 640 + SX * (j - r / 2); y = Y0 + r * SY + 10
            bc.set_source_rgba(0.8, 0.82, 1, 0.55); bc.arc(x, y, 3.5, 0, TAU); bc.fill()
    bc.set_source_rgba(0.75, 0.78, 1, 0.25); bc.set_line_width(3)
    for k in range(14):
        x = 640 + SX * (k - 6.5)
        bc.move_to(x, YBIN + 8); bc.line_to(x, YB); bc.stroke()
    bc.set_line_width(4); bc.move_to(640 - SX * 6.5 - 8, YB + 2); bc.line_to(640 + SX * 6.5 + 8, YB + 2); bc.stroke()
    landed = [False] * nb

    def bpos(b, t):
        lt = t - b['t0']
        if lt < 0.5:  # drop from funnel
            return 640, 30 + (Y0 - 30 + 10 - BR - 4 - 30) * (lt / 0.5) ** 2
        lt -= 0.5
        if lt < ROWS * TR:
            r = int(lt / TR); f = (lt - r * TR) / TR
            x = b['xs'][r] + (b['xs'][r + 1] - b['xs'][r]) * ss(f)
            yb = Y0 + r * SY + 10 - BR - 4
            y = yb + SY * f * f - 9 * math.sin(math.pi * f) * (1 - f)
            return x, y
        lt -= ROWS * TR
        x0 = b['xs'][-1]; y0 = Y0 + ROWS * SY + 10 - BR - 4
        dx, dy = b['dest']
        f = min(lt / b['tfall'], 1)
        return x0 + (dx - x0) * ss(f), y0 + (dy - y0) * f * f

    def draw(ctx, t):
        for k, b in enumerate(balls):
            if not landed[k] and t >= b['tland']:
                landed[k] = True
                bc.set_source_rgba(*b['col'], 0.95); bc.arc(*b['dest'], BR, 0, TAU); bc.fill()
                ev.append(('n', t, b['bin'], 0.45))
        ctx.set_source_surface(base); ctx.paint()
        for k, b in enumerate(balls):
            if b['t0'] <= t < b['tland']:
                glow(ctx, *bpos(b, t), BR, b['col'])
    return draw


def s_snow(ev):
    PER = 90.0; GROW = 66.0; RMAX = 300
    crystals = []
    for ci, seed in enumerate((4, 9, 17)):
        rng = np.random.default_rng(seed)
        segs = []  # (x0,y0,x1,y1,d0,w0,w1,level)
        nodes = []
        spine = RMAX * rng.uniform(0.92, 1.0)
        bpts = sorted(rng.uniform(0.2, 0.85, int(rng.integers(4, 7))) * spine)
        prev = 0.0
        for bp in list(bpts) + [spine]:
            segs.append((prev, 0, bp, 0, prev, 9 - 5 * prev / spine, 9 - 5 * bp / spine, 0)); prev = bp
        for bp in bpts:
            Lb = min((spine - bp) * rng.uniform(0.3, 0.55), bp * 0.75)
            nodes.append((bp, 1))
            for sgn in (1, -1):
                ang = sgn * math.pi / 3
                ex, ey = bp + Lb * math.cos(ang), Lb * math.sin(ang)
                segs.append((bp, 0, ex, ey, bp, 5.5, 3, 1))
                subs = sorted(rng.uniform(0.25, 0.75, int(rng.integers(0, 3))) * Lb) if Lb > 60 else []
                for sb in subs:
                    sx, sy = bp + sb * math.cos(ang), sb * math.sin(ang)
                    Ls = (Lb - sb) * rng.uniform(0.3, 0.55)
                    a2 = ang + (math.pi / 3 if sgn < 0 else -math.pi / 3)
                    segs.append((sx, sy, sx + Ls * math.cos(a2), sy + Ls * math.sin(a2), bp + sb, 3.5, 3, 2))
                    if sgn == 1: nodes.append((bp + sb, 2))
        crystals.append(dict(segs=segs, nodes=sorted(nodes), rot=rng.uniform(0, TAU),
                             hue=[rgb('#bfe3ff'), rgb('#d7c9ff'), rgb('#ffe2b8')][ci]))
    bg = rgb('#07111f'); st = dict(ci=-1, ni=0)

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        ci = min(int(t // PER), 2); lt = t - ci * PER
        C = crystals[ci]
        if ci != st['ci']:
            st['ci'] = ci; st['ni'] = 0; ev.append(('c', t, ci, 0.6))
        D = (RMAX * 1.1) * (1 - (1 - min(lt / GROW, 1)) ** 1.6)
        while st['ni'] < len(C['nodes']) and C['nodes'][st['ni']][0] <= D:
            lvl = C['nodes'][st['ni']][1]
            ev.append(('n', t, int(C['nodes'][st['ni']][0] / 35) % 10, 0.45 if lvl == 1 else 0.35)); st['ni'] += 1
        a = 1.0
        if lt > 80: a = max(0, 1 - (lt - 80) / 8)
        if a <= 0: return
        ctx.save(); ctx.translate(640, 360); ctx.rotate(C['rot'] + 0.002 * lt)
        hr = min(D, 38)
        if hr > 0:
            ctx.set_source_rgba(*C['hue'], 0.10 * a)
            for k in range(6):
                ang = k * math.pi / 3
                (ctx.move_to if k == 0 else ctx.line_to)(hr * math.cos(ang), hr * math.sin(ang))
            ctx.close_path(); ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for passn in (0, 1):
            for arm in range(6):
                ctx.save(); ctx.rotate(arm * math.pi / 3)
                for (x0, y0, x1, y1, d0, w0, w1, lv) in C['segs']:
                    if D <= d0: continue
                    L = math.hypot(x1 - x0, y1 - y0)
                    f = min((D - d0) / L, 1.0) if L > 0 else 1
                    xe, ye = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                    wd = w0 + (w1 - w0) * f
                    if passn == 0:
                        ctx.set_source_rgba(0.55, 0.5, 1.0, 0.10 * a); ctx.set_line_width(wd * 3)
                    else:
                        ctx.set_source_rgba(*C['hue'], 0.9 * a); ctx.set_line_width(max(wd, 3))
                    ctx.move_to(x0, y0); ctx.line_to(xe, ye); ctx.stroke()
                ctx.restore()
        ctx.restore()
    return draw


def s_ink(ev):
    rng = np.random.default_rng(31)
    N = 150
    modes = [(rng.uniform(0, TAU), TAU / rng.uniform(500, 900), rng.uniform(0.04, 0.09) * rng.choice([-1, 1]),
              rng.uniform(0, TAU), rng.uniform(0.7, 1.0)) for _ in range(4)]
    AMP = 1900.0
    cols = [rgb('#7b5cff'), rgb('#4f7dff'), rgb('#ffb35c'), rgb('#c86dd7'), rgb('#5fd0c8')]
    P = np.zeros((N, 2)); age = np.zeros(N); life = np.zeros(N); ci = np.zeros(N, int)

    def spawn(i, t):
        P[i] = [rng.uniform(-40, W + 40), rng.uniform(-40, H + 40)]
        age[i] = 0; life[i] = rng.uniform(16, 30)
        ci[i] = int(min(4, max(0, (P[i, 0] / W) * 3 + rng.integers(0, 2))))
    for i in range(N):
        spawn(i, 0); age[i] = rng.uniform(0, life[i])
    bg = rgb('#080a14')
    layer, lc = new_layer(bg)
    st = dict(nextn=3.0)

    def vel(p, t):
        u = np.zeros_like(p)
        for (th, k, om, ph, a) in modes:
            kx, ky = k * math.cos(th), k * math.sin(th)
            arg = p[:, 0] * kx + p[:, 1] * ky + om * t * TAU + ph
            c = np.cos(arg) * a * AMP
            u[:, 0] += c * ky; u[:, 1] -= c * kx
        return u

    def draw(ctx, t):
        decay(layer, bg, 249)
        dt = 1 / FPS
        v1 = vel(P, t); mid = P + v1 * dt / 2; v2 = vel(mid, t + dt / 2)
        newP = P + v2 * dt
        lc.set_line_width(3.5); lc.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(N):
            a = min(age[i] / 2, 1, (life[i] - age[i]) / 2)
            if a > 0:
                lc.set_source_rgba(*cols[ci[i]], 0.55 * a)
                lc.move_to(*P[i]); lc.line_to(*newP[i]); lc.stroke()
        P[:] = newP; age[:] += dt
        for i in range(N):
            if age[i] > life[i] or not (-80 < P[i, 0] < W + 80 and -80 < P[i, 1] < H + 80):
                spawn(i, t)
        if t >= st['nextn']:
            ev.append(('n', t, int(rng.integers(0, 10)), 0.45)); st['nextn'] = t + rng.uniform(2.5, 5.0)
        ctx.set_source_surface(layer); ctx.paint()
    return draw


def s_double(ev):
    from scipy.integrate import solve_ivp
    L = 145.0; g = L * (TAU / 5.0) ** 2
    SUB = 4

    def f(t, y):
        t1, t2, w1, w2 = y
        d = t1 - t2
        den = 3 - math.cos(2 * d)
        a1 = (-3 * g * math.sin(t1) - g * math.sin(t1 - 2 * t2) - 2 * math.sin(d) * (w2 * w2 * L + w1 * w1 * L * math.cos(d))) / (L * den)
        a2 = (2 * math.sin(d) * (2 * w1 * w1 * L + 2 * g * math.cos(t1) + w2 * w2 * L * math.cos(d))) / (L * den)
        return [w1, w2, a1, a2]
    ts = np.arange(0, DUR + 1, 1 / (FPS * SUB))
    sols = []
    for y0 in ([2.0, 2.4, 0, 0], [1.7, -1.3, 0, 0]):
        s = solve_ivp(f, (0, ts[-1]), y0, t_eval=ts, rtol=1e-9, atol=1e-9, method='DOP853')
        sols.append(s.y)
    piv = [(410, 250), (870, 250)]
    cA = [rgb('#6f8bff'), rgb('#ffa86b')]; cB = [rgb('#b48cff'), rgb('#ff7fa8')]
    bg = rgb('#09081a')
    layer, lc = new_layer(bg)

    def xy(j, idx):
        t1, t2 = sols[j][0, idx], sols[j][1, idx]
        px, py = piv[j]
        x1 = px + L * math.sin(t1); y1 = py + L * math.cos(t1)
        return x1, y1, x1 + L * math.sin(t2), y1 + L * math.cos(t2)

    def draw(ctx, t):
        f0 = int(round(t * FPS))
        decay(layer, bg, 253)
        lc.set_line_width(4); lc.set_line_cap(cairo.LINE_CAP_ROUND)
        for j in range(2):
            if f0 > 0:
                lc.set_source_rgba(*cB[j], 0.9)
                lc.move_to(*xy(j, (f0 - 1) * SUB)[2:])
                for k in range(1, SUB + 1): lc.line_to(*xy(j, (f0 - 1) * SUB + k)[2:])
                lc.stroke()
                a, b = sols[j][0, (f0 - 1) * SUB], sols[j][0, f0 * SUB]
                if (a < 0) != (b < 0) and abs(a) < 1.5:
                    ev.append(('n', t, (0 if j == 0 else 5) + int(abs(sols[j][2, f0 * SUB]) * 2) % 5, 0.5))
        ctx.set_source_surface(layer); ctx.paint()
        for j in range(2):
            x1, y1, x2, y2 = xy(j, f0 * SUB); px, py = piv[j]
            ctx.set_source_rgba(0.85, 0.85, 1, 0.45); ctx.set_line_width(4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(px, py); ctx.line_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke()
            ctx.set_source_rgb(0.85, 0.85, 1); ctx.arc(px, py, 5, 0, TAU); ctx.fill()
            glow(ctx, x1, y1, 9, cA[j]); glow(ctx, x2, y2, 11, cB[j])
    return draw


def s_hexballs(ev):
    rng = np.random.default_rng(41)
    RH = 300.0; AP = RH * math.cos(math.pi / 6); OM = TAU / 100; SPD = 70.0
    NB = 7; SUB = 4
    rad = rng.uniform(20, 30, NB)
    P = np.zeros((NB, 2)); V = np.zeros((NB, 2))
    k = 0
    while k < NB:
        p = rng.uniform(-170, 170, 2)
        if all(np.hypot(*(p - P[j])) > rad[k] + rad[j] + 10 for j in range(k)):
            P[k] = p; a = rng.uniform(0, TAU); V[k] = [SPD * math.cos(a), SPD * math.sin(a)]; k += 1
    cols = [lerp_col(PAL, i / (NB - 1)) for i in range(NB)]
    bg = rgb('#0a0c18'); st = dict(f=0)

    def step(t, dt, evs):
        P[:] += V * dt
        ang = OM * t
        for i in range(NB):
            for e in range(6):
                na = ang + math.pi / 6 + e * math.pi / 3
                n = np.array([math.cos(na), math.sin(na)])
                d = P[i] @ n
                if d > AP - rad[i]:
                    vw = OM * np.array([-P[i, 1], P[i, 0]])
                    rv = V[i] - vw
                    if rv @ n > 0:
                        V[i] -= 2 * (rv @ n) * n; evs.append(('n', t, i + 2, 0.5))
                    P[i] -= (d - (AP - rad[i])) * n
        for i in range(NB):
            for j in range(i + 1, NB):
                dv = P[j] - P[i]; dist = math.hypot(*dv); md = rad[i] + rad[j]
                if dist < md and dist > 0:
                    n = dv / dist; rel = (V[i] - V[j]) @ n
                    mi, mj = rad[i] ** 2, rad[j] ** 2
                    if rel > 0:
                        imp = 2 * rel / (mi + mj)
                        V[i] -= imp * mj * n; V[j] += imp * mi * n
                        evs.append(('n', t, 9 - (i + j) % 5, 0.35))
                    ov = md - dist
                    P[i] -= n * ov * mj / (mi + mj); P[j] += n * ov * mi / (mi + mj)
        sp = np.hypot(V[:, 0], V[:, 1])[:, None]
        V[:] *= 1 + 0.01 * (SPD / np.maximum(sp, 1) - 1)

    def draw(ctx, t):
        if t > 0:
            for s in range(SUB): step(t - 1 / FPS + (s + 1) / (FPS * SUB), 1 / (FPS * SUB), ev)
        ctx.set_source_rgb(*bg); ctx.paint()
        ang = OM * t
        ctx.save(); ctx.translate(640, 360)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for wdt, al in ((14, 0.05), (4, 0.5)):
            for e in range(6):
                a = ang + e * math.pi / 3
                (ctx.move_to if e == 0 else ctx.line_to)((RH + 2) * math.cos(a), (RH + 2) * math.sin(a))
            ctx.close_path(); ctx.set_source_rgba(0.78, 0.75, 1, al); ctx.set_line_width(wdt); ctx.stroke()
        for i in range(NB):
            glow(ctx, P[i, 0], P[i, 1], rad[i], cols[i], 0.95)
        ctx.restore()
    return draw


def s_chladni(ev):
    rng = np.random.default_rng(51)
    MODES = [(3, 5, 1), (2, 7, -1), (4, 5, 1), (1, 6, -1), (3, 7, 1)]
    PER = 54.0; N = 1600; SIDE = 560; X0, Y0 = 640 - SIDE / 2, 360 - SIDE / 2
    P = rng.uniform(0.02, 0.98, (N, 2))
    bg = rgb('#0d0a12'); st = dict(m=-1, marks=[])
    STEPS = 3

    def field(p, n, m, s):
        x, y = p[:, 0] * math.pi, p[:, 1] * math.pi
        u = np.cos(n * x) * np.cos(m * y) + s * np.cos(m * x) * np.cos(n * y)
        ux = -n * np.sin(n * x) * np.cos(m * y) - s * m * np.sin(m * x) * np.cos(n * y)
        uy = -m * np.cos(n * x) * np.sin(m * y) - s * n * np.cos(m * x) * np.sin(n * y)
        return u, ux * math.pi, uy * math.pi

    def draw(ctx, t):
        mi = min(int(t // PER), len(MODES) - 1); lt = t - mi * PER
        n, m, s = MODES[mi]
        if mi != st['m']:
            st['m'] = mi; st['marks'] = [4, 9, 15, 22, 30, 39, 48]; ev.append(('c', t, mi, 0.65))
        if st['marks'] and lt >= st['marks'][0]:
            st['marks'].pop(0); ev.append(('n', t, int(rng.integers(0, 10)), 0.4))
        for _ in range(STEPS):
            u, ux, uy = field(P, n, m, s)
            P[:, 0] -= 0.0009 * u * ux; P[:, 1] -= 0.0009 * u * uy
            P[:] += rng.normal(0, 1, P.shape) * (0.0028 * np.abs(u) + 0.0004)[:, None]
            np.clip(P, 0.01, 0.99, out=P)
        ctx.set_source_rgb(*bg); ctx.paint()
        ctx.set_source_rgb(0.085, 0.07, 0.11); ctx.rectangle(X0 - 14, Y0 - 14, SIDE + 28, SIDE + 28); ctx.fill()
        ctx.set_source_rgba(0.8, 0.7, 0.9, 0.25); ctx.set_line_width(3)
        ctx.rectangle(X0 - 14, Y0 - 14, SIDE + 28, SIDE + 28); ctx.stroke()
        ctx.set_source_rgba(0.98, 0.82, 0.56, 0.85)
        for x, y in P:
            ctx.arc(X0 + x * SIDE, Y0 + y * SIDE, 2.6, 0, TAU); ctx.new_sub_path()
        ctx.fill()
    return draw


SCENES = [
    (s_pendwave, "Pendulum Wave"),
    (s_orbits, "Planetary Orbits"),
    (s_rain, "Rain on a Still Pond"),
    (s_harmono, "Harmonograph"),
    (s_galton, "Galton Board"),
    (s_snow, "Snowflake Growth"),
    (s_ink, "Ink in a Slow Current"),
    (s_double, "Double Pendulums"),
    (s_hexballs, "Spheres in a Turning Hexagon"),
    (s_chladni, "Chladni Sand Patterns"),
]
TITLE = ("45 Minutes of Calm Physics", "for sleep  ·  study  ·  relaxation")
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def run(idx, preview=None):
    fn, label = SCENES[idx]
    ev = []
    draw = fn(ev)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ctx = cairo.Context(surf)
    nf = NF if preview is None else int(max(preview) * FPS) + 1
    out = f"{OUT}/scene{idx:02d}.mp4"
    p = None
    if preview is None:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                              '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast',
                              '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    fin_start = 5.0 if idx == 0 else 0.0
    shots = set(int(x * FPS) for x in (preview or []) ) if isinstance(preview, list) else set()
    for f in range(nf):
        t = f / FPS
        ctx.set_operator(cairo.OPERATOR_OVER)
        draw(ctx, t)
        # fades
        a = 1.0
        if t < fin_start + FADE: a = ss((t - fin_start) / FADE)
        if t > DUR - FADE: a = min(a, ss((DUR - t) / FADE))
        if a < 1:
            ctx.set_source_rgba(0, 0, 0, 1 - a); ctx.paint()
        # discreet scene label
        lt = t - fin_start
        la = 0.55 * min(ss((lt - 2) / 2), ss((14 - lt) / 3))
        if la > 0:
            text(ctx, f"{ROMAN[idx]}  ·  {label}", 34, H - 32, 20, la)
        if idx == 0 and t < 6.5:
            ta = min(ss((t - 0.6) / 1.2), ss((5.8 - t) / 1.0))
            if ta > 0:
                text(ctx, TITLE[0], W / 2, 345, 50, 0.92 * ta, center=True)
                text(ctx, TITLE[1], W / 2, 395, 22, 0.6 * ta, center=True)
        surf.flush()
        if p: p.stdin.write(bytes(surf.get_data()))
        if f in shots or (preview is not None and not isinstance(preview, list) and f == nf - 1):
            surf.write_to_png(f"{OUT}/prev{idx:02d}_{f//FPS:04d}.png")
        if f % (FPS * 30) == 0: print(idx, label, int(t), flush=True)
    if p:
        p.stdin.close(); p.wait()
    with open(f"{OUT}/events{idx:02d}.json", "w") as fh:
        json.dump(ev, fh)


if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2:
        run(idx, [float(x) for x in sys.argv[2].split(',')])
    else:
        run(idx)

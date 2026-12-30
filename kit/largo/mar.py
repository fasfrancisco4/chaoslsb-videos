# "Dominoes by the Sea" scene set for the long relaxing format (reuses largo.py engine).
# I.   dominoes x1.5 from a grain of sand to a lighthouse (continuous log zoom on a beach at dusk)
# II.  domino spirals and curves on wet sand, washed away by each tide (top-down)
# III. the domino race on the shore: taller rows fall faster, closer spacing falls faster
# IV.  how the Moon and Sun raise the tides (top-down Earth, spring & neap tides, tide gauge)
# V.   glowing (bioluminescent) waves breaking on a night beach
# VI.  lighthouses whose beams drift in and out of step (a lighthouse "pendulum wave")
# python3 mar.py <scene_index> [preview_seconds_csv]     env OUT=<dir>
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


def domino_side(ctx, px, gy, th, w, hp, cc, al=1.0, pip=True):
    """side view: pivot at the front-bottom corner (px, gy), rotating forward by th."""
    ctx.save(); ctx.translate(px, gy); ctx.rotate(th)
    ctx.rectangle(-w, -hp, w, hp)
    g = cairo.LinearGradient(-w, 0, 0, 0)
    g.add_color_stop_rgba(0, cc[0] * 0.75, cc[1] * 0.75, cc[2] * 0.8, al); g.add_color_stop_rgba(1, *cc, al)
    ctx.set_source(g); ctx.fill_preserve()
    if hp > 30:
        ctx.set_source_rgba(0.08, 0.08, 0.12, 0.35 * al); ctx.set_line_width(3); ctx.stroke()
        if pip:
            ctx.set_source_rgba(0.15, 0.13, 0.2, 0.35 * al); ctx.rectangle(-w * 0.62, -hp * 0.52, w * 0.24, hp * 0.04); ctx.fill()
    else:
        ctx.new_path()
    ctx.restore()


# ------------------------------------------------------------------ I. from a grain of sand to the lighthouse
def s_sand(ev):
    h0, q = 0.001, 1.5
    LH = 42.0                                   # lighthouse height (m)
    K = math.ceil(math.log(LH / h0) / math.log(q))
    h = [h0 * q ** k for k in range(K + 1)]
    tk = [0.17 * x for x in h]
    xs = [0.0]
    for k in range(K): xs.append(xs[-1] + 0.62 * h[k])
    T0 = 7.0; STEP = (DUR - 40 - T0) / K
    hit = []
    for k in range(K):
        gap = (xs[k + 1] - tk[k + 1] / 2) - (xs[k] + tk[k] / 2)
        hit.append(math.asin(min(0.99, gap / h[k])))
    hit.append(math.pi / 2 - 0.02)
    LX = xs[K] + h[K] * 1.45                    # lighthouse stands beyond the last domino
    cols = [lerp_col([rgb('#f1e4cc'), rgb('#efc79a'), rgb('#e9a18e'), rgb('#9fc3e8'), rgb('#bfe6dc')], k / K) for k in range(K + 1)]
    stars = starfield(57, 140, ymax=380, amax=0.5)
    rng = np.random.default_rng(8)
    # sand grains in world coords (x, size) at many scales
    grains = []
    for lvl in range(9):
        sz = 0.0005 * 3.2 ** lvl
        for _ in range(60):
            grains.append((rng.uniform(-0.01, LX + 20) if lvl > 3 else rng.uniform(-0.01, 0.6 * 3.2 ** lvl), sz * rng.uniform(0.6, 1.4), rng.uniform(0.05, 0.8), rng.uniform(0.6, 1.0)))
    said = set()
    GY = 560; HZ = 452

    def theta(k, t):
        u = (t - (T0 + k * STEP)) / STEP
        if u <= 0: return 0.0
        if k == K:
            return hit[k] * ss(u / 1.6) if u < 1.6 else hit[k]
        if u < 1: return hit[k] * u * u
        return hit[k] + (1.2 - hit[k]) * ss((u - 1) / 2.5)

    def draw(ctx, t):
        c = min(max((t - T0) / STEP, 0), K) + 0.55 * ss((t - (T0 + K * STEP)) / 25)
        hc = h0 * q ** c; s = 175 / hc
        Lg = math.log10(hc)
        i = min(int(c), K - 1); f = c - i
        xc = xs[i] + (xs[i + 1] - xs[i]) * min(f, 1) + 0.4 * hc
        if c > K: xc = xs[K] + 0.4 * hc + (LX - xs[K]) * 0.55 * ss((c - K) / 0.55)
        u = t / DUR                              # dusk deepens through the scene
        top = lerp_col([rgb('#2a2550'), rgb('#141a3e'), rgb('#070b22')], u)
        mid = lerp_col([rgb('#8a5a7a'), rgb('#4a3d6a'), rgb('#1d2350')], u)
        hor = lerp_col([rgb('#f0a77e'), rgb('#c0767a'), rgb('#4a4070')], u)
        grad(ctx, [(0, top), (0.7, mid), (1, hor)], 0, HZ)
        sa = ss((u - 0.25) / 0.5)
        for x, y, a, r in stars:
            ctx.set_source_rgba(0.9, 0.92, 1, a * sa); ctx.arc(x, y, r, 0, TAU); ctx.fill()
        soft(ctx, 300, HZ, 360, hor, 0.35)
        # moon rising
        my = 300 - 150 * ss(u)
        soft(ctx, 980, my, 90, rgb('#f4eedc'), 0.18 + 0.12 * u)
        ctx.set_source_rgba(0.95, 0.93, 0.86, 0.5 + 0.45 * u); ctx.arc(980, my, 20, 0, TAU); ctx.fill()
        # sea
        g = cairo.LinearGradient(0, HZ, 0, GY)
        g.add_color_stop_rgb(0, *lerp_col([rgb('#5a4a70'), rgb('#22284e')], u)); g.add_color_stop_rgb(1, *lerp_col([rgb('#2c2f52'), rgb('#101632')], u))
        ctx.set_source(g); ctx.rectangle(0, HZ, W, GY - HZ); ctx.fill()
        for k in range(16):                     # moon glitter
            yy = HZ + 4 + k * 6.5; ww = 18 + k * 7
            ph = math.sin(t * 0.7 + k * 1.7)
            ctx.set_source_rgba(1, 0.95, 0.85, (0.05 + 0.05 * ph) * (0.4 + u)); ctx.rectangle(980 - ww / 2 + 10 * math.sin(k * 2.1 + t * 0.3), yy, ww, 2.5); ctx.fill()
        # gentle foam line washing in and out
        fy = GY - 14 - 8 * math.sin(t * TAU / 11)
        ctx.set_source_rgba(0.85, 0.92, 1, 0.14); ctx.move_to(0, fy)
        for x in range(0, W + 9, 16): ctx.line_to(x, fy + 3 * math.sin(x / 70 + t * 0.6))
        ctx.line_to(W, GY); ctx.line_to(0, GY); ctx.fill()
        X = lambda wx: 640 + (wx - xc) * s
        Y = lambda wy: GY - wy * s
        # sand
        g = cairo.LinearGradient(0, GY, 0, H)
        g.add_color_stop_rgb(0, *lerp_col([rgb('#7a5a48'), rgb('#3a3446')], u)); g.add_color_stop_rgb(1, *lerp_col([rgb('#4a3530'), rgb('#1e1c2a')], u))
        ctx.set_source(g); ctx.rectangle(0, GY, W, H - GY); ctx.fill()
        ctx.set_source_rgba(1, 0.9, 0.8, 0.10); ctx.rectangle(0, GY, W, 3); ctx.fill()
        for gx, gs, gy, ga in grains:
            r = gs * s
            if 1.5 < r < 22:
                x = X(gx)
                if -60 < x < W + 60:
                    yy = GY + 6 + gy * (H - GY - 10) * min(1, r / 20 + 0.3)
                    al = 0.18 * ga * min(1, (r - 1.5) / 4) * (1 - ss((r - 12) / 10))
                    ctx.set_source_rgba(0.95, 0.85, 0.7, al); ctx.arc(x, yy, r, 0, TAU); ctx.fill()
        # lighthouse (world object)
        lw = 5.0 * s; lh = LH * s
        if lw > 1.0 and X(LX) - lw < W + 50:
            x0 = X(LX)
            ctx.move_to(x0 - lw / 2, GY); ctx.line_to(x0 - lw * 0.32, GY - lh); ctx.line_to(x0 + lw * 0.32, GY - lh); ctx.line_to(x0 + lw / 2, GY); ctx.close_path()
            g = cairo.LinearGradient(x0 - lw / 2, 0, x0 + lw / 2, 0)
            g.add_color_stop_rgb(0, *rgb('#cfc6c0')); g.add_color_stop_rgb(1, *rgb('#7d7488'))
            ctx.set_source(g); ctx.fill()
            for b in range(3):                    # stripes
                y1 = GY - lh * (0.18 + 0.27 * b); y2 = y1 - lh * 0.12
                ctx.set_source_rgba(0.62, 0.3, 0.32, 0.85)
                ww1 = lw * (0.5 - 0.18 * (GY - y1) / lh); ww2 = lw * (0.5 - 0.18 * (GY - y2) / lh)
                ctx.move_to(x0 - ww1, y1); ctx.line_to(x0 - ww2, y2); ctx.line_to(x0 + ww2, y2); ctx.line_to(x0 + ww1, y1); ctx.fill()
            ly = GY - lh - lw * 0.35
            on = ss((t - (T0 + K * STEP) - 4) / 5)
            ctx.set_source_rgb(*rgb('#3b3546')); ctx.rectangle(x0 - lw * 0.36, ly - lw * 0.1, lw * 0.72, lw * 0.5); ctx.fill()
            if on > 0:
                ang = (t - T0 - K * STEP) * TAU / 9
                ln = 900 * abs(math.cos(ang)); dirn = 1 if math.sin(ang) > 0 else -1
                g = cairo.LinearGradient(x0, ly, x0 + dirn * ln, ly)
                g.add_color_stop_rgba(0, 1, 0.93, 0.7, 0.22 * on); g.add_color_stop_rgba(1, 1, 0.93, 0.7, 0)
                ctx.set_source(g); ctx.move_to(x0, ly); ctx.line_to(x0 + dirn * ln, ly - 40); ctx.line_to(x0 + dirn * ln, ly + 40); ctx.fill()
                soft(ctx, x0, ly, max(lw, 8) * 1.8, rgb('#ffe9b0'), 0.55 * on)
        # dominoes
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for k in range(K + 1):
            hp = h[k] * s
            if hp < 0.7: continue
            pxs = X(xs[k] + tk[k] / 2)
            if pxs < -hp - 20 or pxs - tk[k] * s > W + 20: continue
            th = theta(k, t)
            if k < K and th >= hit[k] - 1e-9 and k not in said:
                said.add(k); ev.append(('n', t, [0, 2, 4, 3, 5, 4, 7, 6, 5, 8][k % 10], 0.55))
            if k == K and th >= hit[k] - 1e-6 and 'end' not in said:
                said.add('end'); ev.append(('c', t, 2, 0.8))
            # soft shadow on sand
            ctx.save(); ctx.translate(pxs, GY + 2); ctx.scale(1, 0.12)
            soft(ctx, -tk[k] * s / 2 + hp * 0.4 * math.sin(th), 0, hp * 0.6 + 2, (0, 0, 0), 0.35); ctx.restore()
            domino_side(ctx, pxs, GY, th, tk[k] * s, hp, cols[k])
    return draw


# ------------------------------------------------------------------ II. domino shapes on wet sand (top-down)
def s_spiral(ev):
    def spiral():
        pts = []
        th = 0.0; a = 9.0
        while True:
            r = 26 + a * th
            if r > 330: break
            pts.append((640 + r * math.cos(th) * 1.25, 360 + r * math.sin(th) * 0.95)); th += 0.02
        return pts

    def rose():
        return [(640 + 300 * math.cos(3 * u) * math.cos(u), 360 + 300 * math.cos(3 * u) * math.sin(u) * 0.95) for u in np.linspace(0.0, math.pi, 1400)]

    def meander():
        pts = []
        for x in np.linspace(90, 1190, 1500):
            pts.append((x, 360 + 210 * math.sin((x - 90) / 1100 * 3.5 * TAU) * math.sin((x - 90) / 1100 * math.pi) ** 0.5))
        return pts

    def heartwave():
        pts = []
        for u in np.linspace(0, TAU * 2, 2400):
            r = 120 + 170 * (0.5 + 0.5 * math.sin(5 * u / 2))
            pts.append((640 + r * math.cos(u) * 1.2, 360 + r * math.sin(u) * 0.92))
        return pts

    def resample(pts, sp):
        out = [pts[0]]; acc = 0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            d = math.hypot(x1 - x0, y1 - y0); acc += d
            while acc >= sp:
                acc -= sp; f = 1 - acc / d if d else 0
                out.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
        return out

    shapes = [spiral(), rose(), meander(), heartwave()]
    pals = [[rgb('#f2c48d'), rgb('#e99a8c'), rgb('#c49ae0')], [rgb('#9fe0d0'), rgb('#8cc6f2'), rgb('#b7a8f0')],
            [rgb('#ffd98a'), rgb('#ffae8a'), rgb('#9fe6b8')], [rgb('#e7b6f0'), rgb('#9fc7f0'), rgb('#f4e6c8')]]
    SEG = DUR / 4
    rounds = []
    for i, sh in enumerate(shapes):
        p = resample(sh, 13.0)
        dom = []
        for j in range(1, len(p) - 1):
            dx, dy = p[j + 1][0] - p[j - 1][0], p[j + 1][1] - p[j - 1][1]
            n = math.hypot(dx, dy) or 1
            dom.append((p[j][0], p[j][1], dx / n, dy / n))
        n = len(dom)
        t0 = i * SEG + 9.0; dur = SEG - 24
        rounds.append((dom, t0, dur / n, pals[i]))
    rng = np.random.default_rng(5)
    specks = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.5, 3.5), rng.uniform(0.03, 0.09)) for _ in range(260)]

    def bg(c):
        g = cairo.RadialGradient(640, 300, 80, 640, 360, 820)
        g.add_color_stop_rgb(0, *rgb('#5b4a4c')); g.add_color_stop_rgb(1, *rgb('#231d2a'))
        c.set_source(g); c.paint()
        for x, y, r, a in specks:
            c.set_source_rgba(1, 0.92, 0.8, a); c.arc(x, y, r, 0, TAU); c.fill()
        for k in range(9):                        # faint ripple marks in the sand
            c.set_source_rgba(0, 0, 0, 0.06); c.set_line_width(4)
            yy = 40 + k * 80
            c.move_to(0, yy)
            for x in range(0, W + 9, 20): c.line_to(x, yy + 10 * math.sin(x / 90 + k))
            c.stroke()
    bgs = cached(bg)
    said = set()
    HD = 22.0; TW = 4.0; WD = 13.0             # domino height, thickness, width (px)
    FALL = 0.5                                 # seconds for one domino to tip

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ri = min(int(t / SEG), 3); ts = ri * SEG
        dom, t0, dt, pal = rounds[ri]
        n = len(dom)
        appear = ss((t - ts - 1.0) / 4.0)
        wash_out = ss((t - (ts + SEG - 7.0)) / 4.0)    # the tide washes them away
        al = appear * (1 - wash_out)
        if al > 0:
            for j, (x, y, ux, uy) in enumerate(dom):
                tf = t0 + j * dt
                p = ss((t - tf) / FALL)
                ang = 1.35 * p
                ln = TW + HD * math.sin(ang)
                cc = lerp_col(pal, j / n)
                bright = 0.55 + 0.45 * math.sin(ang)
                ctx.save(); ctx.translate(x, y); ctx.rotate(math.atan2(uy, ux))
                ctx.set_source_rgba(0, 0, 0, 0.22 * al); ctx.rectangle(-TW / 2 + 2, -WD / 2 + 3, ln + 1, WD); ctx.fill()
                ctx.set_source_rgba(cc[0] * bright, cc[1] * bright, cc[2] * bright, al)
                ctx.rectangle(-TW / 2, -WD / 2, ln, WD); ctx.fill()
                if p > 0.6:
                    ctx.set_source_rgba(0.2, 0.15, 0.2, 0.35 * al * (p - 0.6) / 0.4); ctx.arc(-TW / 2 + ln * 0.7, 0, 1.6, 0, TAU); ctx.fill()
                ctx.restore()
                if p > 0 and j % 18 == 0 and (ri, j) not in said:
                    said.add((ri, j)); ev.append(('n', t, (j // 18) % 9, 0.5))
            if t > t0 + n * dt + FALL and ('c', ri) not in said:
                said.add(('c', ri)); ev.append(('c', t, 3, 0.7))
        # wave wash: a translucent sheet sliding in from the top and back out
        for wc in (ts + SEG - 7.5,):
            u = (t - wc) / 9.0
            if 0 < u < 1:
                reach = H * 1.25 * math.sin(math.pi * u)
                g = cairo.LinearGradient(0, 0, 0, reach)
                g.add_color_stop_rgba(0, 0.18, 0.32, 0.42, 0.85); g.add_color_stop_rgba(0.85, 0.35, 0.55, 0.62, 0.45); g.add_color_stop_rgba(1, 0.9, 0.95, 1, 0.0)
                ctx.set_source(g); ctx.move_to(0, 0); ctx.line_to(W, 0)
                for x in range(W, -9, -16): ctx.line_to(x, reach + 14 * math.sin(x / 80 + t))
                ctx.close_path(); ctx.fill()
                ctx.set_source_rgba(0.92, 0.96, 1, 0.35 * math.sin(math.pi * u)); ctx.set_line_width(4)
                for x in range(0, W + 9, 16):
                    yy = reach * 0.97 + 14 * math.sin(x / 80 + t)
                    (ctx.move_to if x == 0 else ctx.line_to)(x, yy)
                ctx.stroke()
                if ('w', ri) not in said and u > 0.3:
                    said.add(('w', ri)); ev.append(('n', t, 1, 0.45))
    return draw


# ------------------------------------------------------------------ III. the domino race on the shore
def s_race(ev):
    LANES = 4
    races = [
        # (heights px, spacing/height, label colours)
        ([18, 30, 46, 66], [0.5, 0.5, 0.5, 0.5]),
        ([40, 40, 40, 40], [0.25, 0.4, 0.6, 0.85]),
        ([66, 18, 46, 30], [0.5, 0.5, 0.5, 0.5]),
        ([30, 30, 30, 30], [0.85, 0.6, 0.4, 0.25]),
    ]
    SEG = DUR / len(races)
    X0, X1 = 110, 1170
    pal = [rgb('#f2c48d'), rgb('#e99aa4'), rgb('#a9b4f0'), rgb('#9fe0c8')]
    stars = starfield(71, 90, ymax=200, amax=0.4)

    def speed(hh, d):
        # wave speed ~ sqrt(g h), faster for closer spacing (calm, illustrative constants)
        return 20.0 * math.sqrt(hh) * (1.35 - 0.75 * d)

    def bg(c):
        grad(c, [(0, rgb('#0b1430')), (0.5, rgb('#1d2650')), (1, rgb('#3a3058'))])
        draw_stars(c, stars)
        soft(c, 1080, 80, 120, rgb('#f2ecdc'), 0.2); c.set_source_rgb(*rgb('#efe9da')); c.arc(1080, 80, 18, 0, TAU); c.fill()
        for i in range(LANES):
            gy = 205 + i * 128
            g = cairo.LinearGradient(0, gy, 0, gy + 40)
            g.add_color_stop_rgb(0, *rgb('#5a4652')); g.add_color_stop_rgb(1, *rgb('#2b2536'))
            c.set_source(g); c.rectangle(0, gy, W, 40); c.fill()
            c.set_source_rgba(1, 0.9, 0.8, 0.12); c.rectangle(0, gy, W, 3); c.fill()
            c.set_source_rgba(0.8, 0.9, 1, 0.07)
            c.move_to(0, gy - 28)
            for x in range(0, W + 9, 20): c.line_to(x, gy - 28 + 4 * math.sin(x / 60 + i))
            c.line_to(W, gy); c.line_to(0, gy); c.fill()
        c.set_source_rgba(1, 0.95, 0.85, 0.2); c.set_line_width(3); c.set_dash([6, 10])
        c.move_to(X1 + 20, 120); c.line_to(X1 + 20, 650); c.stroke(); c.set_dash([])
    bgs = cached(bg)
    lanes_cache = {}
    said = set()

    def setup(ri):
        if ri in lanes_cache: return lanes_cache[ri]
        hs, ds = races[ri]
        out = []
        for i in range(LANES):
            hh, d = hs[i], ds[i]
            tw = max(4.0, hh * 0.17); gap = d * hh
            xsl = []; x = X0
            while x < X1: xsl.append(x); x += tw + gap
            hit = math.asin(min(0.99, gap / hh))
            out.append((hh, tw, xsl, hit, speed(hh, d)))
        lanes_cache[ri] = out; return out

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ri = min(int(t / SEG), len(races) - 1); ts = ri * SEG
        al = min(ss((t - ts - 0.5) / 3), ss((ts + SEG - t - 0.5) / 3))
        tr = t - ts - 7.0
        fins = []
        for i, (hh, tw, xsl, hit, v) in enumerate(setup(ri)):
            gy = 205 + i * 128
            front = v * max(tr, 0)
            tfall = (xsl[-1] - X0) / v
            fins.append(tfall)
            for j, x in enumerate(xsl):
                u = (front - (x - X0)) / (v * 0.45)
                if j == len(xsl) - 1:
                    th = (math.pi / 2 - 0.03) * ss(u / 1.8) if u > 0 else 0.0
                else:
                    th = hit * min(max(u, 0), 1) ** 2 if u < 1 else hit + (1.15 - hit) * ss((u - 1) / 3)
                domino_side(ctx, x + tw, gy, th, tw, hh, pal[i], al, pip=False)
            if tr > tfall and (ri, i) not in said:
                said.add((ri, i))
                order = sorted(range(LANES), key=lambda k: (setup(ri)[k][2][-1] - X0) / setup(ri)[k][4])
                ev.append(('n', t, [7, 5, 3, 1][order.index(i)], 0.6))
                lanes_cache.setdefault(('w', ri), []).append(i)
            # winner glow at the finish line
            won = lanes_cache.get(('w', ri), [])
            if won and won[0] == i:
                ga = al * ss((tr - tfall) / 2)
                soft(ctx, X1 + 20, gy - hh / 2, 50, pal[i], 0.35 * ga)
        if tr > 0 and ('go', ri) not in said:
            said.add(('go', ri)); ev.append(('c', ts + 7.0, 0, 0.55))
    return draw


# ------------------------------------------------------------------ IV. the Moon, the Sun and the tides
def s_tides(ev):
    CX, CY, RE = 560, 360, 120
    DAY = 16.0                                 # one Earth turn (s)
    MON = 120.0                                # one lunar orbit (s, not to scale)
    stars = starfield(91, 150, amax=0.45)
    rng = np.random.default_rng(14)
    lands = []
    for k in range(6):
        a0 = rng.uniform(0, TAU); r0 = rng.uniform(0.25, 0.8); sz = rng.uniform(0.22, 0.42)
        pts = []
        for j in range(24):
            aa = j / 24 * TAU
            rr = sz * (1 + 0.3 * math.sin(3 * aa + k) + 0.15 * math.sin(5 * aa + 2 * k))
            pts.append((r0 * math.cos(a0) + rr * math.cos(aa) * 0.6, r0 * math.sin(a0) + rr * math.sin(aa) * 0.6))
        lands.append(pts)
    GX0, GX1, GY0 = 880, 1230, 540
    hist = []

    def bg(c):
        grad(c, [(0, rgb('#04060f')), (1, rgb('#0a1024'))]); draw_stars(c, stars)
        g = cairo.LinearGradient(0, 0, 220, 0)                # sunlight from the left
        g.add_color_stop_rgba(0, 1, 0.85, 0.6, 0.16); g.add_color_stop_rgba(1, 1, 0.85, 0.6, 0)
        c.set_source(g); c.rectangle(0, 0, 220, H); c.fill()
    bgs = cached(bg)
    said = set(); hts = []
    cityA = math.pi * 0.25

    def level(phi, t):
        am = TAU * t / MON + 0.6
        sm = math.pi                                   # the sun is to the left
        return 1.0 * math.cos(2 * (phi - am)) + 0.46 * math.cos(2 * (phi - sm))

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        am = TAU * t / MON + 0.6
        rot = TAU * t / DAY
        # ocean (bulged)
        ctx.move_to(CX + RE + 30, CY)
        pts = []
        for j in range(181):
            phi = j / 180 * TAU
            rr = RE + 16 + 14 * level(phi, t)
            pts.append((CX + rr * math.cos(phi), CY + rr * math.sin(phi)))
        ctx.move_to(*pts[0])
        for p in pts[1:]: ctx.line_to(*p)
        ctx.close_path()
        g = cairo.RadialGradient(CX - 40, CY - 40, 10, CX, CY, RE + 40)
        g.add_color_stop_rgb(0, *rgb('#4b8fd0')); g.add_color_stop_rgb(1, *rgb('#1d4f86'))
        ctx.set_source(g); ctx.fill_preserve()
        ctx.set_source_rgba(0.7, 0.9, 1, 0.35); ctx.set_line_width(3); ctx.stroke()
        # continents rotating
        ctx.save(); ctx.translate(CX, CY); ctx.rotate(rot)
        ctx.arc(0, 0, RE - 2, 0, TAU); ctx.clip()
        for pts2 in lands:
            ctx.move_to(pts2[0][0] * RE, pts2[0][1] * RE)
            for x, y in pts2[1:]: ctx.line_to(x * RE, y * RE)
            ctx.close_path(); ctx.set_source_rgba(0.42, 0.55, 0.38, 0.9); ctx.fill()
        ctx.restore()
        # night side
        ctx.save(); ctx.arc(CX, CY, RE + 32, 0, TAU); ctx.clip()
        g = cairo.LinearGradient(CX - RE, 0, CX + RE, 0)
        g.add_color_stop_rgba(0, 0, 0, 0.05, 0.0); g.add_color_stop_rgba(0.55, 0, 0, 0.05, 0.15); g.add_color_stop_rgba(1, 0, 0, 0.05, 0.6)
        ctx.set_source(g); ctx.paint(); ctx.restore()
        # city marker on the coast
        ca = cityA + rot
        cl = RE + 16 + 14 * level(ca, t)
        mx, my = CX + (RE + 4) * math.cos(ca), CY + (RE + 4) * math.sin(ca)
        glow(ctx, mx, my, 5, rgb('#ffd98a'), 0.9)
        # moon
        MR = 270
        mxx, myy = CX + MR * math.cos(am), CY + MR * 0.92 * math.sin(am)
        ctx.set_source_rgba(1, 1, 1, 0.07); ctx.set_line_width(3)
        ctx.save(); ctx.translate(CX, CY); ctx.scale(1, 0.92); ctx.arc(0, 0, MR, 0, TAU); ctx.restore(); ctx.stroke()
        soft(ctx, mxx, myy, 60, rgb('#e8e4da'), 0.25)
        g = cairo.RadialGradient(mxx - 10, myy - 10, 2, mxx, myy, 26)
        g.add_color_stop_rgb(0, *rgb('#f2efe6')); g.add_color_stop_rgb(1, *rgb('#a5a0a0'))
        ctx.set_source(g); ctx.arc(mxx, myy, 26, 0, TAU); ctx.fill()
        # pull lines
        sa = 0.10 + 0.05 * math.sin(t)
        ctx.set_source_rgba(1, 0.95, 0.85, sa); ctx.set_line_width(3); ctx.set_dash([4, 10])
        ctx.move_to(CX, CY); ctx.line_to(mxx, myy); ctx.stroke(); ctx.set_dash([])
        # tide gauge: water level at the city over time
        lv = level(ca, t)
        hist.append((t, lv))
        while hist and hist[0][0] < t - 60: hist.pop(0)
        ctx.set_source_rgba(1, 1, 1, 0.06); ctx.rectangle(GX0 - 10, 300, GX1 - GX0 + 20, 300); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.12); ctx.set_line_width(3)
        ctx.move_to(GX0, GY0 - 90); ctx.line_to(GX1, GY0 - 90); ctx.stroke()
        ctx.set_source_rgba(0.55, 0.8, 1, 0.75); ctx.set_line_width(3)
        for j, (tt, l) in enumerate(hist):
            x = GX1 - (t - tt) / 60 * (GX1 - GX0); y = GY0 - 90 - l * 62
            (ctx.move_to if j == 0 else ctx.line_to)(x, y)
        ctx.stroke()
        glow(ctx, GX1, GY0 - 90 - lv * 62, 5, rgb('#ffd98a'), 0.9)
        # a little harbour post with the water rising and falling
        px = 1170; base = 640
        ctx.set_source_rgba(0.75, 0.62, 0.5, 0.7); ctx.rectangle(px - 6, base - 120, 12, 120); ctx.fill()
        wl = base - 55 - lv * 30
        ctx.set_source_rgba(0.3, 0.55, 0.85, 0.55); ctx.rectangle(GX0 - 10, wl, GX1 - GX0 + 20, 650 - wl); ctx.fill()
        ctx.set_source_rgba(0.8, 0.92, 1, 0.4); ctx.rectangle(GX0 - 10, wl, GX1 - GX0 + 20, 3); ctx.fill()
        # high-tide events
        if len(hist) > 3:
            (_, a), (_, b), (_, cc) = hist[-3], hist[-2], hist[-1]
            if b > a and b >= cc and b > 0.3:
                k = round(t, 1)
                if not any(abs(k - s) < 2 for s in hts):
                    hts.append(k); ev.append(('n', t, int(4 + 3 * b) % 9, 0.55))
            if b < a and b <= cc and b < -0.3:
                k = round(t, 1)
                if not any(abs(k - s) < 2 for s in hts):
                    hts.append(k); ev.append(('n', t, 1, 0.45))
        # spring tide (moon in line with the sun) chime
        ph = (am - math.pi) % math.pi
        key = int((TAU * t / MON + 0.6 - math.pi) // math.pi)
        if ph < 0.03 and ('s', key) not in said:
            said.add(('s', key)); ev.append(('c', t, 2, 0.7))
    return draw


# ------------------------------------------------------------------ V. glowing waves on a night beach
def s_glow(ev):
    rng = np.random.default_rng(33)
    stars = starfield(101, 170, ymax=300, amax=0.55)
    HZ, SH = 300, 575                           # horizon, shoreline (screen y)
    period = 7.5
    waves = []
    tt = -period * 3
    while tt < DUR + 10:
        waves.append((tt, rng.uniform(0.5, 1.0), rng.uniform(0, TAU), rng.choice([0, 1, 2]))); tt += period * rng.uniform(0.8, 1.25)
    TRAVEL = 22.0
    hues = [rgb('#5ff2e0'), rgb('#6fd0ff'), rgb('#8ff0b0')]
    sparks = []

    def ydepth(p):                                # p 0 at horizon, 1 at shore, perspective
        return HZ + (SH - HZ) * p ** 2.2

    def bg(c):
        grad(c, [(0, rgb('#02030a')), (1, rgb('#0b1630'))], 0, HZ)
        draw_stars(c, stars)
        soft(c, 330, 120, 70, rgb('#e8e4da'), 0.2); c.set_source_rgba(0.93, 0.92, 0.88, 0.85); c.arc(330, 120, 13, 0, TAU); c.fill()
        g = cairo.LinearGradient(0, HZ, 0, SH)
        g.add_color_stop_rgb(0, *rgb('#0b1730')); g.add_color_stop_rgb(1, *rgb('#050a18'))
        c.set_source(g); c.rectangle(0, HZ, W, SH - HZ); c.fill()
        g = cairo.LinearGradient(0, SH, 0, H)
        g.add_color_stop_rgb(0, *rgb('#151522')); g.add_color_stop_rgb(1, *rgb('#0a0a12'))
        c.set_source(g); c.rectangle(0, SH - 8, W, H - SH + 8); c.fill()
        for k in range(18):
            yy = HZ + 6 + k * k * 0.9; ww = 8 + k * 3
            c.set_source_rgba(0.9, 0.9, 1, 0.07); c.rectangle(330 - ww / 2, yy, ww, 2); c.fill()
    bgs = cached(bg)
    said = set()

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for wi, (t0, amp, ph, hc) in enumerate(waves):
            p = (t - t0) / TRAVEL
            if p < 0 or p > 1.35: continue
            col = hues[hc]
            if p <= 1:
                y = ydepth(p)
                thick = 3 + 14 * p ** 2
                br = ss((p - 0.45) / 0.45) * (0.4 + 0.6 * amp)            # glows as it steepens and breaks
                ctx.set_source_rgba(0.6, 0.75, 0.9, 0.10 + 0.12 * p)
                ctx.set_line_width(thick)
                for x in range(-20, W + 21, 20):
                    yy = y + (4 + 10 * p) * math.sin(x / (120 + 200 * (1 - p)) + ph)
                    (ctx.move_to if x == -20 else ctx.line_to)(x, yy)
                ctx.stroke()
                if br > 0:
                    for x in range(-20, W + 21, 20):
                        yy = y + (4 + 10 * p) * math.sin(x / (120 + 200 * (1 - p)) + ph)
                        (ctx.move_to if x == -20 else ctx.line_to)(x, yy - thick * 0.4)
                    ctx.set_source_rgba(*col, 0.22 * br); ctx.set_line_width(thick * 3.2); ctx.stroke_preserve()
                    ctx.set_source_rgba(*col, 0.75 * br); ctx.set_line_width(thick * 0.7); ctx.stroke()
                if p > 0.93 and wi not in said:
                    said.add(wi); ev.append(('n', t, int(amp * 8) % 9, 0.5 + 0.2 * amp))
                    for _ in range(70):
                        x = rng.uniform(0, W)
                        sparks.append([x, SH - 6 + rng.uniform(-6, 6), rng.uniform(-14, 14), rng.uniform(6, 34), t, col, rng.uniform(2.5, 4.5)])
            else:                                             # wash running up the sand and fading
                q = (p - 1) / 0.35
                yy = SH + 70 * math.sin(math.pi * 0.5 * min(q * 1.4, 1)) - 0 * q
                ctx.set_source_rgba(*col, 0.32 * (1 - q) * (0.4 + 0.6 * amp))
                ctx.move_to(-10, SH - 6)
                for x in range(-10, W + 21, 20): ctx.line_to(x, yy + 8 * math.sin(x / 70 + ph))
                ctx.line_to(W + 10, SH - 6); ctx.close_path(); ctx.fill()
        # sparkling plankton left on the sand
        keep = []
        for s_ in sparks:
            x, y, vx, vy, ts, col, r = s_
            age = t - ts
            if age > 9: continue
            keep.append(s_)
            dx = vx * min(age, 2.5); dy = vy * (1 - math.exp(-age))
            a = 0.8 * math.exp(-age / 2.5) * (0.7 + 0.3 * math.sin(age * 3 + x))
            soft(ctx, x + dx, y + dy, r * 3, col, 0.3 * a)
            ctx.set_source_rgba(*col, a); ctx.arc(x + dx, y + dy, r * 0.6, 0, TAU); ctx.fill()
        sparks[:] = keep
    return draw


# ------------------------------------------------------------------ VI. lighthouses drifting in and out of step
def s_lights(ev):
    N = 9; CYC = 80.0; N0 = 7
    T = [CYC / (N0 + k) for k in range(N)]       # all realign every CYC seconds
    stars = starfield(121, 160, ymax=380, amax=0.5)
    HZ = 430
    # lighthouses on headlands, back (small) to front (large)
    LH = []
    for k in range(N):
        depth = k / (N - 1)
        x = [600, 250, 950, 420, 1120, 150, 760, 330, 1010][k]
        sc = 0.45 + 0.75 * depth
        LH.append((x, HZ + 20 + 150 * depth ** 1.3, sc, k))
    LH.sort(key=lambda z: z[1])
    cols = [lerp_col([rgb('#ffd98a'), rgb('#ffb29a'), rgb('#f0a8d8'), rgb('#b9b0ff'), rgb('#9fe6e0')], k / (N - 1)) for k in range(N)]

    def bg(c):
        grad(c, [(0, rgb('#03050f')), (0.7, rgb('#0d1736')), (1, rgb('#1b2752'))], 0, HZ)
        draw_stars(c, stars)
        g = cairo.LinearGradient(0, HZ, 0, H)
        g.add_color_stop_rgb(0, *rgb('#0e1a38')); g.add_color_stop_rgb(1, *rgb('#050914'))
        c.set_source(g); c.rectangle(0, HZ, W, H - HZ); c.fill()
        for (x, y, sc, k) in LH:                   # headlands
            c.set_source_rgb(*lerp_col([rgb('#0f1730'), rgb('#070a16')], (y - HZ) / 200))
            c.move_to(x - 160 * sc, y + 6)
            c.curve_to(x - 90 * sc, y - 18 * sc, x + 70 * sc, y - 22 * sc, x + 190 * sc, y + 6)
            c.line_to(x + 190 * sc, y + 30); c.line_to(x - 160 * sc, y + 30); c.fill()
    bgs = cached(bg)
    said = set()

    def draw(ctx, t):
        ctx.set_source_surface(bgs); ctx.paint()
        for (x, y, sc, k) in LH:
            ang = TAU * t / T[k]
            lw = 16 * sc; lh = 70 * sc
            ly = y - 18 * sc - lh
            c = math.cos(ang); s_ = math.sin(ang)
            # beam: sweeps across, foreshortened when pointing at/away from the viewer
            ln = (260 + 500 * sc) * abs(s_)
            dirn = 1 if s_ > 0 else -1
            front = max(0.0, -c)                     # 1 when facing the viewer
            back = max(0.0, c)
            ba = 0.10 + 0.08 * front - 0.05 * back
            g = cairo.LinearGradient(x, ly, x + dirn * ln, ly)
            g.add_color_stop_rgba(0, *cols[k], ba); g.add_color_stop_rgba(1, *cols[k], 0)
            ctx.set_source(g)
            sp = 14 + 46 * sc * (0.4 + 0.6 * front)
            ctx.move_to(x, ly - 3); ctx.line_to(x + dirn * ln, ly - sp); ctx.line_to(x + dirn * ln, ly + sp); ctx.line_to(x, ly + 3); ctx.fill()
            # tower
            ctx.move_to(x - lw / 2, y - 18 * sc); ctx.line_to(x - lw * 0.33, ly + 6 * sc); ctx.line_to(x + lw * 0.33, ly + 6 * sc); ctx.line_to(x + lw / 2, y - 18 * sc); ctx.close_path()
            ctx.set_source_rgb(*lerp_col([rgb('#3a3a52'), rgb('#6a6478')], sc - 0.45)); ctx.fill()
            ctx.set_source_rgb(*rgb('#22202e')); ctx.rectangle(x - lw * 0.42, ly - 5 * sc, lw * 0.84, 11 * sc); ctx.fill()
            soft(ctx, x, ly, 10 + 34 * sc * (0.35 + 0.65 * front ** 3), cols[k], 0.5 + 0.25 * front ** 3)
            ctx.set_source_rgba(1, 0.97, 0.9, 0.8); ctx.arc(x, ly, 2.5 + 2 * sc, 0, TAU); ctx.fill()
            # reflection on the sea
            ra = 0.05 + 0.12 * front ** 2
            for j in range(10):
                yy = y + 14 + j * 7 * sc; ww = (10 + j * 4) * sc
                ctx.set_source_rgba(*cols[k], ra * (1 - j / 10)); ctx.rectangle(x - ww / 2 + 4 * math.sin(t + j), yy, ww, 2.5); ctx.fill()
            n_turn = int(t / T[k])
            if front > 0.999 and (k, n_turn) not in said:
                said.add((k, n_turn)); ev.append(('n', t, k, 0.5))
        m = int(t / CYC + 0.5)
        if abs(t - m * CYC) < 0.05 and m > 0 and ('all', m) not in said:
            said.add(('all', m)); ev.append(('c', t, 4, 0.7))
    return draw


SCENES = [
    (s_sand, "From a Grain of Sand to the Lighthouse"),
    (s_spiral, "Domino Shapes on Wet Sand"),
    (s_race, "The Domino Race on the Shore"),
    (s_tides, "The Moon, the Sun and the Tides"),
    (s_glow, "Glowing Waves at Night"),
    (s_lights, "Lighthouses in and out of Step"),
]
L.SCENES = SCENES
L.TITLE = ("Dominoes by the Sea", "24 minutes of calm physics  ·  for sleep  ·  study  ·  relaxation")
L.ROMAN = ["I", "II", "III", "IV", "V", "VI"]

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2: L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else: L.run(idx)

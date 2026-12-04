# "Waves & Light" scene set for the long relaxing format (reuses largo.py engine).
# python3 olas.py <scene_index> [preview_seconds_csv]     env OUT=<dir>
import math, sys, os
import numpy as np, cairo
import largo as L
from largo import rgb, lerp_col, ss, glow, W, H, TAU

DUR = int(os.environ.get('DUR', 215))
L.DUR = DUR; L.NF = DUR * L.FPS


# ------------------------------------------------------------ I. ripple tank
def s_ripples(ev):
    bg = rgb('#06111b'); P = 3.2; C = 38.0
    cols = [rgb('#5fd0e0'), rgb('#9b8cff')]
    seq = [0, 2, 4, 3, 1, 2, 3, 5, 4, 2]
    st = {'n': -1}

    def srcs(t):
        d = 145 + 70 * math.cos(TAU * t / DUR * 1.5)
        yy = 360 + 40 * math.sin(TAU * t / DUR)
        return [(640 - d, yy), (640 + d, yy)]

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        n = int(t / P)
        if n != st['n'] and t > 1:
            st['n'] = n
            if n % 10 == 0: ev.append(('c', t, n // 10, 0.6))
            else: ev.append(('n', t, seq[n % len(seq)], 0.5))
        ctx.set_line_width(4)
        for k in range(2):
            for j in range(0, n + 1):
                t0 = j * P
                r = C * (t - t0)
                if r <= 0 or r > 950: continue
                x, y = srcs(t0)[k]
                a = 0.42 * math.exp(-r / 420) * min(1, r / 30)
                ctx.set_source_rgba(*cols[k], a)
                ctx.arc(x, y, r, 0, TAU); ctx.stroke()
                # trough (half period later) faint
                r2 = r - C * P / 2
                if r2 > 0:
                    ctx.set_source_rgba(*cols[k], a * 0.25); ctx.arc(x, y, r2, 0, TAU); ctx.stroke()
        for k, (x, y) in enumerate(srcs(t)):
            ph = (t % P) / P
            glow(ctx, x, y, 9 + 4 * math.exp(-ph * 6), cols[k], 0.9)
    return draw


# ------------------------------------------------------------ II. prism
def _hit(p, d, poly):
    best = None
    for i in range(len(poly)):
        a = np.array(poly[i]); b = np.array(poly[(i + 1) % len(poly)])
        e = b - a
        den = d[0] * (-e[1]) + d[1] * e[0]
        if abs(den) < 1e-9: continue
        w = a - p
        tt = (w[0] * (-e[1]) + w[1] * e[0]) / den
        u = (d[0] * w[1] - d[1] * w[0]) / den
        if tt > 1e-6 and 0 <= u <= 1 and (best is None or tt < best[0]):
            best = (tt, i, e)
    return best


def _refr(d, nrm, eta):
    if np.dot(d, nrm) > 0: nrm = -nrm
    c = -np.dot(d, nrm)
    k = 1 - eta * eta * (1 - c * c)
    if k < 0: return None
    v = eta * d + (eta * c - math.sqrt(k)) * nrm
    return v / np.linalg.norm(v)


def _circ(p, d, C, R, far=False):
    w = p - C; bq = np.dot(w, d); cq = np.dot(w, w) - R * R
    disc = bq * bq - cq
    if disc < 0: return None
    sq = math.sqrt(disc); ts = [x for x in (-bq - sq, -bq + sq) if x > 1e-6]
    if not ts: return None
    return max(ts) if far else min(ts)


def s_droplet(ev):
    bg = rgb('#08091a')
    spec = [rgb(h) for h in ('#ff6b6b', '#ff9f5a', '#ffd86b', '#7fe07a', '#5fc8e8', '#6f8cff', '#b07bff')]
    ns = [1.32 + 0.011 * k for k in range(7)]
    C = np.array([860.0, 350.0]); R = 220.0
    st = {'n': -1}

    def trace(b, ctx, wmain):
        p0 = np.array([-10.0, C[1] - b]); d0 = np.array([1.0, 0.0])
        t1 = _circ(p0, d0, C, R)
        if t1 is None: return
        e1 = p0 + d0 * t1
        for wd, a in ((14, 0.05 * wmain), (6, 0.14 * wmain), (3.5, 0.8 * wmain)):
            ctx.set_source_rgba(1, 0.97, 0.9, a); ctx.set_line_width(wd)
            ctx.move_to(*p0); ctx.line_to(*e1); ctx.stroke()
        n1 = (e1 - C) / R
        for k in range(7):
            d1 = _refr(d0, n1, 1 / ns[k])
            t2 = _circ(e1, d1, C, R, far=True); e2 = e1 + d1 * t2
            n2 = (e2 - C) / R
            d2 = d1 - 2 * np.dot(d1, n2) * n2
            t3 = _circ(e2, d2, C, R, far=True); e3 = e2 + d2 * t3
            n3 = (e3 - C) / R
            d3 = _refr(d2, n3, ns[k])
            ctx.set_source_rgba(*spec[k], 0.22 * wmain); ctx.set_line_width(3)
            ctx.move_to(*e1); ctx.line_to(*e2); ctx.line_to(*e3); ctx.stroke()
            if d3 is None: continue
            e4 = e3 + d3 * 1500
            for wd, a in ((12, 0.06), (4, 0.6)):
                ctx.set_source_rgba(*spec[k], a * wmain); ctx.set_line_width(wd)
                ctx.move_to(*e3); ctx.line_to(*e4); ctx.stroke()

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        g = cairo.RadialGradient(C[0] - 60, C[1] - 70, 20, C[0], C[1], R)
        g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.13); g.add_color_stop_rgba(1, 0.4, 0.6, 1, 0.05)
        ctx.set_source(g); ctx.arc(C[0], C[1], R, 0, TAU); ctx.fill()
        ctx.set_source_rgba(0.75, 0.85, 1, 0.35); ctx.set_line_width(3); ctx.arc(C[0], C[1], R, 0, TAU); ctx.stroke()
        b1 = R * (0.84 + 0.10 * math.sin(TAU * t / 71))
        b2 = R * (0.40 + 0.16 * math.sin(TAU * t / 53 + 1.0))
        trace(b2, ctx, 0.55)
        trace(b1, ctx, 1.0)
        n = int(t / 3.8)
        if n != st['n'] and t > 1:
            st['n'] = n
            idx = int((b1 / R - 0.74) / 0.2 * 6) + 1
            ev.append(('c' if n % 9 == 0 else 'n', t, max(0, idx), 0.5))
    return draw


# ------------------------------------------------------------ III. strings
def s_strings(ev):
    bg = rgb('#0b0c17'); X0, X1 = 170, 1110; NS = 6
    cols = [lerp_col([rgb('#ffb35c'), rgb('#c86dd7'), rgb('#5f8cff'), rgb('#5fd0c8')], k / (NS - 1)) for k in range(NS)]
    ys = [130 + 92 * k for k in range(NS)]
    rng = np.random.default_rng(23)
    plucks = []; t = 1.5
    while t < DUR - 6:
        k = int(rng.integers(0, NS)); pos = rng.uniform(0.2, 0.45)
        plucks.append((t, k, pos)); t += rng.uniform(2.6, 4.6)
    f1 = [0.42 + 0.07 * k for k in range(NS)]
    xs = np.linspace(0, 1, 90)
    done = [False] * len(plucks)

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        disp = [np.zeros_like(xs) for _ in range(NS)]; en = [0.0] * NS
        for i, (tp, k, pos) in enumerate(plucks):
            tau = t - tp
            if tau < 0 or tau > 30: continue
            if not done[i]:
                done[i] = True; ev.append(('n', t, (NS - 1 - k) + 1, 0.6))
            for m in range(1, 5):
                am = 30 * (1.0, 0.4, 0.2, 0.1)[m - 1] * math.sin(m * math.pi * pos) * math.exp(-tau / (9 / m))
                am *= ss(tau / 0.4)
                disp[k] += am * np.sin(m * math.pi * xs) * math.cos(TAU * f1[k] * m * tau)
                en[k] += abs(am)
        for k in range(NS):
            px = X0 + xs * (X1 - X0); py = ys[k] + disp[k]
            g = min(1, en[k] / 25)
            for wd, a in ((12, 0.05 + 0.10 * g), (3, 0.45 + 0.4 * g)):
                ctx.set_source_rgba(*cols[k], a); ctx.set_line_width(wd)
                ctx.move_to(px[0], py[0])
                for x, y in zip(px[1:], py[1:]): ctx.line_to(x, y)
                ctx.stroke()
            for x in (X0, X1):
                ctx.set_source_rgba(0.85, 0.85, 0.95, 0.5); ctx.arc(x, ys[k], 5, 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------ IV. epicycles
def _curve(s, u):
    if s == 0: z = np.exp(1j * u) + 0.3 * np.exp(-5j * u) + 0.1 * np.exp(7j * u) + 0.05 * np.exp(-11j * u)
    elif s == 1: z = (np.sin(u) + 2 * np.sin(2 * u)) - 1j * (np.cos(u) - 2 * np.cos(2 * u))
    else: z = np.exp(1j * u) + 0.45 * np.exp(-2j * u) + 0.15 * np.exp(4j * u) + 0.07 * np.exp(-8j * u) + 0.03 * np.exp(10j * u)
    return z


def s_epicycles(ev):
    bg = rgb('#080a14'); SEG = DUR / 3; T = SEG / 2; NT = 18
    gold = [rgb('#ffcf7a'), rgb('#ff9f8a'), rgb('#c79bff')]
    shapes = []
    M = 512; u = np.linspace(0, TAU, M, endpoint=False)
    for s in range(3):
        z = _curve(s, u); z = z - z.mean(); z = z / np.abs(z).max() * 245
        c = np.fft.fft(z) / M; fr = np.fft.fftfreq(M, 1 / M)
        order = np.argsort(-np.abs(c))[:NT]
        shapes.append([(fr[i], c[i]) for i in order])
    CX, CY = 640, 360
    st = {'n': -1}

    def chain(s, ph):
        pts = [complex(CX, CY)]; p = complex(CX, CY)
        for f, c in shapes[s]:
            p = p + c * np.exp(1j * f * ph); pts.append(p)
        return pts

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        s = min(2, int(t / SEG)); lt = t - s * SEG
        a = min(ss(lt / 3), ss((SEG - lt) / 3))
        if s == 0: a = 1.0 if lt < SEG - 3 else a
        ph = TAU * lt / T
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        # trail
        n = max(2, int(min(lt, T * 2) / T * 220))
        us = np.linspace(0, min(ph, TAU * 2), n)
        tr = np.zeros(n, complex) + complex(CX, CY)
        for f, c in shapes[s]: tr += c * np.exp(1j * f * us)
        c0 = gold[s]
        for wd, al in ((12, 0.07), (4, 0.75)):
            ctx.set_source_rgba(*c0, al * a); ctx.set_line_width(wd)
            ctx.move_to(tr[0].real, tr[0].imag)
            for p in tr[1:]: ctx.line_to(p.real, p.imag)
            ctx.stroke()
        pts = chain(s, ph)
        ctx.set_line_width(3)
        for i in range(len(pts) - 1):
            r = abs(pts[i + 1] - pts[i])
            if r > 3:
                ctx.set_source_rgba(0.6, 0.7, 1, 0.13 * a); ctx.arc(pts[i].real, pts[i].imag, r, 0, TAU); ctx.stroke()
            ctx.set_source_rgba(0.75, 0.82, 1, 0.42 * a)
            ctx.move_to(pts[i].real, pts[i].imag); ctx.line_to(pts[i + 1].real, pts[i + 1].imag); ctx.stroke()
        glow(ctx, pts[-1].real, pts[-1].imag, 7, c0, a)
        k = int(lt / (T / 8))
        if k != st['n'] and lt > 1 and lt < SEG - 2:
            st['n'] = k
            ev.append(('c' if k % 8 == 0 else 'n', t, [0, 2, 4, 5, 4, 2, 3, 1][k % 8] + s, 0.5))
        if lt < 1: st['n'] = -1 if lt < 0.5 else st['n']
    return draw


# ------------------------------------------------------------ V. ocean swell
def s_ocean(ev):
    NL = 7
    rng = np.random.default_rng(31)
    stars = [(rng.uniform(0, W), rng.uniform(0, 270), rng.uniform(0.15, 0.45)) for _ in range(60)]
    sky = cairo.LinearGradient(0, 0, 0, 300)
    sky.add_color_stop_rgb(0, *rgb('#060a1c')); sky.add_color_stop_rgb(1, *rgb('#1a2550'))
    xs = np.linspace(-40, W + 40, 120)
    layers = []
    for i in range(NL):
        dpt = i / (NL - 1)
        y0 = 305 + 60 * i + 8 * i * i
        A = 4 + 16 * dpt
        k1 = TAU / (260 + 300 * dpt); w1 = TAU / (9.5 - 2 * dpt) * 0.9
        k2 = TAU / (170 + 120 * dpt); w2 = TAU / (6.5 - 1 * dpt) * 0.9
        col = lerp_col([rgb('#22335e'), rgb('#0e1a36'), rgb('#071026')], dpt)
        line = lerp_col([rgb('#7f95c8'), rgb('#5f86c8'), rgb('#4fb0c8')], dpt)
        layers.append((y0, A, k1, w1, k2, w2, rng.uniform(0, TAU), col, line))
    st = {'b': [0, 0], 'up': [True, True]}

    def surf(i, x, t):
        y0, A, k1, w1, k2, w2, p, _, _ = layers[i]
        th1 = k1 * x - w1 * t + p; th2 = k2 * x - w2 * t + 2 * p
        X = x - A * 0.6 * np.sin(th1) - A * 0.25 * np.sin(th2)
        Y = y0 - A * np.cos(th1) - A * 0.35 * np.cos(th2)
        return X, Y

    def draw(ctx, t):
        ctx.set_source(sky); ctx.paint()
        for x, y, a in stars:
            ctx.set_source_rgba(0.9, 0.92, 1, a); ctx.arc(x, y, 1.6, 0, TAU); ctx.fill()
        mx = 880 + 160 * t / DUR; my = 150 - 25 * math.sin(math.pi * t / DUR)
        for r, a in ((80, 0.04), (52, 0.07), (36, 0.12)):
            ctx.set_source_rgba(1, 0.93, 0.78, a); ctx.arc(mx, my, r, 0, TAU); ctx.fill()
        ctx.set_source_rgb(1, 0.94, 0.82); ctx.arc(mx, my, 26, 0, TAU); ctx.fill()
        ctx.set_source_rgb(*rgb('#1a2550')); ctx.rectangle(0, 298, W, H); ctx.fill()
        for i in range(NL):
            X, Y = surf(i, xs, t)
            col, line = layers[i][7], layers[i][8]
            ctx.move_to(X[0], Y[0])
            for x, y in zip(X[1:], Y[1:]): ctx.line_to(x, y)
            ctx.line_to(W + 60, H + 10); ctx.line_to(-60, H + 10); ctx.close_path()
            ctx.set_source_rgb(*col); ctx.fill()
            ctx.move_to(X[0], Y[0])
            for x, y in zip(X[1:], Y[1:]): ctx.line_to(x, y)
            ctx.set_source_rgba(*line, 0.55); ctx.set_line_width(3); ctx.stroke()
            # moon glitter on this layer
            dpt = i / (NL - 1)
            for j in range(3):
                gx = mx + math.sin(t * 0.7 + i * 1.7 + j * 2.3) * (14 + 40 * dpt) + (j - 1) * 18 * dpt
                _, gy = surf(i, np.array([gx]), t)
                ln = 10 + 30 * dpt
                ctx.set_source_rgba(1, 0.93, 0.78, 0.35 * (0.6 + 0.4 * math.sin(t * 1.3 + i + j)))
                ctx.set_line_width(3); ctx.move_to(gx - ln / 2, gy[0] + 6); ctx.line_to(gx + ln / 2, gy[0] + 6); ctx.stroke()
            if i in (2, 6):
                bi = 0 if i == 2 else 1
                bx = 330 if i == 6 else 900
                _, by = surf(i, np.array([bx]), t); _, by2 = surf(i, np.array([bx]), t + 0.05)
                up = by2[0] < by[0]
                if st['up'][bi] and not up and t > 1:
                    ev.append(('n', t, (6 if bi == 0 else 1) + st['b'][bi] % 3, 0.5)); st['b'][bi] += 1
                st['up'][bi] = up
                sc = 0.5 if i == 2 else 1.0
                ctx.set_source_rgb(0.2, 0.22, 0.3); ctx.rectangle(bx - 6 * sc, by[0] - 22 * sc, 12 * sc, 22 * sc); ctx.fill()
                glow(ctx, bx, by[0] - 26 * sc, 5 * sc, rgb('#ff8f6b'), 0.6 + 0.4 * math.sin(t * 1.5))
    return draw


# ------------------------------------------------------------ VI. coupled oscillators
def s_chains(ev):
    bg = rgb('#0a0b16'); N = 34; XL, XR = 100, 1180
    dx = (XR - XL) / (N + 1)
    chains = []
    for ci, (yc, c, per, side, off) in enumerate(((255, 165.0, 9.0, 0, 1.0), (475, 120.0, 11.5, 1, 5.0))):
        chains.append(dict(yc=yc, k=(c / dx) ** 2, per=per, side=side, off=off,
                           y=np.zeros(N + 2), v=np.zeros(N + 2), hit=False, n=-1))
    ca = [rgb('#5f8cff'), rgb('#5fd0c8'), rgb('#ffcf7a')]
    st = {'t': 0.0}
    SUB = 6; dt = 1 / 24 / SUB

    def drive(ch, t):
        lt = t - ch['off']
        if lt < 0: return 0.0
        n = int(lt / ch['per']); tl = lt - n * ch['per']
        sgn = 1 if n % 2 == 0 else -1
        return sgn * 70 * math.exp(-((tl - 1.2) / 0.55) ** 2), n, tl

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        for ch in chains:
            r = drive(ch, t)
            if r == 0.0: amp = 0.0
            else:
                amp, n, tl = r
                if n != ch['n'] and tl > 0.6:
                    ch['n'] = n; ev.append(('n', t, 1 + ch['side'] * 3, 0.55))
            for _ in range(SUB):
                y, v = ch['y'], ch['v']
                if ch['side'] == 0: y[0] = amp; y[-1] = 0
                else: y[-1] = amp; y[0] = 0
                a = ch['k'] * (y[2:] - 2 * y[1:-1] + y[:-2]) - 0.08 * v[1:-1]
                v[1:-1] += a * dt; y[1:-1] += v[1:-1] * dt
            far = ch['y'][N] if ch['side'] == 0 else ch['y'][1]
            if abs(far) > 30 and not ch['hit']:
                ch['hit'] = True; ev.append(('n', t, 6 + ch['side'] * 2, 0.5))
            if abs(far) < 8: ch['hit'] = False
            yc = ch['yc']; y = ch['y']
            px = [XL + i * dx for i in range(N + 2)]
            ctx.set_source_rgba(0.75, 0.8, 1, 0.3); ctx.set_line_width(5)
            for xw in (XL, XR):
                ctx.move_to(xw, yc - 70); ctx.line_to(xw, yc + 70); ctx.stroke()
            ctx.set_line_width(3); ctx.set_source_rgba(0.7, 0.75, 1, 0.3)
            ctx.move_to(px[0], yc - y[0])
            for i in range(1, N + 2): ctx.line_to(px[i], yc - y[i])
            ctx.stroke()
            for i in range(1, N + 1):
                u = min(1, abs(y[i]) / 60)
                col = lerp_col(ca, u)
                glow(ctx, px[i], yc - y[i], 8, col, 0.85)
            ctx.set_source_rgba(0.9, 0.9, 1, 0.5)
            ctx.arc(px[0], yc - y[0], 5, 0, TAU); ctx.fill(); ctx.arc(px[-1], yc - y[-1], 5, 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------ VII. lens
def s_lens(ev):
    bg = rgb('#07091a'); NR = 13
    cols = [lerp_col([rgb('#5f8cff'), rgb('#9b7bff'), rgb('#e07bc0'), rgb('#ffbf6b')], k / (NR - 1)) for k in range(NR)]
    st = {'n': -1}

    def draw(ctx, t):
        ctx.set_source_rgb(*bg); ctx.paint()
        lx = 540 + 70 * math.sin(TAU * t / (DUR / 2))
        f = 250 + 90 * math.sin(TAU * t / (DUR / 3) + 1.0)
        th = 0.10 * math.sin(TAU * t / (DUR / 2.5))
        cy = 360
        fx, fy = lx + f, cy + f * math.tan(th)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(0.6, 0.65, 1, 0.08); ctx.set_line_width(3)
        ctx.move_to(0, cy); ctx.line_to(W, cy); ctx.stroke()
        for k in range(NR):
            h = -150 + 300 * k / (NR - 1)
            yl = cy + h
            y0 = yl - lx * math.tan(th)
            d = np.array([fx - lx, fy - yl]); d /= np.linalg.norm(d)
            x2 = W + 20; y2 = yl + d[1] / d[0] * (x2 - lx)
            for wd, a in ((11, 0.05), (3, 0.55)):
                ctx.set_source_rgba(*cols[k], a); ctx.set_line_width(wd)
                ctx.move_to(0, y0); ctx.line_to(lx, yl); ctx.line_to(x2, y2); ctx.stroke()
        # lens shape: thickness from focal length
        hh = 175; bulge = 9000 / f
        ctx.move_to(lx, cy - hh)
        ctx.curve_to(lx + bulge, cy - hh * 0.5, lx + bulge, cy + hh * 0.5, lx, cy + hh)
        ctx.curve_to(lx - bulge, cy + hh * 0.5, lx - bulge, cy - hh * 0.5, lx, cy - hh)
        ctx.close_path()
        ctx.set_source_rgba(0.7, 0.85, 1, 0.08); ctx.fill_preserve()
        ctx.set_source_rgba(0.8, 0.9, 1, 0.4); ctx.set_line_width(3); ctx.stroke()
        glow(ctx, fx, fy, 6, rgb('#fff1d0'), 0.8)
        n = int(t / 4.2)
        if n != st['n'] and t > 1:
            st['n'] = n
            idx = int((f - 160) / 180 * 7)
            ev.append(('c' if n % 8 == 0 else 'n', t, max(0, idx), 0.5))
    return draw


L.SCENES = [
    (s_ripples, "Ripple Tank Interference"),
    (s_droplet, "Light in a Raindrop"),
    (s_strings, "Standing Waves on Strings"),
    (s_epicycles, "Fourier Epicycles"),
    (s_ocean, "Night Ocean Swell"),
    (s_chains, "Coupled Oscillators"),
    (s_lens, "Rays Through a Lens"),
]
L.TITLE = ("25 Minutes of Calm Waves & Light", "for sleep  ·  study  ·  relaxation")

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2:
        L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else:
        L.run(idx)

# "Desk Toys by Lamplight" scene set for the long relaxing format (reuses largo.py engine).
# Slow versions of the channel's Short hits (growing dominoes, pi clacks, brachistochrone)
# plus new desk-toy scenes (Galileo's ringing ramp, Newton's cradle, gravity funnel, wave machine).
# python3 juguetes.py <scene_index> [preview_seconds_csv]     env OUT=<dir>
import math, sys, os
import numpy as np, cairo
import largo as L
from largo import rgb, lerp_col, ss, glow, W, H, TAU

DUR = int(os.environ.get('DUR', 215))
L.DUR = DUR; L.NF = DUR * L.FPS
FPS = L.FPS
DT = 1.0 / FPS


def lamp_bg(ctx, top, bot, glowc, gx=640, gy=-80, gr=760, ga=0.22):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    ctx.set_source(g); ctx.paint()
    rg = cairo.RadialGradient(gx, gy, 0, gx, gy, gr)
    rg.add_color_stop_rgba(0, *glowc, ga); rg.add_color_stop_rgba(1, *glowc, 0)
    ctx.set_source(rg); ctx.paint()


def table(ctx, y, col, edge):
    g = cairo.LinearGradient(0, y, 0, H)
    g.add_color_stop_rgb(0, *col); g.add_color_stop_rgb(1, *[c * 0.55 for c in col])
    ctx.set_source(g); ctx.rectangle(0, y, W, H - y); ctx.fill()
    ctx.set_source_rgba(*edge, 0.5); ctx.rectangle(0, y - 2, W, 4); ctx.fill()


def ball(ctx, x, y, r, c, a=1.0):
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r)
    g.add_color_stop_rgba(0, min(1, c[0] * 1.6 + 0.25), min(1, c[1] * 1.6 + 0.25), min(1, c[2] * 1.6 + 0.25), a)
    g.add_color_stop_rgba(0.55, *c, a)
    g.add_color_stop_rgba(1, c[0] * 0.45, c[1] * 0.45, c[2] * 0.45, a)
    ctx.set_source(g); ctx.arc(x, y, r, 0, TAU); ctx.fill()


def fade_group(ctx, a, fn):
    if a >= 0.999:
        fn(); return
    if a <= 0.001:
        return
    ctx.push_group(); fn(); ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


# ------------------------------------------------------------------ I. growing dominoes
def domino_chain(N, R, target):
    h = R ** np.arange(N); th = 0.17 * h; gap = 0.5 * h
    piv = np.zeros(N); x = 0.0
    for i in range(N):
        piv[i] = x + th[i]; x = piv[i] + gap[i]
    G = 1.0

    def fall(hh, w0, stop):
        k = 1.5 * G / hh; t, a, w, dt = 0.0, 0.0, w0, 2e-3 * math.sqrt(hh)
        ts, As = [0.0], [0.0]
        while a < stop:
            w += k * math.sin(a) * dt; a += w * dt; t += dt
            ts.append(t); As.append(min(a, stop))
        return np.array(ts), np.array(As)
    start = np.zeros(N); curves = []; t = 0.0
    for i in range(N):
        start[i] = t
        w0 = 0.55 * math.sqrt(1.5 * G / h[i])
        stop = math.asin(gap[i] / h[i]) if i < N - 1 else math.pi / 2
        ts, As = fall(h[i], w0, stop); curves.append((ts, As)); t += ts[-1]
    sc = target / t                      # time stretch to the wanted chain duration
    start *= sc; curves = [(ts * sc, As) for ts, As in curves]; T_END = t * sc

    def wv(p): return np.array([math.cos(p), -math.sin(p)])
    def uv(p): return np.array([math.sin(p), math.cos(p)])

    def contact(i, pn_ang):
        pn = np.array([piv[i + 1], 0.0]); wn = wv(pn_ang); p0 = np.array([piv[i], 0.0])
        f = lambda a: np.dot(p0 + h[i] * uv(a) - pn, wn) + th[i + 1]
        if f(math.pi / 2) < 0: return math.pi / 2
        lo, hi = 0.0, math.pi / 2
        for _ in range(30):
            m = 0.5 * (lo + hi)
            if f(m) < 0: lo = m
            else: hi = m
        return 0.5 * (lo + hi)

    def angles(T):
        a = np.zeros(N)
        k = int(np.searchsorted(start, T, side='right')) - 1
        if k < 0: return a, -1
        ts, As = curves[k]; a[k] = np.interp(T - start[k], ts, As)
        for i in range(k - 1, -1, -1): a[i] = contact(i, a[i + 1])
        return a, k
    return dict(h=h, th=th, piv=piv, start=start, T_END=T_END, angles=angles, uv=uv, wv=wv, N=N)


def s_dominoes(ev):
    bg_t, bg_b = rgb('#140e0b'), rgb('#20160f')
    wood = rgb('#3a2818')
    rounds = [  # N, ratio, palette (face, pip)
        (12, 1.30, (rgb('#efe6d2'), rgb('#2a2a33'))),
        (11, 1.35, (rgb('#8fd3c7'), rgb('#123a3a'))),
        (13, 1.28, (rgb('#f2c46d'), rgb('#3a2510'))),
        (12, 1.32, (rgb('#c9b6f0'), rgb('#2b2245'))),
        (12, 1.30, (rgb('#f0a38f'), rgb('#3a1a14'))),
    ]
    RD = DUR / len(rounds)
    chains = [domino_chain(n, r, RD - 14) for n, r, _ in rounds]
    GY = 600
    cam = {'s': None, 'cx': None}
    fired = set()

    def draw(ctx, t):
        lamp_bg(ctx, bg_t, bg_b, rgb('#ffb86b'), gx=760, gy=-120, gr=900, ga=0.18)
        table(ctx, GY, wood, rgb('#c08a52'))
        ri = min(int(t / RD), len(rounds) - 1); tau = t - ri * RD
        C = chains[ri]; face, pip = rounds[ri][2]
        T0 = 5.0                                   # marble arrives at 5 s
        Tc = tau - T0
        a, k = C['angles'](Tc) if Tc >= 0 else (np.zeros(C['N']), -1)
        if Tc > C['T_END']:
            a, k = C['angles'](C['T_END'] - 1e-4); a[-1] = math.pi / 2
            for i in range(C['N'] - 2, -1, -1): pass
        # camera: frame the domino that is falling plus the next two
        kk = max(k, 0); tgt = min(kk + 2, C['N'] - 1)
        s_t = 300.0 / C['h'][tgt]
        cx_t = 0.5 * (C['piv'][max(kk - 1, 0)] - C['th'][max(kk - 1, 0)] + C['piv'][tgt] + C['h'][tgt] * 0.9)
        if Tc > C['T_END']:
            s_t = 300.0 / C['h'][-1]; cx_t = C['piv'][-1] + C['h'][-1] * 0.25
        if tau < DT * 1.5 or cam['s'] is None:
            cam['s'] = 300.0 / C['h'][2]; cam['cx'] = C['piv'][1]
        cam['s'] *= (s_t / cam['s']) ** 0.035
        cam['cx'] += (cx_t - cam['cx']) * 0.035
        s = cam['s']; cx = cam['cx']

        def P(p): return (640 + (p[0] - cx) * s, GY - p[1] * s)
        # marble rolling in
        if tau < T0 + 1:
            mr = 0.18 * C['h'][0]
            xm = C['piv'][0] - C['th'][0] - mr - max(0.0, (T0 - tau)) * 0.6 * C['h'][0]
            if tau > T0: xm = C['piv'][0] - C['th'][0] - mr - (tau - T0) * 0.1 * C['h'][0]
            X, Y = P((xm, mr)); ball(ctx, X, Y, max(mr * s, 2), rgb('#9fb8d8'))
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for i in range(C['N']):
            p0 = np.array([C['piv'][i], 0.0]); u = C['uv'](a[i]); w = C['wv'](a[i])
            hh, tt = C['h'][i], C['th'][i]
            pts = [p0, p0 + hh * u, p0 + hh * u - tt * w, p0 - tt * w]
            sp = [P(q) for q in pts]
            if max(q[0] for q in sp) < -50 or min(q[0] for q in sp) > W + 50: continue
            # shadow on table
            ctx.set_source_rgba(0, 0, 0, 0.25)
            ctx.move_to(sp[0][0] + 4, GY + 2); ctx.line_to(sp[3][0] - 4, GY + 2)
            ctx.line_to(sp[3][0] - 4 + 0.25 * hh * s, GY + 7); ctx.line_to(sp[0][0] + 4 + 0.25 * hh * s, GY + 7)
            ctx.close_path(); ctx.fill()
            ctx.move_to(*sp[0])
            for q in sp[1:]: ctx.line_to(*q)
            ctx.close_path()
            ctx.set_source_rgb(*face); ctx.fill_preserve()
            ctx.set_source_rgba(*[c * 0.6 for c in face], 1); ctx.set_line_width(max(1.5, min(4, tt * s * 0.08))); ctx.stroke()
            # pips: divider line + 2 dots on the visible side face
            mid = p0 + 0.5 * hh * u - 0.5 * tt * w
            dl = P(mid - 0.3 * tt * w); dr = P(mid + 0.3 * tt * w)
            ctx.set_source_rgba(*pip, 0.6); ctx.set_line_width(max(1, tt * s * 0.06))
            ctx.move_to(*dl); ctx.line_to(*dr); ctx.stroke()
            for f in (0.25, 0.75):
                q = P(p0 + f * hh * u - 0.5 * tt * w)
                ctx.arc(q[0], q[1], max(1.0, tt * s * 0.12), 0, TAU); ctx.fill()
            # events: domino starts to fall
            if Tc >= C['start'][i] and (ri, i) not in fired:
                fired.add((ri, i))
                ev.append(('n', t, max(0, 9 - (i * 10) // C['N']), 0.5 + 0.4 * i / C['N']))
        if Tc > C['T_END'] and (ri, 'end') not in fired:
            fired.add((ri, 'end')); ev.append(('c', t, 0, 0.7))
        # round fades
        fa = min(ss(tau / 2.5), ss((RD - tau) / 2.5))
        if fa < 1:
            ctx.set_source_rgba(*bg_t, 1 - fa); ctx.paint()
    return draw


# ------------------------------------------------------------------ II. Galileo's ringing ramp
def s_galileo(ev):
    A = np.array([150.0, 220.0]); B = np.array([1150.0, 520.0])
    D = B - A; Lr = float(np.hypot(*D)); U = D / Lr; Nn = np.array([U[1], -U[0]])   # normal (up-left)
    NB = 7; DTB = 2.3; BR = 15
    RND = 26.0; NR = int(DUR // RND)
    smax = Lr * 0.93
    acc = 2 * smax / (NB * DTB) ** 2
    cols = [rgb('#e8b64c'), rgb('#9ec7e6'), rgb('#e88a6a'), rgb('#b7e08a'), rgb('#d7a8f0'), rgb('#f0d89a'),
            rgb('#8fe0d0'), rgb('#f0a0b8'), rgb('#c0c8ff')]

    def bell_pos(mode):
        if mode == 0:   # odd-number spacing: equal time between rings
            return [smax * (n / NB) ** 2 for n in range(1, NB + 1)]
        return [smax * n / NB for n in range(1, NB + 1)]
    swing = [0.0] * NB; swv = [0.0] * NB; last_s = [0.0]
    rung = set()

    def draw(ctx, t):
        lamp_bg(ctx, rgb('#0b1410'), rgb('#132019'), rgb('#ffc77a'), gx=500, gy=-140, gr=950, ga=0.16)
        ri = min(int(t / RND), NR - 1); tau = t - ri * RND
        mode = ri % 2
        prev = bell_pos((ri - 1) % 2) if ri > 0 else bell_pos(0)
        cur = bell_pos(mode)
        mv = ss((tau - 0.5) / 3.5)
        bp = [p + (c - p) * mv for p, c in zip(prev, cur)]
        # ramp (wooden beam with groove)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        off = -Nn * 0.0
        ctx.set_source_rgb(*rgb('#5a3d24')); ctx.set_line_width(26)
        p1 = A - Nn * 13; p2 = B - Nn * 13
        ctx.move_to(*p1); ctx.line_to(*p2); ctx.stroke()
        ctx.set_source_rgb(*rgb('#8a6038')); ctx.set_line_width(5)
        ctx.move_to(*(A - Nn * 1)); ctx.line_to(*(B - Nn * 1)); ctx.stroke()
        # legs
        ctx.set_source_rgb(*rgb('#3f2a18')); ctx.set_line_width(12)
        for q in (A + U * 30, B - U * 30):
            ctx.move_to(q[0], q[1] + 20); ctx.line_to(q[0], 650); ctx.stroke()
        ctx.set_source_rgba(*rgb('#1c2a22'), 1); ctx.rectangle(0, 650, W, 70); ctx.fill()
        # ball kinematics
        tb = tau - 5.0
        sb = 0.5 * acc * tb * tb if tb > 0 else 0.0
        sb = min(sb, Lr - 10)
        # bells: hanging above the rail on little gallows
        for n in range(NB):
            key = (ri, n)
            if tb > 0 and sb >= bp[n] and key not in rung and mv >= 1:
                rung.add(key); swv[n] += 2.2
                ev.append(('n', t, n + (0 if mode == 0 else 1), 0.8))
            swv[n] += (-14 * swing[n] - 1.4 * swv[n]) * DT; swing[n] += swv[n] * DT
            base = A + U * bp[n]
            top = base + np.array([0, -78.0])
            ctx.set_source_rgba(*rgb('#c8a46a'), 0.5); ctx.set_line_width(3)
            ctx.move_to(*(base - Nn * 0)); ctx.line_to(base[0], top[1]); ctx.stroke()
            ang = swing[n] * 0.35
            bx = top[0] + 34 * math.sin(ang); by = top[1] + 34 * math.cos(ang)
            ctx.move_to(*top); ctx.line_to(bx, by); ctx.stroke()
            ctx.save(); ctx.translate(bx, by); ctx.rotate(-ang)
            g = cairo.LinearGradient(-BR, 0, BR, 0)
            g.add_color_stop_rgb(0, *rgb('#7a5a22')); g.add_color_stop_rgb(0.45, *rgb('#f0cd78')); g.add_color_stop_rgb(1, *rgb('#8a6626'))
            ctx.set_source(g)
            ctx.move_to(-5, 0); ctx.curve_to(-BR, 4, -BR, 18, -BR - 3, 24); ctx.line_to(BR + 3, 24)
            ctx.curve_to(BR, 18, BR, 4, 5, 0); ctx.close_path(); ctx.fill()
            ctx.restore()
            # ring halo when struck
            amp = min(1.0, abs(swv[n]) * 0.25 + abs(swing[n]) * 0.6)
            if amp > 0.02:
                ctx.set_source_rgba(*rgb('#ffe2a0'), 0.18 * amp); ctx.arc(bx, by + 12, 30, 0, TAU); ctx.fill()
        # ball
        c = cols[ri % len(cols)]
        fa = min(ss((tau - 1.0) / 2), 1.0)
        if tb > (NB * DTB) + 2.5 and mode == 0 or tb > 16.5 + 2.5 and mode == 1:
            pass
        r = 14
        pc = A + U * (sb + 14) + Nn * (r + 1)
        if sb >= Lr - 11:
            # rolls off into a little cup at the end
            pc = B + U * 0 + Nn * (r + 1)
            fa *= ss((RND - 1.5 - tau) / 2)
        if fa > 0:
            ball(ctx, pc[0], pc[1], r, c, fa)
            rot = (sb / r)
            ctx.set_source_rgba(1, 1, 1, 0.35 * fa); ctx.set_line_width(3)
            ctx.arc(pc[0], pc[1], r * 0.6, rot, rot + 1.2); ctx.stroke()
        # cup
        ctx.set_source_rgb(*rgb('#6b4a2c'))
        ctx.rectangle(B[0] + 8, B[1] - 24, 46, 40); ctx.fill()
        ctx.set_source_rgb(*rgb('#2a1c10')); ctx.rectangle(B[0] + 13, B[1] - 20, 36, 8); ctx.fill()
        fr = min(ss(tau / 1.5), ss((RND - tau) / 1.2)) if False else 1.0
    return draw


# ------------------------------------------------------------------ III. pi clacks
def clack_sim(ratio, w1, w2, x1, x2, V, wall):
    m1, m2 = 1.0, float(ratio); t = 0.0; v1 = 0.0; v2 = -V
    st = [(t, x1, v1, x2, v2)]
    while True:
        dts = []
        if v1 > v2: dts.append(((x2 - (x1 + w1)) / (v1 - v2), 'b'))
        if v1 < 0: dts.append(((x1 - wall) / (-v1), 'w'))
        if not dts: break
        dt, kind = min(dts); dt = max(dt, 0.0)
        t += dt; x1 += v1 * dt; x2 += v2 * dt
        if kind == 'b':
            u1 = ((m1 - m2) * v1 + 2 * m2 * v2) / (m1 + m2); u2 = ((m2 - m1) * v2 + 2 * m1 * v1) / (m1 + m2)
            v1, v2 = u1, u2; x1 = min(x1, x2 - w1)
        else:
            v1 = -v1; x1 = wall
        st.append((t, x1, v1, x2, v2))
    return np.array(st)


def s_clacks(ev):
    WALL = 150.0; GY = 560
    spec = [  # ratio, small w, big w, V, colours
        (1, 70, 70, 60, rgb('#8ab4ff'), rgb('#8ab4ff')),
        (100, 60, 120, 48, rgb('#9fe0c8'), rgb('#e8a87c')),
        (10000, 55, 170, 36, rgb('#f2d48a'), rgb('#7c9ce8')),
        (1000000, 50, 220, 26, rgb('#e8a0c8'), rgb('#6fd0c0')),
    ]
    sims = []
    for r, w1, w2, V, c1, c2 in spec:
        x1 = 420.0; x2 = 700.0
        sims.append((clack_sim(r, w1, w2, x1, x2, V, WALL), w1, w2, c1, c2, len(str(r)) - 1))
    # round lengths proportional to time until big block leaves frame
    lens = []
    for st, w1, w2, *_ in sims:
        tl, x1, v1, x2, v2 = st[-1]
        tout = tl + max(0.0, (W + 40 - x2) / max(v2, 1e-6))
        lens.append(min(tout + 2, 80))
    k = DUR / sum(lens); lens = [l * k for l in lens]
    t0s = np.concatenate([[0], np.cumsum(lens)])
    seen = {}

    def pos(st, tt):
        i = int(np.searchsorted(st[:, 0], tt, side='right')) - 1; i = max(0, min(i, len(st) - 1))
        s = st[i]; d = tt - s[0]
        return s[1] + s[2] * d, s[3] + s[4] * d, i

    def draw(ctx, t):
        lamp_bg(ctx, rgb('#0b0f1a'), rgb('#131a2a'), rgb('#ffcf8a'), gx=350, gy=-100, gr=900, ga=0.15)
        table(ctx, GY, rgb('#2a2f45'), rgb('#9aa8d8'))
        ri = int(np.searchsorted(t0s, t, side='right')) - 1; ri = min(ri, len(sims) - 1)
        tau = t - t0s[ri]; D = lens[ri]
        st, w1, w2, c1, c2, nd = sims[ri]
        tt = max(0.0, tau - 3.0)
        x1, x2, i = pos(st, tt)
        n_prev = seen.get(ri, 0)
        if i > n_prev:
            for j in range(n_prev + 1, i + 1):
                ev.append(('n', t, (j * 3) % 10 if nd else j % 10, 0.6))
            seen[ri] = i
        # wall
        g = cairo.LinearGradient(WALL - 40, 0, WALL, 0)
        g.add_color_stop_rgb(0, *rgb('#1d2236')); g.add_color_stop_rgb(1, *rgb('#3a4366'))
        ctx.set_source(g); ctx.rectangle(WALL - 40, 140, 40, GY - 140); ctx.fill()
        # blocks
        for x, w, c in ((x1, w1, c1), (x2, w2, c2)):
            if x > W + 10: continue
            g = cairo.LinearGradient(0, GY - w, 0, GY)
            g.add_color_stop_rgb(0, *[min(1, v * 1.15) for v in c]); g.add_color_stop_rgb(1, *[v * 0.7 for v in c])
            ctx.set_source(g); ctx.rectangle(x, GY - w, w, w); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.18); ctx.set_line_width(3)
            ctx.rectangle(x + 1.5, GY - w + 1.5, w - 3, w - 3); ctx.stroke()
            ctx.set_source_rgba(0, 0, 0, 0.22); ctx.rectangle(x + 4, GY + 2, w, 6); ctx.fill()
        # discreet tally of clacks as small dots (rows of 10), no numbers
        dots = min(i, 400)
        for j in range(dots):
            cx = 210 + (j % 50) * 17; cy = 640 + (j // 50) * 9
            if cy > 708: break
            ctx.set_source_rgba(*c1, 0.35); ctx.arc(cx, cy, 3, 0, TAU); ctx.fill()
        fa = min(ss(tau / 2.0), ss((D - tau) / 2.0))
        if fa < 1:
            ctx.set_source_rgba(*rgb('#0b0f1a'), 1 - fa); ctx.paint()
    return draw


# ------------------------------------------------------------------ IV. Newton's cradle
def s_cradle(ev):
    NBall = 5; R = 36; Lp = 300; PY = 150; CX = 640
    px = [CX + (i - 2) * 2 * R for i in range(NBall)]
    T = 2.6; A0 = 0.62
    seq = [1, 2, 1, 3, 2, 1]
    SEG = DUR / len(seq)
    bg = rgb('#1a0b10')
    st = {'last': None}

    def draw(ctx, t):
        lamp_bg(ctx, rgb('#160a0e'), rgb('#24111a'), rgb('#ffd29a'), gx=640, gy=-60, gr=820, ga=0.2)
        table(ctx, 610, rgb('#3a1c26'), rgb('#d8a0b0'))
        si = min(int(t / SEG), len(seq) - 1); tau = t - si * SEG; k = seq[si]
        LIFT = 3.5
        th = [0.0] * NBall
        if tau < LIFT:
            a = -A0 * ss((tau - 0.6) / (LIFT - 0.6))
            for i in range(k): th[i] = a
        else:
            q = tau - LIFT
            amp = A0 * math.exp(-q / 26) * ss((SEG - 1.0 - tau) / 5.0)
            ph = TAU * q / T
            v = -amp * math.cos(ph)
            if v < 0:
                for i in range(k): th[i] = v
            else:
                for i in range(NBall - k, NBall): th[i] = v
            n = int((ph + math.pi / 2) // math.pi)
            if st['last'] != (si, n) and n >= 1 and amp > 0.03:
                st['last'] = (si, n)
                ev.append(('n', t, (2 + k + (n % 2) * 2) % 10, min(1.0, 0.4 + amp)))
        # frame
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        fx0, fx1 = CX - 300, CX + 300
        ctx.set_source_rgb(*rgb('#b9a3a8')); ctx.set_line_width(9)
        ctx.move_to(fx0, 610); ctx.line_to(fx0, PY); ctx.line_to(fx1, PY); ctx.line_to(fx1, 610); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, 0.25); ctx.set_line_width(3)
        ctx.move_to(fx0 - 2, 600); ctx.line_to(fx0 - 2, PY - 2); ctx.line_to(fx1 - 2, PY - 2); ctx.stroke()
        for i in range(NBall):
            bx = px[i] + Lp * math.sin(th[i]); by = PY + Lp * math.cos(th[i])
            ctx.set_source_rgba(0.85, 0.8, 0.82, 0.55); ctx.set_line_width(3)
            ctx.move_to(px[i] - 14, PY); ctx.line_to(bx, by); ctx.line_to(px[i] + 14, PY); ctx.stroke()
            # reflection on the table
            ry = 610 + (610 - by) * 0.18 + 40
            ctx.set_source_rgba(0.75, 0.75, 0.85, 0.06); ctx.arc(bx, 652, R * 0.9, 0, TAU); ctx.fill()
            ball(ctx, bx, by, R, rgb('#a9b4c8'))
            ctx.set_source_rgba(1, 1, 1, 0.5); ctx.arc(bx - R * 0.35, by - R * 0.4, R * 0.16, 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------------ V. brachistochrone & tautochrone
def _track(pts):
    d = np.hypot(*np.diff(pts, axis=0).T); s = np.concatenate([[0], np.cumsum(d)])
    Ls = s[-1]; slope = np.gradient(pts[:, 1], s)
    G = 9.81; ss_, v, t, dt = 1e-9, 0.0, 0.0, 2e-4
    ts, sl = [0.0], [0.0]
    while ss_ < Ls:
        a = G * np.interp(ss_, s, slope); v += a * dt
        y = np.interp(min(ss_, Ls), s, pts[:, 1])
        if t > 0.005: v = math.sqrt(max(2 * G * y, 1e-9))
        ss_ += v * dt; t += dt; ts.append(t); sl.append(min(ss_, Ls))
    return dict(p=pts, s=s, L=Ls, ts=np.array(ts), sl=np.array(sl), T=t)


def s_brachi(ev):
    BX, BY = math.pi, 2.0; n = 1500
    u = np.linspace(0, 1, n)
    straight = np.column_stack([BX * u, BY * u])
    th = np.linspace(0, math.pi, n); cyc = np.column_stack([th - np.sin(th), 1 - np.cos(th)])
    c = (BX ** 2 + BY ** 2) / (2 * BX)
    ph = np.linspace(math.pi, math.atan2(BY, BX - c), n); circ = np.column_stack([c + c * np.cos(ph), c * np.sin(ph)])
    para = np.column_stack([BX * u, BY * (1 - (1 - u) ** 2.6)])
    tracks = [_track(p) for p in (straight, para, circ, cyc)]
    STR = 7.0
    S = 220; OX = (W - BX * S) / 2; OY = 150
    cols = [rgb('#7fa8e8'), rgb('#e8c27f'), rgb('#c79ae8'), rgb('#8fe0a8')]
    # tautochrone bowl
    r = 1.0; S2 = 150; OX2 = (W - TAU * r * S2) / 2; OY2 = 230
    tb = np.linspace(0, TAU, 600); bowl = np.column_stack([r * (tb - np.sin(tb)), r * (1 - np.cos(tb))])
    plan = [('R', 22), ('T', 42), ('R', 22), ('T', 42), ('R', 22), ('T', 43), ('R', 22)]
    k = DUR / sum(d for _, d in plan); plan = [(m, d * k) for m, d in plan]
    t0s = np.concatenate([[0], np.cumsum([d for _, d in plan])])
    fired = set()

    def P(x, y): return OX + x * S, OY + y * S

    def draw(ctx, t):
        lamp_bg(ctx, rgb('#090d1a'), rgb('#10182b'), rgb('#f2b07a'), gx=900, gy=-120, gr=900, ga=0.15)
        ri = int(np.searchsorted(t0s, t, side='right')) - 1; ri = min(ri, len(plan) - 1)
        mode, D = plan[ri]; tau = t - t0s[ri]
        fa = min(ss(tau / 2.5), ss((D - tau) / 2.5))
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        rot = ri // 2
        if mode == 'R':
            tt = max(0.0, (tau - 4.0) / STR)
            for j, tr in enumerate(tracks):
                cj = cols[(j + rot) % 4]
                ctx.set_source_rgba(*cj, 0.45 * fa); ctx.set_line_width(5)
                pts = tr['p'][::10]
                ctx.move_to(*P(*pts[0]))
                for q in pts[1:]: ctx.line_to(*P(*q))
                ctx.line_to(*P(*tr['p'][-1])); ctx.stroke()
                s = np.interp(tt, tr['ts'], tr['sl']) if tt < tr['T'] else tr['L']
                x = np.interp(s, tr['s'], tr['p'][:, 0]); y = np.interp(s, tr['s'], tr['p'][:, 1])
                X, Y = P(x, y)
                ball(ctx, X, Y - 2, 14, cj, fa)
                if tt >= tr['T'] and (ri, j) not in fired:
                    fired.add((ri, j)); ev.append(('n', t, 7 - 2 * len([f for f in fired if f[0] == ri]) + 2, 0.75))
            # start / finish pegs
            for (x, y) in ((0, 0), (BX, BY)):
                X, Y = P(x, y); ctx.set_source_rgba(1, 0.9, 0.75, 0.6 * fa); ctx.arc(X, Y, 6, 0, TAU); ctx.fill()
        else:
            ctx.set_source_rgba(*cols[(3 + rot) % 4], 0.5 * fa); ctx.set_line_width(6)
            ctx.move_to(OX2 + bowl[0, 0] * S2, OY2 + bowl[0, 1] * S2)
            for q in bowl[1:]: ctx.line_to(OX2 + q[0] * S2, OY2 + q[1] * S2)
            ctx.stroke()
            tt = max(0.0, (tau - 4.0) / STR)
            w = math.sqrt(9.81 / (4 * r))
            starts = [0.35, 0.9, 1.6, 2.4] if rot % 2 == 0 else [0.5, 1.25, 2.05]
            for j, t0 in enumerate(starts):
                side = 1 if j % 2 == 0 else -1
                u0 = 4 * r * math.cos(t0 / 2)
                uu = u0 * math.cos(w * tt)
                thb = 2 * math.acos(max(-1, min(1, uu / (4 * r))))
                if side < 0: thb = TAU - thb
                x = r * (thb - math.sin(thb)); y = r * (1 - math.cos(thb))
                # put ball on the inner side of the curve
                X = OX2 + x * S2; Y = OY2 + y * S2 - 13
                ball(ctx, X, Y, 13, cols[(j + rot) % 4], fa)
            m = int((w * tt) / math.pi + 0.5)
            if tau > 4.5 and m >= 1 and (ri, 'm', m) not in fired and w * tt >= (m - 0.5) * math.pi:
                fired.add((ri, 'm', m)); ev.append(('c', t, 2, 0.6))
    return draw


# ------------------------------------------------------------------ VI. gravity funnel
def s_funnel(ev):
    CX, CY, RF = 640, 360, 330
    GM = 2.6e6; GAM = 0.024
    cols = [rgb('#f0c27a'), rgb('#8fd0f0'), rgb('#e890b0'), rgb('#a8e89a'), rgb('#c0a0f0'), rgb('#f0a080'),
            rgb('#90e8d8'), rgb('#f0e0a0')]
    rng = np.random.default_rng(31)
    marbles = []; spawn = [3.0]; cnt = [0]
    trail = L.new_layer(rgb('#0c0816')) if hasattr(L, 'new_layer') else None

    def add(t):
        a = rng.uniform(0, TAU); r0 = RF - 20
        v = math.sqrt(GM / r0) * rng.uniform(0.82, 0.95)
        d = 1 if cnt[0] % 3 else -1
        marbles.append(dict(x=CX + r0 * math.cos(a), y=CY + r0 * math.sin(a), vx=-d * v * math.sin(a), vy=d * v * math.cos(a),
                            c=cols[cnt[0] % len(cols)], ang=a, rev=0, born=t, path=[]))
        cnt[0] += 1

    def draw(ctx, t):
        ctx.set_source_rgb(*rgb('#0c0816')); ctx.paint()
        # funnel surface: rings closer together toward the centre
        rg = cairo.RadialGradient(CX, CY, 10, CX, CY, RF + 30)
        rg.add_color_stop_rgb(0, *rgb('#020104')); rg.add_color_stop_rgb(0.25, *rgb('#1c1430'))
        rg.add_color_stop_rgb(0.85, *rgb('#3a2c5c')); rg.add_color_stop_rgb(1, *rgb('#0c0816'))
        ctx.set_source(rg); ctx.arc(CX, CY, RF + 30, 0, TAU); ctx.fill()
        ctx.set_line_width(3)
        for j in range(1, 14):
            rr = 18 + (RF - 18) * (j / 13) ** 1.6
            ctx.set_source_rgba(0.75, 0.65, 1, 0.05 + 0.04 * (j / 13)); ctx.arc(CX, CY, rr, 0, TAU); ctx.stroke()
        ctx.set_source_rgba(*rgb('#d8b878'), 0.5); ctx.set_line_width(6); ctx.arc(CX, CY, RF + 28, 0, TAU); ctx.stroke()
        if t >= spawn[0] and t < DUR - 40:
            add(t); spawn[0] = t + rng.uniform(9, 14)
        sub = 12; h = DT / sub
        for m in list(marbles):
            for _ in range(sub):
                dx = m['x'] - CX; dy = m['y'] - CY; r2 = dx * dx + dy * dy; r = math.sqrt(r2)
                a = -GM / (r2 * r)
                m['vx'] += (a * dx - GAM * m['vx']) * h; m['vy'] += (a * dy - GAM * m['vy']) * h
                m['x'] += m['vx'] * h; m['y'] += m['vy'] * h
            dx = m['x'] - CX; dy = m['y'] - CY; r = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            da = (ang - m['ang'] + math.pi) % TAU - math.pi
            m['ang'] = ang; m['rev'] += da
            if abs(m['rev']) >= TAU:
                m['rev'] -= math.copysign(TAU, m['rev'])
                ev.append(('n', t, min(9, int(9 * (1 - (r - 25) / RF))), 0.45))
            m['path'].append((m['x'], m['y']))
            if len(m['path']) > 70: m['path'].pop(0)
            if r < 26:
                marbles.remove(m); ev.append(('c', t, cnt[0] % 5, 0.6)); continue
            # trail
            pth = m['path']
            for j in range(1, len(pth), 2):
                ctx.set_source_rgba(*m['c'], 0.10 * j / len(pth)); ctx.set_line_width(5)
                ctx.move_to(*pth[j - 1]); ctx.line_to(*pth[min(j + 1, len(pth) - 1)]); ctx.stroke()
            sz = 6 + 8 * min(1, (r - 20) / RF) ** 0.6
            ctx.set_source_rgba(0, 0, 0, 0.35); ctx.arc(m['x'] + 3, m['y'] + 4, sz, 0, TAU); ctx.fill()
            ball(ctx, m['x'], m['y'], sz, m['c'])
        # dark throat
        ctx.set_source_rgb(0.01, 0.0, 0.02); ctx.arc(CX, CY, 22, 0, TAU); ctx.fill()
    return draw


# ------------------------------------------------------------------ VII. wave machine
def s_wavemachine(ev):
    N = 54; X0, X1 = 110, 1170; CY = 370; LR = 170; EL = 0.42
    xs = np.linspace(X0, X1, N)
    phi = np.zeros(N); vel = np.zeros(N)
    C2 = 90.0; GAM = 0.10
    st = {'arr': -1.0, 'pk': set()}
    c_up, c_dn = rgb('#7fe0d0'), rgb('#f0b07a')

    def drive(t):
        if t < 72:                                    # single pulses, fixed far end
            q = (t - 3) % 12
            return 0.9 * math.sin(math.pi * q / 2.4) ** 2 if q < 2.4 else 0.0, 'fixed', int((t - 3) // 12)
        if t < 144:                                   # single pulses, free far end
            q = (t - 72) % 12
            return 0.9 * math.sin(math.pi * q / 2.4) ** 2 if q < 2.4 else 0.0, 'free', 100 + int((t - 72) // 12)
        amp = 0.32 * ss((t - 146) / 12) * ss((DUR - 8 - t) / 12)   # slow standing wave
        return amp * math.sin(TAU * t / 8.4), 'fixed', -1

    def draw(ctx, t):
        lamp_bg(ctx, rgb('#08141a'), rgb('#0e1f26'), rgb('#ffd0a0'), gx=640, gy=-140, gr=900, ga=0.14)
        d, end, pid = drive(t)
        if pid >= 0 and d > 0.05 and pid not in st['pk']:
            st['pk'].add(pid); ev.append(('n', t, 1 if end == 'fixed' else 3, 0.6))
        sub = 14; h = DT / sub
        for _ in range(sub):
            phi[0] = d
            if end == 'fixed': phi[-1] = 0.0
            else: phi[-1] = phi[-2]
            acc = np.zeros(N)
            acc[1:-1] = C2 * (phi[2:] - 2 * phi[1:-1] + phi[:-2]) - GAM * vel[1:-1]
            vel[:] += acc * h; phi[1:-1] += vel[1:-1] * h
        # arrival at far end -> note
        if abs(phi[-3]) > 0.35 and t - st['arr'] > 4:
            st['arr'] = t; ev.append(('n', t, 6 if phi[-3] > 0 else 8, 0.55))
        # spine
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(0.8, 0.85, 0.9, 0.45); ctx.set_line_width(6)
        ctx.move_to(X0 - 30, CY); ctx.line_to(X1 + 30, CY); ctx.stroke()
        for xx in (X0 - 30, X1 + 30):
            ctx.set_source_rgb(*rgb('#3a4a52')); ctx.rectangle(xx - 10, CY - 6, 20, 330 - (CY - 360)); ctx.fill()
        Y = LR * np.sin(phi); Z = LR * np.cos(phi)
        sy = -(Y * math.cos(EL)) + Z * math.sin(EL) * 0.9
        sx = Z * 0.12
        # ribbons through rod ends
        for sgn, c in ((1, c_up), (-1, c_dn)):
            ctx.set_source_rgba(*c, 0.16); ctx.set_line_width(4)
            ctx.move_to(xs[0] + sgn * sx[0], CY - sgn * sy[0])
            for i in range(1, N): ctx.line_to(xs[i] + sgn * sx[i], CY - sgn * sy[i])
            ctx.stroke()
        order = np.argsort(-np.abs(Z))
        for i in range(N):
            ex1 = xs[i] + sx[i]; ey1 = CY - sy[i]; ex2 = xs[i] - sx[i]; ey2 = CY + sy[i]
            ctx.set_source_rgba(0.85, 0.88, 0.92, 0.55); ctx.set_line_width(3)
            ctx.move_to(ex1, ey1); ctx.line_to(ex2, ey2); ctx.stroke()
            dz = Z[i] / LR      # >0 means end 1 towards viewer
            ball(ctx, ex1, ey1, 7 + 2.5 * dz, c_up, 0.7 + 0.3 * dz)
            ball(ctx, ex2, ey2, 7 - 2.5 * dz, c_dn, 0.7 - 0.3 * dz)
        ctx.set_source_rgba(0.9, 0.92, 0.95, 0.6)
        for i in range(N):
            ctx.arc(xs[i], CY, 3.5, 0, TAU); ctx.fill()
    return draw


L.SCENES = [
    (s_dominoes, "Dominoes That Grow 1.3× Each"),
    (s_galileo, "Galileo's Ringing Ramp"),
    (s_clacks, "The Clacks That Count π"),
    (s_cradle, "Newton's Cradle by Lamplight"),
    (s_brachi, "The Fastest Slope · Brachistochrone"),
    (s_funnel, "Marbles in a Gravity Funnel"),
    (s_wavemachine, "The Wave Machine"),
]
L.TITLE = ("25 Minutes of Desk Toy Physics", "for sleep  ·  study  ·  relaxation")
L.ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]

if __name__ == '__main__':
    idx = int(sys.argv[1])
    if len(sys.argv) > 2:
        L.run(idx, [float(x) for x in sys.argv[2].split(',')])
    else:
        L.run(idx)

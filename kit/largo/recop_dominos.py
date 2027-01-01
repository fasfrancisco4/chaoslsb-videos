"""Horizontal 'How many dominoes to reach ...?' journeys for the Friday best-of (1280x720, 30 fps).
Each segment = 1-2 rounds. Every domino is Q x bigger than the last; continuous log zoom follows the chain,
guess-the-number countdown before the chain starts, milestones on the way, zoom-out reveal at the end.
Usage: python3 recop_dominos.py <segment_slug> OUTDIR [--stills]
Segments are defined in SEGS at the bottom (mars, jupiter, saturn, helio, star, blackhole, galaxy, h50, h330, mountain)."""
import sys, os, math, numpy as np, cairo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'domino'))
from hv_h import *

TAU = 2 * math.pi
GY = 560
LY = 9.4607e15; AU = 1.496e11; RE = 6.371e6


def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def lerpc(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))


def piece(xs, ys, x): return float(np.interp(x, xs, ys))


def fmt(m):
    if m < 0.01: return f'{m * 1000:.1f} mm'.replace('.0 mm', ' mm')
    if m < 1: return f'{m * 100:.1f} cm'.replace('.0 cm', ' cm')
    if m < 1000: return f'{m:.1f} m' if m < 10 else f'{m:,.0f} m'
    if m < 1e6: return f'{m / 1000:.1f} km' if m < 1e4 else f'{m / 1000:,.0f} km'
    if m < 1e9: return f'{m / 1e3:,.0f} km'
    if m < 1e12: return f'{m / 1e9:.1f} million km' if m < 1e10 else f'{m / 1e9:,.0f} million km'
    if m < 0.1 * LY: return f'{m / 1e12:.1f} billion km' if m < 1e13 else f'{m / 1e12:,.0f} billion km'
    ly = m / LY
    return f'{ly:.2f} light-years' if ly < 10 else f'{ly:,.0f} light-years'


# ----------------------------------------------------------------------------------------------- themes
LS = [-3.0, -1.0, 0.6, 2.6, 4.2, 5.6, 9.0, 13.0, 22.0]
THEMES = {
    'dusk': dict(top=['#1e1614', '#1e1a2a', '#16234e', '#0f1a44', '#080d26', '#03040c', '#03040c', '#04030e', '#05030f'],
                 bot=['#3d2a20', '#3a2c3c', '#b77060', '#4b5a9a', '#1a2050', '#070916', '#070916', '#0a0618', '#0d0820'],
                 gnd=['#5b3c26', '#4a3324', '#1f2b25', '#1b2a2c', '#1f3a5a', '#2d5f8c', '#2d5f8c', '#2d5f8c', '#2d5f8c'], lamp='#ffb978'),
    'teal': dict(top=['#0f1c1e', '#102328', '#0f3a48', '#0b2b3c', '#061a28', '#020a10', '#02070c', '#030812', '#040a16'],
                 bot=['#24403e', '#27484a', '#5fa0a0', '#2f6e7e', '#123648', '#04121a', '#041018', '#061226', '#08142c'],
                 gnd=['#2f4a44', '#2a423e', '#25402f', '#24433a', '#1f4a5a', '#2d6f8c', '#2d6f8c', '#2d6f8c', '#2d6f8c'], lamp='#aef0e0'),
    'plum': dict(top=['#1c1020', '#22122a', '#2c1846', '#1c1440', '#0e0a28', '#05030f', '#05030f', '#07030f', '#0a0412'],
                 bot=['#3e2440', '#452a4c', '#b0608a', '#5a4aa0', '#201a52', '#0a0718', '#0a0718', '#120820', '#1a0a26'],
                 gnd=['#4a2e44', '#44293e', '#2e2436', '#2a2a44', '#2a3a6a', '#3a5a9a', '#3a5a9a', '#3a5a9a', '#3a5a9a'], lamp='#ffb0d0'),
    'amber': dict(top=['#201608', '#241a0c', '#3a2a18', '#2a1c14', '#120c10', '#050408', '#050408', '#080408', '#0c0608'],
                  bot=['#4a3418', '#4c381e', '#d08a40', '#8a5a40', '#2a1a24', '#0a0810', '#0a0810', '#140a10', '#1c0c10'],
                  gnd=['#6a4a24', '#5c4020', '#3a3020', '#3a3424', '#3a3a4a', '#4a5a7a', '#4a5a7a', '#4a5a7a', '#4a5a7a'], lamp='#ffd27a'),
    'ice': dict(top=['#121822', '#141c2a', '#1c3050', '#142848', '#0a1630', '#030712', '#030712', '#040816', '#050a1a'],
                bot=['#2a3444', '#2e3a4c', '#8ab0d0', '#4a70a8', '#1a2a5a', '#070c1a', '#070c1a', '#0a1024', '#0c142c'],
                gnd=['#3a4656', '#36404e', '#2c3a44', '#2a3a4c', '#2a4a6a', '#3a6a9a', '#3a6a9a', '#3a6a9a', '#3a6a9a'], lamp='#cfe6ff'),
}
for th in THEMES.values():
    for k in ('top', 'bot', 'gnd'): th[k] = [rgb(x) for x in th[k]]

MATS = {  # face gradient start -> end along the chain, edge, pips
    'ivory': ([rgb('#f4ecdc'), rgb('#f2d2a8'), rgb('#f0b8a0')], rgb('#1c1820')),
    'obsidian': ([rgb('#2a2a34'), rgb('#343046'), rgb('#3a3450')], rgb('#f2e6c8')),
    'jade': ([rgb('#9fe0c8'), rgb('#6cc8b0'), rgb('#4aa8a0')], rgb('#0e2a28')),
    'gold': ([rgb('#ffe3a0'), rgb('#f2c060'), rgb('#e0a040')], rgb('#3a2408')),
    'coral': ([rgb('#ffc0a8'), rgb('#f59a8a'), rgb('#e07a90')], rgb('#2a1018')),
    'glass': ([rgb('#bfe8ff'), rgb('#a8d0ff'), rgb('#c0b8ff')], rgb('#102040')),
    'lilac': ([rgb('#e6d8ff'), rgb('#c8b0f0'), rgb('#a890e0')], rgb('#201438')),
}

rs0 = np.random.default_rng(31)
STARS = [(rs0.uniform(0, W), rs0.uniform(0, H), rs0.uniform(0.15, 0.6), rs0.uniform(1.0, 2.2)) for _ in range(170)]


def soft(c, x, y, r, col, a):
    if r <= 0 or a <= 0: return
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(x, y, r, 0, TAU); c.fill()


# ----------------------------------------------------------------------------------------------- one round
class Round:
    def __init__(s, cfg, t0):
        s.cfg = cfg; s.t0 = t0
        s.h0 = cfg['h0']; s.q = cfg.get('q', 1.5); s.kind = cfg['kind']; s.goal = cfg['goal']
        h = [s.h0]; xs = [0.0]
        while True:
            k = len(h) - 1
            tk = 0.17 * h[k]
            if s.kind == 'height' and h[k] >= s.goal: break
            if s.kind == 'reach':
                px = xs[k] + tk / 2; a = 0.62
                tip = (px + h[k] * math.sin(a), h[k] * math.cos(a))
                if math.hypot(*tip) >= s.goal: break
            xs.append(xs[-1] + 0.62 * h[k]); h.append(h[-1] * s.q)
        s.h = h; s.xs = xs; s.K = K = len(h) - 1; s.N = K + 1
        s.tk = [0.17 * x for x in h]
        s.hit = []
        for k in range(K):
            gap = (xs[k + 1] - s.tk[k + 1] / 2) - (xs[k] + s.tk[k] / 2)
            s.hit.append(math.asin(min(0.99, gap / h[k])))
        s.hit.append(0.895 if s.kind == 'height' else 0.62)
        px = xs[K] + s.tk[K] / 2; a = s.hit[K]
        s.tip = (px + h[K] * math.sin(a) - s.tk[K] * math.cos(a) * 0, h[K] * math.cos(a))
        # timeline
        s.TQ = 4.6; s.TG = 5.4                     # question, guess countdown
        s.TS = t0 + s.TQ + s.TG                    # first domino starts falling
        TC = cfg['chain']; r = cfg.get('accel', 0.45)
        w = [r ** (k / max(K - 1, 1)) for k in range(K)]
        sc = TC / sum(w); d = [x * sc for x in w]
        d.append(max(d[-1] * 2.2, 1.3) if K > 0 else 1.5)
        s.d = d; s.st = [s.TS]
        for x in d: s.st.append(s.st[-1] + x)
        s.TI = s.st[K] + d[K]                     # impact of the last domino
        s.TE = s.TI + cfg.get('outro', 9.5)      # round end
        s.cols = [lerpc_list(MATS[cfg['mat']][0], k / max(K, 1)) for k in range(K + 1)]
        s.pipc = MATS[cfg['mat']][1]
        rg = np.random.default_rng(cfg.get('seed', 1))
        s.pips = [(int(rg.integers(0, 7)), int(rg.integers(0, 7))) for _ in range(K + 1)]
        # guesses
        n = s.N; g = cfg.get('guesses')
        if g is None:
            lo = max(3, int(round(n * 0.55 / 5)) * 5); hi = int(round(n * 1.8 / 5)) * 5 + 5
            g = [lo, n, hi]
            rot = cfg.get('seed', 1) % 3
            g = g[rot:] + g[:rot]
        s.guesses = g
        # end camera boxes
        s.obj_box = target_box(s)
        # milestones that occur
        s.ms = [(m, txt) for m, txt in cfg.get('milestones', []) if s.h0 * 3 < m < h[K] * 0.9]

    def theta(s, k, t):
        u = (t - s.st[k]) / s.d[k]
        if u <= 0: return 0.0
        if u < 1: return s.hit[k] * u * u
        if k == s.K: return s.hit[k]
        return s.hit[k] + (1.22 - s.hit[k]) * ease((t - s.st[k + 1]) / (2.5 * s.d[k]))

    def cidx(s, t):
        if t <= s.st[0]: return 0.0
        k = int(np.searchsorted(s.st, t, side='right')) - 1
        if k >= s.K: return float(s.K)
        return k + (t - s.st[k]) / s.d[k]

    def cam(s, t):
        """returns log scale, world x centre, world y at screen row GY-220"""
        c = min(s.cidx(t), s.K)
        hc = s.h0 * s.q ** c
        ls = math.log(190 / hc)
        i = min(int(c), s.K - 1) if s.K > 0 else 0; f = c - i
        xc = s.xs[i] + (s.xs[min(i + 1, s.K)] - s.xs[i]) * f + 0.4 * hc
        # end: two-stage zoom-out
        x0, x1, y1 = s.obj_box
        ls1 = math.log(min(1060 / (x1 - x0), 430 / y1)); xc1 = 0.5 * (x0 + x1)
        X0 = -0.04 * x1; ls2 = math.log(min(1120 / (x1 - X0), 430 / y1)); xc2 = 0.5 * (X0 + x1)
        u1 = ease((t - s.TI + 0.3) / 2.2); u2 = ease((t - s.TI - 4.2) / 2.6)
        ls = lerp(ls, ls1, u1); xc = lerp(xc, xc1, u1)
        ls = lerp(ls, ls2, u2); xc = lerp(xc, xc2, u2)
        return ls, xc


def lerpc_list(cols, u):
    u = min(max(u, 0), 1) * (len(cols) - 1); i = min(int(u), len(cols) - 2)
    return lerpc(cols[i], cols[i + 1], u - i)


def target_box(s):
    K = s.K; px = s.xs[K] + s.tk[K] / 2
    x0 = px - 0.35 * s.h[K]
    T = s.cfg['target']
    if s.kind == 'height':
        w = target_width(T, s.goal)
        return x0, s.tip[0] + w * 1.08, max(s.goal, s.h[K]) * 1.08
    R = s.cfg['R']
    cx, cy = target_center(s)
    return x0, cx + max(R, 0.05 * s.h[K]) * 1.3, max(s.h[K], cy + R) * 1.1


def target_width(T, goal):
    return {'building': 0.42, 'turbine': 0.35, 'tower': 0.42, 'supertall': 0.16, 'mountain': 1.8, 'star': 1.0, 'blackhole': 1.0}[T] * goal


def target_center(s):
    a = s.hit[s.K]; R = s.cfg['R']
    if s.cfg['target'] == 'helio':   # the boundary is a huge arc; the tip touches it
        return s.tip[0] + R, s.tip[1]
    if s.cfg['target'] == 'galaxy':  # bullseye: the tip lands on the core
        return s.tip
    return s.tip[0] + R * 1.15 * math.sin(a), s.tip[1] + R * 1.15 * math.cos(a)


# ----------------------------------------------------------------------------------------------- drawing
def draw_person(c, X, Y, hp, col, a):
    if hp < 3: return
    c.set_source_rgba(*col, a)
    c.arc(X, Y - hp * 0.91, hp * 0.085, 0, TAU); c.fill()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(max(1.5, hp * 0.11))
    c.move_to(X, Y - hp * 0.80); c.line_to(X, Y - hp * 0.45); c.stroke()
    c.set_line_width(max(1.2, hp * 0.08))
    c.move_to(X, Y - hp * 0.45); c.line_to(X - hp * 0.09, Y); c.move_to(X, Y - hp * 0.45); c.line_to(X + hp * 0.09, Y)
    c.move_to(X, Y - hp * 0.74); c.line_to(X - hp * 0.13, Y - hp * 0.46); c.move_to(X, Y - hp * 0.74); c.line_to(X + hp * 0.13, Y - hp * 0.46)
    c.stroke()


def draw_tree(c, X, Y, hp, col, a):
    if hp < 3: return
    c.set_source_rgba(*col, a)
    c.rectangle(X - hp * 0.04, Y - hp * 0.35, hp * 0.08, hp * 0.35); c.fill()
    c.move_to(X, Y - hp); c.line_to(X - hp * 0.26, Y - hp * 0.3); c.line_to(X + hp * 0.26, Y - hp * 0.3); c.close_path(); c.fill()


def draw_house(c, X, Y, hp, col, a):
    if hp < 3: return
    c.set_source_rgba(*col, a)
    w = hp * 1.2
    c.rectangle(X - w / 2, Y - hp * 0.6, w, hp * 0.6); c.fill()
    c.move_to(X - w * 0.58, Y - hp * 0.6); c.line_to(X, Y - hp); c.line_to(X + w * 0.58, Y - hp * 0.6); c.close_path(); c.fill()


LANDS = [(1.75, draw_person, 1.6), (8.0, draw_house, 1.3), (14.0, draw_tree, 1.2)]


def draw_target(c, s, P, sc, t):
    T = s.cfg['target']; g = s.goal
    tipx, tipy = s.tip
    if s.kind == 'height':
        w = target_width(T, g)
        X0, Yb = P(tipx, 0); wp = w * sc; hp = g * sc
        if hp < 1: return
        if T == 'building':
            c.set_source_rgb(*rgb('#3a4058')); c.rectangle(X0, Yb - hp, wp, hp); c.fill()
            c.set_source_rgba(0, 0, 0, 0.35); c.rectangle(X0, Yb - hp, wp, hp * 0.03); c.fill()
            if hp > 60:
                nr, nc = 16, 5
                for i in range(nr):
                    for j in range(nc):
                        lit = (i * 7 + j * 3) % 5 < 3
                        c.set_source_rgba(*(rgb('#ffd98a') if lit else rgb('#262a3c')), 0.9)
                        c.rectangle(X0 + wp * (0.08 + j * 0.185), Yb - hp + hp * (0.05 + i * 0.058), wp * 0.12, hp * 0.03); c.fill()
        elif T == 'turbine':
            hub = g * 0.7; L = g * 0.3
            xm = X0 + wp * 0.35
            c.set_source_rgb(*rgb('#d8dde6'))
            c.move_to(xm - wp * 0.05, Yb); c.line_to(xm - wp * 0.025, Yb - hub * sc); c.line_to(xm + wp * 0.025, Yb - hub * sc); c.line_to(xm + wp * 0.05, Yb); c.close_path(); c.fill()
            ang = t * 0.9
            hx, hy = xm, Yb - hub * sc
            for b in range(3):
                th = ang + b * TAU / 3
                ex, ey = hx + L * sc * math.sin(th), hy - L * sc * math.cos(th)
                nx, ny = math.cos(th) * L * sc * 0.05, math.sin(th) * L * sc * 0.05
                c.move_to(hx + nx, hy + ny); c.line_to(ex, ey); c.line_to(hx - nx, hy - ny); c.close_path()
                c.set_source_rgb(*rgb('#eef1f5')); c.fill()
            c.arc(hx, hy, max(2, L * sc * 0.06), 0, TAU); c.set_source_rgb(*rgb('#b8c0cc')); c.fill()
        elif T == 'tower':
            # generic steel lattice mast: straight tapered legs, antenna
            body = g * 0.86
            bw = wp; top = Yb - body * sc
            xl0, xr0 = X0, X0 + bw; xl1, xr1 = X0 + bw * 0.42, X0 + bw * 0.58
            c.set_source_rgba(*rgb('#c88a4a'), 1); c.set_line_width(max(3, bw * 0.03))
            c.move_to(xl0, Yb); c.line_to(xl1, top); c.move_to(xr0, Yb); c.line_to(xr1, top); c.stroke()
            c.set_line_width(max(1.5, bw * 0.012))
            n = 14
            for i in range(n):
                u0, u1 = i / n, (i + 1) / n
                yl0 = Yb + (top - Yb) * u0; yl1 = Yb + (top - Yb) * u1
                a0 = xl0 + (xl1 - xl0) * u0; b0 = xr0 + (xr1 - xr0) * u0
                a1 = xl0 + (xl1 - xl0) * u1; b1 = xr0 + (xr1 - xr0) * u1
                c.move_to(a0, yl0); c.line_to(b1, yl1); c.move_to(b0, yl0); c.line_to(a1, yl1); c.move_to(a1, yl1); c.line_to(b1, yl1)
            c.stroke()
            c.set_line_width(max(2, bw * 0.02)); c.move_to(X0 + bw / 2, top); c.line_to(X0 + bw / 2, Yb - hp); c.stroke()
            soft(c, X0 + bw / 2, Yb - hp, max(6, bw * 0.08), rgb('#ff6a5a'), 0.8)
        elif T == 'supertall':
            c.set_source_rgb(*rgb('#5a7aa0'))
            c.move_to(X0, Yb); c.line_to(X0 + wp * 0.12, Yb - hp * 0.82); c.line_to(X0 + wp * 0.88, Yb - hp * 0.82); c.line_to(X0 + wp, Yb); c.close_path(); c.fill()
            c.set_source_rgba(*rgb('#9fc0e8'), 0.5)
            c.move_to(X0 + wp * 0.5, Yb); c.line_to(X0 + wp * 0.52, Yb - hp * 0.82); c.line_to(X0 + wp * 0.88, Yb - hp * 0.82); c.line_to(X0 + wp, Yb); c.close_path(); c.fill()
            c.set_source_rgb(*rgb('#8aa4c4')); c.set_line_width(max(2, wp * 0.04))
            c.move_to(X0 + wp * 0.5, Yb - hp * 0.82); c.line_to(X0 + wp * 0.5, Yb - hp); c.stroke()
            soft(c, X0 + wp * 0.5, Yb - hp, max(6, wp * 0.3), rgb('#ff7a6a'), 0.7)
        elif T == 'mountain':
            # left slope passes through the domino tip: steep generic peak
            m = g / (0.9 * g)
            xf = tipx - tipy / m; xp = xf + 0.9 * g; xr = xp + 0.9 * g
            A = P(xf, 0); Bp = P(xp, g); Cc = P(xr, 0)
            c.move_to(*A); c.line_to(*Bp); c.line_to(*Cc); c.close_path(); c.set_source_rgb(*rgb('#4a5670')); c.fill()
            c.move_to(*Bp); c.line_to(*Cc); c.line_to(*P(xp + 0.25 * g, 0)); c.close_path(); c.set_source_rgba(0, 0, 0, 0.22); c.fill()
            sn = 0.22
            c.move_to(*P(xp - 0.9 * g * sn, g * (1 - sn))); c.line_to(*Bp); c.line_to(*P(xp + 0.9 * g * sn, g * (1 - sn)))
            c.line_to(*P(xp + 0.9 * g * sn * 0.4, g * (1 - sn * 0.7))); c.line_to(*P(xp, g * (1 - sn * 1.05))); c.line_to(*P(xp - 0.9 * g * sn * 0.5, g * (1 - sn * 0.6)))
            c.close_path(); c.set_source_rgb(*rgb('#eef2f8')); c.fill()
        elif T in ('star', 'blackhole'):
            R = g / 2
            sx = tipx + math.sqrt(max(R * R - (tipy - R) ** 2, 0))
            X, Y = P(sx, R); rp = R * sc
            if rp > 2.0e4 or X - rp * 2.7 > W + 50: return
            if T == 'star':
                soft(c, X, Y, rp * 1.7, rgb('#ff7a40'), 0.35)
                gr = cairo.RadialGradient(X - rp * 0.25, Y - rp * 0.25, rp * 0.1, X, Y, rp)
                gr.add_color_stop_rgb(0, *rgb('#ffd2a0')); gr.add_color_stop_rgb(0.7, *rgb('#f07a48')); gr.add_color_stop_rgb(1, *rgb('#b0402a'))
                c.set_source(gr); c.arc(X, Y, rp, 0, TAU); c.fill()
                rg = np.random.default_rng(5)
                for _ in range(14):
                    aa = rg.uniform(0, TAU); rr = rg.uniform(0, 0.8)
                    soft(c, X + rp * rr * math.cos(aa), Y + rp * rr * math.sin(aa), rp * rg.uniform(0.08, 0.2), rgb('#ffe0b0'), 0.25)
            else:
                c.save(); c.translate(X, Y); c.scale(1, 0.28)
                for rr, al in ((2.6, 0.10), (2.1, 0.22), (1.7, 0.45)):
                    c.arc(0, 0, rp * rr, 0, TAU); c.arc_negative(0, 0, rp * 1.25, TAU, 0)
                    c.set_source_rgba(*rgb('#ffb060'), al); c.fill()
                c.restore()
                soft(c, X, Y, rp * 1.6, rgb('#ff9a50'), 0.25)
                c.arc(X, Y, rp * 1.05, 0, TAU); c.set_source_rgba(*rgb('#ffd8a0'), 0.9); c.set_line_width(max(3, rp * 0.05)); c.stroke()
                c.arc(X, Y, rp, 0, TAU); c.set_source_rgb(0, 0, 0); c.fill()
                c.save(); c.translate(X, Y); c.scale(1, 0.28)
                c.arc(0, 0, rp * 2.1, 0, math.pi); c.arc_negative(0, 0, rp * 1.25, math.pi, 0); c.set_source_rgba(*rgb('#ffc070'), 0.55); c.fill()
                c.restore()
        return
    # reach targets
    R = s.cfg['R']; cx, cy = target_center(s); X, Y = P(cx, cy); rp = R * sc
    if rp > 2.0e5 or (X - rp * 2.5 > W + 50 and T != 'helio'): return
    if T == 'helio' and X - rp > W + 50: return
    vis = ease((t - s.st[max(s.K - 6, 0)]) / 2.0)
    if T == 'helio':
        c.save(); c.set_line_width(max(3, 4)); c.set_source_rgba(*rgb('#8fd0ff'), 0.55 * vis)
        c.arc(X, Y, rp, math.pi * 0.55, math.pi * 1.45); c.stroke()
        c.set_source_rgba(*rgb('#8fd0ff'), 0.10 * vis); c.set_line_width(max(18, rp * 0.02)); c.arc(X, Y, rp, math.pi * 0.55, math.pi * 1.45); c.stroke()
        c.restore(); return
    if T == 'galaxy':
        draw_galaxy(c, X, Y, rp, vis, t); return
    r = max(rp, 7.0)
    if T == 'saturn':
        c.save(); c.translate(X, Y); c.rotate(-0.35); c.scale(1, 0.32)
        c.arc(0, 0, r * 2.3, 0, math.pi); c.arc_negative(0, 0, r * 1.5, math.pi, 0); c.set_source_rgba(*rgb('#e8d8b0'), 0.75 * vis); c.fill(); c.restore()
    soft(c, X, Y, r * 3 + 14, s.cfg['glow'], 0.35 * vis)
    gr = cairo.RadialGradient(X - r * 0.35, Y - r * 0.35, r * 0.1, X, Y, r)
    c0, c1 = s.cfg['pc']
    gr.add_color_stop_rgba(0, *c0, vis); gr.add_color_stop_rgba(1, *c1, vis)
    c.set_source(gr); c.arc(X, Y, r, 0, TAU); c.fill()
    if T in ('jupiter', 'saturn') and r > 10:
        c.save(); c.arc(X, Y, r, 0, TAU); c.clip()
        for i, (yy, hh, al) in enumerate([(-0.55, 0.12, .35), (-0.25, 0.14, .4), (0.05, 0.1, .3), (0.32, 0.16, .38), (0.62, 0.1, .3)]):
            c.rectangle(X - r, Y + yy * r, 2 * r, hh * r); c.set_source_rgba(*s.cfg['band'], al * vis); c.fill()
        if T == 'jupiter':
            c.save(); c.translate(X + r * 0.3, Y + r * 0.42); c.scale(1, 0.55); c.arc(0, 0, r * 0.16, 0, TAU); c.restore()
            c.set_source_rgba(*rgb('#c0603a'), 0.8 * vis); c.fill()
        c.restore()
    if T == 'mars' and r > 10:
        c.save(); c.arc(X, Y, r, 0, TAU); c.clip()
        for dx, dy, rr in ((-0.3, -0.1, 0.35), (0.25, 0.3, 0.25), (0.1, -0.45, 0.2)):
            soft(c, X + dx * r, Y + dy * r, rr * r, rgb('#7a2c18'), 0.6 * vis)
        c.arc(X, Y - r * 0.92, r * 0.3, 0, TAU); c.set_source_rgba(1, 1, 1, 0.7 * vis); c.fill()
        c.restore()
    if T == 'saturn':
        c.save(); c.translate(X, Y); c.rotate(-0.35); c.scale(1, 0.32)
        c.arc(0, 0, r * 2.3, math.pi, TAU); c.arc_negative(0, 0, r * 1.5, TAU, math.pi); c.set_source_rgba(*rgb('#e8d8b0'), 0.85 * vis); c.fill(); c.restore()


GAL = None


def draw_galaxy(c, X, Y, rp, vis, t):
    global GAL
    if GAL is None:
        rg = np.random.default_rng(8); pts = []
        for arm in range(4):
            for _ in range(700):
                u = rg.uniform(0.04, 1.0) ** 0.8
                th = arm * TAU / 4 + 4.2 * math.log(u * 6 + 1) + rg.normal(0, 0.22)
                rr = u + rg.normal(0, 0.02)
                pts.append((rr * math.cos(th), rr * math.sin(th), rg.uniform(0.2, 0.8), rg.integers(0, 3)))
        for _ in range(600):
            rr = abs(rg.normal(0, 0.12)); th = rg.uniform(0, TAU)
            pts.append((rr * math.cos(th), rr * math.sin(th), rg.uniform(0.3, 0.9), 0))
        GAL = pts
    if rp < 4: return
    cols = [rgb('#ffe6c0'), rgb('#bcd4ff'), rgb('#ffb8d8')]
    c.save(); c.translate(X, Y); c.scale(1, 0.55); c.rotate(0.2 + t * 0.004)
    soft(c, 0, 0, rp * 1.1, rgb('#6a5aa0'), 0.18 * vis)
    soft(c, 0, 0, rp * 0.35, rgb('#ffd8a0'), 0.55 * vis)
    pr = max(1.2, min(3.0, rp * 0.004))
    for x, y, a, k in GAL:
        c.set_source_rgba(*cols[k], a * vis * 0.8); c.rectangle(x * rp - pr / 2, y * rp - pr / 2, pr, pr); c.fill()
    c.restore()
    soft(c, X, Y, max(10, rp * 0.08), rgb('#fff4dc'), 0.9 * vis)


def draw_domino(c, s, k, P, sc, t):
    hp = s.h[k] * sc
    if hp < 0.7: return
    X0, Yb = P(s.xs[k] + s.tk[k] / 2, 0)
    if X0 < -hp - 30 or X0 - s.tk[k] * sc > W + 30: return
    th = s.theta(k, t); w = max(s.tk[k] * sc, 0.6)
    c.save(); c.translate(X0, Yb); c.rotate(th)
    cc = s.cols[k]
    c.rectangle(-w, -hp, w, hp)
    if hp > 6:
        g = cairo.LinearGradient(-w, 0, 0, 0)
        g.add_color_stop_rgb(0, cc[0] * 0.74, cc[1] * 0.74, cc[2] * 0.78); g.add_color_stop_rgb(1, *cc)
        c.set_source(g)
    else:
        c.set_source_rgb(*cc)
    c.fill_preserve()
    if hp > 30:
        c.set_source_rgba(0.05, 0.04, 0.08, 0.45); c.set_line_width(3); c.stroke()
        pc = s.pipc
        c.set_source_rgba(*pc, 0.55); c.rectangle(-w * 0.82, -hp * 0.51, w * 0.64, max(2, hp * 0.018)); c.fill()
        if hp > 70 and w > 14:
            LAYP = {0: [], 1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)], 4: [(0, 0), (0, 2), (2, 0), (2, 2)],
                    5: [(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)], 6: [(0, 0), (0, 2), (1, 0), (1, 2), (2, 0), (2, 2)]}
            rr = min(w * 0.09, hp * 0.03)
            for half, nv in enumerate(s.pips[k]):
                for r_, c_ in LAYP[nv]:
                    x = -w * (0.78 - 0.28 * c_); y = -hp * (0.94 - half * 0.5 - 0.13 * r_)
                    c.arc(x, y, rr, 0, TAU); c.set_source_rgba(*pc, 0.85); c.fill()
    else:
        c.new_path()
    c.restore()


def big(c, s_, y, size, col, a, font='Archivo Black', x=640):
    if a > 0.002: text(c, s_, x, y, size, (*col, a), font=font, stroke=(0.05, 0.04, 0.08, 0.75 * a))


def draw_round(c, s, t, theme):
    CREAM = rgb('#fbf3e4'); ACC = s.cfg['acc']
    ls, xc = s.cam(t); sc = math.exp(ls)
    hc = 190 / sc; Lg = math.log10(max(hc, 1e-4))
    # shake after impacts of the last few dominoes
    ox = oy = 0.0
    for k in range(max(s.K - 5, 0), s.K + 1):
        t0 = s.st[k + 1] if k < s.K else s.TI
        if t >= t0:
            amp = (1.2 + 0.8 * (k - s.K + 5)) if k < s.K else 7
            e = math.exp(-(t - t0) * 6); ox += amp * e * math.sin((t - t0) * 53); oy += amp * e * math.sin((t - t0) * 41 + 1)
    th = theme
    top = tuple(piece(LS, [x[j] for x in th['top']], Lg) for j in range(3))
    bot = tuple(piece(LS, [x[j] for x in th['bot']], Lg) for j in range(3))
    gc = tuple(piece(LS, [x[j] for x in th['gnd']], Lg) for j in range(3))
    g = cairo.LinearGradient(0, 0, 0, GY); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    c.set_source(g); c.paint()
    sa = ease((Lg - 3.9) / 1.4)
    if sa > 0:
        for x, y, al, r in STARS:
            c.set_source_rgba(0.9, 0.92, 1, al * sa); c.arc(x, y, r, 0, TAU); c.fill()
    if Lg < 0.3:
        soft(c, 1040, 120, 380, rgb(th['lamp']) if isinstance(th['lamp'], str) else th['lamp'], 0.15 * (1 - ease((Lg + 1.2) / 1.4)))
    P = lambda wx, wy: (640 + (wx - xc) * sc + ox, GY - wy * sc + oy)
    # ground / Earth
    rs = RE * sc
    if rs < 2.5e4:
        ex, ey = P(0, -RE)
        soft(c, ex, ey, rs * 1.1 + 8, rgb('#7fb2ff'), 0.35)
        gr = cairo.RadialGradient(ex - rs * 0.3, ey - rs * 0.3, 0, ex, ey, max(rs, 5))
        gr.add_color_stop_rgb(0, *rgb('#4f8fc8')); gr.add_color_stop_rgb(1, *gc)
        c.set_source(gr); c.arc(ex, ey, max(rs, 5.0), 0, TAU); c.fill()
        ra = ease((Lg - 5.2) / 1.0)
        c.set_source_rgba(1, 0.9, 0.7, 0.18 * ra); c.set_line_width(3)
        c.move_to(ex, GY + oy); c.line_to(W + 10, GY + oy); c.stroke()
        if rs < 30 and t > s.TI + 3.5:
            a = ease((t - s.TI - 4.5) / 0.8)
            text(c, 'EARTH', ex, ey + 34, 20, (*CREAM, 0.8 * a), font='Fira Sans', weight=1)
    else:
        c.set_source_rgb(*gc); c.rectangle(0, GY + oy, W, H - GY); c.fill()
        c.set_source_rgba(1, 1, 1, 0.07); c.rectangle(0, GY + oy, W, 3); c.fill()
    # landmarks (behind the chain)
    silc = tuple(x * 0.55 for x in bot)
    for hh, fn, f in LANDS:
        if hh * 2 > s.h[s.K]: continue
        k = next((i for i in range(s.K + 1) if s.h[i] >= hh * f), None)
        if k is None: continue
        X, Y = P(s.xs[k] - 0.2 * s.h[k], 0)
        hp = hh * sc
        if -200 < X < W + 200 and hp < 620: fn(c, X, Y, hp, lerpc(silc, CREAM, 0.25), 0.8 * (1 - ease((hp - 480) / 140)))
    draw_target(c, s, P, sc, t)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for k in range(s.K + 1): draw_domino(c, s, k, P, sc, t)
    # starting ball
    if t < s.st[0] + 0.8:
        r0 = s.h0 * 0.28
        bx = s.xs[0] - s.tk[0] / 2 - r0 - max(0, (s.st[0] - t)) * s.h0 * 3.0
        if t > s.st[0]: bx = s.xs[0] - s.tk[0] / 2 - r0 - (t - s.st[0]) * s.h0 * 0.4
        X, Y = P(bx, r0); rr = r0 * sc
        gr = cairo.RadialGradient(X - rr * 0.3, Y - rr * 0.3, rr * 0.1, X, Y, rr)
        gr.add_color_stop_rgb(0, 0.95, 0.96, 1); gr.add_color_stop_rgb(1, 0.45, 0.48, 0.55)
        c.set_source(gr); c.arc(X, Y, rr, 0, TAU); c.fill()
    # target label at end
    if t > s.TI + 0.8:
        a = ease((t - s.TI - 1.0) / 0.6)
        x0, x1, y1 = s.obj_box
        if s.kind == 'reach':
            cx, cy = target_center(s); X, Y = P(cx, cy)
            if s.cfg['target'] == 'galaxy': X, Y = X, Y - 60
            elif s.cfg['target'] == 'helio':
                rp = s.cfg['R'] * sc; X, Y = X - 0.94 * rp + 60, max(Y - 0.34 * rp - 30, 250)
            text(c, s.cfg['label'], min(max(X, 120), 1160), Y + 46 if s.cfg['target'] not in ('galaxy', 'helio') else Y, 24, (*CREAM, 0.9 * a), font='Archivo Black')
    # HUD
    CR = CREAM
    if s.st[0] - 0.3 < t < s.TI + 1.2:
        k = min(int(np.searchsorted(s.st, t, side='right')) - 1, s.K); k = max(k, 0)
        al = min(ease((t - s.st[0] + 0.3) / 0.4), 1 - ease((t - s.TI - 0.6) / 0.6))
        text(c, f'DOMINO {k + 1}', 40, 662, 36, (*CR, al), align='l', font='Archivo Black')
        text(c, f'HEIGHT  {fmt(s.h[k])}', 40, 700, 25, (*ACC, al), align='l', weight=1)
        # progress bar (log) towards the goal
        u = min(1, math.log(s.h[k] / s.h0) / math.log(s.h[s.K] / s.h0)) if s.K else 1
        bx0, bx1, by = 330, 950, 34
        c.set_source_rgba(*CR, 0.18 * al); rrect(c, bx0, by - 7, bx1 - bx0, 14, 7); c.fill()
        c.set_source_rgba(*ACC, 0.9 * al); rrect(c, bx0, by - 7, max(14, (bx1 - bx0) * u), 14, 7); c.fill()
        text(c, fmt(s.h0), bx0 - 14, by + 8, 20, (*CR, 0.7 * al), align='r', weight=1)
        text(c, s.cfg['goal_lbl'], bx1 + 14, by + 8, 20, (*ACC, 0.9 * al), align='l', font='Archivo Black')
    # question + guesses
    tl = t - s.t0
    big(c, s.cfg['q'], 120, 50, CR, popup_alpha(tl, 0.2, s.TQ + s.TG + 0.4))
    big(c, s.cfg['sub'], 178, 28, ACC, popup_alpha(tl, 0.9, s.TQ + 0.2), font='Fira Sans')
    if s.TQ < tl < s.TQ + s.TG + 0.6:
        ga = popup_alpha(tl, s.TQ, s.TQ + s.TG + 0.6)
        big(c, 'YOUR GUESS?', 196, 30, ACC, ga, font='Fira Sans')
        for i, n in enumerate(s.guesses):
            x = 640 + (i - 1) * 250
            c.set_source_rgba(0.05, 0.04, 0.08, 0.55 * ga); rrect(c, x - 100, 222, 200, 76, 16); c.fill()
            c.set_source_rgba(*ACC, 0.8 * ga); c.set_line_width(3); rrect(c, x - 100, 222, 200, 76, 16); c.stroke()
            text(c, f'{n:,}', x, 278, 44, (*CR, ga), font='Archivo Black')
        cd = 3 - int((tl - s.TQ - 1.8) // 1.0)
        if 1 <= cd <= 3 and tl > s.TQ + 1.8:
            text(c, str(cd), 640, 380, 60, (*CR, 0.85 * ga), font='Archivo Black')
    for m, txt in s.ms:
        cm = math.log(m / s.h0) / math.log(s.q)
        km = min(int(cm), s.K - 1); tm = s.st[km] + (cm - km) * s.d[km]
        big(c, txt, 118, 38, CR, popup_alpha(t, tm, tm + 2.6))
    # reveal
    if t > s.TI:
        big(c, s.cfg['boom'], 116, 74, ACC, popup_alpha(t, s.TI + 0.05, s.TI + 2.4))
        u = t - s.TI - 2.5
        if u > 0:
            a = ease(u / 0.5) * (1 - ease((t - s.TE + 0.6) / 0.6))
            big(c, f'{s.N} DOMINOES', 110, 64, ACC, a)
            for i, line in enumerate(s.cfg['facts']):
                line = line.format(last=fmt(s.h[s.K]), N=s.N)
                big(c, line, 162 + 40 * i, 28, CR, ease((u - 0.9 - 0.8 * i) / 0.5) * (1 - ease((t - s.TE + 0.6) / 0.6)), font='Fira Sans')
            # highlight the right guess
            gi = s.guesses.index(s.N) if s.N in s.guesses else None
            if gi is not None and u > 3.2:
                txts = '   ·   '.join((f'[{n}]' if n == s.N else str(n)) for n in s.guesses)
                big(c, f'GUESSES: {txts}', 690, 22, CR, 0.75 * ease((u - 3.2) / 0.5) * (1 - ease((t - s.TE + 0.6) / 0.6)), font='Fira Sans')
    if t > s.TE - 0.6:
        c.set_source_rgba(0, 0, 0, ease((t - s.TE + 0.6) / 0.6)); c.paint()
    if t < s.t0 + 0.5 and s.t0 > 0.1:
        c.set_source_rgba(0, 0, 0, 1 - ease((t - s.t0) / 0.5)); c.paint()


# ----------------------------------------------------------------------------------------------- audio
def build_audio(rounds, DUR, snd):
    A = Audio(DUR)
    root = snd['root']; scale = snd['scale']; bpm = snd['bpm']; inst = snd['inst']
    def note(i): return nfreq(root + scale[i % len(scale)] + 12 * (i // len(scale)))
    beat = 60 / bpm
    rg = np.random.default_rng(snd.get('seed', 2))
    # wood click
    def click(h):
        f = max(110, 2400 * (rounds[0].h0 / h) ** 0.11)
        n = int(0.09 * SR); tt = np.arange(n) / SR
        ns = rg.normal(0, 1, n) * np.exp(-tt / 0.006)
        tone = np.sin(2 * np.pi * f * tt) * np.exp(-tt / (0.02 + 0.03 * min(1, math.log10(h / rounds[0].h0 + 1) / 8)))
        return 0.5 * ns * 0.4 + tone
    for r in rounds:
        # pad across the round
        A.add(pad([note(0) / 2, note(2) / 2, note(4) / 2], r.TE - r.t0, 0.07, att=2.0, rel=1.5), r.t0, 1.0)
        # question sting
        for j in range(3): A.add(bell(note(4 + 2 * j), 1.4, 0.5), r.t0 + 0.3 + 0.18 * j, 0.22, pan=-0.3 + 0.3 * j)
        # countdown ticks
        for j in range(3):
            A.add(bell(1500, 0.15, 0.04, ratio=1.41, idx=1.0), r.t0 + r.TQ + 1.8 + j, 0.35)
        A.add(bell(note(7), 0.8, 0.3), r.t0 + r.TQ + 4.8, 0.3)
        # arpeggio pulse during chain
        tb = r.st[0]; i = 0
        while tb < r.TI - 0.2:
            u = (tb - r.st[0]) / max(r.TI - r.st[0], 1)
            f = note([0, 2, 4, 2, 5, 4, 7, 4][i % 8] + (2 if u > 0.66 else 0))
            sig = pluck(f, 0.5, 0.16) if inst == 'pluck' else bell(f, 0.7, 0.22, ratio=inst_ratio(inst), idx=0.9)
            A.add(sig, tb, 0.13 + 0.07 * u, pan=0.35 * math.sin(i * 1.3))
            tb += beat / 2 * (1 - 0.35 * u); i += 1
        A.add(pad([note(0) / 4], r.TI - r.st[0], 0.08, att=3, rel=0.3), r.st[0], 1.0)
        # domino clicks
        for k in range(r.K):
            A.add(click(r.h[k]), r.st[k + 1], 0.55, pan=-0.4 + 0.8 * k / max(r.K, 1))
            if r.h[k + 1] > 50 * r.h0 and k >= r.K - 6:
                A.add(thump(55 + 30 * (r.K - k) / 6, 0.5, 0.18), r.st[k + 1], 0.35)
        # milestones
        for j, (m, txt) in enumerate(r.ms):
            cm = math.log(m / r.h0) / math.log(r.q); km = min(int(cm), r.K - 1); tm = r.st[km] + (cm - km) * r.d[km]
            A.add(bell(note(7 + j % 3), 1.5, 0.6), tm, 0.25, pan=0.2)
        # swell before impact + impact
        sw = 3.0; tt = env_t(sw); fsw = 60 * 2 ** (tt / sw * 1.5)
        s_ = np.sin(2 * np.pi * np.cumsum(fsw) / SR) * (tt / sw) ** 2
        A.add(s_, r.TI - sw, 0.22)
        A.add(thump(42, 1.6, 0.45), r.TI, 0.9)
        nz = rg.normal(0, 1, int(1.2 * SR)); nz = np.convolve(nz, np.ones(40) / 40, 'same') * np.exp(-np.arange(len(nz)) / SR / 0.3)
        A.add(nz, r.TI, 0.5)
        for j in range(4):
            A.add(bell(note(j * 2), 3.0, 1.2), r.TI + 0.4 + 0.05 * j, 0.2, pan=-0.45 + 0.3 * j)
        # number reveal
        for j in range(3): A.add(bell(note(7 + j * 2), 1.6, 0.6), r.TI + 2.5 + 0.15 * j, 0.24)
    return A


def inst_ratio(inst): return {'bell': 3.5, 'glass': 2.0, 'marimba': 4.0, 'kalimba': 5.4}[inst]


# ----------------------------------------------------------------------------------------------- segments
HUM_MS = [(1.75, 'TALLER THAN YOU'), (10, 'TALLER THAN A HOUSE'), (45, 'TALLER THAN A 15-STOREY BUILDING'), (250, 'TALLER THAN MOST SKYSCRAPERS'),
          (1200, 'ABOVE THE LOW CLOUDS'), (4000, 'HIGHER THAN MOST MOUNTAINS')]
COS_MS = [(1.75, 'TALLER THAN YOU'), (8849, 'TALLER THAN THE HIGHEST MOUNTAIN'), (1e5, 'SPACE BEGINS HERE'), (3.84e8, 'AS FAR AS THE MOON'),
          (1.5e11, 'AS FAR AS THE SUN'), (4.5e12, 'PAST THE LAST PLANET'), (LY, 'ONE LIGHT-YEAR'), (4.0e16, 'PAST THE NEAREST STAR'),
          (9.5e18, '1,000 LIGHT-YEARS')]

S = {}
S['h50'] = dict(theme='dusk', snd=dict(root=50, scale=[0, 2, 4, 7, 9], bpm=96, inst='marimba'), rounds=[
    dict(h0=0.005, kind='height', goal=50, target='building', mat='ivory', chain=24, acc=rgb('#ffc36a'), seed=3,
         q='5 MM DOMINO vs 50 METERS', sub='each domino 1.5× bigger · how many does it take?', goal_lbl='50 M',
         boom='CRASH!', milestones=HUM_MS, facts=['from 5 mm to a 16-storey building', 'the last domino is {last} tall']),
    dict(h0=0.005, kind='height', goal=100, target='turbine', mat='jade', chain=25, acc=rgb('#8ff0d0'), seed=4,
         q='NOW: 5 MM vs 100 METERS', sub='double the height · how many more dominoes?', goal_lbl='100 M',
         boom='TIMBER!', milestones=HUM_MS, facts=['twice as tall… only 2 more dominoes', 'each step of 1.5× adds up fast'])])
S['h330'] = dict(theme='amber', snd=dict(root=45, scale=[0, 3, 5, 7, 10], bpm=92, inst='kalimba'), rounds=[
    dict(h0=0.005, kind='height', goal=330, target='tower', mat='obsidian', chain=27, acc=rgb('#ffb060'), seed=5,
         q='5 MM DOMINO vs A 330 M IRON TOWER', sub='each domino 1.5× bigger', goal_lbl='330 M',
         boom='CLANG!', milestones=HUM_MS, facts=['the last domino is {last} tall', 'that is over 80,000× the first one']),
    dict(h0=0.005, kind='height', goal=1000, target='supertall', mat='gold', chain=27, acc=rgb('#ffe08a'), seed=6,
         q='5 MM vs 1 KILOMETER', sub='a tower above the clouds', goal_lbl='1 KM',
         boom='BOOM!', milestones=HUM_MS, facts=['3× taller than the iron tower', '…and only 3 more dominoes'])])
S['mountain'] = dict(theme='ice', snd=dict(root=52, scale=[0, 2, 3, 7, 9], bpm=88, inst='glass'), rounds=[
    dict(h0=0.005, kind='height', goal=8849, target='mountain', mat='glass', chain=30, acc=rgb('#9fd8ff'), seed=7,
         q='5 MM DOMINO vs THE TALLEST MOUNTAIN', sub='8,849 m · each domino 1.5× bigger', goal_lbl='8,849 M',
         boom='AVALANCHE!', milestones=HUM_MS, facts=['from 5 mm to the roof of the world', 'the last one is as tall as the peak']),
    dict(h0=0.005, kind='height', goal=8849, target='mountain', mat='lilac', chain=36, acc=rgb('#d0b0ff'), seed=8,
         q='WHAT IF EACH IS ONLY 1.3× BIGGER?', sub='same 5 mm start · same mountain', goal_lbl='8,849 M',
         boom='AVALANCHE!', milestones=HUM_MS, facts=['a smaller step needs many more dominoes', '1.5× → 37   ·   1.3× → 56'])])
S['mountain']['rounds'][1]['q_ratio'] = 1.3
S['mars'] = dict(theme='dusk', snd=dict(root=48, scale=[0, 2, 4, 7, 9], bpm=104, inst='bell'), rounds=[
    dict(h0=0.005, kind='reach', goal=5.46e10, target='mars', R=3.39e6, pc=(rgb('#ffb08a'), rgb('#b0442a')), glow=rgb('#ff8a5a'), label='MARS',
         mat='coral', chain=74, acc=rgb('#ff9a70'), seed=9, q='HOW MANY DOMINOES TO REACH MARS?', sub='start: 5 mm · each one 1.5× bigger · Mars at its closest',
         goal_lbl='MARS', boom='TOUCHDOWN!', milestones=COS_MS, facts=['54.6 million km away at its closest', 'the last domino is {last} tall'])])
S['jupiter'] = dict(theme='amber', snd=dict(root=46, scale=[0, 2, 5, 7, 9], bpm=100, inst='marimba'), rounds=[
    dict(h0=0.001, kind='reach', goal=5.88e11, target='jupiter', R=6.99e7, pc=(rgb('#f6e0c0'), rgb('#b08050')), glow=rgb('#ffd8a0'), band=rgb('#a86a3a'), label='JUPITER',
         mat='gold', chain=70, acc=rgb('#ffd07a'), seed=10, q='HOW MANY DOMINOES TO REACH JUPITER?', sub='start: a 1 mm grain of sand · each one 1.5× bigger',
         goal_lbl='JUPITER', boom='TOUCHDOWN!', milestones=COS_MS, facts=['588 million km away at its closest', 'light takes 33 minutes to get there'])])
S['saturn'] = dict(theme='teal', snd=dict(root=49, scale=[0, 4, 5, 7, 11], bpm=98, inst='kalimba'), rounds=[
    dict(h0=0.005, kind='reach', goal=1.2e12, target='saturn', R=5.8e7, pc=(rgb('#f8ecc8'), rgb('#c0a060')), glow=rgb('#f8e0a0'), band=rgb('#b89050'), label='SATURN',
         mat='jade', chain=72, acc=rgb('#ffe6a0'), seed=11, q='HOW MANY DOMINOES TO REACH SATURN?', sub='start: 5 mm · each one 1.5× bigger',
         goal_lbl='SATURN', boom='RING HIT!', milestones=COS_MS, facts=['1.2 billion km away at its closest', 'its rings are wider than 20 Earths'])])
S['helio'] = dict(theme='ice', snd=dict(root=44, scale=[0, 2, 3, 7, 10], bpm=94, inst='glass'), rounds=[
    dict(h0=0.005, kind='reach', goal=1.8e13, target='helio', R=1.8e13, label='EDGE OF THE SOLAR WIND', mat='glass', chain=74, acc=rgb('#9fd8ff'), seed=12,
         q='HOW MANY DOMINOES TO LEAVE THE SOLAR SYSTEM?', sub="to the edge of the Sun's wind · each one 1.5× bigger",
         goal_lbl='EDGE', boom='WE\'RE OUT!', milestones=COS_MS, facts=['about 120 times the Earth–Sun distance', 'our fastest probes took over 30 years'])])
S['star'] = dict(theme='plum', snd=dict(root=47, scale=[0, 3, 5, 7, 10], bpm=102, inst='bell'), rounds=[
    dict(h0=0.005, kind='height', goal=2.4e12, target='star', mat='lilac', chain=74, acc=rgb('#ffa070'), seed=13,
         q='HOW MANY DOMINOES TO BE AS TALL AS THE BIGGEST STARS?', sub='a red hypergiant ~1,700× wider than the Sun',
         goal_lbl='STAR', boom='SIZZLE!', milestones=COS_MS, facts=['2.4 billion km across', 'it would swallow the orbit of Jupiter'])])
S['blackhole'] = dict(theme='plum', snd=dict(root=43, scale=[0, 1, 5, 7, 8], bpm=90, inst='glass'), rounds=[
    dict(h0=0.005, kind='height', goal=2.4e14, target='blackhole', mat='obsidian', chain=78, acc=rgb('#ffb060'), seed=14,
         q='HOW MANY DOMINOES FOR THE BIGGEST BLACK HOLE?', sub='as tall as its event horizon · each one 1.5× bigger',
         goal_lbl='HORIZON', boom='GONE.', milestones=COS_MS, facts=['40 billion times the mass of the Sun', '~1,600 Earth–Sun distances across'])])
S['galaxy'] = dict(theme='dusk', snd=dict(root=45, scale=[0, 2, 4, 7, 11], bpm=108, inst='kalimba'), rounds=[
    dict(h0=0.005, kind='reach', goal=2.46e20, target='galaxy', R=4.9e20, label='THE CENTER OF THE GALAXY', mat='ivory', chain=84, acc=rgb('#ffd8a0'), seed=15,
         q='HOW MANY DOMINOES TO THE CENTER OF THE GALAXY?', sub='26,000 light-years away · each one 1.5× bigger',
         goal_lbl='CENTER', boom='BULLSEYE!', milestones=COS_MS, facts=['26,000 light-years from Earth', 'the last domino is {last} tall'])])


if __name__ == '__main__':
    slug = sys.argv[1]; OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
    seg = S[slug]
    rounds = []; t = 0.0
    for cfg in seg['rounds']:
        cfg = dict(cfg); ratio = cfg.pop('q_ratio', 1.5)
        r = Round(dict(cfg, q=ratio), t)         # Round reads ratio from 'q'
        r.cfg = cfg                              # text config (question in 'q')
        rounds.append(r); t = r.TE
    DUR = round(t, 2); NF = int(round(DUR * FPS))
    for r in rounds: print(slug, 'N', r.N, 'last', fmt(r.h[-1]), 'TS', round(r.TS, 1), 'TI', round(r.TI, 1), 'TE', round(r.TE, 1))
    theme = THEMES[seg['theme']]

    def frame(c, f):
        T = f / FPS
        r = next((x for x in rounds if T < x.TE), rounds[-1])
        draw_round(c, r, T, theme)
    if '--stills' in sys.argv:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
        for r in rounds:
            for T in [r.t0 + 2.5, r.t0 + r.TQ + 3, r.st[r.K // 3], r.st[2 * r.K // 3], r.TI - 0.3, r.TI + 3.0, r.TI + 7.5]:
                frame(c, int(T * FPS)); surf.write_to_png(os.path.join(OUT, f'still_{T:06.1f}.png'))
        sys.exit()
    A = build_audio(rounds, DUR, seg['snd']); A.master(os.path.join(OUT, 'clip.wav'))
    v = Video(os.path.join(OUT, 'clip.mp4'), NF)
    for f in range(NF):
        frame(v.c, f); v.push(f)
    v.close(); print('done', DUR)

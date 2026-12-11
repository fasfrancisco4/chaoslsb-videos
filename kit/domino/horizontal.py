"""Horizontal extended growing dominoes (1280x720, ~112 s).
Round 1: 28 dominoes, each 1.3x bigger (1 cm -> 11.9 m). Round 2: 18 dominoes, each 1.5x bigger (1 cm -> 9.9 m).
Usage: python3 horizontal.py OUTDIR [--stills]"""
import sys, os, math, importlib.util, numpy as np, cairo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from hv_h import *
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
STILLS = '--stills' in sys.argv

def load_chain(name, n, r, g, t0):
    os.environ.update(DOM_N=str(n), DOM_R=str(r), DOM_G=str(g), DOM_T0=str(t0))
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, 'domino_h.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
C1 = load_chain('chain1', 28, 1.3, 22.0, 8.5)
C2 = load_chain('chain2', 18, 1.5, 22.0, 6.5)
R1_END = C1.T_END + 7.5
R2_OFF = R1_END                       # round-2 local time = T - R2_OFF
R2_END = R2_OFF + C2.T_END + 6.0
OUT0 = R2_END; DUR = round(OUT0 + 8.0, 1); NF = int(round(DUR * FPS))
print('R1 end', C1.T_END, 'R2 start', R2_OFF, 'R2 giant', R2_OFF + C2.T_END, 'outro', OUT0, 'dur', DUR)
GY = 600
D = np.array([-0.40, 0.28])
# palette: warm dusk slate, ivory/teal tiles, amber giant
SKY0, SKY1, SKY2 = (0.13, 0.15, 0.24), (0.32, 0.27, 0.38), (0.80, 0.52, 0.42)
GND0, GND1 = (0.20, 0.19, 0.24), (0.12, 0.11, 0.15)
IVORY = (0.95, 0.92, 0.84); TEAL = (0.16, 0.62, 0.62); AMBER = (1.0, 0.74, 0.32); CREAM = (0.98, 0.95, 0.88)
sky = cairo.LinearGradient(0, 0, 0, GY); sky.add_color_stop_rgb(0, *SKY0); sky.add_color_stop_rgb(0.65, *SKY1); sky.add_color_stop_rgb(1, *SKY2)
gnd = cairo.LinearGradient(0, GY, 0, H); gnd.add_color_stop_rgb(0, *GND0); gnd.add_color_stop_rgb(1, *GND1)
LAY = {0: [], 1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)], 4: [(0, 0), (0, 2), (2, 0), (2, 2)],
       5: [(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)], 6: [(0, 0), (0, 2), (1, 0), (1, 2), (2, 0), (2, 2)]}
rs = np.random.default_rng(11)

def fmt_len(cm):
    if cm < 100: return f'{cm:.0f} cm' if cm >= 10 else f'{cm:.1f} cm'
    return f'{cm / 100:.1f} m'

def make_cam(C, nf_local, hook_wide, zoom_in):
    N = C.N; h, back, piv, start = C.h, C.back, C.piv, C.start
    SMAX = 300.0
    def tg(j):
        if j >= N - 1:
            j = N - 1; s = min(SMAX, 420 / h[j]); return math.log(s), piv[j] + 0.4 * h[j]
        s = min(SMAX, 0.55 * 520 / h[j + 1]); cx = 0.5 * (back[j] + piv[j + 1]) + 0.15 * h[j]; return math.log(s), cx
    def raw(T):
        k = max(int(np.searchsorted(start, T, side='right')) - 1, 0)
        a = tg(k); b = tg(k + 1)
        u = ease((T - start[k]) / (start[k + 1] - start[k])) if k < N - 1 else 0
        return lerp(a[0], b[0], u), lerp(a[1], b[1], u)
    L0, L1 = -2.0, piv[-1] + h[-1] * 1.1
    WIDE = (math.log(min(1180 / (L1 - L0), 480 / h[-1])), 0.5 * (L0 + L1))
    cam = []; ls, cx = raw(0)
    for f in range(nf_local):
        T = f / FPS; tl, tc = raw(T); a = 1 - math.exp(-1 / FPS / 0.3)
        ls += (tl - ls) * a; cx += (tc - cx) * a
        wv = 1 - ease((T - hook_wide) / zoom_in)
        wv = max(wv, ease((T - C.T_END - 1.0) / 1.8))
        L = lerp(ls, WIDE[0], wv); X = lerp(cx, WIDE[1], wv)
        if T < hook_wide + zoom_in + 0.5:   # zoom about the first domino (keeps the shot readable)
            x0 = C.piv[0]; sw = math.exp(WIDE[0]); Xw = W / 2 + (x0 - WIDE[1]) * sw
            Xs = W / 2 + (x0 - cx) * math.exp(ls)
            Xt = lerp(Xs, Xw, wv); X = x0 - (Xt - W / 2) / math.exp(L)
        cam.append((L, X))
    return cam
CAM1 = make_cam(C1, int((R1_END + 1) * FPS), 4.6, 3.4)
CAM2 = make_cam(C2, int((C2.T_END + 15) * FPS), 2.8, 3.2)
PIPS1 = [(int(rs.integers(1, 7)), int(rs.integers(0, 7))) for _ in range(C1.N)]; PIPS1[-1] = (6, 6)
PIPS2 = [(int(rs.integers(1, 7)), int(rs.integers(0, 7))) for _ in range(C2.N)]; PIPS2[-1] = (6, 6)

def shake(C, T):
    ox = oy = 0.0
    for i in range(C.N - 6, C.N + 1):
        t0 = C.start[i] if i < C.N else C.T_END
        if T < t0: continue
        amp = (1.5 + 1.2 * (i - C.N + 6)) if i < C.N else 9
        e = math.exp(-(T - t0) * 7); ox += amp * e * math.sin((T - t0) * 61); oy += amp * e * math.sin((T - t0) * 47 + 1)
    return ox, oy

def scene(c, C, T, cam, pips, face, pipc, side):
    lsc, cxw = cam[min(int(T * FPS), len(cam) - 1)]; s = math.exp(lsc); ox, oy = shake(C, T)
    def P(p): return (W / 2 + (p[0] - cxw) * s + ox, GY - p[1] * s + oy)
    c.set_source(sky); c.paint()
    c.arc(1010, 520, 70, 0, 6.283); c.set_source_rgba(1.0, 0.80, 0.55, 0.35); c.fill()
    c.arc(1010, 520, 46, 0, 6.283); c.set_source_rgba(1.0, 0.88, 0.68, 0.7); c.fill()
    c.rectangle(0, GY + oy, W, H); c.set_source(gnd); c.fill()
    c.rectangle(0, GY + oy - 2, W, 4); c.set_source_rgba(*CREAM, 0.5); c.fill()
    # ground ruler: ticks at 10^k cm
    for step in (1, 10, 100, 1000):
        sp = step * s
        if sp < 10: continue
        al = min(1, (sp - 10) / 40) * 0.5
        xx = math.floor((cxw - W / 2 / s) / step) * step; cnt = 0
        ln = 6 + 14 * min(1, sp / 300)
        while xx < cxw + W / 2 / s + step and cnt < 200:
            X, _ = P((xx, 0)); c.move_to(X, GY + oy + 4); c.line_to(X, GY + oy + 4 + ln)
            cnt += 1; xx += step
        c.set_line_width(3); c.set_source_rgba(*CREAM, al); c.stroke()
    # scale bar (bottom right)
    for step, lab in ((1, '1 cm'), (10, '10 cm'), (100, '1 m'), (1000, '10 m')):
        if 70 <= step * s < 700: pass
    best = None
    for step, lab in ((1, '1 cm'), (10, '10 cm'), (100, '1 m'), (1000, '10 m')):
        if step * s >= 60: best = (step, lab); break
    if best:
        L = best[0] * s
        if L < 400:
            x1 = 1240; x0 = x1 - L; yb = 676
            c.set_source_rgba(*CREAM, 0.85); c.set_line_width(4)
            c.move_to(x0, yb - 8); c.line_to(x0, yb + 8); c.move_to(x0, yb); c.line_to(x1, yb); c.move_to(x1, yb - 8); c.line_to(x1, yb + 8); c.stroke()
            text(c, best[1], x1 - L / 2, yb - 16, 24, (*CREAM, 0.9), weight=1)
    ang, k = C.angles(T)
    # marble
    mr = 0.32
    if T <= C.T_HIT0: mx = C.back[0] - mr - (C.T_HIT0 - T) * 3.0
    else: mx = C.back[0] - mr - (T - C.T_HIT0) * 0.6
    X, Y = P((mx, mr)); rr = mr * s
    if rr > 1:
        c.arc(X, Y, rr, 0, 6.283); c.set_source_rgb(0.95, 0.42, 0.38); c.fill()
        c.arc(X - rr * 0.3, Y - rr * 0.3, rr * 0.35, 0, 6.283); c.set_source_rgba(1, 1, 1, 0.4); c.fill()
    for i in range(C.N - 1, -1, -1):
        hh = C.h[i] * s
        if hh < 0.8: continue
        phi = ang[i]; pv = np.array([C.piv[i], 0.0]); u = C.uvec(phi); w = C.wvec(phi)
        X0, _ = P(pv)
        if X0 < -C.h[i] * s * 1.2 - 50 or X0 - C.h[i] * s * 0.3 > W + 60: continue
        giant = i == C.N - 1
        fc = AMBER if giant else face; pc = (0.25, 0.14, 0.06) if giant else pipc
        fr = [pv, pv + C.h[i] * u, pv + C.h[i] * u - C.th[i] * w, pv - C.th[i] * w]
        dd = D * C.dep[i]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            n = fr[b] - fr[a]; n = np.array([n[1], -n[0]])
            if np.dot(n, D) <= 0: continue
            q = [fr[a], fr[b], fr[b] + dd, fr[a] + dd]
            c.move_to(*P(q[0]))
            for p in q[1:]: c.line_to(*P(p))
            c.close_path()
            big = (a, b) == (2, 3)
            col = fc if big else tuple(0.72 * x for x in fc)
            c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgba(0, 0, 0, 0.45); c.set_line_width(max(0.6, min(3, hh * 0.012))); c.stroke()
            if big and hh > 16:
                A = fr[3]; ea = dd; eb = fr[2] - fr[3]
                def Q(a_, b_): return P(A + a_ * ea + b_ * eb)
                c.move_to(*Q(0.12, 0.5)); c.line_to(*Q(0.88, 0.5)); c.set_source_rgba(*pc, 0.8); c.set_line_width(max(1.5, hh * 0.012)); c.stroke()
                pa = np.array(P(A)); M0 = np.array(P(A + ea)) - pa; M1 = np.array(P(A + eb)) - pa
                for half, nval in ((0, pips[i][0]), (1, pips[i][1])):
                    for r_, c_ in LAY[nval]:
                        aa = 0.25 + 0.25 * c_; bb = half * 0.5 + 0.11 + 0.14 * r_
                        c.save(); c.transform(cairo.Matrix(M0[0], M0[1], M1[0], M1[1], *P(A + aa * ea + bb * eb)))
                        c.scale(0.12, 0.06); c.arc(0, 0, 1, 0, 6.283); c.restore(); c.set_source_rgb(*pc); c.fill()
        c.move_to(*P(fr[0]))
        for p in fr[1:]: c.line_to(*P(p))
        c.close_path(); c.set_source_rgb(*tuple(0.55 * x for x in fc)); c.fill_preserve()
        c.set_source_rgba(0, 0, 0, 0.5); c.set_line_width(max(0.6, min(3, hh * 0.012))); c.stroke()
    # HUD
    if C.T_HIT0 - 0.5 < T < C.T_END + 1.0:
        kk = max(k, 0) + 1
        al = min(ease((T - C.T_HIT0 + 0.5) / 0.4), 1 - ease((T - C.T_END - 0.5) / 0.5))
        text(c, f'DOMINO {kk} / {C.N}', 40, 660, 34, (*CREAM, al), align='l', font='Archivo Black')
        text(c, f'HEIGHT {fmt_len(C.h[kk - 1])}   ·   ×{C.h[kk - 1]:,.0f}' if C.h[kk - 1] >= 10 else f'HEIGHT {fmt_len(C.h[kk - 1])}   ·   ×{C.h[kk - 1]:.1f}',
             40, 700, 24, (*AMBER, al), align='l', weight=1)
    text(c, side, 1240, 40, 22, (*CREAM, 0.55), align='r', weight=1)
    return k

def big(c, s, y, size, col, a, font='Archivo Black'):
    if a > 0: text(c, s, 640, y, size, (*col, a), font=font, stroke=(0.08, 0.07, 0.12, 0.7 * a))

def frame(c, f):
    T = f / FPS
    if T < R1_END:
        C = C1
        scene(c, C1, T, CAM1, PIPS1, IVORY, TEAL, 'ROUND 1 · EACH ONE 1.3× BIGGER')
        big(c, 'CAN 1 CM TOPPLE A 12 M GIANT?', 90, 50, CREAM, popup_alpha(T, 0.3, 5.6))
        big(c, 'EACH DOMINO IS 1.3× BIGGER THAN THE LAST', 150, 32, AMBER, popup_alpha(T, 1.5, 5.6), font='Fira Sans')
        big(c, 'WILL THE GIANT FALL?', 100, 56, CREAM, popup_alpha(T, C.start[C.N - 3], C.T_END + 0.2))
        big(c, 'TIMBER!', 120, 90, AMBER, popup_alpha(T, C.T_END + 0.05, C.T_END + 1.6))
        big(c, 'THE LAST ONE IS 1,192× BIGGER', 90, 52, AMBER, popup_alpha(T, C.T_END + 1.9, R1_END - 0.2))
        big(c, '1 CM  →  11.9 M  ·  28 DOMINOES', 150, 34, CREAM, popup_alpha(T, C.T_END + 2.8, R1_END - 0.2), font='Fira Sans')
        if T > R1_END - 0.5:
            c.set_source_rgba(0, 0, 0, 0.6 * ease((T - R1_END + 0.5) / 0.5)); c.paint()
        return
    t = T - R2_OFF; C = C2
    if t < C2.T_END + 15:
        scene(c, C2, t, CAM2, PIPS2, TEAL, IVORY, 'ROUND 2 · EACH ONE 1.5× BIGGER')
        if t < 0.5: c.set_source_rgba(0, 0, 0, 0.6 * (1 - ease(t / 0.5))); c.paint()
        big(c, 'ROUND 2: 1.5× BIGGER EACH TIME', 90, 46, CREAM, popup_alpha(t, 0.2, 4.6))
        big(c, 'FEWER STEPS TO A GIANT?', 150, 34, AMBER, popup_alpha(t, 1.2, 4.6), font='Fira Sans')
        big(c, 'BIGGER JUMPS…', 100, 54, CREAM, popup_alpha(t, C.start[C.N - 4], C.start[C.N - 2]))
        big(c, 'HERE COMES THE GIANT', 100, 54, AMBER, popup_alpha(t, C.start[C.N - 2] + 0.2, C.T_END + 0.2))
        big(c, 'TIMBER!', 120, 90, AMBER, popup_alpha(t, C.T_END + 0.05, C.T_END + 1.6))
        big(c, 'ONLY 18 DOMINOES → 985× BIGGER', 90, 48, AMBER, popup_alpha(t, C.T_END + 1.9, C.T_END + 6.2))
    if T >= OUT0 - 0.4:
        u = T - OUT0
        if u < 0.4 or True:
            a0 = ease((u + 0.4) / 0.6)
            c.set_source_rgba(0.07, 0.07, 0.11, 0.82 * a0); c.paint()
        big(c, 'FROM 1 CM TO A BUILDING', 170, 54, CREAM, ease(u / 0.5))
        text(c, '1.3× EACH', 380, 300, 34, (*IVORY, ease((u - 0.8) / 0.5)), font='Archivo Black')
        text(c, '28 DOMINOES', 380, 360, 30, (*CREAM, ease((u - 1.1) / 0.5)), weight=1)
        text(c, 'LAST ONE 11.9 M', 380, 410, 30, (*AMBER, ease((u - 1.4) / 0.5)), weight=1)
        text(c, '1.5× EACH', 900, 300, 34, (*TEAL, ease((u - 2.0) / 0.5)), font='Archivo Black')
        text(c, '18 DOMINOES', 900, 360, 30, (*CREAM, ease((u - 2.3) / 0.5)), weight=1)
        text(c, 'LAST ONE 9.9 M', 900, 410, 30, (*AMBER, ease((u - 2.6) / 0.5)), weight=1)
        big(c, 'SMALL STEPS, GIANT RESULT', 540, 40, AMBER, ease((u - 3.6) / 0.6), font='Fira Sans')

if __name__ == '__main__':
    if STILLS:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
        for T in [2.5, 7.5, 20, 40, C1.T_END - 3, C1.T_END + 4, R2_OFF + 2, R2_OFF + 25, R2_OFF + C2.T_END + 3, OUT0 + 5]:
            frame(c, int(T * FPS)); surf.write_to_png(os.path.join(OUT, f'still_{T:06.1f}.png'))
        sys.exit()
    A = Audio(DUR)
    # D lydian-ish ascending scale -> mapped high (small) to low (big)
    SCALE = [0, 2, 4, 6, 7, 9, 11]
    def note_for(i, N):
        idx = int(round((N - 1 - i) * 20 / (N - 1)))   # 0..20 steps, big = low
        return 38 + 12 * (idx // 7) + SCALE[idx % 7]
    def chain_audio(C, off, pan_span=0.8):
        for i in range(C.N):
            t = off + C.start[i]; m = note_for(i, C.N); sz = i / (C.N - 1)
            A.add(pluck(nfreq(m), 1.2, 0.25 + 0.5 * sz), t, 0.30, -pan_span + 2 * pan_span * sz)
            A.add(bell(nfreq(m + 12), 1.0, 0.25, ratio=2.0, idx=0.8), t, 0.10 * (1 - sz) + 0.04)
            if sz > 0.5: A.add(thump(50 + 30 * (1 - sz), 0.6, 0.12 + 0.25 * sz), t, 0.15 + 0.35 * (sz - 0.5))
        A.add(thump(38, 1.6, 0.5), off + C.T_END, 0.75)
        A.add(thump(55, 1.0, 0.25), off + C.T_END + 0.02, 0.4)
        for j, m in enumerate([50, 57, 62, 66, 69, 74]):
            A.add(bell(nfreq(m), 4.0, 1.4), off + C.T_END + 1.9 + 0.08 * j, 0.16, -0.5 + 0.2 * j)
        # anticipation: soft heartbeat during the last 3 falls
        t = off + C.start[C.N - 3]
        while t < off + C.T_END - 0.3:
            A.add(thump(48, 0.4, 0.09), t, 0.25); A.add(thump(48, 0.4, 0.09), t + 0.22, 0.15); t += 0.9
    chain_audio(C1, 0.0); chain_audio(C2, R2_OFF)
    A.add(pad([nfreq(50), nfreq(57), nfreq(64)], R1_END + 0.6, 0.07, att=2.0), 0, 1)
    A.add(pad([nfreq(47), nfreq(54), nfreq(62)], R2_END - R2_OFF + 0.6, 0.07, att=1.5), R2_OFF, 1)
    for j, m in enumerate([62, 66, 69]): A.add(bell(nfreq(m + 12), 1.4, 0.5), 0.6 + 0.35 * j, 0.22)
    for j, m in enumerate([59, 62, 66]): A.add(bell(nfreq(m + 12), 1.4, 0.5), R2_OFF + 0.4 + 0.35 * j, 0.22)
    for j, m in enumerate([50, 57, 62, 66, 69, 74, 78]): A.add(bell(nfreq(m), 5.0, 2.0), OUT0 + 0.1 + 0.12 * j, 0.15, -0.6 + 0.2 * j)
    A.add(pad([nfreq(38), nfreq(50), nfreq(57), nfreq(66)], DUR - OUT0 + 0.4, 0.08, att=1.5), OUT0 - 0.4, 1)
    A.master(os.path.join(OUT, 'clip.wav')); print('audio done')
    v = Video(os.path.join(OUT, 'clip.mp4'), NF)
    for f in range(NF):
        frame(v.c, f); v.push(f)
    v.close(); print('video done', DUR)

"""Horizontal extended brachistochrone + tautochrone (1280x720, ~115 s).
R1: 4 ramps A->B(pi,2). R2: 5 ramps to a far, shallow finish B(3.6,1) (cycloid dips below B).
R3: tautochrone, 5 balls in one cycloid bowl, then cycloid vs circle bowl. Usage: python3 horizontal.py OUTDIR [--stills]"""
import sys, os, math, numpy as np, cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hv_h import *
from sim import Track, curve_straight, curve_circle, curve_dive, curve_cycloid, BX, BY, G
from scipy.optimize import brentq
from scipy.integrate import solve_ivp
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
STILLS = '--stills' in sys.argv
# palette: chalkboard green + chalk + bright balls
BG0, BG1 = (0.09, 0.15, 0.13), (0.13, 0.21, 0.18)
CHALK = (0.94, 0.95, 0.90)
TANG = (1.0, 0.58, 0.25); SKY = (0.40, 0.75, 1.0); LEMON = (0.98, 0.88, 0.35); PINK = (1.0, 0.50, 0.72); LIME = (0.55, 0.90, 0.45)
# ---------------- round 1 ----------------
TR1 = [Track(curve_straight()), Track(curve_circle()), Track(curve_dive()), Track(curve_cycloid())]
N1 = ['STRAIGHT', 'ARC', 'DIVE', 'CYCLOID']; C1 = [TANG, SKY, PINK, LIME]
# ---------------- round 2: far shallow finish ----------------
BX2, BY2 = 3.6, 1.0
thB = brentq(lambda th: (th - np.sin(th)) / (1 - np.cos(th)) - BX2, 0.5, 6.0); rB = BY2 / (1 - np.cos(thB))
def chaikin(P, it=6):
    P = np.array(P, float)
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1]); P = np.array(Q)
    return P
def dense(P, n=4000):
    d = np.hypot(*np.diff(P, axis=0).T); s = np.concatenate([[0], np.cumsum(d)]); u = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])])
def c2_straight(): u = np.linspace(0, 1, 4000); return np.column_stack([BX2 * u, BY2 * u])
def c2_circle():
    c = (BX2**2 + BY2**2) / (2 * BX2); ph = np.linspace(np.pi, np.arctan2(BY2, BX2 - c), 4000)
    return np.column_stack([c + c * np.cos(ph), c * np.sin(ph)])
def c2_cyc(): th = np.linspace(0, thB, 4000); return np.column_stack([rB * (th - np.sin(th)), rB * (1 - np.cos(th))])
def c2_dive(): return dense(chaikin([(0, 0), (0, 1.0), (0.25, 1.0), (BX2, 1.0)], 5))
def c2_deep(): return dense(chaikin([(0, 0), (0, 1.75), (2.7, 1.75), (BX2, 1.0)], 5))
TR2 = [Track(c2_straight()), Track(c2_circle()), Track(c2_dive()), Track(c2_deep()), Track(c2_cyc())]
N2 = ['STRAIGHT', 'ARC', 'DIVE', 'DEEP DIVE', 'CYCLOID']; C2 = [TANG, SKY, PINK, LEMON, LIME]
for nm, tr in zip(N1 + N2, TR1 + TR2): print(nm, round(tr.T, 3))
# ---------------- round 3: tautochrone ----------------
RC = 1.0; WT = math.sqrt(G / (4 * RC)); TQ = math.pi / (2 * WT)   # time to bottom
TH0 = [0.10 * math.pi, 0.32 * math.pi, 0.55 * math.pi, 1.55 * math.pi, 1.80 * math.pi]  # 3 left, 2 right
C3 = [TANG, SKY, LEMON, PINK, LIME]
def cyc_xy(th0, t):
    u0 = 4 * RC * math.cos(th0 / 2); u = u0 * np.cos(WT * t)
    th = 2 * np.arccos(np.clip(u / (4 * RC), -1, 1)); return RC * (th - np.sin(th)), RC * (1 - np.cos(th))
RCIRC = 4 * RC  # same small-amplitude period
def circ_sol(th0_cyc):
    hgt = 2 * RC - RC * (1 - math.cos(th0_cyc))   # height above bottom
    a0 = math.acos(1 - hgt / RCIRC) * (1 if th0_cyc < math.pi else -1)
    sol = solve_ivp(lambda t, y: [y[1], -G / RCIRC * math.sin(y[0])], (0, 12), [a0, 0], max_step=0.002, dense_output=True, rtol=1e-9)
    return sol
CS = [circ_sol(t) for t in TH0]
# ---------------- timeline ----------------
SL1 = 0.2; GO1 = 9.0; FIN1 = [GO1 + tr.T / SL1 for tr in TR1]; R1T = max(FIN1)
RT1 = R1T + 7.5              # real-speed replay
R2S = RT1 + 4.0 + 1.0        # round 2 start
SL2 = 0.2; GO2 = R2S + 7.0; FIN2 = [GO2 + tr.T / SL2 for tr in TR2]; R2T = max(FIN2)
R3S = R2T + 9.0
SL3 = 0.25; GO3 = R3S + 6.0; ARR3 = GO3 + TQ / SL3
CMP = ARR3 + 13.0            # comparison cycloid vs circle starts
GOC = CMP + 3.0; SLC = 0.6
OUTRO = GOC + 24.0
DUR = round(OUTRO + 9.0, 1); NF = int(round(DUR * FPS))
print('R2S', R2S, 'R3S', R3S, 'CMP', CMP, 'OUTRO', OUTRO, 'DUR', DUR)
BG = cairo.LinearGradient(0, 0, 0, H); BG.add_color_stop_rgb(0, *BG1); BG.add_color_stop_rgb(1, *BG0)
BR = 13

def draw_tracks(c, trs, cols, S, X0, Y0, alpha=1.0, lw=6):
    for tr, col in zip(trs, cols):
        p = tr.p[::20]
        c.move_to(X0 + p[0, 0] * S, Y0 + p[0, 1] * S)
        for q in p[1:]: c.line_to(X0 + q[0] * S, Y0 + q[1] * S)
        c.line_to(X0 + tr.p[-1, 0] * S, Y0 + tr.p[-1, 1] * S)
        c.set_source_rgba(*col, 0.85 * alpha); c.set_line_width(lw); c.set_line_cap(1); c.set_line_join(1); c.stroke()

def ball(c, x, y, col, r=BR, a=1.0):
    c.new_path()
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(*col, a); c.fill_preserve()
    c.set_source_rgba(0.05, 0.08, 0.07, 0.6 * a); c.set_line_width(3); c.stroke()
    c.arc(x - r * 0.3, y - r * 0.3, r * 0.3, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.35 * a); c.fill()

def endpoint(c, x, y, lbl):
    c.arc(x, y, 8, 0, 2 * math.pi); c.set_source_rgba(*CHALK, 1); c.fill()
    text(c, lbl, x, y - 18, 28, (*CHALK, 1), weight=1)

def race(c, T, trs, names, cols, S, X0, Y0, GO, SL, FIN, BXw, BYw, legend_x, title):
    tt = (T - GO) * SL
    draw_tracks(c, trs, cols, S, X0, Y0)
    endpoint(c, X0, Y0, 'A'); endpoint(c, X0 + BXw * S, Y0 + BYw * S, 'B')
    for i, tr in enumerate(trs):
        x, y = tr.pos(max(tt, 0)); ball(c, X0 + x * S, Y0 + y * S, cols[i])
    # legend / finish table
    order = sorted(range(len(trs)), key=lambda i: FIN[i])
    done = [i for i in order if T >= FIN[i]]
    for k, i in enumerate(range(len(trs))):
        y = 150 + 44 * k
        c.arc(legend_x, y - 9, 10, 0, 2 * math.pi); c.set_source_rgb(*cols[i]); c.fill()
        text(c, names[i], legend_x + 22, y, 26, (*CHALK, 0.9), align='l', weight=1)
        if i in done:
            place = done.index(i) + 1
            text(c, f'{place}.  {trs[i].T:.3f} s', legend_x + 350, y, 26, (*cols[i], 1), align='r', font='Archivo Black')
    if T >= GO:
        text(c, f'RACE TIME  {min(tt, max(t.T for t in trs)):.3f} s', 640, 690, 28, (*CHALK, 0.85), weight=1)

def countdown(c, T, GO):
    for k, n in enumerate(['3', '2', '1', 'GO!']):
        t0 = GO - 2.4 + 0.8 * k
        if t0 <= T < t0 + 0.8:
            u = (T - t0) / 0.8; a = 1 - ease((u - 0.6) / 0.4)
            text(c, n, 640, 380, 110 if k < 3 else 90, (*LEMON, a), font='Archivo Black', stroke=(0.05, 0.08, 0.07, 0.7 * a))

S1 = 230; X1 = 110; Y1 = 125
S2 = 215; X2 = 90; Y2 = 160
S3 = 120; X3 = 640 - math.pi * S3; Y3 = 330

def frame(c, f):
    T = f / FPS
    c.set_source(BG); c.paint()
    text(c, 'FASTEST SLIDE', 24, 704, 20, (*CHALK, 0.35), align='l')
    if T < R2S:
        a_out = 1 - ease((T - (R2S - 0.6)) / 0.6)
        text(c, 'ROUND 1', 1256, 704, 20, (*CHALK, 0.6), align='r', weight=1)
        replay = T >= R1T + 6.5 - 0.0 and T < RT1 + 3.0
        if T < RT1:
            race(c, T, TR1, N1, C1, S1, X1, Y1, GO1, SL1, FIN1, BX, BY, 900, '')
        else:
            u = T - RT1
            race(c, GO1 + u / SL1 * 1.0, TR1, N1, C1, S1, X1, Y1, GO1, SL1, FIN1, BX, BY, 900, '')
            text(c, 'REAL SPEED: THE WHOLE RACE TAKES ~1 SECOND', 640, 60, 30, (*CHALK, popup_alpha(u, 0, 4.0)), weight=1)
        text(c, 'WHICH SLIDE IS FASTEST FROM A TO B?', 640, 60, 38, (*CHALK, popup_alpha(T, 0.3, GO1 - 2.5)), font='Fira Sans', weight=1)
        text(c, 'PICK YOUR COLOR!', 640, 450, 58, (*LEMON, popup_alpha(T, 1.8, GO1 - 2.5)), font='Archivo Black', stroke=(0.05, 0.08, 0.07, 0.6 * popup_alpha(T, 1.8, GO1 - 2.5)))
        countdown(c, T, GO1)
        if GO1 <= T < R1T + 0.3: text(c, 'SLOW MOTION 5×', 640, 60, 30, (*CHALK, 0.8), weight=1)
        a = popup_alpha(T, R1T + 0.6, RT1)
        text(c, 'THE SHORTEST PATH CAME LAST!', 640, 60, 44, (*TANG, a), font='Archivo Black', stroke=(0.05, 0.08, 0.07, 0.6 * a))
        return
    if T < R3S:
        text(c, 'ROUND 2', 1256, 704, 20, (*CHALK, 0.6), align='r', weight=1)
        race(c, T, TR2, N2, C2, S2, X2, Y2, GO2, SL2, FIN2, BX2, BY2, 900, '')
        text(c, 'NEW FINISH: FAR AWAY AND ONLY A LITTLE LOWER', 640, 60, 34, (*CHALK, popup_alpha(T, R2S + 0.2, GO2 - 2.5)), weight=1)
        text(c, 'NOW WHO WINS?', 640, 120, 48, (*LEMON, popup_alpha(T, R2S + 1.6, GO2 - 2.5)), font='Archivo Black')
        countdown(c, T, GO2)
        if GO2 <= T < R2T + 0.3: text(c, 'SLOW MOTION 5×', 640, 60, 30, (*CHALK, 0.8), weight=1)
        a = popup_alpha(T, R2T + 0.6, R3S)
        text(c, 'THE WINNER DIPS BELOW THE FINISH!', 640, 60, 42, (*LIME, a), font='Archivo Black', stroke=(0.05, 0.08, 0.07, 0.6 * a))
        a = popup_alpha(T, R2T + 2.4, R3S)
        text(c, 'going deeper buys speed, the cycloid balances it perfectly', 640, 110, 26, (*CHALK, 0.8 * a))
        return
    if T < CMP:
        text(c, 'ROUND 3 · TAUTOCHRONE', 1256, 704, 20, (*CHALK, 0.6), align='r', weight=1)
        th = np.linspace(0, 2 * math.pi, 240); xs = X3 + RC * (th - np.sin(th)) * S3 * 1.0; ys = Y3 + RC * (1 - np.cos(th)) * S3
        S = S3 * 1.0
        c.move_to(xs[0], ys[0])
        for x, y in zip(xs[1:], ys[1:]): c.line_to(x, y)
        c.set_source_rgba(*CHALK, 0.9); c.set_line_width(7); c.stroke()
        tt = max(T - GO3, 0) * SL3
        for i, t0 in enumerate(TH0):
            x, y = cyc_xy(t0, tt); ball(c, X3 + x * S, Y3 + y * S - BR, C3[i])
        text(c, '5 BALLS, 5 HEIGHTS, ONE CYCLOID BOWL', 640, 60, 34, (*CHALK, popup_alpha(T, R3S + 0.2, GO3)), weight=1)
        text(c, 'WHO REACHES THE BOTTOM FIRST?', 640, 120, 46, (*LEMON, popup_alpha(T, R3S + 1.5, ARR3)), font='Archivo Black')
        a = popup_alpha(T, ARR3 - 0.05, CMP)
        text(c, 'ALL 5 AT ONCE!', 640, 120, 64, (*LIME, a), font='Archivo Black', stroke=(0.05, 0.08, 0.07, 0.6 * a))
        if T >= GO3: text(c, 'SLOW MOTION 4×', 640, 690, 26, (*CHALK, 0.7), weight=1)
        return
    # comparison: cycloid (left) vs circle (right)
    tt = max(T - GOC, 0) * SLC
    if T < OUTRO:
        aa = ease((T - CMP) / 0.6)
        for side, (cx0, lbl) in enumerate([(70, 'CYCLOID BOWL'), (670, 'CIRCULAR BOWL')]):
            S = 86; Yb = 300
            if side == 0:
                th = np.linspace(0, 2 * math.pi, 200); xs = cx0 + RC * (th - np.sin(th)) * S; ys = Yb + RC * (1 - np.cos(th)) * S
            else:
                a0 = math.acos(1 - 2 * RC / RCIRC); ph = np.linspace(-a0, a0, 200)
                cxm = cx0 + math.pi * RC * S; xs = cxm + RCIRC * np.sin(ph) * S; ys = Yb + 2 * RC * S - RCIRC * (1 - np.cos(ph)) * S
                ys = Yb + 2 * RC * S - (RCIRC * (1 - np.cos(ph))) * S
                ys = Yb + 2 * RC * S - (2 * RC * S) + (2 * RC - RCIRC * (1 - np.cos(ph))) * S * 0 + RCIRC * (1 - np.cos(ph)) * 0
                ys = Yb + 2 * RC * S - RCIRC * (1 - np.cos(ph)) * S * 0 - 0
                ys = Yb + (2 * RC - RCIRC * (1 - np.cos(ph))) * S
            c.move_to(xs[0], ys[0])
            for x, y in zip(xs[1:], ys[1:]): c.line_to(x, y)
            c.set_source_rgba(*CHALK, 0.9 * aa); c.set_line_width(6); c.stroke()
            text(c, lbl, cx0 + math.pi * RC * S, 560, 30, (*(LIME if side == 0 else TANG), aa), weight=1)
            for i, t0 in enumerate(TH0):
                if side == 0:
                    x, y = cyc_xy(t0, tt); px, py = cx0 + x * S, Yb + y * S
                else:
                    a_ = CS[i].sol(tt)[0]; px = cxm + RCIRC * math.sin(a_) * S; py = Yb + (2 * RC - RCIRC * (1 - math.cos(a_))) * S
                ball(c, px, py - 11, C3[i], r=11, a=aa)
        text(c, 'SAME TEST IN A CIRCULAR BOWL', 640, 70, 38, (*CHALK, popup_alpha(T, CMP + 0.2, GOC + 4)), weight=1)
        a = popup_alpha(T, GOC + 5.5, OUTRO)
        text(c, 'CYCLOID: STILL TOGETHER', 330, 640, 30, (*LIME, a), font='Archivo Black')
        text(c, 'CIRCLE: DRIFTING APART', 950, 640, 30, (*TANG, a), font='Archivo Black')
        if T >= GOC: text(c, 'SLOW MOTION', 640, 120, 24, (*CHALK, 0.6), weight=1)
        return
    u = T - OUTRO
    text(c, 'THE CYCLOID', 640, 230, 80, (*LIME, ease(u / 0.6)), font='Archivo Black')
    text(c, 'FASTEST PATH  ✓', 640, 340, 44, (*CHALK, ease((u - 1.0) / 0.5)), font='DejaVu Sans', weight=1)
    text(c, 'SAME ARRIVAL TIME FROM ANY HEIGHT  ✓', 640, 410, 44, (*CHALK, ease((u - 2.0) / 0.5)), font='DejaVu Sans', weight=1)
    th = np.linspace(0, math.pi, 100); xs = 440 + (th - np.sin(th)) * 127; ys = 470 + (1 - np.cos(th)) * 60
    c.move_to(xs[0], ys[0])
    for x, y in zip(xs[1:], ys[1:]): c.line_to(x, y)
    c.set_source_rgba(*LIME, 0.8 * ease((u - 3) / 0.6)); c.set_line_width(6); c.stroke()

if __name__ == '__main__':
    if STILLS:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
        for T in [3, GO1 + 3, RT1 - 1, GO2 + 4.5, R2T + 3, ARR3 + 1, GOC + 8, OUTRO + 4]:
            frame(c, int(T * FPS)); surf.write_to_png(os.path.join(OUT, f'still_{T:06.1f}.png'))
        sys.exit()
    A = Audio(DUR); rng = np.random.default_rng(5)
    # E dorian-ish pentatonic notes per ball
    NOTE = [64, 67, 69, 71, 74, 76]
    def roll_ticks(tr, GO, SL, note, pan, nt=14, t_end=None):
        marks = np.linspace(0, tr.L, nt + 1)[1:-1]
        tm = np.interp(marks, tr.ss, tr.ts)
        for k, t in enumerate(tm):
            A.add(pluck(nfreq(note + 12 * (k % 2 == 1) * 0), 0.25, 0.06), GO + t / SL, 0.18, pan)
    def race_audio(trs, GO, SL, FIN, t_start, t_end, root):
        for k in range(3): A.add(pluck(nfreq(root), 0.6, 0.15), GO - 2.4 + 0.8 * k, 0.4)
        A.add(bell(nfreq(root + 12), 1.0, 0.3), GO - 0.0, 0.35)
        for i, tr in enumerate(trs):
            roll_ticks(tr, GO, SL, NOTE[i] , -0.6 + 1.2 * i / (len(trs) - 1))
        order = sorted(range(len(trs)), key=lambda i: FIN[i])
        for p, i in enumerate(order):
            A.add(bell(nfreq([76, 74, 71, 69, 67][p]), 1.6, 0.6), FIN[i], 0.35 - 0.04 * p, -0.6 + 1.2 * i / (len(trs) - 1))
            A.add(thump(70, 0.4, 0.1), FIN[i], 0.25)
        A.add(pad([nfreq(root - 12), nfreq(root - 5), nfreq(root)], t_end - t_start, 0.06), t_start, 1)
    race_audio(TR1, GO1, SL1, FIN1, 0, RT1, 52)
    # real speed replay ticks
    for i, tr in enumerate(TR1):
        A.add(bell(nfreq(NOTE[i] + 12), 0.8, 0.3), RT1 + tr.T, 0.2, -0.6 + 0.4 * i)
    A.add(pad([nfreq(45), nfreq(52), nfreq(57)], R2S - RT1 + 0.5, 0.06), RT1, 1)
    race_audio(TR2, GO2, SL2, FIN2, R2S, R3S, 50)
    for j, m in enumerate([62, 66, 69, 74]): A.add(bell(nfreq(m), 2.0, 0.8), R2T + 0.6 + 0.12 * j, 0.22)
    # round 3: tick at release, chord on every bottom pass
    A.add(pad([nfreq(40), nfreq(47), nfreq(52)], CMP - R3S + 0.5, 0.06), R3S, 1)
    A.add(pluck(nfreq(52), 0.6, 0.2), GO3, 0.4)
    k = 0; t = ARR3
    while t < CMP:
        for j, m in enumerate([64, 68, 71, 76, 80]): A.add(bell(nfreq(m), 1.6, 0.6), t, 0.12, -0.6 + 0.3 * j)
        t += TQ * 2 / SL3
    # comparison: per ball bottom passes (circle) vs chord (cycloid)
    A.add(pad([nfreq(45), nfreq(52), nfreq(57)], OUTRO - CMP + 0.5, 0.06), CMP, 1)
    t = GOC + TQ / SLC
    while t < OUTRO:
        for j, m in enumerate([64, 68, 71, 76, 80]): A.add(bell(nfreq(m), 1.2, 0.4), t, 0.08, -0.8)
        t += 2 * TQ / SLC
    ts = np.linspace(0, 12, 120001)
    for i, sol in enumerate(CS):
        a = sol.sol(ts)[0]; zc = ts[1:][np.sign(a[1:]) != np.sign(a[:-1])]
        for z in zc:
            tz = GOC + z / SLC
            if tz < OUTRO: A.add(pluck(nfreq([64, 68, 71, 76, 80][i]), 0.5, 0.15), tz, 0.22, 0.6)
    for j, m in enumerate([52, 59, 64, 68, 71, 76]): A.add(bell(nfreq(m), 5.0, 1.8), OUTRO + 0.06 * j, 0.18, -0.5 + 0.2 * j)
    for k, tt in enumerate([1.0, 2.0]): A.add(bell(nfreq(83 + 2 * k), 1.0, 0.4), OUTRO + tt, 0.2)
    A.add(pad([nfreq(40), nfreq(52), nfreq(56), nfreq(59)], DUR - OUTRO, 0.08), OUTRO, 1)
    A.master(os.path.join(OUT, 'clip.wav')); print('audio done')
    v = Video(os.path.join(OUT, 'clip.mp4'), NF)
    for f in range(NF):
        frame(v.c, f); v.push(f)
    v.close(); print('video done', DUR)

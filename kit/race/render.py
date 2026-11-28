import numpy as np, cairo, subprocess, sys, math, pickle, os
from sim import *
SEED = int(os.environ.get('SEED', 4))
S = simulate(SEED, T=45)
C = S['C']; F = S['frames']; done = S['done']; order = S['order']
FIN = C['finish']
T_WIN = done[order[0]]
T_LAST = done[order[-1]]
TEND = T_LAST + 4.6
NF = int(TEND * FPS)
NAMES = ['RED', 'YELLOW', 'TEAL', 'PURPLE']
COL = [(0.92, 0.29, 0.24), (0.97, 0.74, 0.12), (0.07, 0.62, 0.58), (0.47, 0.32, 0.82)]
PAPER = (0.965, 0.935, 0.875); INK = (0.16, 0.15, 0.20)
Q_T = T_WIN - 4.5           # question appears before climax
events = S['events']
rng = np.random.default_rng(11)

# camera path (precomputed, smoothed)
cam = np.zeros(NF)
cy = 0.0
for f in range(NF):
    fi = min(f, len(F) - 1); t = f / FPS
    ys = [F[fi, i, 1] for i in range(4) if done[i] is None or done[i] > t]
    lead = max(ys) if ys else FIN
    if any(d is not None and d <= t for d in done): lead = FIN + 400
    target = min(max(lead - 820, 0), FIN - 1100)
    cy += (target - cy) * (0.12 if f else 1)
    cam[f] = cy

def leader(t, fi):
    fin = [i for i in order if done[i] <= t]
    if fin: return fin[0]
    return int(np.argmax(F[fi, :, 1]))

peg_hits = {}; bump_hits = {}; bar_hits = {}
for (t, k, i, sp, h) in events:
    if k == 'peg': peg_hits.setdefault(h, []).append((t, i))
    if k == 'bump': bump_hits.setdefault(h, []).append((t, i))
    if k == 'bar': bar_hits.setdefault(h, []).append((t, i))
def recent(lst, t, dur):
    best = None
    for (te, i) in lst or []:
        if 0 <= t - te < dur: best = (1 - (t - te) / dur, i)
    return best

conf = [(rng.uniform(0, W), rng.uniform(-500, -20), rng.normal(0, 70), rng.uniform(260, 560), rng.uniform(0, 6.28), rng.normal(0, 7), rng.uniform(12, 24), rng.random()) for _ in range(240)]

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)

def text(s, x, y, size, rgb, weight=1, align='c', outline=None, alpha=1):
    c.select_font_face("Inter", 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > W - 120: size *= (W - 120) / e.width; c.set_font_size(size); e = c.text_extents(s)
    xx = x - e.width / 2 - e.x_bearing if align == 'c' else (x - e.x_bearing if align == 'l' else x - e.width - e.x_bearing)
    c.move_to(xx, y); c.text_path(s)
    if outline:
        c.set_source_rgba(*outline, alpha); c.set_line_width(12); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, alpha); c.fill()
    return e

def ball(x, y, col, r=BR, a=1):
    c.set_source_rgba(0, 0, 0, 0.18 * a); c.arc(x + 4, y + 6, r, 0, 6.283); c.fill()
    c.set_source_rgba(*[v * 0.6 for v in col], a); c.arc(x, y, r, 0, 6.283); c.fill()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, 1, x, y, r)
    g.add_color_stop_rgba(0, *[min(1, v + 0.35) for v in col], a); g.add_color_stop_rgba(1, *col, a)
    c.set_source(g); c.arc(x, y, r - 3, 0, 6.283); c.fill()
    c.set_source_rgba(1, 1, 1, 0.75 * a); c.arc(x - r * 0.35, y - r * 0.38, r * 0.22, 0, 6.283); c.fill()

def rrect(x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -1.5708, 0); c.arc(x + w - r, y + h - r, r, 0, 1.5708)
    c.arc(x + r, y + h - r, r, 1.5708, 3.1416); c.arc(x + r, y + r, r, 3.1416, 4.7124); c.close_path()

def frame(f):
    t = f / FPS; fi = min(f, len(F) - 1); P = F[fi]; cy = cam[f]
    c.set_source_rgb(*PAPER); c.paint()
    # dotted paper grid (scrolls with world)
    c.set_source_rgba(*INK, 0.08)
    off = -(cy % 60)
    for yy in np.arange(off, H, 60):
        for xx in range(30, W, 60):
            c.arc(xx, yy, 2.2, 0, 6.283); c.fill()
    c.save(); c.translate(0, -cy)
    # finish line (checkered)
    sq = 30
    for k, xx in enumerate(range(XL, XR, sq)):
        for r in range(2):
            c.set_source_rgb(*(INK if (k + r) % 2 else (1, 1, 1))); c.rectangle(xx, FIN - sq + r * sq, sq, sq); c.fill()
    text('FINISH', W / 2, FIN - 50, 44, INK, 1)
    # podium tray
    c.set_source_rgba(*INK, 0.08); rrect(XL + 20, FIN + 180, XR - XL - 40, 170, 30); c.fill()
    # segments
    c.set_line_cap(1); c.set_source_rgb(*INK); c.set_line_width(10)
    for (x1, y1, x2, y2) in C['segs']:
        if y2 < cy - 100 and y1 < cy - 100: continue
        if y1 > cy + H + 100 and y2 > cy + H + 100: continue
        c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()
    # pegs
    for h, (x, y, r) in enumerate(C['pegs']):
        if not (cy - 50 < y < cy + H + 50): continue
        hh = recent(peg_hits.get(h), t, 0.45)
        if hh:
            a, i = hh
            c.set_source_rgba(*COL[i], 0.35 * a); c.arc(x, y, r + 16 * a + 4, 0, 6.283); c.fill()
            c.set_source_rgb(*[INK[k] * (1 - a) + COL[i][k] * a for k in range(3)])
        else:
            c.set_source_rgb(*INK)
        c.arc(x, y, r, 0, 6.283); c.fill()
    # bumpers
    for h, (x, y, r) in enumerate(C['bumpers']):
        hh = recent(bump_hits.get(h), t, 0.35)
        a = hh[0] if hh else 0
        rr = r + 7 * a
        c.set_source_rgb(*INK); c.arc(x, y, rr, 0, 6.283); c.fill()
        c.set_source_rgb(*(COL[hh[1]] if hh else (0.98, 0.55, 0.45))); c.arc(x, y, rr - 9, 0, 6.283); c.fill()
        c.set_source_rgb(*PAPER); c.arc(x, y, (rr - 9) * 0.4, 0, 6.283); c.fill()
    # spinning bars
    for bi, (bx, by, ln, om, ph) in enumerate(C['bars']):
        ang = ph + om * t; ux, uy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        hh = recent(bar_hits.get(bi), t, 0.3)
        c.set_line_width(18); c.set_source_rgb(*INK); c.move_to(bx - ux, by - uy); c.line_to(bx + ux, by + uy); c.stroke()
        if hh:
            c.set_line_width(8); c.set_source_rgba(*COL[hh[1]], hh[0]); c.move_to(bx - ux, by - uy); c.line_to(bx + ux, by + uy); c.stroke()
        c.set_source_rgb(*PAPER); c.arc(bx, by, 6, 0, 6.283); c.fill()
    # trails
    for i in range(4):
        if done[i] is not None and done[i] <= t: continue
        for k in range(1, 9):
            j = fi - k
            if j < 0: break
            c.set_source_rgba(*COL[i], 0.22 * (1 - k / 9)); c.arc(F[j, i, 0], F[j, i, 1], BR * (1 - k / 14), 0, 6.283); c.fill()
    # balls
    for i in range(4):
        ball(P[i, 0], P[i, 1], COL[i])
    # podium labels
    for rank, i in enumerate(order):
        if done[i] <= t:
            a = min(1, (t - done[i]) / 0.3)
            x = XL + 150 + 235 * rank
            text(['1ST', '2ND', '3RD', '4TH'][rank], x, FIN + 225, 34, INK, 1, alpha=a)
    c.restore()
    # off-screen arrows (balls above view)
    for i in range(4):
        y = P[i, 1] - cy
        if y < 200 and not (done[i] is not None and done[i] <= t):
            x = P[i, 0]
            c.set_source_rgb(*COL[i]); c.move_to(x, 205); c.line_to(x - 18, 235); c.line_to(x + 18, 235); c.close_path(); c.fill()
    # race tracker (right edge)
    tx, ty0, ty1 = W - 34, 380, 1500
    c.set_source_rgba(*INK, 0.25); c.set_line_width(6); c.move_to(tx, ty0); c.line_to(tx, ty1); c.stroke()
    c.set_source_rgb(*INK); c.rectangle(tx - 14, ty1, 28, 8); c.fill()
    for i in range(4):
        prog = min(1, max(0, (P[i, 1] - 120) / (FIN - 120)))
        if done[i] is not None and done[i] <= t: prog = 1
        ball(tx, ty0 + (ty1 - ty0) * prog, COL[i], r=13)
    # top header
    band = 0 if t < 3.4 else min(1, (t - 3.4) / 0.4)
    if band:
        hb = 200 if t < T_WIN else 250
        g = cairo.LinearGradient(0, 210, 0, 210 + hb + 40)
        g.add_color_stop_rgba(0, *PAPER, 0.92 * band); g.add_color_stop_rgba(0.8, *PAPER, 0.92 * band); g.add_color_stop_rgba(1, *PAPER, 0)
        c.set_source(g); c.rectangle(0, 210, W - 70, hb + 40); c.fill()
    if t < 3.4:
        a = min(1, t / 0.25) * min(1, (3.4 - t) / 0.4)
        c.set_source_rgba(*PAPER, 0.9 * a); rrect(60, 1170, W - 120, 340, 40); c.fill()
        c.set_source_rgba(*INK, a); c.set_line_width(5); rrect(60, 1170, W - 120, 340, 40); c.stroke()
        text('PICK YOUR COLOR', W / 2, 1280, 92, INK, 1, alpha=a)
        for i in range(4):
            x = 170 + 247 * i
            pop = min(1, max(0, (t - 0.3 - 0.25 * i) / 0.25))
            ball(x, 1370, COL[i], r=34 * pop + 0.01, a=a)
            text(NAMES[i], x, 1455, 34, COL[i], 1, alpha=a * pop)
    else:
        text('MARBLE RACE', W / 2, 300, 50, INK, 1, alpha=min(1, (t - 3.4) / 0.4) * (0 if t > Q_T else 1))
    # question before the climax
    if Q_T <= t < T_WIN:
        a = min(1, (t - Q_T) / 0.3)
        sc = 1 + 0.04 * math.sin(t * 9)
        c.save(); c.translate(W / 2, 300); c.scale(sc, sc)
        text('WHO TAKES IT?', 0, 10, 100, (1, 1, 1), 1, outline=INK, alpha=a)
        c.restore()
    # winner banner
    if t >= T_WIN:
        wi = order[0]; a = min(1, (t - T_WIN) / 0.25)
        pop = 1 + 0.25 * max(0, 1 - (t - T_WIN) / 0.3)
        c.save(); c.translate(W / 2, 330); c.scale(pop, pop)
        text(NAMES[wi] + ' WINS!', 0, 0, 130, COL[wi], 1, outline=INK, alpha=a)
        c.restore()
        if order and len(order) > 1:
            m = done[order[1]] - done[order[0]]
            text('by %.2f seconds' % m, W / 2, 420, 44, INK, 0, alpha=a)
        # confetti
        for (x0, y0, vx, vy, ph, om, sz, cc) in conf:
            tt = t - T_WIN; x = x0 + vx * tt; y = y0 + vy * tt
            if y > H + 30: continue
            col = COL[wi] if cc < 0.55 else (COL[int(cc * 7) % 4] if cc < 0.85 else (1, 1, 1))
            c.save(); c.translate(x, y); c.rotate(ph + om * tt); c.scale(1, abs(math.cos(ph * 3 + tt * 5)) + 0.2)
            c.set_source_rgb(*col); c.rectangle(-sz / 2, -sz / 4, sz, sz / 2); c.fill(); c.restore()
    # bottom HUD
    c.set_source_rgba(*INK, 0.9); rrect(90, 1640, W - 180, 130, 40); c.fill()
    tt = min(t, T_WIN)
    text('%d:%04.1f' % (int(tt) // 60, tt % 60), 150, 1725, 58, PAPER, 1, align='l')
    li = leader(t, fi)
    lab = 'WINNER' if t >= T_WIN else 'LEADER'
    text(lab, 640, 1722, 40, (0.75, 0.73, 0.70), 1, align='r')
    ball(690, 1705, COL[li], r=24)
    text(NAMES[li], 730, 1722, 46, COL[li], 1, align='l')
    # fade
    if t > TEND - 1.0:
        c.set_source_rgba(0, 0, 0, min(1, (t - (TEND - 1.0)) / 1.0)); c.paint()

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'keys':
        for tk in [0.5, 2.0, 9.0, Q_T + 1, T_WIN + 1.2, TEND - 1.5]:
            frame(int(tk * FPS)); surf.write_to_png('key_%05.1f.png' % tk)
        print('TWIN', T_WIN, 'TEND', TEND, 'order', order)
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-i', sys.argv[2], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mode], stdin=subprocess.PIPE)
        for f in range(NF):
            frame(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait()

# Landscape extended marble race: 6 marbles, 3-race grand prix on a wide zig-zag course (race 2 mirrored),
# points 6-5-4-3-2-1, live leader + standings, champion at the end.
# usage: python3 horizontal.py keys|render [outdir]   -> clip.mp4 + clip.wav
import numpy as np, cairo, subprocess, sys, math, wave, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marble_sim_h import simulate, XL, XR, BR, tray_pos
W, H, FPS = 1280, 720, 30
OUT = sys.argv[2] if len(sys.argv) > 2 else '.'
RACES = [(1, False), (2, True), (10, False)]
SIMS = [simulate(sd, mirror=m) for sd, m in RACES]
PTS = [6, 5, 4, 3, 2, 1]
NAMES = ['RED', 'ORANGE', 'LIME', 'CYAN', 'BLUE', 'PINK']
COL = [(0.96, 0.30, 0.36), (1.0, 0.60, 0.18), (0.62, 0.88, 0.27), (0.22, 0.82, 0.90), (0.38, 0.50, 1.0), (1.0, 0.47, 0.80)]
BG0 = (0.10, 0.12, 0.18); BG1 = (0.05, 0.06, 0.10); LINE = (0.84, 0.86, 0.92); FG = (0.94, 0.95, 0.97)
S = 0.66; OX = 20; VIEWH = H / S
FONT = 'Fira Sans'

# ---------- timeline ----------
segs = []   # (kind, race, t0, dur)
t = 0.0
PRE = [3.5, 2.5, 2.5]
for k, Sm in enumerate(SIMS):
    segs.append(('pre', k, t, PRE[k])); t += PRE[k]
    d = len(Sm['frames']) / FPS
    segs.append(('race', k, t, d)); t += d
    segs.append(('res', k, t, 4.5)); t += 4.5
segs.append(('champ', 2, t, 6.5)); t += 6.5
TOTAL = round(t * FPS) / FPS; NF = int(round(TOTAL * FPS))
print('TOTAL', TOTAL)
# points
tot_after = []; P = np.zeros(6, int)
for Sm in SIMS:
    for r, i in enumerate(Sm['order']): P[i] += PTS[r]
    tot_after.append(P.copy())
CHAMP = int(np.argmax(P)); print('points', P, 'champ', NAMES[CHAMP], [Sm['order'] for Sm in SIMS])

def seg_at(f):
    tt = f / FPS
    for s in segs:
        if s[2] <= tt < s[2] + s[3] + 1e-9: return s, tt - s[2]
    return segs[-1], tt - segs[-1][2]

# camera per race
CAMS = []
for Sm in SIMS:
    Fr = Sm['frames']; fin = Sm['C']['finish']; done = Sm['done']
    cam = np.zeros(len(Fr)); cy = 0.0
    for f in range(len(Fr)):
        tt = f / FPS
        ys = [Fr[f, i, 1] for i in range(6) if done[i] is None or done[i] > tt]
        lead = max(ys) if ys else fin + 400
        target = min(max(lead - 0.6 * VIEWH, -60), fin + 400 - VIEWH)
        cy += (target - cy) * (0.10 if f else 1); cam[f] = cy
    CAMS.append(cam)

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -1.5708, 0); c.arc(x + w - r, y + h - r, r, 0, 1.5708)
    c.arc(x + r, y + h - r, r, 1.5708, 3.1416); c.arc(x + r, y + r, r, 3.1416, 4.7124); c.close_path()

def text(c, s, x, y, size, rgb, alpha=1, weight=1, align='c', outline=False):
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    xx = x - e.width / 2 - e.x_bearing if align == 'c' else (x - e.x_bearing if align == 'l' else x - e.width - e.x_bearing)
    c.move_to(xx, y)
    if outline:
        c.text_path(s); c.set_source_rgba(0, 0, 0, 0.55 * alpha); c.set_line_width(6); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*rgb, alpha); c.fill()
    else:
        c.set_source_rgba(*rgb, alpha); c.show_text(s)

def ball(c, x, y, col, r, a=1):
    c.set_source_rgba(*[v * 0.55 for v in col], a); c.arc(x, y, r, 0, 6.283); c.fill()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, 1, x, y, r)
    g.add_color_stop_rgba(0, *[min(1, v + 0.35) for v in col], a); g.add_color_stop_rgba(1, *col, a)
    c.set_source(g); c.arc(x, y, r * 0.86, 0, 6.283); c.fill()
    c.set_source_rgba(1, 1, 1, 0.7 * a); c.arc(x - r * 0.33, y - r * 0.36, r * 0.22, 0, 6.283); c.fill()

def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)

HITS = []
for Sm in SIMS:
    hh = {'peg': {}, 'bump': {}, 'bar': {}}
    for (te, kd, i, sp, h) in Sm['events']:
        if kd in hh: hh[kd].setdefault(h, []).append((te, i))
    HITS.append(hh)
def recent(lst, tt, dur):
    best = None
    for (te, i) in lst or []:
        if 0 <= tt - te < dur: best = (1 - (tt - te) / dur, i)
        if te > tt: break
    return best

grad = cairo.LinearGradient(0, 0, 0, H); grad.add_color_stop_rgb(0, *BG0); grad.add_color_stop_rgb(1, *BG1)
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
c.set_line_cap(1); c.set_line_join(1)
rng = np.random.default_rng(5)
conf = [(rng.uniform(0, 1100), rng.uniform(-400, -10), rng.normal(0, 50), rng.uniform(180, 380), rng.uniform(0, 6.28), rng.normal(0, 6), rng.uniform(12, 20), rng.random()) for _ in range(70)]

def world(k, fi, rt):
    Sm = SIMS[k]; C = Sm['C']; Fr = Sm['frames']; done = Sm['done']; P_ = Fr[fi]; cy = CAMS[k][fi]; fin = C['finish']
    c.save(); c.translate(OX, 0); c.scale(S, S); c.translate(-XL, -cy)
    # faint world dots
    c.set_source_rgba(*LINE, 0.06)
    y0 = math.floor(cy / 90) * 90
    for yy in np.arange(y0, cy + VIEWH + 90, 90):
        for xx in range(XL + 45, XR, 90): c.arc(xx, yy, 3.5, 0, 6.283); c.fill()
    # finish
    if fin - 80 < cy + VIEWH:
        sq = 40
        for j, xx in enumerate(range(XL, XR, sq)):
            for r in range(2):
                c.set_source_rgb(*((0.12, 0.12, 0.15) if (j + r) % 2 else (0.92, 0.92, 0.95))); c.rectangle(xx, fin - sq + r * sq, sq, sq); c.fill()
        text(c, 'FINISH', (XL + XR) / 2, fin - 70, 60, FG)
        c.set_source_rgba(*LINE, 0.08); rrect(c, XL + 40, fin + 170, XR - XL - 80, 170, 40); c.fill()
    c.set_source_rgb(*LINE); c.set_line_width(10)
    for (x1, y1, x2, y2) in C['segs']:
        if max(y1, y2) < cy - 50 or min(y1, y2) > cy + VIEWH + 50: continue
        c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()
    hh = HITS[k]
    for h, (x, y, r) in enumerate(C['pegs']):
        if not (cy - 40 < y < cy + VIEWH + 40): continue
        q = recent(hh['peg'].get(h), rt, 0.45)
        if q:
            a, i = q
            c.set_source_rgba(*COL[i], 0.35 * a); c.arc(x, y, r + 14 * a + 4, 0, 6.283); c.fill()
            c.set_source_rgb(*[LINE[j] * (1 - a) + COL[i][j] * a for j in range(3)])
        else: c.set_source_rgb(*LINE)
        c.arc(x, y, r, 0, 6.283); c.fill()
    for h, (x, y, r) in enumerate(C['bumpers']):
        if not (cy - 80 < y < cy + VIEWH + 80): continue
        q = recent(hh['bump'].get(h), rt, 0.35); a = q[0] if q else 0; rr = r + 6 * a
        c.set_source_rgb(*LINE); c.arc(x, y, rr, 0, 6.283); c.fill()
        c.set_source_rgb(*(COL[q[1]] if q else (0.98, 0.78, 0.30))); c.arc(x, y, rr - 9, 0, 6.283); c.fill()
        c.set_source_rgb(*BG0); c.arc(x, y, (rr - 9) * 0.4, 0, 6.283); c.fill()
    for bi, (bx, by, ln, om, ph) in enumerate(C['bars']):
        if not (cy - 200 < by < cy + VIEWH + 200): continue
        ang = ph + om * rt; ux, uy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        q = recent(hh['bar'].get(bi), rt, 0.3)
        c.set_line_width(18); c.set_source_rgb(*LINE); c.move_to(bx - ux, by - uy); c.line_to(bx + ux, by + uy); c.stroke()
        if q:
            c.set_line_width(8); c.set_source_rgba(*COL[q[1]], q[0]); c.move_to(bx - ux, by - uy); c.line_to(bx + ux, by + uy); c.stroke()
        c.set_source_rgb(*BG0); c.arc(bx, by, 6, 0, 6.283); c.fill()
    for i in range(6):
        if done[i] is not None and done[i] <= rt: continue
        for kk in range(1, 8):
            j = fi - kk
            if j < 0: break
            c.set_source_rgba(*COL[i], 0.22 * (1 - kk / 8)); c.arc(Fr[j, i, 0], Fr[j, i, 1], BR * (1 - kk / 13), 0, 6.283); c.fill()
    for i in range(6): ball(c, P_[i, 0], P_[i, 1], COL[i], BR)
    lead = leader(k, fi, rt)
    if rt > 0 and lead is not None and not (done[lead] is not None and done[lead] <= rt):
        x, y = P_[lead]
        c.set_source_rgb(1, 0.85, 0.3)
        c.move_to(x, y - BR - 14); c.line_to(x - 16, y - BR - 40); c.line_to(x + 16, y - BR - 40); c.close_path(); c.fill()
    for rank, i in enumerate(Sm['order']):
        if done[i] <= rt:
            tx, ty = tray_pos(rank, fin)
            text(c, ['1ST', '2ND', '3RD', '4TH', '5TH', '6TH'][rank], tx, ty - 50, 40, FG, min(1, (rt - done[i]) / 0.3))
    c.restore()
    for i in range(6):
        if done[i] is not None and done[i] <= rt: continue
        sy = (P_[i, 1] - cy) * S
        if sy < 0:
            sx = OX + (P_[i, 0] - XL) * S
            c.set_source_rgb(*COL[i]); c.move_to(sx, 6); c.line_to(sx - 11, 24); c.line_to(sx + 11, 24); c.close_path(); c.fill()

def leader(k, fi, rt):
    Sm = SIMS[k]; done = Sm['done']
    fins = [i for i in Sm['order'] if done[i] <= rt]
    if fins: return fins[0]
    return int(np.argmax(Sm['frames'][fi, :, 1]))

def live_order(k, fi, rt):
    Sm = SIMS[k]; done = Sm['done']
    fins = [i for i in Sm['order'] if done[i] <= rt]
    rest = sorted([i for i in range(6) if i not in fins], key=lambda i: -Sm['frames'][fi, i, 1])
    return fins + rest

def sidebar(k, order, pts_before, title, sub):
    x0 = 1112
    c.set_source_rgba(0.03, 0.04, 0.07, 0.75); rrect(c, x0, 10, 158, 700, 18); c.fill()
    text(c, title, x0 + 79, 46, 26, FG)
    text(c, sub, x0 + 79, 74, 20, FG, 0.65, 0)
    for r, i in enumerate(order):
        y = 112 + r * 70
        if r == 0:
            c.set_source_rgba(*COL[i], 0.22); rrect(c, x0 + 8, y - 26, 142, 60, 12); c.fill()
        text(c, str(r + 1), x0 + 22, y + 12, 24, FG, 0.7, 1)
        ball(c, x0 + 52, y + 4, COL[i], 13)
        text(c, NAMES[i], x0 + 72, y + 2, 20, COL[i], 1, 1, 'l')
        text(c, f'{pts_before[i]} pts', x0 + 72, y + 26, 20, FG, 0.6, 0, 'l')

def results_panel(k, a):
    Sm = SIMS[k]; order = Sm['order']; done = Sm['done']
    c.set_source_rgba(0.03, 0.04, 0.07, 0.92 * a); rrect(c, 180, 70, 760, 590, 30); c.fill()
    c.set_source_rgba(*LINE, 0.35 * a); c.set_line_width(3); rrect(c, 180, 70, 760, 590, 30); c.stroke()
    text(c, 'FINAL RACE RESULTS' if k == 2 else f'RACE {k + 1} RESULTS', 560, 130, 40, FG, a)
    for r, i in enumerate(order):
        y = 200 + r * 74
        text(c, ['1ST', '2ND', '3RD', '4TH', '5TH', '6TH'][r], 240, y + 12, 28, FG, a * 0.8, 1, 'l')
        ball(c, 345, y, COL[i], 20, a)
        text(c, NAMES[i], 380, y + 12, 30, COL[i], a, 1, 'l')
        gap = '' if r == 0 else f'+{done[i] - done[order[0]]:.2f} s'
        text(c, gap if r else f'{done[i]:.2f} s', 650, y + 12, 24, FG, a * 0.7, 0, 'r')
        text(c, f'+{PTS[r]}', 760, y + 12, 28, (1, 0.85, 0.3), a, 1, 'r')
        text(c, f'{tot_after[k][i]}', 880, y + 12, 30, FG, a, 1, 'r')
    text(c, 'PTS', 760, 172, 20, FG, 0.55 * a); text(c, 'TOTAL', 880, 172, 20, FG, 0.55 * a, 1, 'r')

def draw(f):
    (kind, k, s0, dur), lt = seg_at(f)
    tt = f / FPS
    c.set_source(grad); c.paint()
    Sm = SIMS[k]; nfr = len(Sm['frames'])
    if kind == 'pre': fi, rt = 0, 0.0
    elif kind == 'race': fi = min(int(lt * FPS), nfr - 1); rt = fi / FPS
    else: fi, rt = nfr - 1, (nfr - 1) / FPS
    world(k, fi, rt)
    pts_before = tot_after[k - 1] if k > 0 else np.zeros(6, int)
    if kind == 'race': order = live_order(k, fi, rt); title = 'FINAL RACE' if k == 2 else f'RACE {k + 1}/3'; sub = 'live order'
    elif kind == 'pre': order = list(np.argsort(-pts_before, kind='stable')) if k else list(range(6)); title = 'FINAL RACE' if k == 2 else f'RACE {k + 1}/3'; sub = 'standings' if k else 'grand prix'
    else: order = list(np.argsort(-tot_after[k], kind='stable')); title = 'STANDINGS'; sub = 'after race %d' % (k + 1); pts_before = tot_after[k]
    sidebar(k, order, pts_before, title, sub)
    # top messages over course
    cxm = 560
    if kind == 'pre':
        a = ease(lt / 0.3) * ease((dur - lt) / 0.3)
        c.set_source_rgba(0.03, 0.04, 0.07, 0.8 * a); rrect(c, 160, 230, 800, 260, 30); c.fill()
        if k == 0:
            text(c, 'PICK YOUR COLOR', cxm, 300, 54, FG, a)
            text(c, '3 races · points for every finish · most points wins', cxm, 340, 24, FG, 0.75 * a, 0)
            for i in range(6):
                x = cxm - 312 + 125 * i; pop = ease((lt - 0.3 - 0.2 * i) / 0.25)
                ball(c, x, 400, COL[i], 26 * pop + 0.01, a)
                text(c, NAMES[i], x, 456, 22, COL[i], a * pop)
        else:
            text(c, 'RACE 2 · MIRRORED COURSE' if k == 1 else 'FINAL RACE', cxm, 320, 52, FG, a)
            lead_i = int(np.argmax(pts_before)); s_ = np.sort(pts_before)
            line = f'{NAMES[lead_i]} leads with {s_[-1]} pts' + (' · it’s close!' if s_[-1] - s_[-2] <= 2 else '')
            text(c, line, cxm, 375, 28, COL[lead_i], a)
            n = int(math.ceil(dur - lt))
            text(c, str(n), cxm, 450, 44, FG, a * 0.9)
    elif kind == 'race':
        lead = leader(k, fi, rt); dn = Sm['done']; w0 = dn[Sm['order'][0]]
        c.set_source_rgba(0.03, 0.04, 0.07, 0.7); rrect(c, 14, 12, 352, 54, 16); c.fill()
        text(c, '%d:%04.1f' % (int(min(rt, w0)) // 60, min(rt, w0) % 60), 30, 50, 30, FG, 1, 1, 'l')
        if rt < w0:
            text(c, 'LEADER', 170, 48, 20, FG, 0.6, 1, 'l'); text(c, NAMES[lead], 250, 49, 26, COL[lead], 1, 1, 'l')
        else:
            text(c, 'WINNER', 165, 48, 20, FG, 0.6, 1, 'l'); text(c, NAMES[Sm['order'][0]], 250, 49, 26, COL[Sm['order'][0]], 1, 1, 'l')
        if rt >= w0:
            a = ease((rt - w0) / 0.25); wi = Sm['order'][0]
            pop = 1 + 0.2 * max(0, 1 - (rt - w0) / 0.3)
            c.save(); c.translate(cxm, 120); c.scale(pop, pop)
            text(c, NAMES[wi] + ' WINS RACE %d!' % (k + 1) if k < 2 else NAMES[wi] + ' WINS THE FINAL RACE!', 0, 0, 48, COL[wi], a, 1, 'c', True)
            c.restore()
            text(c, 'by %.2f s' % (dn[Sm['order'][1]] - w0), cxm, 162, 26, FG, a, 0, 'c', True)
        elif rt > w0 - 4:
            a = ease((rt - (w0 - 4)) / 0.3)
            text(c, 'WHO TAKES IT?', cxm, 120, 48, FG, a, 1, 'c', True)
    elif kind == 'res':
        results_panel(k, ease(lt / 0.35))
    elif kind == 'champ':
        a = ease(lt / 0.4)
        for (x0, y0, vx, vy, ph, om, sz, cc) in conf:
            u = lt; x = x0 + vx * u; y = y0 + vy * u
            if y > H + 20: continue
            col = COL[CHAMP] if cc < 0.6 else ((1, 0.85, 0.3) if cc < 0.85 else FG)
            c.save(); c.translate(x, y); c.rotate(ph + om * u); c.scale(1, abs(math.cos(ph * 3 + u * 5)) + 0.2)
            c.set_source_rgb(*col); c.rectangle(-sz / 2, -sz / 4, sz, sz / 2); c.fill(); c.restore()
        c.set_source_rgba(0.03, 0.04, 0.07, 0.92 * a); rrect(c, 180, 110, 760, 500, 30); c.fill()
        text(c, 'GRAND PRIX CHAMPION', cxm, 190, 34, FG, a * 0.85)
        pop = 1 + 0.2 * max(0, 1 - lt / 0.4)
        ball(c, cxm, 290, COL[CHAMP], 48 * pop, a)
        text(c, NAMES[CHAMP] + '!', cxm, 410, 76, COL[CHAMP], a, 1, 'c', True)
        s_ = np.sort(P); ru = int(np.argsort(-P, kind='stable')[1])
        text(c, f'{P[CHAMP]} points · {NAMES[ru]} 2nd with {s_[-2]}', cxm, 470, 28, FG, a * 0.8, 0)
        wins = [Sm_['order'][0] for Sm_ in SIMS]
        text(c, 'race winners: ' + ' · '.join(NAMES[w] for w in wins), cxm, 530, 22, FG, a * 0.6, 0)
    kf = min(ease(tt / 0.5), ease((TOTAL - tt) / 1.0))
    if kf < 1: c.set_source_rgba(0, 0, 0, 1 - kf); c.paint()

# ---------- sound: glockenspiel FM in G major hexatonic, wood knocks, boings, groove bed ----------
def audio(path):
    SR = 48000; n = int(TOTAL * SR); L_ = np.zeros(n); R_ = np.zeros(n); tg = np.arange(n) / SR
    def add(sig, t0, pan=0.0):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if 0 <= i < n and j > i:
            L_[i:j] += sig[:j - i] * math.sqrt((1 - pan) / 2) * 1.414; R_[i:j] += sig[:j - i] * math.sqrt((1 + pan) / 2) * 1.414
    hexa = [0, 2, 4, 7, 9, 11]
    def note(d, base=392.0): return base * 2 ** ((hexa[d % 6] + 12 * (d // 6)) / 12)
    def glock(f0, dur=0.5, amp=0.12):
        tt = np.arange(int(dur * SR)) / SR
        mod = 1.2 * np.exp(-tt * 12) * np.sin(2 * np.pi * 3.5 * f0 * tt)
        return amp * np.sin(2 * np.pi * f0 * tt + mod) * np.exp(-tt * 7) * np.minimum(1, tt * 1500)
    def knock(f0, amp):
        tt = np.arange(int(0.09 * SR)) / SR
        return amp * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 55) * np.minimum(1, tt * 3000)
    for (kind, k, s0, dur) in segs:
        if kind != 'race': continue
        Sm = SIMS[k]; per = {}
        for (te, kd, i, sp, h) in Sm['events']:
            tv = s0 + te; fb = int(tv * FPS); vol = min(1, sp / 700)
            x = Sm['frames'][min(int(te * FPS), len(Sm['frames']) - 1), i, 0]; pan = float(np.clip((x - (XL + XR) / 2) / 900, -0.8, 0.8))
            if kd != 'finish':
                per[fb] = per.get(fb, 0) + 1
                if per[fb] > 4: continue
            if kd == 'peg': add(glock(note(h % 9 + i % 3), 0.5, 0.11 * (0.4 + 0.6 * vol)), tv, pan)
            elif kd == 'wall': add(knock(160 + 20 * (i % 3), 0.16 * vol), tv, pan)
            elif kd == 'bar': add(knock(620, 0.18 * vol), tv, pan)
            elif kd == 'bump':
                tt = np.arange(int(0.3 * SR)) / SR
                add(0.13 * np.sin(2 * np.pi * np.cumsum(260 + 500 * tt) / SR) * np.exp(-tt * 10), tv, pan)
            elif kd == 'ball': add(knock(1500, 0.07 * vol), tv, pan)
            elif kd == 'finish':
                rank = h
                for j, d in enumerate([12, 10, 9, 7, 6, 4][rank:rank + 1] * 1):
                    add(glock(note(d, 392), 1.2, 0.2 if rank == 0 else 0.13), tv)
                if rank == 0:
                    for j, d in enumerate([0, 2, 3, 6, 8]): add(glock(note(d + 6, 392), 0.9, 0.12), tv + 0.15 + 0.08 * j, -0.4 + 0.2 * j)
    # groove bed during races (soft bass on beats + shaker), lighter elsewhere
    bed = np.zeros(n); bpm = 112; beat = 60 / bpm
    bassn = [98.0, 98.0, 130.8, 110.0]
    for (kind, k, s0, dur) in segs:
        nb = int(dur / beat)
        for b in range(nb):
            tb = s0 + b * beat
            if kind == 'race':
                tt = np.arange(int(0.35 * SR)) / SR; fq = bassn[(b // 4) % 4]
                i = int(tb * SR); sig = 0.11 * np.sin(2 * np.pi * fq * tt) * np.exp(-tt * 6) * np.minimum(1, tt * 300)
                bed[i:i + len(sig)] += sig[:max(0, n - i)]
                tt = np.arange(int(0.05 * SR)) / SR; nz = rng.normal(0, 1, len(tt)); nz = np.diff(nz, prepend=0)
                i2 = int((tb + beat / 2) * SR); sig = 0.025 * nz * np.exp(-tt * 60)
                bed[i2:i2 + len(sig)] += sig[:max(0, n - i2)]
            elif b % 2 == 0:
                tt = np.arange(int(1.2 * SR)) / SR
                i = int(tb * SR); sig = 0.06 * (np.sin(2 * np.pi * 196 * tt) + 0.5 * np.sin(2 * np.pi * 293.7 * tt)) * np.exp(-tt * 2) * np.minimum(1, tt * 50)
                bed[i:i + len(sig)] += sig[:max(0, n - i)]
    L_ += bed; R_ += bed
    for (kind, k, s0, dur) in segs:
        if kind == 'pre':
            for j in range(int(dur)):
                add(knock(900, 0.25), s0 + dur - int(dur) + j)
            add(knock(1400, 0.3), s0 + dur)
        if kind == 'res':
            for r in range(6): add(glock(note(6 - r, 392), 0.4, 0.09), s0 + 0.3 + 0.12 * r)
        if kind == 'champ':
            for j, d in enumerate([0, 2, 3, 4, 6, 8, 9, 12]): add(glock(note(d), 1.5, 0.16), s0 + 0.2 + 0.1 * j, -0.6 + 0.17 * j)
            tt = np.arange(int(4 * SR)) / SR
            for d in [0, 2, 3, 6]: add(0.05 * np.sin(2 * np.pi * note(d, 196) * tt) * np.exp(-tt * 0.8) * np.minimum(1, tt * 20), s0 + 1.0)
    st = np.stack([L_, R_], 1)
    rms = np.sqrt((st ** 2).mean()); st *= 10 ** (-17.5 / 20) / rms
    st = 0.89 * np.tanh(st / 0.89)
    fade = np.minimum(np.clip(tg / 0.5, 0, 1), np.clip((TOTAL - tg) / 1.0, 0, 1)); st *= fade[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    if sys.argv[1] == 'keys':
        for ts in sys.argv[3:]:
            draw(int(float(ts) * FPS)); surf.write_to_png(f'{OUT}/key_{ts}.png')
        print([(s[0], s[1], round(s[2], 1)) for s in segs]); sys.exit()
    audio(f'{OUT}/clip.wav')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', f'{OUT}/clip.mp4'], stdin=subprocess.PIPE)
    for f in range(NF):
        draw(f); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()

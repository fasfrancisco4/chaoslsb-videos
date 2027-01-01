"""Horizontal extended 'clacks = digits of pi' (1280x720, ~115 s): 5 rounds 1..1e8 kg -> 3..31415 clacks.
Run from anywhere: python3 horizontal.py OUTDIR [--stills]"""
import sys, os, math, numpy as np, cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hv_h import *
from sim import simulate
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
STILLS = '--stills' in sys.argv
WALL = 110.0; FLOOR = 560
ROUNDS = [(1, 70, 260), (100, 95, 230), (10**4, 125, 200), (10**6, 160, 190), (10**8, 200, 180)]
MASS_LBL = ['1 kg', '100 kg', '10,000 kg', '1,000,000 kg', '100,000,000 kg']
SHORT_LBL = ['1 kg', '100 kg', '10⁴ kg', '10⁶ kg', '10⁸ kg']
# palette: midnight teal + mint small block + amber/rose big blocks
BG0, BG1 = (0.06, 0.10, 0.14), (0.10, 0.17, 0.22)
INK = (0.93, 0.95, 0.92); MINT = (0.37, 0.85, 0.71); AMBER = (0.98, 0.72, 0.30); ROSE = (0.95, 0.45, 0.48)
BIGCOL = [(0.55, 0.62, 0.95), (0.98, 0.72, 0.30), (0.95, 0.52, 0.40), (0.85, 0.42, 0.62), (0.62, 0.45, 0.88)]
VAR = int(os.environ.get('CLACKS_VAR', '0'))
if VAR == 1:   # variant for the 2027-01-01 best-of: deep plum night, coral small block, gold/ice big blocks, D dorian ticks
    BG0, BG1 = (0.09, 0.05, 0.12), (0.17, 0.09, 0.20)
    INK = (0.97, 0.93, 0.90); MINT = (1.0, 0.55, 0.45); AMBER = (0.98, 0.82, 0.38); ROSE = (0.55, 0.85, 0.95)
    BIGCOL = [(0.55, 0.85, 0.95), (0.98, 0.82, 0.38), (0.70, 0.90, 0.55), (0.98, 0.60, 0.75), (0.75, 0.70, 1.00)]
# ---- timeline ----
T_HOOK = 6.0; INTRO = 4.0; RES = 3.0
rounds = []; t = T_HOOK
for n, (ratio, w2, V) in enumerate(ROUNDS):
    st, ev = simulate(ratio, 70, w2, 330, 760, V)
    ets = np.array([e[0] for e in ev]); kinds = [e[1] for e in ev]
    run = ets[-1] + 2.0
    r = dict(n=n, ratio=ratio, w2=w2, st=st, ets=ets, kinds=kinds, t0=t, ts=t + INTRO, te=t + INTRO + run, tr=t + INTRO + run + RES)
    rounds.append(r); t = r['tr']
# slow-motion replay of round 5 burst (0.08x around densest part)
r5 = rounds[-1]; SLOW = 0.08
c0 = r5['ets'][0] - 0.15; c1 = r5['ets'][-1] + 0.1
REP0 = t; REP_DUR = 18.0; t += REP_DUR
FIN0 = t; DUR = round(FIN0 + 14.0, 1); FIN1 = DUR
NF = int(round(DUR * FPS))
print('replay window', c0, c1, 'final card from', FIN0)

def bgpat():
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG1); g.add_color_stop_rgb(1, *BG0); return g
BG = bgpat()

def pos_at(st, tt):
    k = int(np.searchsorted(st[:, 0], tt, side='right')) - 1; k = max(0, min(k, len(st) - 1))
    s = st[k]; d = tt - s[0]; return s[1] + s[2] * d, s[3] + s[4] * d

def draw_scene(c, r, tt, zoom=1.0, zx=WALL):
    # tt = sim time (may be <0 -> blocks resting / approaching)
    c.save()
    if zoom != 1.0:
        c.translate(WALL + 40, FLOOR); c.scale(zoom, zoom); c.translate(-zx, -FLOOR)
    # floor & wall
    c.set_source_rgba(*INK, 0.85); c.set_line_width(4); c.move_to(WALL - 4, FLOOR + 2); c.line_to(2400, FLOOR + 2); c.stroke()
    c.set_source_rgb(0.20, 0.28, 0.34); c.rectangle(WALL - 46, 150, 44, FLOOR - 148); c.fill()
    c.set_source_rgba(*INK, 0.85); c.move_to(WALL - 2, 150); c.line_to(WALL - 2, FLOOR + 4); c.stroke()
    c.set_line_width(3); c.set_source_rgba(*INK, 0.25)
    for y in range(170, FLOOR, 36): c.move_to(WALL - 44, y + 24); c.line_to(WALL - 6, y); c.stroke()
    st = r['st']
    if tt < 0: x1, x2 = st[0, 1], st[0, 3] - st[0, 4] * tt
    else: x1, x2 = pos_at(st, tt)
    w1, w2 = 70, r['w2']
    # big block
    col = BIGCOL[r['n']]
    rrect(c, x2, FLOOR - w2, w2, w2, 10); c.set_source_rgb(*col); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(4); c.stroke()
    text(c, SHORT_LBL[r['n']], x2 + w2 / 2, FLOOR - w2 / 2 + 10, 26 if w2 > 90 else 22, (0.08, 0.1, 0.14, 1), weight=1, maxw=w2 - 10)
    rrect(c, x1, FLOOR - w1, w1, w1, 8); c.set_source_rgb(*MINT); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.25); c.stroke()
    text(c, '1 kg', x1 + w1 / 2, FLOOR - w1 / 2 + 8, 22, (0.05, 0.12, 0.10, 1), weight=1)
    c.restore()

def count_at(r, tt): return int(np.searchsorted(r['ets'], tt, side='right'))

def scoreboard(c, upto, hl=-1):
    x = 1240
    text(c, 'RESULTS', x, 120, 22, (*INK, 0.6), align='r', weight=1)
    for k in range(upto):
        rr = rounds[k]; n = len(rr['ets'])
        a = 1.0 if k != hl else 1.0
        text(c, f'{SHORT_LBL[k]}', x - 120, 158 + 36 * k, 22, (*INK, 0.7), align='r')
        text(c, f'{n}', x, 158 + 36 * k, 28, (*AMBER, a), font='Archivo Black', align='r')

def frame(c, f):
    T = f / FPS
    c.set_source(BG); c.paint()
    text(c, 'π CLACKS', 24, 700, 20, (*INK, 0.35), align='l')
    if T < T_HOOK:
        r = rounds[0]; draw_scene(c, r, 0.0)
        a = popup_alpha(T, 0.3, T_HOOK + 0.3)
        text(c, 'COUNT THE CLACKS', 640, 110, 34, (*INK, a), weight=1)
        a2 = popup_alpha(T, 1.6, T_HOOK + 0.3)
        text(c, 'CAN COLLISIONS SPELL π ?', 640, 190, 64, (*AMBER, a2), font='Archivo Black')
        a3 = popup_alpha(T, 3.0, T_HOOK + 0.3)
        text(c, 'frictionless blocks · perfectly elastic · one wall', 640, 250, 26, (*INK, 0.7 * a3))
        return
    if T >= FIN0:
        u = T - FIN0
        text(c, 'THE CLACK COUNTS', 640, 110, 34, (*INK, ease(u / 0.5)), weight=1)
        for k in range(5):
            a = ease((u - 0.6 - 0.9 * k) / 0.4)
            n = len(rounds[k]['ets']); y = 200 + 62 * k
            text(c, SHORT_LBL[k], 470, y, 30, (*INK, 0.7 * a), align='r')
            c.set_source_rgba(*INK, 0.25 * a); c.set_line_width(3); c.move_to(495, y - 10); c.line_to(560, y - 10); c.stroke()
            s = str(n); xs = 590
            for j, ch in enumerate(s):
                colr = AMBER if True else INK
                text(c, ch, xs + 46 * j, y + 6, 52, (*AMBER, a), font='Archivo Black', align='l')
        a = ease((u - 6.0) / 0.6)
        text(c, 'π = 3.14159265…', 640, 560, 72, (*MINT, a), font='Archivo Black')
        a = ease((u - 8.0) / 0.6)
        text(c, '100× THE MASS = ONE MORE DIGIT OF π', 640, 640, 36, (*INK, a), weight=1)
        return
    if T >= REP0:
        u = T - REP0; tt = c0 + u * SLOW * (c1 - c0) / (SLOW * REP_DUR) if False else c0 + (c1 - c0) * min(u / (REP_DUR - 1.5), 1)
        r = r5; zm = 1 + 0.6 * ease(u / 1.5)
        draw_scene(c, r, tt, zoom=zm, zx=WALL - 10)
        sp = (c1 - c0) / (REP_DUR - 1.5)
        text(c, f'SLOW MOTION · {sp:.2f}× · ROUND 5 REPLAY', 640, 70, 28, (*INK, 0.8), weight=1)
        n = count_at(r, tt)
        text(c, f'{n:,}', 1060, 200, 78, (*AMBER, 1), font='Archivo Black')
        text(c, 'CLACKS', 1060, 236, 24, (*INK, 0.7), weight=1)
        a = popup_alpha(u, 2.0, 8.0)
        text(c, 'THE LITTLE BLOCK IS TRAPPED, RATTLING FASTER AND FASTER', 640, 660, 30, (*MINT, a), weight=1)
        a = popup_alpha(u, 8.5, REP_DUR + 1)
        text(c, 'UNTIL THE GIANT FINALLY WINS AND LEAVES', 640, 660, 30, (*MINT, a), weight=1)
        return
    r = [rr for rr in rounds if T >= rr['t0']][-1]
    n = r['n']
    tt = T - r['ts']
    draw_scene(c, r, max(tt, 0.0))
    text(c, f'ROUND {n + 1} / 5', 40, 50, 26, (*INK, 0.75), align='l', weight=1)
    text(c, f'1 kg  vs  {MASS_LBL[n]}', 40, 86, 26, (*BIGCOL[n], 1), align='l', weight=1)
    scoreboard(c, n)
    k = count_at(r, tt) if tt >= 0 else 0
    if tt < 0:
        u = T - r['t0']
        if n == 0: msg = 'EQUAL MASSES'
        else: msg = 'NOW 100× HEAVIER…'
        text(c, msg, 640, 150, 54, (*AMBER, popup_alpha(u, 0.1, INTRO + 0.2)), font='Archivo Black')
        text(c, 'HOW MANY CLACKS?', 640, 220, 38, (*INK, popup_alpha(u, 1.1, INTRO + 0.2)), weight=1)
        if n == 4: text(c, 'WAIT FOR IT…', 640, 280, 30, (*ROSE, popup_alpha(u, 2.0, INTRO + 0.2)), weight=1)
    else:
        sz = 96
        last = r['ets'][-1]
        done = tt > last + 0.3
        colr = MINT if done else AMBER
        text(c, f'{k:,}', 640, 190, sz, (*colr, 1), font='Archivo Black')
        text(c, 'CLACKS', 640, 228, 26, (*INK, 0.7), weight=1)
        if done:
            u = tt - last - 0.3
            text(c, f'{len(r["ets"]):,} CLACKS!', 640, 320, 46, (*MINT, ease(u / 0.3)), font='Archivo Black')

if __name__ == '__main__':
    import json
    v = None if STILLS else Video(os.path.join(OUT, 'clip.mp4'), NF)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H) if STILLS else v.surf
    c = cairo.Context(surf)
    if STILLS:
        for T in [3, rounds[1]['ts'] + 3, rounds[2]['t0'] + 1, rounds[4]['ts'] + 2.5, REP0 + 6, FIN0 + 10]:
            frame(c, int(T * FPS)); surf.write_to_png(os.path.join(OUT, f'still_{T:06.1f}.png'))
        sys.exit()
    # ---------- audio ----------
    A = Audio(DUR); rng = np.random.default_rng(3)
    TICK_B = bell(2100, 0.12, 0.03, ratio=1.41, idx=1.5); TICK_W = bell(1500, 0.12, 0.03, ratio=1.41, idx=1.5)
    SC = [57, 60, 62, 64, 67, 69, 72, 74, 76, 79]  # A minor pentatonic
    if VAR == 1:
        TICK_B = bell(1760, 0.14, 0.035, ratio=2.0, idx=1.1); TICK_W = bell(1320, 0.14, 0.035, ratio=2.0, idx=1.1)
        SC = [62, 64, 65, 67, 69, 71, 72, 74, 76, 77]  # D dorian
    def event_audio(ets, kinds, t_off, speed=1.0):
        ets = t_off + (ets - ets[0]) / speed + ets[0] * (1 if speed == 1 else 0)
        return ets
    for r in rounds:
        ets = r['ets'] + r['ts']; ks = r['kinds']
        bins = {}
        for e, kd in zip(ets, ks):
            b = int(e * 30)
            if b in bins: bins[b][1] += 1
            else: bins[b] = [e, 1, kd]
        for b, (e, cnt, kd) in bins.items():
            a = 0.55 if cnt == 1 else 0.55 / (1 + 0.15 * math.log(cnt))
            A.add(TICK_B if kd == 'b' else TICK_W, e, a * rng.uniform(0.85, 1.05), pan=-0.5 if kd == 'w' else -0.2)
        # rate hum for dense rounds
        if len(ets) > 100:
            hist, edges = np.histogram(ets, bins=np.arange(r['ts'], r['te'], 0.01))
            rate = np.convolve(hist / 0.01, np.ones(15) / 15, 'same')
            tt = np.arange(int((r['te'] - r['ts']) * SR)) / SR
            rr = np.interp(tt, edges[:-1] - r['ts'], rate)
            f = 180 + 120 * np.log10(1 + rr / 50)
            amp = np.clip(np.log10(1 + rr / 20) / 3.0, 0, 1) * 0.18
            ph = 2 * np.pi * np.cumsum(f) / SR
            s = amp * (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph))
            A.add(s, r['ts'], 1.0)
        # result: bells spelling the count digits
        for j, ch in enumerate(str(len(r['ets']))):
            A.add(bell(nfreq(SC[int(ch) % 10] + 12), 1.4, 0.5), r['ets'][-1] + r['ts'] + 0.3 + 0.16 * j, 0.32, pan=-0.3 + 0.15 * j)
        # intro: soft rising sweep + low pluck
        tt = env_t(1.2); fsw = 300 * 2 ** (tt / 1.2); s = np.sin(2 * np.pi * np.cumsum(fsw) / SR) * np.sin(np.pi * tt / 1.2) ** 2
        A.add(s, r['t0'] + 0.1, 0.08)
        A.add(pluck(nfreq(45 + [0, 3, 5, 7, 10][r['n']]), 1.5, 0.5), r['t0'] + 0.1, 0.5)
        A.add(pad([nfreq(45 + [0, 3, 5, 7, 10][r['n']]), nfreq(52 + [0, 3, 5, 7, 10][r['n']])], r['tr'] - r['t0'] + 0.5, 0.06), r['t0'], 1.0)
    A.add(pad([nfreq(45), nfreq(52), nfreq(57)], T_HOOK + 0.5, 0.06), 0, 1)
    for j, m in enumerate([57, 60, 64]): A.add(bell(nfreq(m + 12), 1.5, 0.6), 1.6 + 0.3 * j, 0.25)
    # replay: slowed ticks (sparse) -- every event at slowed time, rate limited
    sp = (c1 - c0) / (REP_DUR - 1.5)
    ets = REP0 + (r5['ets'] - c0) / sp
    last = -1
    for e, kd in zip(ets, r5['kinds']):
        if e - last > 1 / 24 and e < REP0 + REP_DUR:
            A.add(TICK_B if kd == 'b' else TICK_W, e, 0.45, pan=-0.3); last = e
    A.add(pad([nfreq(50), nfreq(57), nfreq(62)], REP_DUR + 0.5, 0.07), REP0, 1)
    # final: digits bells + chord
    for k in range(5):
        A.add(bell(nfreq(SC[k] + 12), 1.6, 0.6), FIN0 + 0.6 + 0.9 * k, 0.3)
    for j, m in enumerate([57, 60, 64, 69, 72]):
        A.add(bell(nfreq(m), 4.0, 1.5), FIN0 + 6.0 + 0.05 * j, 0.2, pan=-0.4 + 0.2 * j)
    A.add(pad([nfreq(45), nfreq(52), nfreq(57), nfreq(64)], FIN1 - FIN0, 0.08, att=2), FIN0, 1)
    A.master(os.path.join(OUT, 'clip.wav'))
    print('audio done')
    for f in range(NF):
        frame(v.c, f); v.push(f)
    v.close(); print('video done', DUR)

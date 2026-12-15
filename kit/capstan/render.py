"""Capstan effect: 1 kg holds a melon, tyre, fridge, car, truck and finally a 31-tonne locomotive, one extra rope turn at a time.
Load ratio = exp(mu*theta), mu = 0.30, theta = pi + 2*pi*n (both ends hang down).
usage: render.py keys OUTDIR t1 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
W, H, FPS = 1080, 1920, 30
FONT = "Inter"; TEND = 31.0; NF = int(TEND * FPS); SR = 48000
MU = 0.30
def hold(n): return math.exp(MU * (math.pi + 2 * math.pi * n))
INK = (0.13, 0.15, 0.22); CREAM = (0.98, 0.94, 0.86); RED = (0.88, 0.25, 0.20); GREEN = (0.10, 0.55, 0.38); BLUE = (0.14, 0.36, 0.62); YEL = (1, 0.78, 0.22); WHITE = (1, 1, 1)
BX, BY, BR, PITCH = 400, 560, 78, 78       # bar; heavy rope x
HY = 1080                                  # hook y
# rounds: start, duration, object, kg label, turns
R = [(2.9, 2.7, 'melon', '2.5 KG MELON', 0), (5.6, 2.6, 'tyre', '16 KG TIRE', 1), (8.2, 2.6, 'fridge', '110 KG FRIDGE', 2),
     (10.8, 3.0, 'car', '730 KG CAR', 3), (13.8, 3.2, 'truck', '4,800 KG TRUCK', 4), (17.0, 14.0, 'loco', '31,000 KG TRAIN', 5)]
F1 = 0.75        # hook failure
LREL = 21.9      # locomotive released
UNW = 25.0; F2 = 26.3; FIN = 27.5
G = 2700.0
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def seg(T, a, b): return ease((T - a) / (b - a))
def fade(T, a, b=None, d=0.2): return seg(T, a, a + d) * (1 - seg(T, b, b + d) if b else 1)
def text(s, x, y, size, rgb, a=1, anchor='c', maxw=W - 90, out=None):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    if out: c.set_source_rgba(*out, a); c.set_line_width(size * 0.2); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
def rr(x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def fs(rgb, lw=5):
    c.set_source_rgb(*rgb); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()
def box(x, y, w, h, r, rgb, lw=5): rr(x, y, w, h, r); fs(rgb, lw)
def circ(x, y, r, rgb, lw=5): c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi); fs(rgb, lw)
def label(s, cx, cy, size, bg, fg, a=1, pad=34):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); w = c.text_extents(s).width
    w = min(w, W - 130); rr(cx - w / 2 - pad, cy - size * 0.78, w + 2 * pad, size * 1.56, 16); c.set_source_rgba(*bg, a); c.fill()
    text(s, cx, cy + size * 0.36, size, fg, a, maxw=w)
# ---------- objects, drawn with hang point at (0,0) ----------
def sling(pts):
    c.set_line_width(9); c.set_source_rgb(0.25, 0.27, 0.33)
    for x, y in pts: c.move_to(0, 0); c.line_to(x, y); c.stroke()
def wheel(x, y, r, hub=(0.8, 0.8, 0.82)): circ(x, y, r, (0.17, 0.17, 0.2)); circ(x, y, r * 0.5, hub, 4)
def melon():
    sling([(-62, 85), (62, 85)]); c.save(); c.translate(0, 140); c.save(); c.scale(1.2, 1); c.new_sub_path(); c.arc(0, 0, 80, 0, 6.3); c.restore(); fs((0.25, 0.62, 0.30))
    c.set_source_rgb(0.10, 0.38, 0.18); c.set_line_width(9)
    for k in (-62, -32, 0, 32, 62):
        c.move_to(k * 0.35, -76); c.curve_to(k * 1.35, -30, k * 1.35, 30, k * 0.35, 76); c.stroke()
    c.restore()
def tyre():
    sling([(-40, 70), (40, 70)]); circ(0, 180, 130, (0.17, 0.17, 0.2)); circ(0, 180, 78, (0.80, 0.82, 0.86))
    c.set_source_rgb(0.4, 0.42, 0.48); c.set_line_width(13)
    for k in range(5):
        a = k * 2 * math.pi / 5 - math.pi / 2; c.move_to(0, 180); c.line_to(70 * math.cos(a), 180 + 70 * math.sin(a)); c.stroke()
    circ(0, 180, 18, INK)
    c.set_source_rgb(0.4, 0.4, 0.45); c.set_line_width(5)
    for k in range(28):
        a = k * math.pi / 14; c.move_to(114 * math.cos(a), 180 + 114 * math.sin(a)); c.line_to(127 * math.cos(a), 180 + 127 * math.sin(a)); c.stroke()
def fridge():
    sling([(-105, 60), (105, 60)]); box(-120, 55, 240, 400, 24, (0.50, 0.80, 0.80)); c.move_to(-120, 190); c.line_to(120, 190); c.stroke()
    box(-98, 105, 16, 64, 7, WHITE, 4); box(-98, 215, 16, 110, 7, WHITE, 4)
    box(10, 235, 60, 72, 4, YEL, 3); circ(40, 100, 14, RED, 3); circ(84, 130, 12, YEL, 3)
def car():
    sling([(-190, 225), (170, 225)])
    c.move_to(-130, 225); c.curve_to(-105, 125, -80, 110, -20, 110); c.line_to(40, 110); c.curve_to(90, 110, 115, 150, 150, 225); c.close_path(); fs((0.94, 0.45, 0.30))
    for p in ([(-103, 220), (-72, 138), (-8, 138), (-8, 220)], [(12, 220), (12, 138), (50, 138), (112, 220)]):
        c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.close_path(); fs((0.78, 0.92, 0.98), 4)
    box(-245, 218, 490, 110, 40, (0.94, 0.45, 0.30)); box(205, 240, 36, 30, 10, YEL, 4); box(-243, 240, 24, 34, 8, RED, 4); box(-30, 250, 40, 9, 4, INK, 1)
    wheel(-145, 328, 52); wheel(145, 328, 52)
def truck():
    sling([(-250, 110), (84, 110)]); box(-325, 105, 420, 270, 12, (0.97, 0.97, 0.94))
    c.rectangle(-325, 215, 420, 46); c.set_source_rgb(*BLUE); c.fill(); text("HEAVY STUFF", -115, 252, 38, WHITE)
    c.move_to(105, 375); c.line_to(105, 165); c.line_to(220, 165); c.curve_to(262, 170, 280, 250, 320, 270); c.line_to(320, 375); c.close_path(); fs(BLUE)
    c.move_to(135, 190); c.line_to(214, 190); c.line_to(250, 262); c.line_to(135, 262); c.close_path(); fs((0.78, 0.92, 0.98), 4)
    box(-325, 372, 648, 26, 8, (0.3, 0.32, 0.38)); box(298, 300, 24, 34, 8, YEL, 4)
    for x in (-230, -120, 215): wheel(x, 405, 54)
def loco():
    sling([(-290, 100), (250, 150)])
    GR = (0.13, 0.42, 0.36)
    box(-385, 340, 760, 34, 6, (0.70, 0.18, 0.16))                 # frame
    box(-160, 160, 490, 180, 60, GR)                              # boiler
    for x in (-60, 60, 180): c.rectangle(x, 160, 16, 180); c.set_source_rgb(*YEL); c.fill()
    box(318, 178, 44, 144, 14, INK)                               # smokebox
    c.move_to(235, 165); c.line_to(222, 50); c.line_to(304, 50); c.line_to(290, 165); c.close_path(); fs(INK); box(212, 34, 102, 24, 8, (0.70, 0.18, 0.16))
    box(80, 112, 70, 54, 24, YEL); box(-40, 122, 54, 44, 20, YEL)
    box(-380, 110, 230, 232, 10, GR); box(-402, 86, 274, 34, 12, (0.70, 0.18, 0.16)); box(-345, 145, 72, 80, 8, (0.80, 0.93, 0.98)); box(-255, 145, 72, 80, 8, (0.80, 0.93, 0.98))
    text("N 5", -262, 298, 48, YEL)
    c.move_to(362, 345); c.line_to(418, 440); c.line_to(330, 440); c.line_to(330, 345); c.close_path(); fs((0.70, 0.18, 0.16))
    for x in (-290, -150, -10): 
        circ(x, 400, 66, (0.70, 0.18, 0.16)); circ(x, 400, 48, CREAM, 4); c.set_source_rgb(0.70, 0.18, 0.16); c.set_line_width(8)
        for k in range(4): a = k * math.pi / 4 + .2; c.move_to(x - 46 * math.cos(a), 400 - 46 * math.sin(a)); c.line_to(x + 46 * math.cos(a), 400 + 46 * math.sin(a)); c.stroke()
        circ(x, 400, 13, INK, 2)
    for x in (130, 240): circ(x, 425, 40, (0.70, 0.18, 0.16)); circ(x, 425, 24, CREAM, 4)
    box(-296, 410, 300, 16, 8, (0.75, 0.77, 0.8), 4); circ(368, 200, 18, YEL, 4)
OBJ = dict(melon=(melon, 225, 1.0), tyre=(tyre, 312, 1.0), fridge=(fridge, 457, 1.0), car=(car, 382, 1.0), truck=(truck, 461, 1.0), loco=(loco, 468, 0.93))
# ---------- scene pieces ----------
DUST = np.random.default_rng(4).uniform(0, 1, (46, 4))
def background(T):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.98, 0.91, 0.78); g.add_color_stop_rgb(0.75, 0.95, 0.80, 0.64); g.add_color_stop_rgb(1, 0.85, 0.62, 0.46); c.set_source(g); c.paint()
    for k in range(9):                                       # plank wall
        c.rectangle(k * 135, 0, 3, H); c.set_source_rgba(0.5, 0.3, 0.15, 0.13); c.fill()
    c.save(); c.translate(1080, 380)                          # sun rays through window
    for k in range(4):
        c.move_to(0, 0); a = 2.0 + k * 0.28; c.line_to(2400 * math.cos(a), 2400 * math.sin(a)); c.line_to(2400 * math.cos(a + .13), 2400 * math.sin(a + .13)); c.close_path(); c.set_source_rgba(1, 1, 0.9, 0.16); c.fill()
    c.restore()
    for x, y, s, p in DUST:
        c.arc((x * W + 18 * math.sin(T * .6 + p * 9)) % W, (y * H - T * 14 * (s + .3)) % H, 1.5 + 2.5 * s, 0, 6.3); c.set_source_rgba(1, 1, 0.95, 0.55); c.fill()
def tcol(f):   # tension colour 0..1 (log)
    f = min(max(f, 0), 1); a, b, d = np.array([0.35, 0.66, 0.45]), np.array([0.96, 0.75, 0.30]), np.array([0.86, 0.24, 0.16])
    return tuple(a + (b - a) * f * 2) if f < .5 else tuple(b + (d - b) * (f - .5) * 2)
def rope(p, q, col, phase=0, w=24, k=1):
    (x0, y0), (x1, y1) = p, q; L = math.hypot(x1 - x0, y1 - y0)
    if L < 1: return
    c.save(); c.translate(x0, y0); c.rotate(math.atan2(y1 - y0, x1 - x0))
    c.rectangle(0, -w / 2 - 3, L, w + 6); c.set_source_rgb(*INK); c.fill()
    c.rectangle(0, -w / 2, L, w); c.set_source_rgb(*col); c.fill_preserve(); c.clip()
    c.set_source_rgba(0.1, 0.05, 0.05, 0.38); c.set_line_width(4); s = (phase % 18) - 36
    while s < L + 20: c.move_to(s, w / 2); c.line_to(s + 16, -w / 2); s += 18
    c.stroke(); c.restore()
def bar_body(T):
    g = cairo.LinearGradient(0, BY - BR, 0, BY + BR)
    for o, col in ((0, (0.45, 0.27, 0.15)), (0.3, (0.80, 0.55, 0.33)), (0.6, (0.62, 0.39, 0.22)), (1, (0.30, 0.17, 0.10))): g.add_color_stop_rgb(o, *col)
    c.rectangle(-10, BY - BR, W + 20, 2 * BR); c.set_source(g); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    c.set_source_rgba(0.25, 0.13, 0.06, 0.35); c.set_line_width(3)
    for k, y in enumerate((-50, -22, 8, 33, 56)):
        c.move_to(0, BY + y); 
        for x in range(0, W + 40, 40): c.line_to(x, BY + y + 5 * math.sin(x * .011 + k * 2))
        c.stroke()
def weight(x, y, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot)
    c.arc(0, 14, 17, math.pi, 0); c.set_source_rgb(*INK); c.set_line_width(9); c.stroke()
    c.move_to(-34, 22); c.line_to(34, 22); c.line_to(46, 108); c.line_to(-46, 108); c.close_path(); fs(YEL); text("1 KG", 0, 80, 30, INK); c.restore()
def scene(T):
    """returns dict of state"""
    S = dict(n=0., obj=None, oy=0., lift=None, slip=0., fly=None, load=0., kg=None, held=0)
    if T < R[0][0] - 0.0:                                  # hook: car, 0 turns
        S.update(obj='car', kg='730 KG CAR')
        S['lift'] = 0 + 900 * seg(T, 0.35, F1) if T < F1 + 0.1 else None
        if T > F1: f = 0.5 * G * (T - F1) ** 2; S['slip'] = f; S['oy'] = f
        if T > 2.1:   # reset
            S.update(obj=None, oy=0, slip=0, reset=1)
        return S
    i = max(k for k in range(6) if T >= R[k][0]); s, d, o, kg, n = R[i]; t = T - s
    S.update(obj=o, kg=kg, n=(n if n == 0 else n - 1 + seg(t, 0.25, 0.85)))
    up, rel = (0.6, 1.1) if i < 5 else (1.3, LREL - s)
    S['oy'] = 950 * (1 - seg(t, 0, up))
    S['lift'] = S['oy']
    if t > rel:
        u = t - rel; S['lift'] = 950 * seg(u, 0, 0.5 if i < 5 else .8); S['load'] = 1; S['held'] = u
        S['oy'] = (14 + 3 * i) * (1 - math.exp(-u * 5) * math.cos(u * 17)) 
        if i < 5 and t > d - 0.55:
            S['lift'] = 950 * (1 - seg(t, d - .55, d - .33)) + S['oy'] * 0
            if t > d - 0.33: S['oy'] = S['lift'] = 950 * ((t - d + 0.33) / .33) ** 2
    if i == 5:
        if T > UNW: S['n'] = 5 - seg(T, UNW + 0.1, F2 - 0.05)
        if T > F2: f = 0.5 * G * (T - F2) ** 2; S['slip'] = f; S['oy'] += f
        if T > F2 + 0.2: S['lift'] = None
    return S
def frame(T):
    background(T); S = scene(T)
    sh = 0
    for t0, am in ((F1 + 0.85, 26), (F2 + 0.85, 46)):
        if 0 < T - t0 < 0.8: sh += am * math.exp(-(T - t0) * 6) * math.sin((T - t0) * 70)
    c.save(); c.translate(sh * 0.5, sh)
    n = S['n']; nt = int(math.floor(n + 1e-6)); fr = n - nt
    # weight side
    wx = BX + PITCH * (n + 1); wy0 = 800; wy = wy0 - S['slip']; gone = wy < BY + BR + 12
    heavy = S['load'] or S['slip'] > 0
    lo = tcol(0.0)
    if not gone:
        rope((wx, BY), (wx, wy + 4), lo, -S['slip']); weight(wx, wy)
    bar_body(T)
    # coils on the front: strip k from bottom at x_k to top at x_k+pitch*.5
    tot = n + 1
    if not gone:
        for k in range(nt + 1 + (1 if fr > .01 else 0)):
            f = 1.0 if k <= nt else fr
            x0 = BX + PITCH * k
            if k == 0: p, q = (BX, BY + BR), (BX + PITCH * .35, BY - BR)
            else: p, q = (x0 - PITCH * .12, BY + BR), (x0 + PITCH * .35, BY - BR)
            q = (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
            lvl = (1 - k / max(tot, 1)) * (0.25 + 0.15 * n) if heavy else 0
            rope(p, q, tcol(lvl), S['slip'], w=26)
        rope((BX, HY + S['oy'] * (1 if S['load'] or S['slip'] else 0)), (BX, BY + BR - 4), tcol(0.25 + .15 * n if heavy else 0), S['slip'])
    elif S['slip'] > 0:                                     # rope whips off
        t = math.sqrt(2 * S['slip'] / G) - math.sqrt(2 * (wy0 - BY - BR - 12) / G)
        rope((BX, HY + S['oy']), (BX, BY + BR + S['slip'] - 150), tcol(.6), 0)
        weight(wx + 260 * t, BY + BR - 1500 * t + 1300 * t * t, t * 11)
    # hook
    hy = HY + (S['oy'] if S['load'] or S['slip'] else 0)
    # lift
    if S['lift'] is not None and S['obj'] and S['lift'] < 940:
        _, ob, sc = OBJ[S['obj']]; ly = HY + ob * sc + 8 + S['lift']
        box(BX - 380, ly, 760, 34, 8, YEL); c.save(); c.rectangle(BX - 377, ly + 3, 754, 28); c.clip()
        c.set_source_rgb(*INK)
        for k in range(16): x = BX - 380 + k * 52; c.move_to(x, ly + 34); c.line_to(x + 24, ly + 34); c.line_to(x + 46, ly); c.line_to(x + 22, ly); c.close_path(); c.fill()
        c.restore(); c.rectangle(BX - 45, ly + 34, 90, 1400); fs((0.62, 0.66, 0.72)); c.rectangle(BX - 28, ly + 34, 16, 1400); c.set_source_rgba(1, 1, 1, .5); c.fill()
    if S['obj']:
        fn, ob, sc = OBJ[S['obj']]; c.save(); c.translate(BX, HY + S['oy']); c.scale(sc, sc); fn(); c.restore()
    if not (S['slip'] > 0 and gone) : circ(BX, hy, 15, (0.5, 0.53, 0.6), 5)
    else: circ(BX, HY + S['oy'], 15, (0.5, 0.53, 0.6), 5)
    # impact dust
    for t0, am in ((F1 + 0.85, 1), (F2 + 0.85, 1.6)):
        u = T - t0
        if 0 < u < 1.4:
            rg = np.random.default_rng(7)
            for k in range(46):
                a = rg.uniform(math.pi, 2 * math.pi); v = rg.uniform(200, 900) * am; 
                x = BX + rg.uniform(-250, 250) + v * math.cos(a) * (1 - math.exp(-2.5 * u)) * .5; y = 1920 + v * math.sin(a) * (1 - math.exp(-2.5 * u)) * .5 + 90 * u
                c.arc(x, y, (18 + 50 * u) * rg.uniform(.5, 1.2), 0, 6.3); c.set_source_rgba(0.93, 0.86, 0.76, 0.75 * (1 - u / 1.4)); c.fill()
    c.restore()
    # ---------- text ----------
    if T < 2.9:
        a = fade(T, -1, 2.65)
        text("1 KG vs A CAR", W / 2, 180, 112, INK, a)
        label("how many rope turns to hold it?", W / 2, 290, 50, RED, WHITE, a * fade(T, -1))
        if T > F1 + .25: text("NOT ZERO.", 690, 1000, 84, RED, fade(T, F1 + .25, 2.5, .1), out=CREAM)
    elif T < FIN:
        i = max(k for k in range(6) if T >= R[k][0]); s, d, o, kg, n0 = R[i]; t = T - s
        loc = i == 5
        a = fade(T, s + .05, (s + d - .2) if not loc else FIN - .2, .15)
        if not loc:
            text(f"{n0} TURN{'S' if n0 != 1 else ''}" if n0 else "JUST OVER THE BAR", W / 2, 180, 112 if n0 else 92, INK, a)
            label(kg, W / 2, 300, 62, BLUE, WHITE, a)
        elif T < LREL + .25:
            text("5 TURNS vs A TRAIN", W / 2, 170, 98, INK, a)
            label("CAN 1 KG HOLD 31,000 KG?", W / 2, 290, 60, RED, WHITE, a)
            if T > s + 1.9:
                cd = max(1, 3 - int((T - s - 1.9) / 1.0)); pu = (T - s - 1.9) % 1.0
                text(f"{cd}", 965, 1110, 150 * (1 + .3 * math.exp(-pu * 8)), RED, 1, out=CREAM)
        elif T < UNW:
            b = fade(T, LREL + .25, UNW - .1, .12); text("IT HOLDS!", W / 2, 180, 130, GREEN, b); label("a train, held by 1 KG", W / 2, 300, 56, GREEN, WHITE, b)
        else:
            b = fade(T, UNW, FIN - .2, .15); text("TAKE AWAY 1 TURN…", W / 2, 180, 96, INK, b); label("5 → 4", W / 2, 300, 70, RED, WHITE, b)
        if S['load'] and not S['slip'] and not (loc and T > UNW):
            u = S['held']; k = fade(T, T - u + .12, None, .1) * (1 if loc else fade(T, s, s + d - .45, .1)); z = 1 + .35 * math.exp(-u * 9)
            if u > .12: text("HOLDS ✓".replace(" ✓", "!"), 720 if i < 2 else 890, 1040 if i >= 2 else 1240, (86 if i < 2 else 64) * z, GREEN, k, out=CREAM)
    # counter panel
    if 2.9 <= T < FIN + .1:
        a = fade(T, 2.9, FIN - .2); m = hold(S['n'])
        rr(90, 1650, 900, 170, 28); c.set_source_rgba(*INK, .93 * a); c.fill()
        text("TURNS", 220, 1708, 34, (.75, .78, .85), a); text(f"{int(round(S['n'])) if abs(S['n'] - round(S['n'])) < .02 else int(S['n'])}", 220, 1796, 84, YEL, a)
        text("1 KG CAN HOLD UP TO", 650, 1708, 34, (.75, .78, .85), a)
        text(f"{m:,.1f} kg" if m < 10 else f"{m:,.0f} kg", 650, 1796, 84, WHITE, a)
    elif T < 2.9:
        pass
    if T >= FIN:
        a = fade(T, FIN, None, .3)
        text("EVERY TURN", W / 2, 180, 110, INK, a); label("multiplies your grip × 6.6", W / 2, 300, 60, RED, WHITE, fade(T, FIN + .25))
        rows = [(k, hold(k)) for k in range(6)]
        rr(120, 790, 840, 800, 36); c.set_source_rgba(*INK, .94 * a); c.fill()
        for k, m in rows:
            b = fade(T, FIN + .35 + .17 * k, None, .12); y = 900 + k * 124
            text(f"{k} turn{'s' if k != 1 else ''}", 180, y, 56, (.8, .83, .9), b, 'l'); text(f"{m:,.1f} kg" if m < 10 else f"{m:,.0f} kg", 900, y, 60 + (12 if k == 5 else 0), YEL if k == 5 else WHITE, b, 'r')
        text("how sailors hold a ship by hand", W / 2, 1700, 52, INK, fade(T, FIN + 1.5))
        text("ideal rope on wood, friction 0.30", W / 2, 1765, 34, (.35, .25, .2), fade(T, FIN + 1.7))
    fb = ease((T - (TEND - .6)) / .6)
    if fb > 0: c.set_source_rgba(0, 0, 0, fb); c.paint()
# ---------- audio: plucked rope-bass (Karplus-Strong, D dorian), creaks, lift motor, crashes ----------
def audio(path):
    from scipy.signal import butter, lfilter
    N = int(TEND * SR); L = np.zeros(N); Rr = np.zeros(N); rg = np.random.default_rng(1)
    def add(s, t, g=1., pan=0.):
        i = int(t * SR); s = s[:max(0, N - i)]; L[i:i + len(s)] += s * g * (1 - pan * .5); Rr[i:i + len(s)] += s * g * (1 + pan * .5)
    def tt(d): return np.arange(int(d * SR)) / SR
    def ks(f, d=1.6, bright=.5):
        p = int(SR / f); n = int(d * SR); x = np.zeros(n + p); x[:p] = rg.uniform(-1, 1, p); x[:p] = np.convolve(x[:p], np.ones(6) / 6, 'same')
        a = np.zeros(p + 1); exc = np.zeros(n); exc[:p] = x[:p]; den = np.zeros(p + 2); den[0] = 1; den[p] = -.5 * .997; den[p + 1] = -.5 * .997
        return lfilter([1], den, exc) * np.minimum(1, (n - np.arange(n)) / 2000)
    def bp(s, a, b): q, w = butter(2, [a / (SR / 2), b / (SR / 2)], 'band'); return lfilter(q, w, s)
    def creak(d, f0):
        t = tt(d); f = f0 * (1 + .35 * np.sin(t * 5) + .2 * np.sin(t * 13)); ph = np.cumsum(f) / SR
        return bp((ph % 1 < .06).astype(float), 350, 2400) * np.sin(np.pi * t / d) ** .7
    def crash(big):
        t = tt(1.8); s = np.sin(2 * np.pi * (38 * t + 5 * (1 - np.exp(-t * 18)))) * np.exp(-t * 3.2) * 1.3 + bp(rg.normal(0, 1, len(t)), 90, 1400) * np.exp(-t * 5) * .9
        for f in (311, 467, 733, 1180, 1720): s += .13 * np.sin(2 * np.pi * f * t) * np.exp(-t * rg.uniform(3, 8))
        return s * big
    def clank(): t = tt(.7); return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((1240, 9), (2010, 13), (3320, 18))) / 3
    def whir(d, a=90, b=170): t = tt(d); f = np.linspace(a, b, len(t)); s = 2 * ((np.cumsum(f) / SR) % 1) - 1; return bp(s, 120, 900) * np.sin(np.pi * t / d) ** .5
    def whoosh(d): t = tt(d); return bp(rg.normal(0, 1, len(t)), 500, 3500) * (t / d) ** 2
    D = 73.42; sc = [0, 2, 3, 5, 7, 9, 10]
    def nt(k): return D * 2 ** ((sc[k % 7] + 12 * (k // 7)) / 12)
    # groove: plucked bass ostinato, denser with each round
    beat = .4; k = 0; t = 2.9
    pat = [0, 4, 7, 4, 6, 4, 3, 4]
    while t < LREL - 3.0:
        i = max(j for j in range(6) if t >= R[j][0]); add(ks(nt(pat[k % 8] + (i % 3) * 1), .9), t, .20, -.3 + .6 * (k % 2))
        if i >= 2: add(ks(nt(pat[(k * 3) % 8] + 14), .5), t + beat / 2, .10, .4)
        if i >= 1 and k % 2: x = tt(.08); add(bp(rg.normal(0, 1, len(x)), 2500, 7000) * np.exp(-x * 60), t, .22)
        k += 1; t += beat
    # hook
    add(ks(nt(0) / 1, 1.2), 0.02, .5); add(whir(.4, 150, 90), .33, .35); add(whoosh(.85), F1, .5); add(clank(), F1 + .34, .6, .3); add(crash(.9), F1 + .85)
    for i, (s, d, o, kg, n) in enumerate(R):
        add(whir(.6 if i < 5 else 1.3), s, .35)
        if n:
            for j in range(4): add(ks(nt(7 + n + j), .5), s + .28 + .14 * j, .28, .3)
        rel = s + 1.1 if i < 5 else LREL
        add(creak(.5 + .12 * i, 28 + 5 * i), rel, .5 + .1 * i, -.2)
        for m in (0, 2, 4, 7): add(ks(nt(7 + n + m), 1.5), rel + .15 + .02 * m, .26, m * .1 - .3)
        x = tt(.5); add(np.sin(2 * np.pi * (48 * x + 2 * (1 - np.exp(-x * 25)))) * np.exp(-x * 8), rel + .05, .4 + .12 * i)
        if i < 5: add(whir(.4, 170, 80), s + d - .5, .25)
    # suspense: heart-like thumps + creaks
    for j in range(3): 
        x = tt(.35); add(np.sin(2 * np.pi * 55 * x) * np.exp(-x * 12), R[5][0] + 1.9 + j, .9); add(ks(nt(21), .5), R[5][0] + 1.9 + j, .35)
    add(creak(3., 18), R[5][0] + 1.8, .45, .2); add(creak(2.4, 24), LREL + .5, .35, -.3)
    for j, m in enumerate((0, 4, 7, 9, 11, 14)): add(ks(nt(m + 7), 2.6), LREL + .28 + .07 * j, .34, -.5 + .2 * j)
    for j in range(5): add(ks(nt(14 - j), .5), UNW + .12 + .22 * j, .34); 
    add(creak(1.2, 45), UNW + .1, .6); add(whoosh(.85), F2, .7); add(clank(), F2 + .34, .8, .4); add(crash(1.5), F2 + .85)
    for j in range(6): add(ks(nt(7 + 2 * j), 1.6), FIN + .35 + .17 * j, .32, -.5 + .2 * j)
    for m in (0, 4, 7, 9, 11): add(ks(nt(m), 2.5), FIN + 1.6, .3)
    S = np.stack([L, Rr], 1); room = np.random.default_rng(5).normal(0, .004, N); S += room[:, None]
    S /= np.percentile(np.abs(S), 99.9); S = np.tanh(S * 1.1); S *= .9 / np.abs(S).max()
    S[-int(.7 * SR):] *= np.linspace(1, 0, int(.7 * SR))[:, None]
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32767).astype(np.int16).tobytes())
def main():
    if sys.argv[1] == 'keys':
        od = sys.argv[2]; os.makedirs(od, exist_ok=True)
        for ts in sys.argv[3:]: frame(float(ts)); surf.write_to_png(f"{od}/k_{float(ts):05.1f}.png")
        return
    out = sys.argv[2]; wav = out + '.wav'; audio(wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF): frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait(); os.remove(wav)
if __name__ == '__main__': main()

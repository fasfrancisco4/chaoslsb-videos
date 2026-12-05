"""FASTEST SLIDE: carrera de braquistócrona (4 rampas) + ronda 2 tautócrona (4 alturas, misma llegada).
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ..."""
import sys, math, subprocess, json
import numpy as np, cairo
from sim import build, tauto_pos, TAUTO_T, BX, BY

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
INK = (0.165, 0.118, 0.271); PAPER = (0.988, 0.980, 1.0)
BG_TOP = (0.937, 0.914, 0.972); BG_BOT = (0.851, 0.812, 0.937)
CORAL = (0.976, 0.333, 0.353); AMBER = (0.957, 0.635, 0.0); INDIGO = (0.420, 0.306, 1.0); EMER = (0.0, 0.659, 0.471)
NAMES = ["SHORTEST", "ROUND", "DIVE", "SWOOP"]; COLS = [CORAL, AMBER, INDIGO, EMER]
TR = build()
ORDER = sorted(range(4), key=lambda i: TR[i].T)
# ---- línea de tiempo
GO1 = 4.6; SLOW1 = 0.2
FIN = [GO1 + TR[i].T / SLOW1 for i in range(4)]
R1_END = 14.0; R2 = 14.6; GO2 = 18.7; SLOW2 = 0.25
ARR = GO2 + TAUTO_T / SLOW2
OUTRO = 27.6; TOTAL = 31.0
# tiempo real de la ronda 2 (cámara lenta que se suelta tras la llegada)
_ts = np.arange(GO2, TOTAL + 0.1, 1 / 600)
_f = SLOW2 + (0.75 - SLOW2) * np.clip((_ts - (ARR + 1.2)) / 1.2, 0, 1)
_real2 = np.concatenate([[0], np.cumsum(_f[:-1]) / 600])
def real2(t): return 0.0 if t < GO2 else float(np.interp(t, _ts, _real2))
# ronda 1: px
S1 = 300; X1 = (W - BX * S1) / 2; Y1 = 520
def w2s1(x, y): return X1 + x * S1, Y1 + y * S1
# ronda 2
S2 = 140; X2 = (W - 2 * math.pi * S2) / 2; TOPS = [430, 730, 1030, 1330]
TH0 = [0.12 * math.pi, 0.38 * math.pi, 0.62 * math.pi, 0.86 * math.pi]
R2COL = [CORAL, AMBER, INDIGO, EMER]
BR = 22


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x):
    x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def text(cr, s, x, y, size, col, align='c', alpha=1.0, outline=None, weight=cairo.FONT_WEIGHT_BOLD):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); cr.set_font_size(size)
    e = cr.text_extents(s)
    x0 = x - e.width / 2 - e.x_bearing if align == 'c' else (x if align == 'l' else x - e.width - e.x_bearing)
    cr.move_to(x0, y)
    if outline:
        cr.text_path(s); cr.set_source_rgba(*outline[0], alpha); cr.set_line_width(outline[1])
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke_preserve(); cr.set_source_rgba(*col, alpha); cr.fill()
    else:
        cr.set_source_rgba(*col, alpha); cr.show_text(s)
    return e.width


def fit(cr, s, maxw, size):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    w = cr.text_extents(s).width; return size if w <= maxw else size * maxw / w


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def banner(cr, s, y, size, t_in, t, col=INK, fg=PAPER, t_out=None, rot=-0.02):
    a = pop((t - t_in) / 0.25)
    if t_out is not None: a *= 1 - ease((t - t_out) / 0.25)
    if a <= 0: return
    size = fit(cr, s, W - 150, size)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); bw = e.width + 70; bh = size * 1.5
    sc = 0.6 + 0.4 * back((t - t_in) / 0.3)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc); cr.rotate(rot)
    cr.set_source_rgba(0, 0, 0, 0.12 * a); rrect(cr, -bw / 2 + 6, -bh / 2 + 8, bw, bh, 24); cr.fill()
    cr.set_source_rgba(*col, a); rrect(cr, -bw / 2, -bh / 2, bw, bh, 24); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


def background(cr):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG_TOP); g.add_color_stop_rgb(1, *BG_BOT)
    cr.set_source(g); cr.paint()
    cr.set_line_width(1.5); cr.set_source_rgba(*INK, 0.055)
    for x in range(0, W + 1, 54): cr.move_to(x + 0.5, 0); cr.line_to(x + 0.5, H)
    for y in range(0, H + 1, 54): cr.move_to(0, y + 0.5); cr.line_to(W, y + 0.5)
    cr.stroke()


def ball(cr, x, y, col, r=BR, alpha=1.0, glow=0.0):
    if glow > 0:
        g = cairo.RadialGradient(x, y, r, x, y, r * 3.2); g.add_color_stop_rgba(0, *col, 0.5 * glow); g.add_color_stop_rgba(1, *col, 0)
        cr.set_source(g); cr.arc(x, y, r * 3.2, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(0, 0, 0, 0.18 * alpha); cr.arc(x + 3, y + 5, r, 0, 2 * math.pi); cr.fill()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r)
    g.add_color_stop_rgba(0, *[min(1, c * 0.5 + 0.55) for c in col], alpha); g.add_color_stop_rgba(1, *col, alpha)
    cr.set_source(g); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill_preserve()
    cr.set_source_rgba(*INK, alpha); cr.set_line_width(3.5); cr.stroke()


def polyline(cr, pts, frac=1.0):
    n = max(2, int(len(pts) * frac))
    cr.move_to(*pts[0])
    for p in pts[1:n:4]: cr.line_to(*p)
    cr.line_to(*pts[n - 1])


def track1(cr, i, frac, alpha=1.0):
    pts = [w2s1(x, y) for x, y in TR[i].p]
    # carril: sombra + color, desplazado hacia abajo el radio de la bola (la bola rueda encima)
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    polyline(cr, [(x + 2, y + 5) for x, y in pts], frac); cr.set_source_rgba(0, 0, 0, 0.12 * alpha); cr.set_line_width(11); cr.stroke()
    polyline(cr, pts, frac); cr.set_source_rgba(*INK, alpha); cr.set_line_width(12); cr.stroke()
    polyline(cr, pts, frac); cr.set_source_rgba(*COLS[i], alpha); cr.set_line_width(7); cr.stroke()


def pill(cr, cx, cy, w, h, col, label, a, chip=True):
    cr.set_source_rgba(*PAPER, 0.92 * a); rrect(cr, cx - w / 2, cy - h / 2, w, h, h / 2); cr.fill()
    cr.set_source_rgba(*col, a); cr.set_line_width(4); rrect(cr, cx - w / 2, cy - h / 2, w, h, h / 2); cr.stroke()
    if chip:
        ball(cr, cx - w / 2 + h / 2 + 4, cy, col, r=h * 0.3, alpha=a)
        text(cr, label, cx + h * 0.3, cy + h * 0.17, h * 0.46, INK, alpha=a)
    else:
        text(cr, label, cx, cy + h * 0.17, h * 0.46, INK, alpha=a)


for _tr in TR:
    _g = np.gradient(_tr.p, axis=0); _g /= np.linalg.norm(_g, axis=1)[:, None]
    _tr.nx, _tr.ny = _g[:, 1], -_g[:, 0]
OFF = BR + 5
def bpos1(i, rt):
    tr = TR[i]; x, y = w2s1(*tr.pos(rt))
    s = np.interp(rt, tr.ts, tr.ss) if rt < tr.T else tr.L
    nx = np.interp(s, tr.s, tr.nx); ny = np.interp(s, tr.s, tr.ny); n = math.hypot(nx, ny)
    return x + OFF * nx / n, y + OFF * ny / n
def bpos2(th0, rt):
    x, y = tauto_pos(th0, rt); x2, y2 = tauto_pos(th0, rt + 1e-4)
    # tangente en sentido de parámetro creciente = derivada de la cicloide en th
    th = 2 * math.acos(max(-1, min(1, (4 * math.cos(th0 / 2) * math.cos(math.sqrt(9.81 / 4) * rt)) / 4)))
    tx, ty = 1 - math.cos(th), math.sin(th); n = math.hypot(tx, ty) or 1
    return x, y, OFF * ty / n / S2, -OFF * tx / n / S2


def round1(cr, t):
    # cabecera
    text(cr, "WHICH SLIDE IS FASTEST?", W / 2, 175, fit(cr, "WHICH SLIDE IS FASTEST?", W - 100, 78), INK)
    text(cr, "same start · same finish · no friction", W / 2, 232, 36, INK, alpha=0.6, weight=cairo.FONT_WEIGHT_NORMAL)
    # bandera de meta en B y marca de salida
    bx, by = w2s1(BX, BY)
    cr.set_source_rgb(*INK); cr.set_line_width(5); cr.move_to(bx + 34, by + BR + 4); cr.line_to(bx + 34, by - 90); cr.stroke()
    for k in range(3):
        for j in range(2):
            cr.set_source_rgb(*(INK if (k + j) % 2 == 0 else PAPER)); cr.rectangle(bx + 36 + k * 16, by - 90 + j * 16, 16, 16); cr.fill()
    ax, ay = w2s1(0, 0)
    text(cr, "START", ax + 44, ay - 34, 30, INK, align='l', alpha=0.7)
    # carriles (se dibujan en la intro)
    for i in [1, 2, 0, 3]:
        track1(cr, i, ease((t - 0.05 - 0.1 * i) / 0.7))
    # leyenda «pick your color»
    if t < GO1 + 0.4:
        a = pop((t - 0.6) / 0.35) * (1 - ease((t - GO1) / 0.35))
        text(cr, "PICK YOUR COLOR", W / 2, 296, 38, INK, alpha=a)
        for i in range(4):
            cx = W / 2 + (-1 if i % 2 == 0 else 1) * 250; cy = 340 + (i // 2) * 66
            aa = a * pop((t - 0.7 - 0.12 * i) / 0.3)
            pill(cr, cx, cy, 440, 56, COLS[i], NAMES[i], aa)
    # cuenta atrás
    for k, s in enumerate(["3", "2", "1"]):
        tk = GO1 - 2.1 + k * 0.7
        if tk <= t < tk + 0.7:
            x = (t - tk) / 0.7; sc = 1.4 - 0.4 * pop(x * 3); a = 1 - ease((x - 0.6) / 0.4)
            cr.save(); cr.translate(770, 700); cr.scale(sc, sc)
            text(cr, s, 0, 60, 170, INK, alpha=a, outline=(PAPER, 14)); cr.restore()
    if GO1 <= t < GO1 + 0.8:
        a = 1 - ease((t - GO1 - 0.45) / 0.35)
        cr.save(); cr.translate(770, 700); cr.scale(1 + 0.3 * (t - GO1), 1 + 0.3 * (t - GO1))
        text(cr, "GO!", 0, 55, 160, EMER, alpha=a, outline=(PAPER, 14)); cr.restore()
    rt = max(0.0, (t - GO1) * SLOW1)
    # estelas
    for i in [0, 1, 2, 3]:
        if rt <= 0: break
        tr = TR[i]; n = 14
        for k in range(n, 0, -1):
            tk = rt - k * 0.012
            if tk < 0: continue
            x, y = bpos1(i, tk); a = 0.28 * (1 - k / n)
            cr.set_source_rgba(*COLS[i], a); cr.arc(x, y, BR * (1 - 0.5 * k / n), 0, 2 * math.pi); cr.fill()
    # bolas (entran cayendo en la intro)
    zorder = [0, 2, 1, 3] if rt < 0.5 else sorted(range(4), key=lambda i: -TR[i].T)
    for i in zorder:
        if t < GO1:
            td = t - (0.25 + 0.14 * i)
            if td < 0: continue
            # caída con rebote
            x, y = w2s1(0, 0); x += OFF
            if td < 0.35: y = y - 300 * (1 - (td / 0.35) ** 2)
            elif td < 0.6: u = (td - 0.35) / 0.25; y = y - 70 * 4 * u * (1 - u)
            ball(cr, x, y, COLS[i])
        else:
            x, y = bpos1(i, rt)
            done = t >= FIN[i]
            ball(cr, x, y, COLS[i], glow=(1.0 if i == ORDER[0] and done else 0))
    # pie: cronómetro + tabla
    if t >= GO1 - 2.1:
        a = pop((t - GO1 + 2.1) / 0.3)
        rtd = min(rt, TR[ORDER[-1]].T)
        text(cr, "RACE TIME", W / 2 - 230, 1345, 36, INK, alpha=0.65 * a)
        text(cr, "%.3f s" % rtd, W / 2 - 230, 1430, 84, INK, alpha=a)
        text(cr, "SLOW MOTION", W / 2 + 230, 1345, 36, INK, alpha=0.65 * a)
        text(cr, "5× SLOWER", W / 2 + 230, 1430, 60, INK, alpha=a * (0.6 + 0.4 * (rt > 0 and rt < TR[ORDER[-1]].T)))
    for place, i in enumerate(ORDER):
        if t < FIN[i]: continue
        a = pop((t - FIN[i]) / 0.25); y = 1525 + place * 82
        cr.save(); cr.translate(W / 2, y); s = 0.8 + 0.2 * back((t - FIN[i]) / 0.3); cr.scale(s, s)
        col = COLS[i]
        cr.set_source_rgba(*(col if place == 0 else PAPER), 0.95 * a); rrect(cr, -380, -34, 760, 68, 34); cr.fill()
        cr.set_source_rgba(*col, a); cr.set_line_width(4); rrect(cr, -380, -34, 760, 68, 34); cr.stroke()
        fg = PAPER if place == 0 else INK
        text(cr, ["1ST", "2ND", "3RD", "4TH"][place], -320, 13, 34, fg, align='l', alpha=a)
        ball(cr, -200, 0, col, r=16, alpha=a)
        text(cr, NAMES[i], -165, 13, 36, fg, align='l', alpha=a)
        text(cr, "%.3f s" % TR[i].T, 340, 13, 36, fg, align='r', alpha=a)
        cr.restore()
    # banners
    w = ORDER[0]
    banner(cr, "%s WINS!" % NAMES[w], 330, 84, FIN[w] + 0.05, t, col=EMER, t_out=FIN[ORDER[-1]] + 0.3)
    banner(cr, "THE SHORTEST PATH CAME LAST!", 330, 60, FIN[ORDER[-1]] + 0.45, t, t_out=FIN[ORDER[-1]] + 1.75)
    banner(cr, "THE SWOOP IS A CYCLOID", 330, 64, FIN[ORDER[-1]] + 1.9, t, col=EMER, t_out=R1_END)
    if t > FIN[ORDER[-1]] + 2.0:
        a = pop((t - FIN[ORDER[-1]] - 2.0) / 0.4)
        text(cr, "the fastest curve between 2 points", W / 2, 432, 40, INK, alpha=a)


def round2(cr, t):
    text(cr, "ROUND 2", W / 2, 150, 46, INK, alpha=0.65)
    text(cr, "SAME CURVE, 4 HEIGHTS", W / 2, 222, fit(cr, "SAME CURVE, 4 HEIGHTS", W - 100, 74), INK)
    rt = real2(t)
    # línea del fondo
    xb = X2 + math.pi * S2
    cr.set_source_rgba(*INK, 0.35); cr.set_line_width(3); cr.set_dash([14, 12])
    cr.move_to(xb, TOPS[0] - 20); cr.line_to(xb, TOPS[-1] + 2 * S2 + 30); cr.stroke(); cr.set_dash([])
    flash = 0.0
    if rt >= TAUTO_T:
        k = round((rt - TAUTO_T) / (2 * TAUTO_T)); tp = TAUTO_T * (1 + 2 * k)
        dts = abs(rt - tp) / max(1e-6, (rt / max(t - GO2, 1e-3)))
        flash = max(0, 1 - abs(rt - tp) / 0.08)
    if flash > 0:
        cr.set_source_rgba(*EMER, 0.5 * flash); cr.set_line_width(10)
        cr.move_to(xb, TOPS[0] - 20); cr.line_to(xb, TOPS[-1] + 2 * S2 + 30); cr.stroke()
    th = np.linspace(0, 2 * math.pi, 600)
    for j in range(4):
        top = TOPS[j]; a = pop((t - R2 - 0.1 * j) / 0.4)
        pts = [(X2 + S2 * (u - math.sin(u)), top + S2 * (1 - math.cos(u))) for u in th]
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        polyline(cr, pts); cr.set_source_rgba(*INK, a); cr.set_line_width(12); cr.stroke()
        polyline(cr, pts); cr.set_source_rgba(*R2COL[j], a); cr.set_line_width(7); cr.stroke()
        # marca de altura de salida
        x0, y0, ox, oy = bpos2(TH0[j], 0)
        sx, sy = X2 + S2 * (x0 + ox), top + S2 * (y0 + oy)
        cr.set_source_rgba(*R2COL[j], 0.5 * a); cr.set_line_width(3); cr.set_dash([6, 8])
        cr.move_to(sx, sy); cr.line_to(X2 - 40, sy); cr.stroke(); cr.set_dash([])
        if t < GO2:
            td = t - (R2 + 0.5 + 0.18 * j)
            if td < 0: continue
            yy = sy - 260 * max(0, 1 - td / 0.3) ** 2
            ball(cr, sx, yy, R2COL[j], alpha=pop(td / 0.15))
        else:
            # estela
            for k in range(10, 0, -1):
                tk = rt - k * 0.015
                if tk < 0: continue
                x, y, ox, oy = bpos2(TH0[j], tk); x += ox; y += oy
                cr.set_source_rgba(*R2COL[j], 0.25 * (1 - k / 10)); cr.arc(X2 + S2 * x, top + S2 * y, BR * (1 - 0.5 * k / 10), 0, 2 * math.pi); cr.fill()
            x, y, ox, oy = bpos2(TH0[j], rt); x += ox; y += oy
            ball(cr, X2 + S2 * x, top + S2 * y, R2COL[j], glow=flash)
    # banners
    banner(cr, "WHO REACHES THE BOTTOM FIRST?", 330, 56, R2 + 1.4, t, col=CORAL, t_out=GO2 + 0.6)
    for k, s in enumerate(["3", "2", "1"]):
        tk = GO2 - 2.1 + k * 0.7
        if tk <= t < tk + 0.7:
            x = (t - tk) / 0.7; sc = 1.4 - 0.4 * pop(x * 3); a = 1 - ease((x - 0.6) / 0.4)
            cr.save(); cr.translate(W / 2, 1810); cr.scale(sc, sc)
            text(cr, s, 0, 0, 110, INK, alpha=a, outline=(PAPER, 12)); cr.restore()
    banner(cr, "WAIT FOR IT…", 330, 64, GO2 + 0.8, t, t_out=ARR - 0.1)
    banner(cr, "ALL 4 AT ONCE!", 330, 92, ARR, t, col=EMER, t_out=ARR + 2.0)
    banner(cr, "EVERY HEIGHT, SAME TIME", 330, 66, ARR + 2.15, t, t_out=OUTRO)
    # pie
    if t >= GO2:
        a = 1.0
        arrived = 4 if rt >= TAUTO_T else 0
        rtd = min(rt, TAUTO_T)
        text(cr, "TIME TO BOTTOM", W / 2 - 240, 1730, 32, INK, alpha=0.65)
        text(cr, "%.3f s" % rtd, W / 2 - 240, 1800, 64, INK)
        text(cr, "AT THE BOTTOM", W / 2 + 240, 1730, 32, INK, alpha=0.65)
        sc = 1 + 0.25 * max(0, 1 - (t - ARR) / 0.25) if t >= ARR else 1
        cr.save(); cr.translate(W / 2 + 240, 1800); cr.scale(sc, sc)
        text(cr, "%d / 4" % arrived, 0, 0, 64, EMER if arrived else INK); cr.restore()


def outro(cr, t):
    to = t - OUTRO
    cr.set_source_rgba(*INK, ease(to / 0.4)); cr.paint()
    a = pop((to - 0.2) / 0.4)
    cr.save(); cr.translate(W / 2, 760); s = 0.7 + 0.3 * back((to - 0.2) / 0.45); cr.scale(s, s)
    text(cr, "THE CYCLOID", 0, 0, 120, PAPER, alpha=a); cr.restore()
    # mini cicloide dibujándose
    fr = ease((to - 0.4) / 0.9)
    if fr > 0:
        th = np.linspace(0, 2 * math.pi, 400); sc = 120; x0 = W / 2 - math.pi * sc
        pts = [(x0 + sc * (u - math.sin(u)), 860 + sc * (1 - math.cos(u))) for u in th]
        polyline(cr, pts, fr); cr.set_source_rgb(*EMER); cr.set_line_width(9); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    for k, s in enumerate(["FASTEST PATH  ✓", "SAME ARRIVAL TIME  ✓"]):
        a = pop((to - 1.0 - 0.4 * k) / 0.35)
        text(cr, s, W / 2, 1250 + k * 90, 58, PAPER if k else (0.6, 1.0, 0.85), alpha=a)
    a = pop((to - 1.9) / 0.4)
    text(cr, "CHAOS LAB", W / 2, 1640, 40, PAPER, alpha=0.6 * a)
    f = ease((to - 2.6) / 0.8)
    if f > 0: cr.set_source_rgba(0, 0, 0, f); cr.paint()


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    background(cr)
    if t < R2:
        round1(cr, t)
        if t > R1_END:
            cr.set_source_rgba(*BG_BOT, ease((t - R1_END) / (R2 - R1_END))); cr.paint()
    else:
        round2(cr, t)
        if t < R2 + 0.3:
            cr.set_source_rgba(*BG_BOT, 1 - ease((t - R2) / 0.3)); cr.paint()
    if t >= OUTRO: outro(cr, t)
    return surf


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(total=TOTAL, fin=FIN, arr=ARR)))
        sys.exit()
    out = sys.argv[1]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(int(round(TOTAL * FPS))):
        a = np.ndarray((H, W, 4), np.uint8, frame(i / FPS).get_data())
        p.stdin.write(np.ascontiguousarray(a[:, :, :3]).tobytes())
    p.stdin.close(); p.wait()
    # eventos para el sonido
    r2 = [(float(t), real2(t)) for t in np.arange(GO2, TOTAL, 1 / 200)]
    json.dump(dict(total=TOTAL, go1=GO1, slow1=SLOW1, fin=FIN, order=ORDER, go2=GO2, arr=ARR, r2=r2, tauto=TAUTO_T,
                   outro=OUTRO, r2start=R2), open('timeline.json', 'w'))

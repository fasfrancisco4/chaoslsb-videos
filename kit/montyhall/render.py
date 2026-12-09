"""MONTY HALL x10.000: 3 puertas, 1 premio. Eliges una, se abre otra vacía: ¿cambiar o quedarse?
Se juegan 10.000 partidas (seed 161): quedarse gana 33 %, cambiar 67 %. Explicación final 1/3 vs 2/3.
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ...   (genera audio.wav)"""
import sys, math, subprocess, json, wave
import numpy as np, cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
BG_T = (0.055, 0.13, 0.11); BG_B = (0.02, 0.06, 0.05)
CREAM = (0.97, 0.93, 0.84); DOOR = (0.80, 0.27, 0.22); DOOR_D = (0.58, 0.17, 0.15)
GOLD = (1.0, 0.80, 0.25); STAY = (1.0, 0.55, 0.20); SWITCH = (0.25, 0.85, 0.95); GREY = (0.45, 0.52, 0.50)
WHITE = (1, 1, 1)

SEED = 161; N = 10000
rng = np.random.default_rng(SEED)
PR = rng.integers(0, 3, N); PK = rng.integers(0, 3, N)
OPEN = np.array([[d for d in range(3) if d != PK[i] and d != PR[i]][0] for i in range(N)])
ST = np.cumsum(PR == PK); SW = np.cumsum(PR != PK)
# game 1 shown slowly is game index 0 — make act-1 demo consistent: pick #1 (index 0) visually
# visual remap so that the pick of game 0 is door 0
def vmap(i, d): return (d - PK[0]) % 3 if i == 0 else d

T_SIM0, T_SIM1 = 8.6, 21.6
T_RES = 21.9; T_WHY = 25.4; TOTAL = 30.6


def n_at(t):
    if t < T_SIM0: return 0
    u = min((t - T_SIM0) / (T_SIM1 - T_SIM0), 1)
    return int(min(N, math.floor(10 ** (4 * u ** 1.15))))


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def win(t, a, b, f=0.25): return min(ease((t - a) / f), ease((b - t) / f))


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


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def star(cr, x, y, r, col, a=1.0, rot=0):
    cr.new_path()
    for k in range(10):
        rr = r if k % 2 == 0 else r * 0.45
        ang = -math.pi / 2 + k * math.pi / 5 + rot
        (cr.move_to if k == 0 else cr.line_to)(x + rr * math.cos(ang), y + rr * math.sin(ang))
    cr.close_path(); cr.set_source_rgba(*col, a); cr.fill()


def door(cr, cx, cy, w, h, num, openf, prize, pick=0.0, dim=0.0, label=True):
    """openf 0..1 apertura; prize True/False/None(no mostrar interior)"""
    x, y = cx - w / 2, cy - h / 2
    # marco
    rrect(cr, x - w * 0.07, y - w * 0.07, w * 1.14, h + w * 0.07, w * 0.06); cr.set_source_rgb(*CREAM); cr.fill()
    # interior
    cr.rectangle(x, y, w, h); cr.set_source_rgb(0.03, 0.05, 0.05); cr.fill()
    if openf > 0.05 and prize is not None:
        if prize:
            g = cairo.RadialGradient(cx, cy, 0, cx, cy, w * 0.7)
            g.add_color_stop_rgba(0, *GOLD, 0.55 * openf); g.add_color_stop_rgba(1, *GOLD, 0)
            cr.rectangle(x, y, w, h); cr.set_source(g); cr.fill()
            star(cr, cx, cy, w * 0.32 * pop(openf), GOLD)
            if label: text(cr, "PRIZE", cx, cy + w * 0.62, w * 0.17, GOLD, alpha=openf)
        else:
            cr.set_line_width(w * 0.05); cr.set_source_rgba(*GREY, openf); cr.set_line_cap(cairo.LINE_CAP_ROUND)
            d = w * 0.16
            cr.move_to(cx - d, cy - d); cr.line_to(cx + d, cy + d); cr.move_to(cx + d, cy - d); cr.line_to(cx - d, cy + d); cr.stroke()
            if label: text(cr, "EMPTY", cx, cy + w * 0.5, w * 0.15, GREY, alpha=openf)
    # hoja (gira sobre bisagra izquierda)
    dw = w * math.cos(openf * math.pi * 0.47)
    if dw > 1:
        cr.save(); cr.rectangle(x, y, dw, h)
        lg = cairo.LinearGradient(x, 0, x + dw, 0)
        sh = 1 - 0.35 * openf
        lg.add_color_stop_rgb(0, *[c * sh for c in DOOR]); lg.add_color_stop_rgb(1, *[c * sh for c in DOOR_D])
        cr.set_source(lg); cr.fill()
        s = dw / w
        cr.set_line_width(max(1, w * 0.025)); cr.set_source_rgba(0, 0, 0, 0.22)
        for (px, py, pw, ph) in [(0.14, 0.08, 0.72, 0.36), (0.14, 0.52, 0.72, 0.38)]:
            cr.rectangle(x + px * dw, y + py * h, pw * dw, ph * h); cr.stroke()
        cr.arc(x + dw * 0.86, cy, w * 0.035 * max(s, 0.3), 0, 2 * math.pi); cr.set_source_rgb(*GOLD); cr.fill()
        if s > 0.4:
            cr.save(); cr.translate(x + dw / 2, y + h * 0.27); cr.scale(s, 1)
            cr.arc(0, 0, w * 0.17, 0, 2 * math.pi); cr.set_source_rgb(*CREAM); cr.fill()
            text(cr, str(num), 0, w * 0.075, w * 0.21, DOOR_D)
            cr.restore()
        cr.restore()
    if dim > 0:
        rrect(cr, x - w * 0.07, y - w * 0.07, w * 1.14, h + w * 0.07, w * 0.06); cr.set_source_rgba(*BG_B, 0.6 * dim); cr.fill()
    if pick > 0:
        rrect(cr, x - w * 0.12, y - w * 0.12, w * 1.24, h + w * 0.17, w * 0.09)
        cr.set_line_width(w * 0.035); cr.set_source_rgba(*SWITCH, pick); cr.stroke()


def banner(cr, s, y, size, col, a, fg=None, padx=36, pady=22):
    if a <= 0: return
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); w = e.width + 2 * padx; h = size + 2 * pady
    sc = 0.85 + 0.15 * back(a)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc)
    rrect(cr, -w / 2, -h / 2, w, h, h / 2); cr.set_source_rgba(*col, a); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg or BG_B, alpha=a)
    cr.restore()


# historial para la gráfica (n log-espaciado)
NS = np.unique(np.round(np.logspace(0, 4, 500)).astype(int))
RATE_ST = ST[NS - 1] / NS * 100; RATE_SW = SW[NS - 1] / NS * 100
CX0, CX1, CY0, CY1 = 150, 990, 1170, 1560


def chart(cr, n, a, final=0.0):
    if a <= 0: return
    cr.save(); cr.push_group()
    rrect(cr, 90, 1110, 900, 500, 30); cr.set_source_rgba(1, 1, 1, 0.05); cr.fill()
    text(cr, "WIN RATE", 120, 1150, 30, CREAM, 'l', alpha=0.8)
    def Y(p): return CY1 - (CY1 - CY0) * p / 100
    def X(nn): return CX0 + (CX1 - CX0) * math.log10(max(nn, 1)) / 4
    cr.set_line_width(2)
    for p in (0, 100):
        cr.set_source_rgba(1, 1, 1, 0.15); cr.move_to(CX0, Y(p)); cr.line_to(CX1, Y(p)); cr.stroke()
    cr.set_dash([10, 10]); cr.set_source_rgba(*CREAM, 0.55); cr.move_to(CX0, Y(50)); cr.line_to(CX1, Y(50)); cr.stroke(); cr.set_dash([])
    text(cr, "50/50?", CX0 - 14, Y(50) + 9, 24, CREAM, 'r', alpha=0.7)
    for p, c in ((100 / 3, STAY), (200 / 3, SWITCH)):
        if final > 0:
            cr.set_dash([4, 8]); cr.set_source_rgba(*c, 0.6 * final); cr.move_to(CX0, Y(p)); cr.line_to(CX1, Y(p)); cr.stroke(); cr.set_dash([])
            text(cr, "1/3" if p < 50 else "2/3", CX0 - 14, Y(p) + 9, 24, c, 'r', alpha=final)
    for k, lab in enumerate(["1", "10", "100", "1K", "10K"]):
        text(cr, lab, X(10 ** k), CY1 + 40, 24, CREAM, alpha=0.5)
    if n >= 1:
        m = np.searchsorted(NS, n, 'right')
        for rates, c, cur in ((RATE_ST, STAY, ST[n - 1] / n * 100), (RATE_SW, SWITCH, SW[n - 1] / n * 100)):
            cr.set_line_width(6); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_source_rgb(*c)
            pts = [(X(NS[j]), Y(rates[j])) for j in range(m)] + [(X(n), Y(cur))]
            cr.move_to(*pts[0])
            for p in pts[1:]: cr.line_to(*p)
            cr.stroke()
            cr.arc(X(n), Y(cur), 12, 0, 2 * math.pi); cr.fill()
    cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()


def scorebar(cr, y, name, col, wins, n, a, glow=0.0):
    if a <= 0: return
    cr.save(); cr.push_group()
    rrect(cr, 90, y - 70, 900, 140, 34); cr.set_source_rgba(1, 1, 1, 0.06 + 0.08 * glow); cr.fill()
    if glow > 0:
        rrect(cr, 90, y - 70, 900, 140, 34); cr.set_line_width(5); cr.set_source_rgba(*col, glow); cr.stroke()
    text(cr, name, 125, y - 14, 44, col, 'l')
    p = wins / n * 100 if n else 0
    text(cr, f"{p:.1f}%" if n else "–", 955, y + 4, 70, WHITE, 'r')
    text(cr, f"{wins:,} WINS", 125, y + 36, 28, CREAM, 'l', alpha=0.7)
    rrect(cr, 380, y - 34, 330, 22, 11); cr.set_source_rgba(1, 1, 1, 0.12); cr.fill()
    if n:
        rrect(cr, 380, y - 34, max(22, 330 * p / 100), 22, 11); cr.set_source_rgb(*col); cr.fill()
    cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()


def counter(cr, n, a):
    if a <= 0: return
    text(cr, "GAMES PLAYED", W / 2, 1712, 30, CREAM, alpha=0.65 * a)
    text(cr, f"{n:,}", W / 2, 1800, 84, WHITE, alpha=a)


def confetti(cr, t0, t):
    if t < t0: return
    r = np.random.default_rng(5); dt = t - t0
    for k in range(120):
        x = r.uniform(0, W); vy = r.uniform(250, 600); y = -40 + vy * dt - 0 * r.uniform(0, 200)
        y = r.uniform(-300, 0) + vy * dt
        if y > H: continue
        c = [SWITCH, GOLD, CREAM, WHITE][k % 4]
        cr.save(); cr.translate(x + 30 * math.sin(dt * 3 + k), y); cr.rotate(dt * r.uniform(-6, 6))
        cr.rectangle(-9, -5, 18, 10); cr.set_source_rgba(*c, max(0, 1 - dt / 3.2)); cr.fill(); cr.restore()


DX = [220, 540, 860]


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG_T); g.add_color_stop_rgb(1, *BG_B)
    cr.set_source(g); cr.paint()
    # foco
    rg = cairo.RadialGradient(W / 2, 700, 50, W / 2, 700, 900); rg.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.07); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(rg); cr.paint()

    if t < T_SIM0:
        # ---- ACTO 1: una partida
        text(cr, "3 DOORS · 1 PRIZE", W / 2, 205, 62, CREAM, alpha=pop(t / 0.4))
        sub = "PICK A DOOR…" if t < 1.3 else ("THEN ONE EMPTY DOOR OPENS" if t < 3.9 else "")
        if sub: text(cr, sub, W / 2, 275, 36, GOLD, alpha=win(t, 0.2, 3.9, 0.2))
        mv = ease((t - 7.6) / 1.0)  # se encogen al pasar al acto 2
        for d in range(3):
            app = back((t - 0.08 * d) / 0.45)
            if app <= 0: continue
            cx = DX[d]; cy = 760 - (760 - 470) * mv; sc = 1 - 0.45 * mv
            prize = d == 1
            op = 0.0
            if d == 2: op = ease((t - 2.5) / 0.7)
            if d == 1: op = ease((t - 6.6) / 0.6)
            if d == 0: op = ease((t - 6.6) / 0.6)
            pick = ease((t - 1.3) / 0.3)
            dim = 0.0
            cr.save(); cr.translate(cx, cy); cr.scale(app * sc, app * sc)
            door(cr, 0, 0, 250, 440, d + 1, op, prize, pick=pick if d == 0 else 0, dim=dim)
            cr.restore()
            if d == 0 and 1.3 < t < 6.4:
                text(cr, "YOUR PICK", cx, cy + 300, 34, SWITCH, alpha=win(t, 1.4, 6.4, 0.2))
        if 4.0 < t < 6.5:
            a = win(t, 4.0, 6.5, 0.2)
            banner(cr, "SWITCH OR STAY?", 1240, 84, WHITE, a)
            text(cr, "MOST PEOPLE SAY: IT'S 50/50", W / 2, 1370, 38, CREAM, alpha=a)
            cr.save()
            for k, (lab, c, x) in enumerate((("STAY", STAY, 330), ("SWITCH", SWITCH, 750))):
                aa = win(t, 4.3 + 0.15 * k, 6.5, 0.2)
                rrect(cr, x - 160, 1450, 320, 110, 55); cr.set_source_rgba(*c, aa); cr.fill()
                text(cr, lab, x, 1522, 52, BG_B, alpha=aa)
            cr.restore()
        if 6.6 < t < 8.6:
            a = win(t, 6.7, 8.6, 0.2)
            text(cr, "SWITCH WINS… THIS TIME.", W / 2, 1260, 56, SWITCH, alpha=a)
            text(cr, "1 GAME PROVES NOTHING.", W / 2, 1360, 44, CREAM, alpha=win(t, 7.1, 8.6, 0.2))
            banner(cr, "LET'S PLAY 10,000 TIMES", 1490, 54, GOLD, win(t, 7.5, 9.0, 0.2))
        counter(cr, 0, ease((t - 0.3) / 0.4))
        return s

    n = n_at(t)
    # ---- ACTO 2: simulación
    if t < T_WHY:
        aout = 1 - ease((t - (T_WHY - 0.5)) / 0.5)
        i = max(n - 1, 0)
        gi = i
        # mini puertas: la partida actual
        rate = 0 if t < T_SIM0 + 0.01 else n / max(t - T_SIM0, 0.01)
        cr.save(); cr.push_group()
        if t < T_RES:
            # fase dentro de la partida (para las primeras lentas)
            if n <= 8:
                # tiempo dentro de la partida
                tt = T_SIM0 + (T_SIM1 - T_SIM0) * (math.log10(max(n, 1)) / 4) ** (1 / 1.15)
                tn = T_SIM0 + (T_SIM1 - T_SIM0) * (math.log10(n + 1) / 4) ** (1 / 1.15)
                f = (t - tt) / max(tn - tt, 0.05)
            else:
                f = 1.0
            for d in range(3):
                vd = vmap(gi, d)
                op = 0.0
                if d == OPEN[gi]: op = ease(f / 0.35)
                elif f > 0.55: op = ease((f - 0.55) / 0.35)
                cr.save(); cr.translate(DX[vd], 470); cr.scale(0.55, 0.55)
                door(cr, 0, 0, 250, 440, vd + 1, op if n > 0 else 0, PR[gi] == d, pick=1.0 if d == PK[gi] else 0, label=False)
                cr.restore()
            if n >= 1:
                stw = PR[gi] == PK[gi]
                lab, c = ("STAY WINS", STAY) if stw else ("SWITCH WINS", SWITCH)
                text(cr, lab, W / 2, 680, 40, c, alpha=1.0 if n > 8 else ease((f - 0.6) / 0.3))
        else:
            r2 = ease((t - T_RES) / 0.6)
            for d in range(3):
                cr.save(); cr.translate(DX[d], 470); cr.scale(0.55, 0.55)
                door(cr, 0, 0, 250, 440, d + 1, 0, None)
                cr.restore()
            cr.rectangle(0, 300, W, 420); cr.set_source_rgba(*BG_T, 0.75 * r2); cr.fill()
            banner(cr, "SWITCHING WINS 2× MORE!", 480, 62, SWITCH, r2)
            text(cr, f"{SW[-1]:,} vs {ST[-1]:,}", W / 2, 640, 46, CREAM, alpha=ease((t - T_RES - 0.5) / 0.4))
        text(cr, "10,000 GAMES · SAME RULES", W / 2, 205, 50, CREAM)
        sw_on = t >= T_RES
        scorebar(cr, 830, "STAY", STAY, int(ST[i]) if n else 0, n, 1.0)
        scorebar(cr, 990, "SWITCH", SWITCH, int(SW[i]) if n else 0, n, 1.0, glow=ease((t - T_RES) / 0.4))
        chart(cr, n, 1.0, final=ease((t - T_RES) / 0.6))
        counter(cr, n, 1.0)
        cr.pop_group_to_source(); cr.paint_with_alpha(aout * ease((t - T_SIM0) / 0.4)); cr.restore()
        # preguntas sobre la gráfica
        if 10 <= n <= 14 or (t > T_SIM0 and 12.3 < t < 13.9):
            pass
        tq1 = (T_SIM0 + (T_SIM1 - T_SIM0) * (1 / 4) ** (1 / 1.15))  # n = 10
        banner(cr, "STAY IS WINNING?!", 1360, 54, STAY, win(t, 11.8, 13.2, 0.2))
        tq2 = (T_SIM0 + (T_SIM1 - T_SIM0) * (math.log10(30) / 4) ** (1 / 1.15))
        banner(cr, "NECK AND NECK… SO 50/50?", 1360, 50, CREAM, win(t, 13.4, 15.2, 0.2))
        banner(cr, "WAIT FOR IT…", 1360, 54, GOLD, win(t, 18.0, 20.6, 0.2))
        confetti(cr, T_RES, t)
        return s

    # ---- ACTO 3: por qué
    tw = t - T_WHY
    text(cr, "WHY?", W / 2, 230, 90, GOLD, alpha=pop(tw / 0.4))
    for d in range(3):
        cr.save(); cr.translate(DX[d], 640); cr.scale(0.8, 0.8)
        op = ease((tw - 1.6) / 0.6) if d == 2 else 0
        door(cr, 0, 0, 250, 440, d + 1, op, False if d == 2 else None, pick=1.0 if d == 0 else 0)
        cr.restore()
    a1 = ease((tw - 0.3) / 0.4)
    text(cr, "1/3", DX[0], 1010, 72, STAY, alpha=a1)
    text(cr, "YOUR PICK", DX[0], 1060, 30, STAY, alpha=a1 * 0.8)
    # llave 2/3: de puertas 2-3 se encoge a la puerta 2
    a2 = ease((tw - 0.7) / 0.4); sh = ease((tw - 2.2) / 0.7)
    x0 = DX[1] - 110; x1 = (DX[2] + 110) * (1 - sh) + (DX[1] + 110) * sh
    cr.set_line_width(8); cr.set_source_rgba(*SWITCH, a2); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x0, 955); cr.line_to(x0, 975); cr.line_to(x1, 975); cr.line_to(x1, 955); cr.stroke()
    text(cr, "2/3", (x0 + x1) / 2, 1060, 72, SWITCH, alpha=a2)
    text(cr, "THE OTHER 2 DOORS", (x0 + x1) / 2, 1110, 28, SWITCH, alpha=a2 * 0.8 * (1 - sh))
    text(cr, "ALL OF IT MOVES HERE", (x0 + x1) / 2, 1110, 28, SWITCH, alpha=a2 * 0.8 * sh)
    a3 = ease((tw - 3.0) / 0.4)
    text(cr, "THE HOST ALWAYS SHOWS YOU", W / 2, 1290, 44, CREAM, alpha=a3)
    text(cr, "AN EMPTY DOOR — SO SWITCH!", W / 2, 1350, 44, CREAM, alpha=a3)
    banner(cr, "SO… WOULD YOU SWITCH?", 1560, 58, SWITCH, ease((tw - 3.6) / 0.4))
    counter(cr, N, 1 - ease(tw / 0.5))
    fo = ease((t - (TOTAL - 0.8)) / 0.8)
    if fo > 0: cr.set_source_rgba(0, 0, 0, fo); cr.paint()
    return s


def raw(i):
    s = frame(i / FPS); return bytes(np.ndarray((H, W, 4), np.uint8, s.get_data())[:, :, :3].copy().data)


# ---------------- sonido: marimba FM en Re dórico, tempo libre por partidas
SR = 48000


def sound(path):
    n = int((TOTAL + 1) * SR); Lc = np.zeros(n); Rc = np.zeros(n)

    def add(x, t0, g=1.0, pan=0.0):
        a = int(t0 * SR); b = min(n, a + len(x))
        if a >= n or b <= a: return
        Lc[a:b] += x[:b - a] * g * (1 - pan) / 2 * 1.4; Rc[a:b] += x[:b - a] * g * (1 + pan) / 2 * 1.4

    def fm(f, dur, g, t0, ratio=3.5, idx=2.0, pan=0.0, dec=6.0):
        tt = np.arange(int(dur * SR)) / SR; env = np.exp(-dec * tt) * (1 - np.exp(-tt * 400))
        x = np.sin(2 * np.pi * f * tt + idx * np.exp(-tt * 9) * np.sin(2 * np.pi * f * ratio * tt))
        add(x * env, t0, g, pan)

    def creak(t0, dur, g):
        m = int(dur * SR); x = np.random.default_rng(int(t0 * 100)).normal(0, 1, m)
        tt = np.arange(m) / SR; f = 180 + 120 * np.sin(np.pi * tt / dur)
        saw = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * tt)))
        x = np.convolve(x, np.ones(40) / 40, 'same') * 0.5 + saw * 0.25
        add(x * np.sin(np.pi * tt / dur) ** 2, t0, g)

    def buzz(t0, g):
        tt = np.arange(int(0.35 * SR)) / SR
        x = np.sign(np.sin(2 * np.pi * 98 * tt)) * 0.3 + np.sin(2 * np.pi * 147 * tt)
        add(np.convolve(x, np.ones(12) / 12, 'same') * np.exp(-tt * 6), t0, g)

    def sparkle(t0, g):
        for k, f in enumerate([1174.66, 1396.91, 1760.0, 2349.32]): fm(f, 0.6, g, t0 + 0.05 * k, ratio=1.41, idx=1.2, pan=-0.4 + 0.27 * k)

    DOR = [146.83, 164.81, 174.61, 196.0, 220.0, 246.94, 261.63]
    # acto 1
    for d in range(3): fm(293.66 * [1, 1.25, 1.5][d], 0.5, 0.3, 0.08 * d + 0.05, pan=-0.5 + 0.5 * d)
    fm(587.33, 0.4, 0.3, 1.3)
    creak(2.5, 0.7, 0.35); buzz(3.15, 0.35)
    # pregunta: pulso de tensión
    for k in range(8): fm(73.42, 0.3, 0.35, 4.0 + 0.3125 * k, ratio=1.0, idx=0.8, dec=9)
    creak(6.6, 0.6, 0.3); sparkle(7.0, 0.22)
    # acto 2: una nota por partida (capado) que sube de registro con el ritmo
    last = -1; tk = T_SIM0
    while tk < T_SIM1:
        nn = n_at(tk)
        if nn != last and nn >= 1:
            i = nn - 1; sw = PR[i] != PK[i]
            deg = (nn * 3) % 7; octv = 2 if sw else 1
            f = DOR[deg] * octv
            fm(f, 0.25 if nn > 30 else 0.5, 0.22 if nn > 30 else 0.32, tk, ratio=3.5 if sw else 2.0, pan=0.45 if sw else -0.45)
            last = nn
        tk += 1 / 22
    # riser
    m = int((T_SIM1 - 16.5) * SR); x = np.arange(m) / m
    nz = np.random.default_rng(3).normal(0, 1, m); nz = np.convolve(nz, np.ones(20) / 20, 'same')
    add(nz * x ** 2 * 0.5 + np.sin(2 * np.pi * np.cumsum(110 + 330 * x ** 2) / SR) * x ** 2 * 0.15, 16.5)
    # bajo pulsante
    for k in range(int((T_SIM1 - T_SIM0) / 0.5)): fm(73.42 if k % 4 < 2 else 65.41, 0.4, 0.28, T_SIM0 + 0.5 * k, ratio=1.0, idx=1.0, dec=7)
    # resultado
    fm(55.0, 1.5, 0.6, T_RES, ratio=1.0, idx=3.0, dec=3)
    for f in [293.66, 369.99, 440.0, 587.33, 739.99]: fm(f, 2.2, 0.2, T_RES + 0.02, ratio=2.0, idx=1.0, dec=1.8)
    sparkle(T_RES + 0.4, 0.2)
    # por qué
    fm(392.0, 0.6, 0.25, T_WHY + 0.3); fm(587.33, 0.6, 0.25, T_WHY + 0.7)
    creak(T_WHY + 1.6, 0.6, 0.25); buzz(T_WHY + 2.1, 0.2)
    for k, f in enumerate([440.0, 587.33, 739.99]): fm(f, 0.5, 0.22, T_WHY + 2.3 + 0.12 * k, ratio=1.41, idx=1.0)
    for f in [146.83, 220.0, 293.66, 369.99, 440.0]: fm(f, 3.2, 0.22, T_WHY + 3.6, ratio=2.0, idx=0.7, dec=1.0)
    st = np.column_stack([Lc, Rc])[:int(TOTAL * SR)]
    nf = int(0.9 * SR); st[-nf:] *= np.linspace(1, 0, nf)[:, None]
    st = np.tanh(st * 1.3); st *= 0.9 / np.max(np.abs(st))
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(total=TOTAL, st=int(ST[-1]), sw=int(SW[-1]))))
        sys.exit()
    out = sys.argv[1]
    sound('audio.wav')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-i', 'audio.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for b in pool.imap(raw, range(int(round(TOTAL * FPS))), chunksize=8):
            p.stdin.write(b)
    p.stdin.close(); p.wait()

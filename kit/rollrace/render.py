"""ROLLING RACE «pick your color»: aro, bola hueca, disco y bola maciza (misma masa y radio) ruedan sin deslizar
por rampas idénticas; gana la de menor momento de inercia. Ronda 2: bola gigante 10 kg vs bola diminuta 0,1 kg → empate.
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ...   (genera también audio.wav)"""
import sys, math, subprocess, json, wave
import numpy as np, cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
PAPER_T = (1.0, 0.953, 0.906); PAPER_B = (0.984, 0.878, 0.812)
INK = (0.18, 0.12, 0.16); WHITE = (1, 1, 1)
CORAL = (0.976, 0.365, 0.333); LEMON = (0.949, 0.749, 0.0); SKY = (0.18, 0.62, 0.95); VIOLET = (0.47, 0.30, 0.86)
G = 9.81; TH = math.radians(12); L = 2.0  # rampa de 2 m
OBJ = [("RING", 1.0, CORAL), ("HOLLOW BALL", 2 / 3, LEMON), ("DISC", 0.5, SKY), ("SOLID BALL", 0.4, VIOLET)]
def acc(k): return G * math.sin(TH) / (1 + k)
TF = [math.sqrt(2 * L / acc(k)) for _, k, _ in OBJ]
ORDER = sorted(range(4), key=lambda i: TF[i])
# línea de tiempo
GO1 = 3.4; SLOW = 3.5
FIN1 = [GO1 + TF[i] * SLOW for i in range(4)]
R1_END = FIN1[ORDER[-1]] + 2.6
R2 = R1_END + 0.4; GO2 = R2 + 2.6
TF2 = math.sqrt(2 * L / acc(0.4))
FIN2 = GO2 + TF2 * SLOW
OUTRO = FIN2 + 3.0; TOTAL = OUTRO + 3.6
# geometría rampas (ronda 1)
RX0, RX1 = 110, 970
DROP = (RX1 - RX0) * math.tan(TH)
LANES = [570, 850, 1130, 1410]  # y del inicio de la rampa (arriba izquierda)
RPX = 54
PXM = (RX1 - RX0) / math.cos(TH) / L  # px por metro a lo largo


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def text(cr, s, x, y, size, col, align='c', alpha=1.0, outline=None):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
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


def banner(cr, s, y, size, t_in, t, col=INK, fg=WHITE, t_out=None, rot=-0.02):
    a = pop((t - t_in) / 0.2)
    if t_out is not None: a *= 1 - ease((t - t_out) / 0.25)
    if a <= 0: return
    size = fit(cr, s, W - 160, size)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); bw = e.width + 64; bh = size * 1.5
    sc = 0.6 + 0.4 * back((t - t_in) / 0.28)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc); cr.rotate(rot)
    cr.set_source_rgba(0, 0, 0, 0.14 * a); rrect(cr, -bw / 2 + 6, -bh / 2 + 8, bw, bh, 22); cr.fill()
    cr.set_source_rgba(*col, a); rrect(cr, -bw / 2, -bh / 2, bw, bh, 22); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


def background(cr):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *PAPER_T); g.add_color_stop_rgb(1, *PAPER_B)
    cr.set_source(g); cr.paint()
    cr.set_source_rgba(*INK, 0.06)
    for x in range(0, W, 54):
        for y in range(0, H, 54):
            cr.arc(x + 27, y + 27, 2.2, 0, 6.283); cr.fill()


def ramp(cr, y0, x0=RX0, x1=RX1, flag=None):
    y1 = y0 + (x1 - x0) * math.tan(TH)
    cr.set_source_rgba(*INK, 0.10)
    cr.move_to(x0, y0); cr.line_to(x1, y1); cr.line_to(x1, y1 + 26); cr.line_to(x0, y1 + 26); cr.close_path(); cr.fill()
    cr.set_source_rgb(*INK); cr.set_line_width(8); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x0, y0); cr.line_to(x1, y1); cr.stroke()
    # meta a cuadros
    for k in range(6):
        cr.set_source_rgb(*(INK if k % 2 == 0 else WHITE)); cr.rectangle(x1 - 8, y1 - 60 + k * 10, 10, 10); cr.fill()
    cr.set_source_rgb(*INK); cr.set_line_width(3); cr.move_to(x1 - 8, y1); cr.line_to(x1 - 8, y1 - 64); cr.stroke()
    return y1


def body(cr, cx, cy, r, ang, k, col, scale_detail=1.0):
    cr.save(); cr.translate(cx, cy); cr.rotate(ang)
    cr.set_source_rgba(0, 0, 0, 0.12); cr.arc(4, 6, r, 0, 6.283); cr.fill()
    lw = max(3, r * 0.12)
    if k == 1.0:  # aro
        cr.set_source_rgb(*col); cr.set_line_width(r * 0.24); cr.arc(0, 0, r * 0.88, 0, 6.283); cr.stroke()
        cr.set_source_rgba(*INK, 0.85); cr.set_line_width(lw * 0.5)
        for a in (0, math.pi / 2, math.pi, 1.5 * math.pi):
            cr.move_to(0, 0); cr.line_to(r * 0.76 * math.cos(a), r * 0.76 * math.sin(a))
        cr.stroke(); cr.arc(0, 0, r * 0.12, 0, 6.283); cr.fill()
    elif k < 0.45:  # bola maciza
        g = cairo.RadialGradient(-r * 0.35, -r * 0.35, r * 0.1, 0, 0, r)
        g.add_color_stop_rgb(0, *[min(1, c + 0.35) for c in col]); g.add_color_stop_rgb(1, *[c * 0.7 for c in col])
        cr.set_source(g); cr.arc(0, 0, r, 0, 6.283); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.85); cr.set_line_width(lw * 0.6)
        cr.arc(0, 0, r * 0.62, -0.5, 0.9); cr.stroke(); cr.arc(0, 0, r * 0.62, math.pi - 0.5, math.pi + 0.9); cr.stroke()
    elif k < 0.6:  # disco
        cr.set_source_rgb(*col); cr.arc(0, 0, r, 0, 6.283); cr.fill()
        cr.set_source_rgba(*INK, 0.85); cr.set_line_width(lw * 0.5); cr.arc(0, 0, r * 0.93, 0, 6.283); cr.stroke()
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.move_to(0, 0); cr.arc(0, 0, r * 0.7, -0.35, 0.35); cr.close_path(); cr.fill()
        cr.move_to(0, 0); cr.arc(0, 0, r * 0.7, math.pi - 0.35, math.pi + 0.35); cr.close_path(); cr.fill()
    else:  # bola hueca: anillo grueso + interior claro
        cr.set_source_rgb(*col); cr.arc(0, 0, r, 0, 6.283); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.55); cr.arc(0, 0, r * 0.72, 0, 6.283); cr.fill()
        cr.set_source_rgba(*INK, 0.8); cr.set_line_width(lw * 0.5)
        cr.move_to(-r * 0.72, 0); cr.line_to(r * 0.72, 0); cr.stroke()
        cr.set_source_rgb(*col); cr.arc(r * 0.45, 0, r * 0.12, 0, 6.283); cr.fill()
    cr.restore()


def pos_on(y0, s_m, r, x0=RX0, pxm=PXM):
    d = s_m * pxm
    bx = x0 + d * math.cos(TH) + r * math.sin(TH) + 6
    by = y0 + d * math.sin(TH) - r * math.cos(TH) - 4
    return bx, by


def s_of(t, go, tf, k):
    rt = min(max(0, (t - go) / SLOW), tf)
    return 0.5 * acc(k) * rt * rt


def countdown(cr, go, t, y):
    for k, s in enumerate(["3", "2", "1", "GO!"]):
        t1 = go - 1.8 + 0.6 * k
        a = pop((t - t1) / 0.12) * (1 - ease((t - t1 - 0.45) / 0.15))
        if a > 0:
            sc = 1.4 - 0.4 * pop((t - t1) / 0.2)
            cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc)
            text(cr, s, 0, 0, 150, INK if k < 3 else CORAL, alpha=a, outline=(WHITE, 12)); cr.restore()


def round1(cr, t):
    for i, (name, k, col) in enumerate(OBJ):
        y0 = LANES[i]; y1 = ramp(cr, y0)
        s = s_of(t, GO1, TF[i], k)
        bx, by = pos_on(y0, s, RPX)
        body(cr, bx, by, RPX, s / (RPX / PXM), k, col)
        # etiqueta
        a = 1 - ease((t - GO1) / 0.4) if t < FIN1[ORDER[-1]] else pop((t - FIN1[i]) / 0.3)
        text(cr, name, RX0 + 2 * RPX + 30, y0 - 50, 44, col, align='l', alpha=max(a, 0.0), outline=(WHITE, 7))
        if t >= FIN1[i]:
            place = ORDER.index(i)
            lab = ["1ST", "2ND", "3RD", "4TH"][place]
            a = pop((t - FIN1[i]) / 0.25)
            cr.save(); cr.translate(RX1 - 130, y1 - 120); sc = 0.5 + 0.5 * back((t - FIN1[i]) / 0.3); cr.scale(sc, sc)
            cr.set_source_rgba(*(col if place == 0 else INK), a); rrect(cr, -70, -40, 140, 70, 18); cr.fill()
            text(cr, lab, 0, 12, 40, WHITE, alpha=a); cr.restore()
            rt = f"{TF[i]:.2f} s"
            text(cr, rt, RX1 - 130, y1 - 170, 32, INK, alpha=a)
    # títulos
    a = 1 - ease((t - GO1 + 0.3) / 0.3)
    text(cr, "WHICH ROLLS DOWN FIRST?", W / 2, 165, fit(cr, "WHICH ROLLS DOWN FIRST?", W - 120, 76), INK, alpha=a)
    text(cr, "same mass · same size · same ramp", W / 2, 232, 40, INK, alpha=0.7 * a)
    banner(cr, "PICK YOUR COLOR!", 330, 60, 0.0, t, col=CORAL, t_out=GO1 - 0.3)
    countdown(cr, GO1, t, 1560)
    if GO1 + 0.3 < t < FIN1[ORDER[0]]:
        banner(cr, "WHO WILL WIN?", 260, 66, GO1 + 0.3, t, t_out=FIN1[ORDER[0]] - 0.25)
    w = ORDER[0]
    banner(cr, f"{OBJ[w][0]} WINS!", 250, 80, FIN1[w] + 0.1, t, col=OBJ[w][2], t_out=R1_END - 0.3)
    last = FIN1[ORDER[-1]]
    banner(cr, "MASS AT THE RIM = HARDER TO SPIN", 370, 50, last + 0.4, t, col=INK, rot=0.015, t_out=R1_END - 0.3)


def round2(cr, t):
    t2 = t - R2
    banner(cr, "ROUND 2: GIANT vs TINY", 210, 70, R2 + 0.05, t, col=INK, t_out=GO2 - 0.2)
    if GO2 - 0.2 < t < FIN2:
        banner(cr, "WHICH WINS NOW?", 230, 72, GO2 - 0.1, t, col=CORAL, t_out=FIN2 - 0.2)
    lanes = [(640, 130, "10 kg", VIOLET), (1180, 26, "0.1 kg", (0.0, 0.62, 0.5))]
    for j, (y0, r, lab, col) in enumerate(lanes):
        y1 = ramp(cr, y0)
        s = s_of(t, GO2, TF2, 0.4)
        bx, by = pos_on(y0, s, r)
        body(cr, bx, by, r, s / (r / PXM), 0.4, col)
        a = 1 - ease((t - GO2) / 0.4)
        text(cr, ("GIANT BALL · " if j == 0 else "TINY BALL · ") + lab, RX0 + 10, y0 - (2 * r + 40) if j == 0 else y0 - 80,
             44, col, align='l', alpha=a, outline=(WHITE, 7))
        if t >= FIN2:
            aa = pop((t - FIN2) / 0.25)
            text(cr, f"{TF2:.2f} s", RX1 - 130, y1 - 2 * r - 40 if j == 0 else y1 - 90, 44, INK, alpha=aa)
    countdown(cr, GO2, t, 1600)
    if t >= FIN2:
        banner(cr, "IT'S A TIE!", 260, 96, FIN2 + 0.05, t, col=CORAL, t_out=OUTRO - 0.2)
        banner(cr, "SIZE & MASS DON'T MATTER", 1530, 58, FIN2 + 0.7, t, col=INK, rot=0.015, t_out=OUTRO - 0.2)


def hud(cr, t):
    if t > OUTRO: return
    by = 1700
    cr.set_source_rgba(*INK, 0.92); rrect(cr, 150, by, W - 300, 150, 34); cr.fill()
    if t < R2:
        rt = min(max(0, (t - GO1) / SLOW), TF[ORDER[-1]])
    else:
        rt = min(max(0, (t - GO2) / SLOW), TF2)
    text(cr, "RACE TIME", W / 2, by + 50, 32, (1, 0.85, 0.75))
    text(cr, f"{rt:.2f} s", W / 2, by + 125, 70, WHITE)
    run = (GO1 < t < FIN1[ORDER[-1]]) or (GO2 < t < FIN2)
    if run: text(cr, "SLOW-MO ×3.5", W / 2, by - 22, 30, INK, alpha=0.6)


def outro(cr, t):
    to = t - OUTRO
    cr.set_source_rgba(*INK, ease(to / 0.4)); cr.paint()
    a = pop((to - 0.2) / 0.35)
    text(cr, "ONLY THE SHAPE", W / 2, 470, 100, WHITE, alpha=a)
    text(cr, "DECIDES THE RACE", W / 2, 580, 84, (1, 0.8, 0.45), alpha=a)
    for k, i in enumerate(ORDER):
        aa = pop((to - 0.6 - 0.25 * k) / 0.3)
        y = 800 + k * 200
        if aa > 0:
            cr.push_group(); body(cr, 270, y, 60, to * 2 + k, OBJ[i][1], OBJ[i][2]); cr.pop_group_to_source(); cr.paint_with_alpha(aa)
        text(cr, OBJ[i][0], 370, y + 14, 52, WHITE, align='l', alpha=aa)
        text(cr, f"{TF[i]:.2f} s", W - 120, y + 14, 48, OBJ[i][2], align='r', alpha=aa)
    a = pop((to - 1.8) / 0.4)
    text(cr, "rolls a ramp? pick the solid ball.", W / 2, 1640, 40, WHITE, alpha=0.75 * a)
    f = ease((to - 2.7) / 0.9)
    if f > 0: cr.set_source_rgba(0, 0, 0, f); cr.paint()


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    background(cr)
    if t >= OUTRO + 0.4: outro(cr, t); return surf
    if t < R2:
        round1(cr, t)
        if t > R1_END: cr.set_source_rgba(*PAPER_B, ease((t - R1_END) / 0.4)); cr.paint()
    else:
        round2(cr, t)
        if t < R2 + 0.3: cr.set_source_rgba(*PAPER_B, 1 - ease((t - R2) / 0.3)); cr.paint()
    hud(cr, t)
    if t >= OUTRO: outro(cr, t)
    return surf


def raw(i):
    a = np.ndarray((H, W, 4), np.uint8, frame(i / FPS).get_data())
    return np.ascontiguousarray(a[:, :, :3]).tobytes()


# ---------------- sonido: plucks Karplus-Strong en La menor pentatónica, rodadura con ruido filtrado, wood-blocks
def sound(path):
    SR = 48000; N = int(TOTAL * SR) + SR; Lc = np.zeros(N); Rc = np.zeros(N); r = np.random.default_rng(5)
    def add(sig, t0, a, pan=0.0):
        i = int(t0 * SR); j = min(N, i + len(sig))
        if 0 <= i < N:
            Lc[i:j] += a * (1 - max(0, pan)) * sig[:j - i]
            Rc[i:j] += a * (1 + min(0, pan)) * sig[:j - i]
    def pluck(f, dur, a, t0, pan=0.0, damp=0.996):
        n = int(dur * SR); p = int(SR / f); buf = r.uniform(-1, 1, p); y = np.zeros(n)
        for i in range(n):
            y[i] = buf[i % p]; buf[i % p] = damp * 0.5 * (buf[i % p] + buf[(i + 1) % p])
        add(y, t0, a, pan)
    def block(t0, a, f=900):
        tt = np.arange(int(0.12 * SR)) / SR
        add((np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.3 * tt)) * np.exp(-tt / 0.02), t0, a)
    def thump(t0, a, f=70):
        tt = np.arange(int(0.5 * SR)) / SR
        add(np.sin(2 * np.pi * (f + 90 * np.exp(-tt / 0.025)) * tt) * np.exp(-tt / 0.12), t0, a)
    def roll(go, tfin, k, slow, a, pan, cutoff):
        n = int((tfin - go) * SR); tt = np.arange(n) / SR / slow
        v = acc(k) * tt; env = np.clip(v / 3.0, 0, 1)
        x = r.normal(0, 1, n); m = max(2, int(cutoff)); x = np.convolve(x, np.ones(m) / m, 'same')
        bump = 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(v * 6) / SR)
        add(x * env * bump * 3, go, a, pan)
    # intro
    for k, f in enumerate([220.0, 261.63, 329.63, 392.0]): pluck(f, 0.8, 0.35, 0.15 + 0.15 * k, pan=-0.6 + 0.4 * k)
    for go in (GO1, GO2):
        for k in range(3): block(go - 1.8 + 0.6 * k, 0.5)
        block(go, 0.6, 1400); thump(go, 0.4)
    pans = [-0.6, -0.2, 0.2, 0.6]
    for i, (_, k, _) in enumerate(OBJ): roll(GO1, FIN1[i], k, SLOW, 0.10, pans[i], 30 + 15 * i)
    notes = [880.0, 659.26, 523.25, 440.0]
    for place, i in enumerate(ORDER):
        pluck(notes[place], 1.4, 0.5 if place == 0 else 0.32, FIN1[i], pan=pans[i]); thump(FIN1[i], 0.25, 110)
    w = FIN1[ORDER[0]]
    for k, f in enumerate([440.0, 523.25, 659.26, 880.0]): pluck(f, 1.2, 0.25, w + 0.15 + 0.07 * k)
    last = FIN1[ORDER[-1]]; pluck(110.0, 1.5, 0.4, last + 0.4, damp=0.999)
    # transición
    nz = r.normal(0, 1, int(0.6 * SR)); nz = np.convolve(nz, np.ones(30) / 30, 'same') * np.sin(np.linspace(0, np.pi, len(nz))) ** 2
    add(nz * 3, R1_END - 0.1, 0.25)
    roll(GO2, FIN2, 0.4, SLOW, 0.16, -0.4, 80); roll(GO2, FIN2, 0.4, SLOW, 0.08, 0.4, 6)
    # tensión
    d = FIN2 - GO2; m = int(d * SR); x = np.arange(m) / m
    add(np.sin(2 * np.pi * np.cumsum(110 + 110 * x) / SR) * x ** 2 * 0.3, GO2, 1.0)
    thump(FIN2, 0.7, 55)
    for f in [440.0, 554.37, 659.26, 880.0]: pluck(f, 2.0, 0.28, FIN2 + 0.02)
    for k, f in enumerate([523.25, 659.26, 783.99]): pluck(f, 1.0, 0.22, FIN2 + 0.7 + 0.1 * k)
    # outro
    for k in range(4): pluck([880.0, 659.26, 523.25, 440.0][k], 1.0, 0.25, OUTRO + 0.6 + 0.25 * k, pan=-0.3 + 0.2 * k)
    for f in [110.0, 220.0, 329.63, 392.0, 493.88]: pluck(f, 3.0, 0.22, OUTRO + 1.8, damp=0.999)
    st = np.column_stack([Lc, Rc])[:int(TOTAL * SR)]
    nf = int(0.9 * SR); st[-nf:] *= np.linspace(1, 0, nf)[:, None]
    st = np.tanh(st * 1.3); st *= 0.9 / np.max(np.abs(st))
    st = (st * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(st.tobytes())


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(total=TOTAL, fin1=FIN1, r2=R2, fin2=FIN2, outro=OUTRO, tf=TF)))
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

"""FOLD TO THE MOON: una hoja de 0,1 mm doblada 42 veces (en teoría). Cámara con zoom-out logarítmico,
marcas de referencia (persona, casa, rascacielos, aviones, espacio, estación espacial, Luna), contador abajo.
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ...   (genera también audio.wav)"""
import sys, math, subprocess, json, wave
import numpy as np, cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
CREAM = (1.0, 0.965, 0.89); TANG = (1.0, 0.478, 0.16); INK = (0.07, 0.07, 0.12); MINT = (0.55, 1.0, 0.82)
T0 = 1e-4  # 0,1 mm
NF = 42
MOON = 3.844e8
# ---- tiempos de cada doblez: acelera, frena antes del final
iv = []
for n in range(1, NF + 1):
    if n <= 3: d = 0.75
    elif n <= 30: d = 0.75 - 0.4 * (n - 3) / 27
    elif n <= 38: d = 0.36
    elif n <= 41: d = 0.55
    else: d = 1.6  # pausa con pregunta antes del 42
    iv.append(d)
FT = list(np.cumsum([1.3] + iv[:-1]))  # FT[k] = instante del doblez k+1
FOLD_T = {n: FT[n - 1] for n in range(1, NF + 1)}
T42 = FOLD_T[42]; Q_T = FOLD_T[39] - 0.1
OUTRO = T42 + 4.4; TOTAL = OUTRO + 4.2
GROUND = 1500; TOPY = 640

REFS = [  # altura m, etiqueta, fold aprox
    (0.008, "PHONE · 8 mm"), (1.7, "A PERSON · 1.7 m"), (10, "A HOUSE · 10 m"), (828, "TALLEST TOWER · 828 m"),
    (11000, "AIRLINERS · 11 km"), (1e5, "SPACE BEGINS · 100 km"), (4.1e5, "SPACE STATION · 410 km"),
    (3.6e7, "SATELLITES · 36,000 km"), (MOON, "THE MOON · 384,400 km")]
CALLOUTS = {7: "THICKER THAN A PHONE", 14: "TALLER THAN YOU", 17: "TALLER THAN A HOUSE", 23: "TALLER THAN ANY TOWER",
            27: "ABOVE THE PLANES", 30: "IT'S IN SPACE!", 32: "PAST THE SPACE STATION", 39: ""}


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def folds_at(t):
    """número de dobleces continuo (con animación de 0,28 s)"""
    f = 0.0
    for n in range(1, NF + 1):
        f += ease((t - FOLD_T[n]) / (0.28 if n < 42 else 0.9))
    return f


def thick(t): return T0 * 2 ** folds_at(t)


def mpp(t):
    """metros por píxel de la cámara (suave, en log)"""
    th = thick(t)
    target = max(th, 0.002) / (GROUND - TOPY)
    if t > T42 + 0.9:  # final: aleja un poco para ver la Luna entera por debajo
        target *= 1 + 0.45 * ease((t - T42 - 0.9) / 1.5)
    return target


def fmt_len(m):
    if m < 0.01: return f"{m * 1000:.1f} mm"
    if m < 1: return f"{m * 100:.1f} cm"
    if m < 1000: return f"{m:,.1f} m" if m < 100 else f"{m:,.0f} m"
    return f"{m / 1000:,.1f} km" if m < 1e5 else f"{m / 1000:,.0f} km"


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


def banner(cr, s, y, size, t_in, t, col=TANG, fg=INK, t_out=None, rot=-0.02):
    a = pop((t - t_in) / 0.2)
    if t_out is not None: a *= 1 - ease((t - t_out) / 0.25)
    if a <= 0: return
    size = fit(cr, s, W - 160, size)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); bw = e.width + 64; bh = size * 1.5
    sc = 0.6 + 0.4 * back((t - t_in) / 0.28)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc); cr.rotate(rot)
    cr.set_source_rgba(0, 0, 0, 0.25 * a); rrect(cr, -bw / 2 + 6, -bh / 2 + 8, bw, bh, 22); cr.fill()
    cr.set_source_rgba(*col, a); rrect(cr, -bw / 2, -bh / 2, bw, bh, 22); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


rng = np.random.default_rng(7)
STARS = [(rng.uniform(0, W), rng.uniform(0, GROUND), rng.uniform(0.8, 2.6), rng.uniform(0, 6.28)) for _ in range(260)]


def sky(cr, t):
    th = thick(t); L = math.log10(max(th, 1e-4))  # -4 .. 8.6
    s = np.clip((L - 2.5) / 3.0, 0, 1)  # 0 = día, 1 = espacio
    top = (0.36 * (1 - s) + 0.01 * s, 0.62 * (1 - s) + 0.01 * s, 0.86 * (1 - s) + 0.05 * s)
    bot = (0.72 * (1 - s) + 0.04 * s, 0.86 * (1 - s) + 0.05 * s, 0.95 * (1 - s) + 0.14 * s)
    g = cairo.LinearGradient(0, 0, 0, GROUND)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    cr.set_source(g); cr.rectangle(0, 0, W, H); cr.fill()
    if s > 0.05:
        for x, y, r, ph in STARS:
            cr.set_source_rgba(1, 1, 1, s * (0.5 + 0.5 * math.sin(ph + t * 2))); cr.arc(x, y, r, 0, 6.283); cr.fill()
    # suelo -> planeta: el borde se curva al subir
    curv = np.clip((L - 4.0) / 3.0, 0, 1)
    R = 1e6 if curv < 0.01 else 2600 / curv ** 1.5
    cx, cy = W / 2, GROUND + R
    cr.save()
    if curv > 0.01:
        g2 = cairo.RadialGradient(cx, cy, R, cx, cy, R + 60)
        g2.add_color_stop_rgba(0, 0.4, 0.75, 1.0, 0.7 * curv); g2.add_color_stop_rgba(1, 0.4, 0.75, 1.0, 0)
        cr.set_source(g2); cr.arc(cx, cy, R + 60, 0, 6.283); cr.fill()
    gr = (0.30 * (1 - curv) + 0.12 * curv, 0.62 * (1 - curv) + 0.38 * curv, 0.36 * (1 - curv) + 0.78 * curv)
    cr.set_source_rgb(*gr); cr.arc(cx, cy, R, 0, 6.283); cr.fill()
    cr.restore()


def refs(cr, t):
    m = mpp(t)
    for h, lab in REFS:
        y = GROUND - h / m
        if y < 120 or y > GROUND - 14: continue
        a = min(1, (GROUND - 14 - y) / 50)
        if lab.startswith("THE MOON"): continue
        cr.set_source_rgba(1, 1, 1, 0.55 * a); cr.set_line_width(3); cr.set_dash([14, 12])
        cr.move_to(40, y); cr.line_to(W - 40, y); cr.stroke(); cr.set_dash([])
        text(cr, lab, 60, y - 14, fit(cr, lab, 520, 34), CREAM, align='l', alpha=a, outline=(INK, 6))
    # Luna
    y = GROUND - MOON / m
    if y > -300:
        r = max(70, 1.737e6 / m)
        a = min(1, (y + 300) / 300)
        mx = 280
        g = cairo.RadialGradient(mx - r * 0.3, y - r * 0.3, r * 0.1, mx, y, r)
        g.add_color_stop_rgba(0, 0.97, 0.96, 0.9, a); g.add_color_stop_rgba(1, 0.68, 0.67, 0.64, a)
        cr.set_source(g); cr.arc(mx, y, r, 0, 6.283); cr.fill()
        for dx, dy, rr in [(-0.35, -0.2, 0.18), (0.3, 0.25, 0.14), (0.1, -0.45, 0.1), (-0.15, 0.4, 0.12), (0.45, -0.15, 0.08)]:
            cr.set_source_rgba(0.55, 0.54, 0.52, 0.6 * a); cr.arc(mx + dx * r, y + dy * r, rr * r, 0, 6.283); cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.5 * a); cr.set_line_width(3); cr.set_dash([14, 12])
        cr.move_to(40, y); cr.line_to(mx - r - 20, y); cr.move_to(mx + r + 20, y); cr.line_to(W - 40, y); cr.stroke(); cr.set_dash([])
        text(cr, "THE MOON · 384,400 km", 300, y - r - 28, 44, CREAM, alpha=a, outline=(INK, 7))


def stack(cr, t):
    m = mpp(t); th = thick(t); f = folds_at(t)
    hpx = th / m
    w = 150
    x0 = 700 - w / 2
    top = GROUND - hpx
    # sombra / brillo
    g = cairo.LinearGradient(x0, 0, x0 + w, 0)
    g.add_color_stop_rgb(0, 0.93, 0.88, 0.78); g.add_color_stop_rgb(0.5, *CREAM); g.add_color_stop_rgb(1, 0.86, 0.8, 0.68)
    cr.set_source(g); cr.rectangle(x0, top, w, hpx + 2); cr.fill()
    # capas visibles mientras son gruesas
    layers = 2 ** f
    lp = hpx / layers
    if lp > 5:
        cr.set_source_rgba(0.75, 0.62, 0.45, 0.8); cr.set_line_width(1.5)
        k = 1
        while k < layers:
            y = GROUND - k * lp; cr.move_to(x0, y); cr.line_to(x0 + w, y); k += 1
        cr.stroke()
    # tapa naranja
    cr.set_source_rgb(*TANG); cr.rectangle(x0 - 8, top - 10, w + 16, 12); cr.fill()
    # flap del doblez: media hoja que gira sobre la bisagra
    for n in range(1, NF + 1):
        u = (t - FOLD_T[n]) / 0.28
        if 0 < u < 1:
            ang = math.pi * ease(u)
            cr.save(); cr.translate(x0 + w + 8, top); cr.set_source_rgba(*CREAM, 0.9 * (1 - u))
            L = 120 * (1 - 0.5 * u)
            cr.move_to(0, 0); cr.line_to(-L * math.cos(ang), -L * math.sin(ang) - 4)
            cr.set_line_width(10); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke(); cr.restore()
            a = 1 - u
            text(cr, "×2", x0 + w + 40, top - 20 - 40 * u, 46, TANG, align='l', alpha=a, outline=(INK, 6))
    return top


def hud(cr, t):
    f = folds_at(t); n = int(round(f - 0.49)) if f > 0.5 else 0
    n = sum(1 for k in range(1, NF + 1) if t >= FOLD_T[k])
    # título
    a = 1 - ease((t - 3.2) / 0.4)
    if a > 0:
        text(cr, "FOLD A SHEET OF PAPER", W / 2, 205, fit(cr, "FOLD A SHEET OF PAPER", W - 140, 74), CREAM, alpha=a, outline=(INK, 9))
        text(cr, "42 TIMES…", W / 2, 300, 96, TANG, alpha=a, outline=(INK, 10))
        text(cr, "HOW TALL DOES IT GET?", W / 2, 390, 56, CREAM, alpha=a, outline=(INK, 8))
    # llamadas
    for k, s in CALLOUTS.items():
        if not s: continue
        t1 = FOLD_T[k] + 0.25
        banner(cr, s, 300, 64, t1, t, t_out=t1 + 0.9)
    banner(cr, "WILL FOLD 42 REACH THE MOON?", 300, 64, Q_T, t, col=CREAM, t_out=T42 + 0.2)
    if t > T42 + 0.5:
        banner(cr, "IT PASSED THE MOON!", 280, 84, T42 + 0.6, t, col=MINT, rot=0.02, t_out=OUTRO - 0.2)
    # contador abajo
    by = 1600
    cr.set_source_rgba(0.02, 0.02, 0.06, 0.72); rrect(cr, 60, by, W - 120, 250, 34); cr.fill()
    text(cr, "FOLDS", 120, by + 70, 36, (0.75, 0.78, 0.9), align='l')
    pulse = 0
    for k in range(1, NF + 1):
        d = t - FOLD_T[k]
        if 0 <= d < 0.2: pulse = 1 - d / 0.2
    wn = text(cr, f"{n}", 120, by + 190, 120 + 14 * pulse, TANG, align='l')
    text(cr, "/ 42", 120 + wn + 18, by + 190, 54, (0.75, 0.78, 0.9), align='l')
    text(cr, "THICKNESS", W - 120, by + 70, 36, (0.75, 0.78, 0.9), align='r')
    s = fmt_len(T0 * 2 ** n)
    text(cr, s, W - 120, by + 175, fit(cr, s, 560, 92), CREAM, align='r')
    # barra hacia la Luna (log)
    fr = min(1, folds_at(t) / 42)
    cr.set_source_rgba(1, 1, 1, 0.15); rrect(cr, 120, by + 212, W - 240, 14, 7); cr.fill()
    cr.set_source_rgb(*TANG); rrect(cr, 120, by + 212, max(14, (W - 240) * fr), 14, 7); cr.fill()
    if t < OUTRO:
        text(cr, "(in theory — real paper gives up at ~12 folds)", W / 2, 1580, 28, CREAM, alpha=0.7)


def outro(cr, t):
    to = t - OUTRO
    cr.set_source_rgba(*INK, ease(to / 0.4) * 0.92); cr.paint()
    lines = [("0.1 mm", CREAM, 90), ("× 2 × 2 × 2 … 42 times", (0.75, 0.78, 0.9), 54), ("= 439,805 km", TANG, 110)]
    for k, (s, c, sz) in enumerate(lines):
        a = pop((to - 0.3 - 0.45 * k) / 0.35)
        text(cr, s, W / 2, 640 + 150 * k, fit(cr, s, W - 140, sz), c, alpha=a)
    a = pop((to - 1.8) / 0.4)
    text(cr, "DOUBLING BEATS DISTANCE", W / 2, 1150, fit(cr, "DOUBLING BEATS DISTANCE", W - 140, 70), MINT, alpha=a)
    text(cr, "how many folds to reach the Sun? ☀", W / 2, 1250, 42, CREAM, alpha=a * 0.85)
    f = ease((to - 3.2) / 0.9)
    if f > 0: cr.set_source_rgba(0, 0, 0, f); cr.paint()


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    sky(cr, t); refs(cr, t); stack(cr, t)
    if t > T42 and t < OUTRO:  # destello al pasar la Luna
        a = max(0, 1 - (t - T42 - 0.7) / 0.5) if t > T42 + 0.7 else 0
        if a > 0: cr.set_source_rgba(1, 1, 1, 0.5 * a); cr.paint()
    hud(cr, t)
    if t > 0 and t < 0.25: cr.set_source_rgba(0, 0, 0, 1 - t / 0.25); cr.paint()
    if t >= OUTRO: outro(cr, t)
    return surf


def raw(i):
    a = np.ndarray((H, W, 4), np.uint8, frame(i / FPS).get_data())
    return np.ascontiguousarray(a[:, :, :3]).tobytes()


# ---------------- sonido
def sound(path):
    SR = 48000; N = int(TOTAL * SR) + SR; out = np.zeros(N); r = np.random.default_rng(11)
    def add(sig, t0, a):
        i = int(t0 * SR); j = min(N, i + len(sig))
        if 0 <= i < N: out[i:j] += a * sig[:j - i]
    def bell(f, dur, a, t0, dec=0.5):
        tt = np.arange(int(dur * SR)) / SR
        s = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt / 0.08)
             + 0.2 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt / 0.03)) * np.exp(-tt / dec)
        add(s * np.minimum(1, tt / 0.004), t0, a)
    def crinkle(t0, a, dur=0.18):
        n = int(dur * SR); x = r.normal(0, 1, n)
        x = x - np.convolve(x, np.ones(6) / 6, 'same')  # agudo
        env = (r.random(n) < 0.04).astype(float); env = np.convolve(env, np.exp(-np.arange(300) / 60), 'same')
        add(x * env * np.exp(-np.arange(n) / (0.5 * n)), t0, a)
    # escala lidia ascendente (Re lidio), timbre campana/marimba
    lyd = [0, 2, 4, 6, 7, 9, 11]
    for n in range(1, NF + 1):
        t0 = FOLD_T[n]
        crinkle(t0, 0.35 if n < 42 else 0.6)
        deg = n - 1; f = 146.83 * 2 ** ((lyd[deg % 7] + 12 * (deg // 7)) / 12)
        while f > 1700: f /= 2
        bell(f, 1.2, 0.22, t0 + 0.02, dec=0.35)
        if n in CALLOUTS and CALLOUTS[n]: bell(f * 1.5, 1.0, 0.12, t0 + 0.27, dec=0.4)
    # dron grave que sube con log(altura)
    n = int(TOTAL * SR); tt = np.arange(n) / SR
    ts = np.arange(0, TOTAL, 0.02); fl = np.array([folds_at(x) for x in ts])
    fol = np.interp(tt, ts, fl)
    fr = 55 * 2 ** (fol / 42 * 2.0)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    dr = (np.sin(ph) + 0.4 * np.sin(1.5 * ph) + 0.25 * np.sin(2 * ph)) * (0.25 + 0.75 * fol / 42)
    dr *= np.minimum(1, tt / 1.0) * (1 - np.clip((tt - OUTRO) / 1.5, 0, 1))
    add(dr, 0, 0.12)
    # riser antes del 42
    d = T42 - Q_T; m = int(d * SR); x = np.arange(m) / m
    nz = r.normal(0, 1, m); nz = np.convolve(nz, np.ones(25) / 25, 'same')
    add(nz * x ** 2 * 0.7 + np.sin(2 * np.pi * np.cumsum(220 + 660 * x ** 2) / SR) * x ** 2 * 0.15, Q_T, 1.0)
    # impacto del 42 + acorde
    tt2 = np.arange(int(0.6 * SR)) / SR
    add(np.sin(2 * np.pi * (60 + 100 * np.exp(-tt2 / 0.03)) * tt2) * np.exp(-tt2 / 0.15), T42 + 0.6, 0.8)
    for k, f in enumerate([293.66, 369.99, 440.0, 554.37, 659.26]): bell(f, 2.5, 0.16, T42 + 0.65 + 0.06 * k, dec=0.9)
    # outro: arpegio por línea
    for k, f in enumerate([587.33, 739.99, 880.0]): bell(f, 1.5, 0.2, OUTRO + 0.3 + 0.45 * k, dec=0.6)
    for f in [146.83, 220.0, 293.66, 415.30, 554.37]: bell(f, 3.0, 0.12, OUTRO + 1.8, dec=1.4)
    out2 = out[:int(TOTAL * SR)]
    nf = int(0.9 * SR); out2[-nf:] *= np.linspace(1, 0, nf)
    out2 = np.tanh(out2 * 1.4); out2 *= 0.9 / np.max(np.abs(out2))
    st = (np.column_stack([out2, out2]) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(st.tobytes())


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(total=TOTAL, t42=T42, q=Q_T, outro=OUTRO)))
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

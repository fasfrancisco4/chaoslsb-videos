"""AGUJAS DE BUFFON: se tiran 10.000 agujas sobre un suelo de tablas (separación = longitud de la aguja).
2 × tiradas ÷ cruces → π. Empieza de una en una y acelera; la cámara se aleja para que quepan.
Sonido: 'tic' metálico por aguja (al acelerar se vuelve lluvia), nota de marimba en escala lidia cuando cruza
(las primeras), campana en cada hito 10/100/1.000/10.000, pad que sube de tono.
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ..."""
import sys, math, subprocess, json, wave
import numpy as np, cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
BG = (0.07, 0.08, 0.14); FLOOR = (0.94, 0.89, 0.79); LINE = (0.30, 0.22, 0.17)
HIT = (0.92, 0.27, 0.26); MISS = (0.36, 0.47, 0.64); GOLD = (1.0, 0.78, 0.25); CREAM = (0.97, 0.94, 0.88)
TEAL = (0.30, 0.80, 0.74)
SEED = 283; N = 10000
TOTAL = 30.0
T0 = 0.25; TS = 6.0; TE = 24.0   # 10 agujas lentas hasta TS, luego exponencial hasta 10.000 en TE
FY0, FY1 = 330, 1410; FH = FY1 - FY0; CY = (FY0 + FY1) / 2

rng = np.random.default_rng(SEED)
YF = rng.random(N); TH = rng.random(N) * math.pi
HC = 0.5 * np.abs(np.sin(TH)); CROSS = (YF < HC) | (1 - YF < HC)
CUM = np.cumsum(CROSS)
r2 = np.random.default_rng(7)
UX = r2.random(N) - 0.5; UYI = r2.random(N) - 0.5   # posición normalizada en la zona visible al caer


def count_at(t):
    if t < T0: return 0
    if t < TS: return min(10, 1 + int((t - T0) / ((TS - T0) / 10)))
    if t >= TE: return N
    return int(10 * 1000 ** ((t - TS) / (TE - TS)))


def drop_time(k):  # instante en que cae la aguja k (0-based)
    if k < 10: return T0 + k * (TS - T0) / 10
    return TS + (TE - TS) * math.log((k + 1) / 10, 1000)


DT = np.array([drop_time(k) for k in range(N)])


def scale_at(t):  # píxeles por unidad (longitud de aguja = espaciado = 1)
    n = max(count_at(t), 10)
    return 250 * (n / 10) ** -0.36


# posición mundo de cada aguja: dentro de la zona visible en su instante de caída, con fracción vertical YF
SC_DROP = np.array([250 * (max(k + 1, 10) / 10) ** -0.36 for k in range(N)])
WX = UX * (W - 60) / SC_DROP
WYB = np.floor(UYI * (FH - 40) / SC_DROP)
WY = WYB + YF   # líneas en enteros


def est_at(n):
    c = CUM[n - 1] if n > 0 else 0
    return (2 * n / c) if c else None


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def win(t, a, b, f=0.25): return min(ease((t - a) / f), ease((b - t) / f))


def text(cr, s, x, y, size, col, align='c', alpha=1.0, weight=cairo.FONT_WEIGHT_BOLD):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); cr.set_font_size(size)
    e = cr.text_extents(s)
    x0 = x - e.width / 2 - e.x_bearing if align == 'c' else (x if align == 'l' else x - e.width - e.x_bearing)
    cr.move_to(x0, y); cr.set_source_rgba(*col, alpha); cr.show_text(s)


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def banner(cr, s, y, size, col, a, fg=(1, 1, 1)):
    if a <= 0: return
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); w = e.width + 72; h = size + 44
    sc = 0.85 + 0.15 * back(a)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc)
    rrect(cr, -w / 2 + 6, -h / 2 + 8, w, h, h / 2); cr.set_source_rgba(0, 0, 0, 0.35 * a); cr.fill()
    rrect(cr, -w / 2, -h / 2, w, h, h / 2); cr.set_source_rgba(*col, a); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


def fmt(n): return f"{n:,}"


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
    cr.set_source_rgb(*BG); cr.paint()
    g = cairo.RadialGradient(W / 2, CY, 100, W / 2, CY, 1200); g.add_color_stop_rgba(0, 0.2, 0.22, 0.4, 0.35); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(g); cr.paint()
    n = count_at(t); sc = scale_at(t)
    # suelo
    cr.save(); rrect(cr, 24, FY0, W - 48, FH, 28); cr.clip()
    cr.set_source_rgb(*FLOOR); cr.paint()
    # vetas suaves de las tablas
    top = (FY0 - CY) / sc; bot = (FY1 - CY) / sc
    for j in range(int(math.floor(top)), int(math.ceil(bot)) + 1):
        y = CY + j * sc
        if sc > 40:
            cr.set_source_rgba(*LINE, 0.06); cr.rectangle(0, y + sc * 0.3, W, sc * 0.08); cr.fill()
        cr.set_source_rgba(*LINE, 0.85 if sc > 30 else 0.6); cr.set_line_width(max(1.2, min(5, sc * 0.022)))
        cr.move_to(0, y); cr.line_to(W, y); cr.stroke()
    # agujas
    if n > 0:
        idx = np.arange(n)
        age = t - DT[:n]
        cx = W / 2 + WX[:n] * sc; cy = CY + WY[:n] * sc
        hl = 0.5 * sc
        lw = max(1.6, min(9, sc * 0.035))
        # recién caídas: caen girando y encogiendo
        an = np.clip(age / 0.28, 0, 1)
        grow = 1 + (1 - an) * 1.2
        th = TH[:n] + (1 - an) * 1.6
        dx = np.cos(th) * hl * grow; dy = np.sin(th) * hl * grow
        cross = CROSS[:n]
        old_fade = 1.0
        for flag, col in ((False, MISS), (True, HIT)):
            m = cross == flag
            if not m.any(): continue
            cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(lw)
            settled = m & (an >= 1)
            for i in np.nonzero(settled)[0]:
                cr.move_to(cx[i] - dx[i], cy[i] - dy[i]); cr.line_to(cx[i] + dx[i], cy[i] + dy[i])
            cr.set_source_rgb(*col); cr.stroke()
            moving = m & (an < 1)
            for i in np.nonzero(moving)[0]:
                cr.move_to(cx[i] - dx[i] + 8, cy[i] - dy[i] + 14); cr.line_to(cx[i] + dx[i] + 8, cy[i] + dy[i] + 14)
                cr.set_source_rgba(0, 0, 0, 0.18 * (1 - an[i])); cr.stroke()
                cr.move_to(cx[i] - dx[i], cy[i] - dy[i]); cr.line_to(cx[i] + dx[i], cy[i] + dy[i])
                cr.set_source_rgba(*col, 0.4 + 0.6 * an[i]); cr.stroke()
        # en la fase lenta, marcar la última aguja que cruza con destello
        if n <= 10 and sc > 100:
            i = n - 1; a = 1 - ease((t - DT[i] - 0.28) / 0.6)
            if a > 0 and age[i] > 0.28 and cross[i]:
                cr.arc(cx[i], cy[i], hl * 1.25, 0, 2 * math.pi); cr.set_source_rgba(*HIT, 0.18 * a); cr.fill()
                text(cr, "CROSSES!", cx[i], cy[i] - hl * 0.9 - 10, 40, HIT, alpha=a)
            elif a > 0 and age[i] > 0.28:
                text(cr, "MISS", cx[i], cy[i] - hl * 0.9 - 10, 38, MISS, alpha=a)
    cr.restore()
    rrect(cr, 24, FY0, W - 48, FH, 28); cr.set_source_rgba(1, 1, 1, 0.25); cr.set_line_width(3); cr.stroke()
    # cabecera
    if t < TS + 0.5:
        a = 1 - ease((t - TS) / 0.4)
        text(cr, "DROP NEEDLES ON A STRIPED FLOOR", W / 2, 165, 48, CREAM, alpha=a)
        text(cr, "COUNT THE ONES THAT CROSS A LINE", W / 2, 240, 42, HIT, alpha=a)
    else:
        a = ease((t - TS - 0.1) / 0.4)
        text(cr, f"{fmt(n)} NEEDLES", W / 2, 185, 72, CREAM, alpha=a)
        text(cr, "NEEDLE LENGTH = GAP BETWEEN LINES", W / 2, 255, 32, TEAL, alpha=a * 0.9)
    # panel inferior
    py = 1450
    rrect(cr, 24, py, W - 48, 440, 28); cr.set_source_rgba(1, 1, 1, 0.06); cr.fill()
    c = int(CUM[n - 1]) if n else 0
    text(cr, "DROPPED", 70, py + 58, 30, CREAM, 'l', alpha=0.6)
    text(cr, fmt(n), 70, py + 125, 62, CREAM, 'l')
    text(cr, "CROSSED A LINE", W - 70, py + 58, 30, HIT, 'r', alpha=0.85)
    text(cr, fmt(c), W - 70, py + 125, 62, HIT, 'r')
    text(cr, "2 × DROPPED ÷ CROSSED =", W / 2, py + 200, 34, CREAM, alpha=0.7)
    e = est_at(n)
    done = ease((t - TE - 0.2) / 0.4)
    col = tuple(CREAM[k] * (1 - done) + GOLD[k] * done for k in range(3))
    text(cr, f"{e:.4f}" if e else "—", W / 2, py + 300, 100, col)
    # mini gráfica de la estimación (escala log de n)
    gx0, gx1, gy0, gy1 = 80, W - 80, py + 330, py + 420
    def gy(v): return gy1 - (min(max(v, 2.4), 4.4) - 2.4) / 2.0 * (gy1 - gy0)
    cr.set_source_rgba(*GOLD, 0.6); cr.set_dash([10, 8]); cr.set_line_width(2.5)
    cr.move_to(gx0, gy(math.pi)); cr.line_to(gx1, gy(math.pi)); cr.stroke(); cr.set_dash([])
    text(cr, "π", gx1 + 30, gy(math.pi) + 12, 34, GOLD)
    if n >= 2:
        ks = np.unique(np.geomspace(1, n, 160).astype(int))
        first = True
        for k in ks:
            v = est_at(k)
            if v is None: continue
            x = gx0 + (math.log10(k) / 4) * (gx1 - gx0); y = gy(v)
            if first: cr.move_to(x, y); first = False
            else: cr.line_to(x, y)
        cr.set_source_rgb(*TEAL); cr.set_line_width(4); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
    # textos
    banner(cr, "CAN RANDOM NEEDLES FIND π?", 870, 54, (0.20, 0.22, 0.42), win(t, 1.6, 4.6))
    banner(cr, "WAY OFF… FOR NOW", 870, 52, MISS, win(t, 6.1, 7.9))
    for (k, lab) in ((100, "100 NEEDLES"), (1000, "1,000 NEEDLES")):
        tk = drop_time(k - 1); banner(cr, lab, 870, 50, (0.20, 0.22, 0.42), win(t, tk, tk + 1.2, 0.15))
    banner(cr, "WILL IT HIT 3.14159…?", 870, 56, HIT, win(t, 18.2, 22.6))
    if t > TE:
        a = ease((t - TE) / 0.35)
        fl = max(0, 1 - (t - TE) / 0.5)
        if fl > 0: cr.set_source_rgba(*GOLD, 0.35 * fl); cr.paint()
        a2 = ease((t - TE - 0.4) / 0.4)
        rrect(cr, 90, 900, W - 180, 160, 30); cr.set_source_rgba(*FLOOR, 0.95 * a2); cr.fill()
        banner(cr, "π FROM PURE RANDOMNESS!", 800, 58, GOLD, a, fg=BG)
        text(cr, "REAL π = 3.14159…", W / 2, 960, 42, LINE, alpha=ease((t - TE - 0.5) / 0.4))
        text(cr, "BUFFON'S NEEDLE · A PUZZLE FROM 1777", W / 2, 1020, 34, LINE, alpha=ease((t - TE - 1.2) / 0.4) * 0.85)
    fo = ease((t - (TOTAL - 0.9)) / 0.9)
    if fo > 0: cr.set_source_rgba(0, 0, 0, fo); cr.paint()
    return s


def raw(i):
    s = frame(i / FPS); return bytes(np.ndarray((H, W, 4), np.uint8, s.get_data())[:, :, :3].copy().data)


SR = 48000


def sound(path):
    n = int((TOTAL + 1) * SR); Lc = np.zeros(n); Rc = np.zeros(n)
    rs = np.random.default_rng(3)

    def add(x, t0, g=1.0, pan=0.0):
        a = int(t0 * SR); b = min(n, a + len(x))
        if a >= n or b <= a or a < 0: return
        Lc[a:b] += x[:b - a] * g * (1 - pan) / 2 * 1.4; Rc[a:b] += x[:b - a] * g * (1 + pan) / 2 * 1.4

    tick_t = np.arange(int(0.05 * SR)) / SR
    def tick(f):
        return (np.sin(2 * np.pi * f * tick_t) + 0.6 * np.sin(2 * np.pi * f * 1.93 * tick_t)) * np.exp(-tick_t * 120)

    def marimba(f, dur=0.9):
        tt = np.arange(int(dur * SR)) / SR
        return (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5) + 0.35 * np.sin(2 * np.pi * f * 4 * tt) * np.exp(-tt * 22)) * (1 - np.exp(-tt * 900))

    def bell(f, dur, g, t0):
        tt = np.arange(int(dur * SR)) / SR
        x = sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d) for a, r, d in ((1, 1, 1.6), (0.5, 2.0, 2.4), (0.35, 3.01, 3.5), (0.2, 4.2, 5)))
        add(x * (1 - np.exp(-tt * 500)), t0, g)

    LYD = [293.66, 329.63, 369.99, 415.30, 440.0, 493.88, 554.37]   # D lidio
    nh = 0
    for k in range(N):
        t0 = DT[k] + 0.26
        if k < 400 or k % max(1, k // 400) == 0:
            g = 0.32 if k < 10 else max(0.05, 0.3 * (400 / (k + 400)))
            add(tick(2600 + rs.random() * 1600), t0, g, rs.random() * 1.4 - 0.7)
        if CROSS[k] and k < 120:
            f = LYD[nh % 7] * (2 if (nh // 7) % 2 else 1); nh += 1
            add(marimba(f), t0, 0.28 if k < 10 else 0.14, rs.random() - 0.5)
    # lluvia de agujas a toda velocidad
    m = int((TE - TS) * SR); tt = np.arange(m) / SR + TS
    rate = np.array([10 * 1000 ** ((x - TS) / (TE - TS)) * math.log(1000) / (TE - TS) for x in tt[::480]])
    rate = np.interp(np.arange(m), np.arange(0, m, 480)[:len(rate)], rate)
    noise = rs.standard_normal(m); hp = noise - np.convolve(noise, np.ones(6) / 6, 'same')
    rain = hp * np.clip(rate / 1200, 0, 1) ** 0.8 * 0.12
    add(rain, TS + 0.26, 1.0)
    # campanas en los hitos
    for k, f in ((10, 587.33), (100, 739.99), (1000, 880.0)):
        bell(f, 2.2, 0.25, drop_time(k - 1) + 0.26)
    for j, f in enumerate([293.66, 440.0, 587.33, 739.99, 880.0, 1174.66]):
        bell(f, 4.0, 0.2, TE + 0.05 + 0.07 * j)
    # pad que sube con el número de agujas
    m = int(TE * SR); tt = np.arange(m) / SR
    prog = np.clip((tt - TS) / (TE - TS), 0, 1)
    env = np.minimum(1, tt / 1.5)
    ph1 = 2 * np.pi * np.cumsum(146.83 * (1 + 0.5 * prog)) / SR
    ph2 = 2 * np.pi * np.cumsum(220.0 * (1 + 0.5 * prog)) / SR
    pad = (np.sin(ph1) + 0.7 * np.sin(ph2) + 0.3 * np.sin(2 * ph1)) * env * (0.05 + 0.05 * prog)
    add(pad, 0)
    m = int((TOTAL - TE) * SR); tt = np.arange(m) / SR
    add(sum(np.sin(2 * np.pi * f * tt) for f in (146.83, 220.0, 293.66, 369.99)) * np.exp(-tt * 0.5) * 0.05, TE)
    st = np.column_stack([Lc, Rc])[:int(TOTAL * SR)]
    nf = int(0.9 * SR); st[-nf:] *= np.linspace(1, 0, nf)[:, None]
    st = np.tanh(st * 1.3); st *= 0.9 / np.max(np.abs(st))
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(final=est_at(N), e10=est_at(10), e100=est_at(100), e1000=est_at(1000))))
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

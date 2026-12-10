"""MUELLE QUE FLOTA: se suelta un muelle colgado (tipo slinky) y la base se queda quieta en el aire
hasta que le llega el colapso desde arriba. Cadena de 60 masas con muelles pretensados, choques inelásticos.
Ronda 1: solo el muelle, cámara lenta, contador «BOTTOM HAS MOVED». Ronda 2: se suelta a la vez una bola
junto a la base: la bola cae y la base sigue quieta. Sonido: clics de espiras al chocar (tono sube),
latido de suspense, 'boing' al soltar, subida antes de la revelación, acorde final.
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ..."""
import sys, math, subprocess, json, wave
import numpy as np, cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
SKY_T = (0.16, 0.10, 0.28); SKY_B = (0.05, 0.27, 0.33)
CREAM = (0.98, 0.95, 0.90); PINK = (1.0, 0.42, 0.62); LIME = (0.70, 0.95, 0.35); AMBER = (1.0, 0.72, 0.22)
CYAN = (0.35, 0.88, 0.95); BALL = (1.0, 0.45, 0.20)
TOTAL = 26.5

# --- física
NM = 60; MT = 0.25; m = MT / NM; g = 9.81
G0 = 0.07 / (NM - 1)                     # hueco con las espiras juntas
KS = m * g * NM * (NM - 1) / 2 / 1.10    # 1,10 m de estiramiento total


def simulate(dur=0.9, dt=2e-5):
    # equilibrio colgando: hueco i (entre i e i+1) soporta (NM-1-i) masas
    gaps = G0 + (NM - 1 - np.arange(NM - 1)) * m * g / KS
    y = np.concatenate([[0], np.cumsum(gaps)]); v = np.zeros(NM)
    out_t, out_y = [], []
    steps = int(dur / dt); rec = max(1, int(1 / 600 / dt))
    tcoll = None
    for s in range(steps):
        d = np.diff(y) - G0
        f = KS * np.maximum(d, 0)
        a = np.full(NM, g); a[:-1] += f / m; a[1:] -= f / m
        v += a * dt; y += v * dt
        for _ in range(4):
            d = np.diff(y)
            c = np.nonzero(d < G0)[0]
            if len(c) == 0: break
            vm = 0.5 * (v[c] + v[c + 1]); v[c] = vm; v[c + 1] = vm
            mid = 0.5 * (y[c] + y[c + 1]); y[c] = mid - G0 / 2; y[c + 1] = mid + G0 / 2
        if tcoll is None and y[-1] - y[-2] <= G0 * 1.01: tcoll = s * dt
        if s % rec == 0: out_t.append(s * dt); out_y.append(y.copy())
    return np.array(out_t), np.array(out_y), tcoll


ST, SY, TC = simulate()
Y0B = SY[0, -1]
PX = 1000 / 1.25; TOPY = 380


def phys_y(tr):
    i = min(max(int(tr * 600), 0), len(ST) - 1)
    if tr <= ST[-1]: return SY[i]
    extra = tr - ST[-1]; vcm = g * ST[-1]
    return SY[-1] + vcm * extra + 0.5 * g * extra ** 2


# tiempo de vídeo -> tiempo físico, con cámara lenta que se suelta al final
R1 = 3.2; SM = 6.0 / TC          # el colapso dura 6 s de vídeo
R2 = 14.0
def treal(t, r0, tend):
    if t < r0: return 0.0
    u = t - r0; tc_v = TC * SM
    if u < tc_v + 1.2: return u / SM
    base = (tc_v + 1.2) / SM; w = u - tc_v - 1.2
    return base + w / SM + 0.12 * w ** 2   # acelera hacia tiempo real


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def win(t, a, b, f=0.25): return min(ease((t - a) / f), ease((b - t) / f))


def text(cr, s, x, y, size, col, align='c', alpha=1.0):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s)
    x0 = x - e.width / 2 - e.x_bearing if align == 'c' else (x if align == 'l' else x - e.width - e.x_bearing)
    cr.move_to(x0, y); cr.set_source_rgba(*col, alpha); cr.show_text(s)


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def banner(cr, s, y, size, col, a, fg=(0.08, 0.06, 0.15)):
    if a <= 0: return
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); w = e.width + 72; h = size + 44
    sc = 0.85 + 0.15 * back(a)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc)
    rrect(cr, -w / 2, -h / 2, w, h, h / 2); cr.set_source_rgba(*col, a); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


def coil_col(i):
    h = i / (NM - 1)
    stops = [PINK, AMBER, LIME, CYAN, (0.62, 0.50, 1.0)]
    x = h * (len(stops) - 1); k = min(int(x), len(stops) - 2); f = x - k
    return tuple(stops[k][j] * (1 - f) + stops[k + 1][j] * f for j in range(3))


def slinky(cr, cx, ys, wid=250):
    # cada masa = una espira vista un poco desde arriba; se dibujan de abajo arriba
    cr.new_path()
    for i in range(NM - 1, -1, -1):
        y = TOPY + ys[i] * PX
        col = coil_col(i)
        cr.save(); cr.translate(cx, y); cr.scale(wid / 2, 15)
        cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgba(*[c * 0.55 for c in col], 1); cr.set_line_width(13); cr.stroke()
        cr.save(); cr.translate(cx, y); cr.scale(wid / 2, 15)
        cr.arc(0, 0, 1, 0, math.pi); cr.restore()
        cr.set_source_rgb(*col); cr.set_line_width(9); cr.stroke()


def claw(cr, cx, y, opened):
    cr.set_source_rgb(0.75, 0.77, 0.82); rrect(cr, cx - 40, y - 150, 80, 110, 14); cr.fill()
    cr.set_source_rgb(0.45, 0.47, 0.55); cr.rectangle(cx - 8, 0, 16, y - 150); cr.fill()
    for sgn in (-1, 1):
        ang = sgn * (0.15 + 0.6 * opened)
        cr.save(); cr.translate(cx + sgn * 30, y - 50); cr.rotate(ang)
        rrect(cr, -12, 0, 24, 70, 10); cr.set_source_rgb(0.62, 0.64, 0.72); cr.fill(); cr.restore()


def bg(cr, t):
    gr = cairo.LinearGradient(0, 0, 0, H); gr.add_color_stop_rgb(0, *SKY_T); gr.add_color_stop_rgb(1, *SKY_B)
    cr.set_source(gr); cr.paint()
    cr.set_source_rgba(1, 1, 1, 0.035)
    for k in range(14):
        x = (k * 97 + 40) % W
        cr.rectangle(x, 0, 2, H); cr.fill()


def scene(cr, t, r0, with_ball, cx):
    tr = treal(t, r0, 0)
    ys = phys_y(tr) if t >= r0 else SY[0] * (1 + 0.02 * math.sin(2 * math.pi * 1.3 * t) * max(0, 1 - t / (r0 - 0.4)))
    cr.new_path()
    op = ease((t - r0) / 0.15) if t >= r0 else 0
    claw(cr, cx, TOPY + ys[0] * PX * (0 if t < r0 else 0) + 10 - 0, op)
    by = TOPY + Y0B * PX
    # línea de salida de la base
    cr.set_source_rgba(*LIME, 0.8); cr.set_dash([18, 12]); cr.set_line_width(4)
    cr.move_to(60, by + 20); cr.line_to(W - 60, by + 20); cr.stroke(); cr.set_dash([])
    text(cr, "START", 70, by + 60, 28, LIME, 'l', alpha=0.9)
    if with_ball:
        bx = cx + 330
        yb = by + 0.5 * g * tr ** 2 * PX
        cr.arc(bx + 6, yb + 8, 52, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, 0.25); cr.fill()
        rg = cairo.RadialGradient(bx - 18, yb - 18, 6, bx, yb, 52); rg.add_color_stop_rgb(0, 1, 0.8, 0.6); rg.add_color_stop_rgb(1, *BALL)
        cr.arc(bx, yb, 52, 0, 2 * math.pi); cr.set_source(rg); cr.fill()
        if t < r0:  # pinza de la bola
            cr.set_source_rgba(0.62, 0.64, 0.72, 1); cr.rectangle(bx - 6, 0, 12, yb - 52); cr.fill()
    slinky(cr, cx, ys)
    return tr, (ys[-1] - Y0B) * 100


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
    bg(cr, t)
    if t < R2 - 0.4:
        a = 1 - ease((t - (R2 - 0.8)) / 0.4)
        cr.push_group()
        tr, mv = scene(cr, t, R1, False, W / 2)
        cr.pop_group_to_source(); cr.paint_with_alpha(a)
        r0 = R1
    else:
        a = ease((t - (R2 - 0.4)) / 0.4)
        cr.push_group()
        tr, mv = scene(cr, t, R2, True, W / 2 - 150)
        cr.pop_group_to_source(); cr.paint_with_alpha(a)
        r0 = R2
    # cabecera (sobre fondo oscuro arriba)
    if t < R2 - 0.4:
        text(cr, "I'M ABOUT TO LET GO", W / 2, 120, 58, CREAM, alpha=a)
        text(cr, "WHAT DOES THE BOTTOM DO?", W / 2, 195, 50, PINK, alpha=a)
    else:
        text(cr, "ROUND 2: + A FREE BALL", W / 2, 120, 54, CREAM, alpha=a)
        text(cr, "BOTH RELEASED AT THE SAME TIME", W / 2, 190, 40, BALL, alpha=a)
    # opciones antes de soltar
    if t < R1:
        oa = win(t, 0.6, R1 - 0.1)
        for k, (lab, col) in enumerate((("FALL", PINK), ("STAY", LIME), ("JUMP UP", CYAN))):
            x = 200 + 340 * k
            cr.save(); cr.translate(x, 1470); sc = 0.8 + 0.2 * back((t - 0.6 - 0.2 * k) / 0.4); cr.scale(sc, sc)
            rrect(cr, -140, -50, 280, 100, 50); cr.set_source_rgba(*col, oa); cr.fill()
            text(cr, lab, 0, 16, 44, (0.08, 0.06, 0.15), alpha=oa); cr.restore()
        text(cr, "PICK ONE ↓", W / 2, 1380, 36, CREAM, alpha=oa * 0.8)
        n = int(R1 - t) + 1
        text(cr, f"RELEASE IN {n}", W / 2, 1600, 44, CREAM, alpha=oa)
    # panel contador
    py = 1680
    rrect(cr, 40, py, W - 80, 200, 30); cr.set_source_rgba(0, 0, 0, 0.35); cr.fill()
    mvd = max(0.0, mv) if t >= r0 else 0.0
    moving = mvd > 0.05
    text(cr, "BOTTOM HAS MOVED", 80, py + 60, 30, CREAM, 'l', alpha=0.65)
    text(cr, f"{mvd:.1f} cm" if mvd < 80 else "FELL ↓", 80, py + 150, 76, PINK if moving else LIME, 'l')
    text(cr, "REAL TIME", W - 80, py + 60, 30, CREAM, 'r', alpha=0.65)
    text(cr, f"{tr:.3f} s", W - 80, py + 150, 76, CREAM, 'r')
    if t >= r0 and tr < TC + 0.03:
        text(cr, f"SLOW MOTION ×{SM:.0f}", W / 2, py - 24, 30, AMBER, alpha=0.85)
    # banners ronda 1
    tcv = R1 + TC * SM
    banner(cr, "THE BOTTOM IS FLOATING?!", 1500, 54, LIME, win(t, R1 + 1.4, R1 + 4.0))
    banner(cr, "IT WAITS FOR THE TOP…", 1500, 52, AMBER, win(t, R1 + 4.2, tcv))
    banner(cr, "…AND ONLY THEN IT FALLS", 1500, 52, PINK, win(t, tcv + 0.05, R2 - 0.5))
    # ronda 2
    t2 = R2 + TC * SM
    banner(cr, "BALL: FALLING · BOTTOM: STUCK", 1500, 48, BALL, win(t, R2 + 1.2, R2 + 3.4))
    banner(cr, "WHEN WILL THE BOTTOM MOVE?", 1500, 52, CYAN, win(t, R2 + 3.2, t2 - 0.15))
    banner(cr, "NOW!", 1500, 80, PINK, win(t, t2 - 0.1, t2 + 1.4))
    if t > t2 + 1.6:
        a = ease((t - t2 - 1.6) / 0.4)
        rrect(cr, 70, 610, W - 140, 330, 34); cr.set_source_rgba(0.08, 0.06, 0.15, 0.85 * a); cr.fill()
        text(cr, "THE BOTTOM DOESN'T KNOW", W / 2, 700, 50, CREAM, alpha=a)
        text(cr, "YOU LET GO", W / 2, 770, 50, CREAM, alpha=a)
        text(cr, "UNTIL THE COLLAPSE REACHES IT", W / 2, 860, 42, LIME, alpha=ease((t - t2 - 2.2) / 0.4))
        banner(cr, "WHAT DOES THE BOTTOM DO? IT WAITS.", 1100, 44, PINK, ease((t - t2 - 3.0) / 0.4))
    fo = ease((t - (TOTAL - 0.9)) / 0.9)
    if fo > 0: cr.set_source_rgba(0, 0, 0, fo); cr.paint()
    return s


def raw(i):
    s = frame(i / FPS); return bytes(np.ndarray((H, W, 4), np.uint8, s.get_data())[:, :, :3].copy().data)


SR = 48000


def sound(path):
    n = int((TOTAL + 1) * SR); Lc = np.zeros(n); Rc = np.zeros(n)
    rs = np.random.default_rng(11)

    def add(x, t0, g=1.0, pan=0.0):
        a = int(t0 * SR); b = min(n, a + len(x))
        if a >= n or b <= a or a < 0: return
        Lc[a:b] += x[:b - a] * g * (1 - pan) / 2 * 1.4; Rc[a:b] += x[:b - a] * g * (1 + pan) / 2 * 1.4

    def click(f, g, t0, pan=0.0):
        tt = np.arange(int(0.08 * SR)) / SR
        x = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.7 * tt)) * np.exp(-tt * 70)
        x += rs.standard_normal(len(tt)) * np.exp(-tt * 400) * 0.3
        add(x, t0, g, pan)

    def boing(t0, g=0.35):
        tt = np.arange(int(0.7 * SR)) / SR
        f = 180 + 260 * np.exp(-tt * 6) * (1 + 0.15 * np.sin(2 * np.pi * 14 * tt))
        add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 4.5), t0, g)

    def thump(t0, g, f=55):
        tt = np.arange(int(0.35 * SR)) / SR
        ff = f * (1 + 1.5 * np.exp(-tt * 30))
        add(np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-tt * 9), t0, g)

    # cuándo se cierra cada hueco (colapso) en tiempo físico
    def close_times():
        out = []
        d = np.diff(SY, axis=1)
        for i in range(NM - 1):
            k = np.nonzero(d[:, i] <= G0 * 1.02)[0]
            if len(k): out.append((i, ST[k[0]]))
        return out
    CT = close_times()
    PENT = [164.81, 196.0, 220.0, 246.94, 293.66]   # mi menor pentatónica
    for r0 in (R1, R2):
        boing(r0)
        for (i, tp) in CT:
            if tp < 1e-4: continue
            f = PENT[i % 5] * 2 ** (i // 5 / 3)
            click(min(f, 3000), 0.16, r0 + tp * SM, (i / NM - 0.5))
        thump(r0 + TC * SM, 0.6, 48)
        # latido de suspense durante el colapso, acelerando
        tt0 = r0 + 0.3; bp = 0.75
        while tt0 < r0 + TC * SM - 0.2:
            thump(tt0, 0.22); thump(tt0 + 0.16, 0.12); tt0 += bp; bp = max(0.38, bp * 0.93)
        # subida
        m = int(TC * SM * SR); tt = np.arange(m) / SR
        fr = 110 * 2 ** (tt / (TC * SM) * 1.5)
        rise = np.sin(2 * np.pi * np.cumsum(fr) / SR) * (tt / (TC * SM)) ** 2 * 0.06
        add(rise, r0)
    # bola de la ronda 2: silbido descendente
    m = int(1.6 * SR); tt = np.arange(m) / SR
    add(np.sin(2 * np.pi * np.cumsum(900 - 500 * tt / 1.6) / SR) * np.exp(-tt * 1.5) * 0.08, R2, pan=0.5)
    # tic-tac de cuenta atrás al principio
    for k in range(4): click(1200 if k < 3 else 1800, 0.18, 0.9 + k * 1.0 if k < 3 else R1 - 0.05)
    # pad en mi menor -> acorde final en mi mayor
    for (a, b, fs) in ((0, R2, [82.41, 123.47, 164.81]), (R2, TOTAL - 4, [73.42, 110.0, 146.83])):
        m = int((b - a) * SR); tt = np.arange(m) / SR
        env = np.minimum(1, tt / 1.0) * np.minimum(1, (b - a - tt) / 0.5)
        add(sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 0.25 * tt)) for f in fs) * env * 0.045, a)
    m = int(4.5 * SR); tt = np.arange(m) / SR
    for j, f in enumerate([164.81, 207.65, 246.94, 329.63, 415.30]):
        x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 0.8) * (1 - np.exp(-tt * 30))
        add(x, TOTAL - 4.5 + 0.09 * j, 0.09)
    st = np.column_stack([Lc, Rc])[:int(TOTAL * SR)]
    nf = int(0.9 * SR); st[-nf:] *= np.linspace(1, 0, nf)[:, None]
    st = np.tanh(st * 1.3); st *= 0.9 / np.max(np.abs(st))
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(tc=TC, sm=SM, len=Y0B, t2=R2 + TC * SM)))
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

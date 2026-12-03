"""COUNT THE CLACKS: 4 rondas (1, 100, 10.000, 1.000.000 kg) -> 3, 31, 314, 3141 choques = dígitos de pi.
Uso: python3 render.py out.mp4            (render completo, sin audio)
     python3 render.py --still 1.0 5.2 ... (PNGs de fotogramas clave)"""
import sys, math, subprocess, json
import numpy as np, cairo
from sim import simulate, pos_at, WALL

W, H, FPS = 1080, 1920, 30
FLOOR = 1150
INK = (0.106, 0.141, 0.251); CHERRY = (0.843, 0.149, 0.239); CREAM = (1.0, 0.973, 0.906)
BG_TOP = (0.969, 0.788, 0.282); BG_BOT = (0.941, 0.541, 0.235)
FONT = "Inter"

# rondas: (relación, ancho grande, x1, x2, V, inicio, duración, nombre)
ROUNDS = [
    dict(ratio=1, w2=110, x1=330, x2=620, V=330, label="1 KG", tag="EQUAL WEIGHTS", dur=3.6),
    dict(ratio=100, w2=180, x1=330, x2=640, V=300, label="100 KG", tag="NOW 100× HEAVIER", dur=4.6),
    dict(ratio=10**4, w2=250, x1=330, x2=650, V=290, label="10,000 KG", tag="NOW 10,000× HEAVIER", dur=7.2),
    dict(ratio=10**6, w2=330, x1=330, x2=1000, V=210, label="1,000,000 KG", tag="1 MILLION × HEAVIER…", dur=7.6),
]
W1 = 110
t0 = 0.0
for r in ROUNDS:
    r['start'] = t0; t0 += r['dur']
    r['st'], r['ev'] = simulate(r['ratio'], W1, r['w2'], r['x1'], r['x2'], r['V'])
    r['evt'] = np.array([e[0] for e in r['ev']])
OUTRO = t0; TOTAL = OUTRO + 4.4
RESULTS = [len(r['ev']) for r in ROUNDS]


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3


def text(cr, s, x, y, size, col, align='c', weight=cairo.FONT_WEIGHT_BOLD, alpha=1.0, outline=None):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); cr.set_font_size(size)
    e = cr.text_extents(s)
    if align == 'c': x0 = x - e.width / 2 - e.x_bearing
    elif align == 'l': x0 = x
    else: x0 = x - e.width - e.x_bearing
    cr.move_to(x0, y)
    if outline:
        cr.text_path(s); cr.set_source_rgba(*outline[0], alpha); cr.set_line_width(outline[1])
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke_preserve(); cr.set_source_rgba(*col, alpha); cr.fill()
    else:
        cr.set_source_rgba(*col, alpha); cr.show_text(s)
    return e.width


def fit_size(cr, s, maxw, size):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    w = cr.text_extents(s).width
    return size if w <= maxw else size * maxw / w


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def background(cr):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG_TOP); g.add_color_stop_rgb(1, *BG_BOT)
    cr.set_source(g); cr.paint()
    cr.set_source_rgba(*INK, 0.07)
    for y in range(40, H, 60):
        for x in range(30 + (30 if (y // 60) % 2 else 0), W, 60):
            cr.arc(x, y, 3, 0, 2 * math.pi); cr.fill()


def scene_static(cr):
    # suelo
    cr.set_source_rgb(*INK); cr.rectangle(0, FLOOR, W, 10); cr.fill()
    cr.set_source_rgba(*INK, 0.25); cr.set_line_width(4)
    for x in range(-40, W + 40, 34):
        cr.move_to(x, FLOOR + 14); cr.line_to(x - 26, FLOOR + 44); cr.stroke()
    # pared
    cr.set_source_rgb(*INK); cr.rectangle(WALL - 14, 640, 14, FLOOR - 640 + 10); cr.fill()
    cr.set_source_rgba(*INK, 0.25)
    for y in range(650, FLOOR, 34):
        cr.move_to(WALL - 18, y); cr.line_to(WALL - 48, y + 26); cr.stroke()


def block(cr, x, w, col, label, alpha=1.0, shadow=True):
    y = FLOOR - w
    if shadow:
        cr.set_source_rgba(0, 0, 0, 0.18 * alpha); rrect(cr, x + 8, y + 10, w, w, 14); cr.fill()
    cr.set_source_rgba(*col, alpha); rrect(cr, x, y, w, w, 14); cr.fill()
    if label:
        cr.set_source_rgba(1, 1, 1, 0.16 * alpha); rrect(cr, x + 8, y + 8, w - 16, w * 0.28, 10); cr.fill()
        s = fit_size(cr, label, w - 22, 40)
        text(cr, label, x + w / 2, y + w / 2 + s * 0.36, s, CREAM, alpha=alpha)


def spark(cr, x, y, age, big=1.0):
    if age < 0 or age > 0.18: return
    a = 1 - age / 0.18; L = (20 + 70 * age / 0.18) * big
    cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(5); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(7):
        an = -math.pi / 2 + (k - 3) * 0.42
        cr.move_to(x + math.cos(an) * L * 0.4, y + math.sin(an) * L * 0.4)
        cr.line_to(x + math.cos(an) * L, y + math.sin(an) * L); cr.stroke()


def banner(cr, s, y, size, t_in, t, col=INK, fg=CREAM, t_out=None):
    a = pop((t - t_in) / 0.25)
    if t_out is not None: a *= 1 - ease((t - t_out) / 0.25)
    if a <= 0: return
    size = fit_size(cr, s, W - 140, size)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); bw = e.width + 70; bh = size * 1.45
    sc = 0.7 + 0.3 * a
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc); cr.rotate(-0.025)
    cr.set_source_rgba(*col, a); rrect(cr, -bw / 2, -bh / 2, bw, bh, 22); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(surf)
    background(cr)
    # cabecera
    text(cr, "COUNT THE CLACKS", W / 2, 190, 92, INK)
    ri = max(i for i, r in enumerate(ROUNDS) if r['start'] <= t) if t < OUTRO else None
    if ri is not None:
        text(cr, "ROUND %d OF 4" % (ri + 1), W / 2, 262, 44, INK, alpha=0.75)
    scene_static(cr)
    count = 0
    if ri is not None:
        r = ROUNDS[ri]; tl = t - r['start']
        # bloque pequeño con estela si va rápido
        for k in range(6, -1, -1):
            ts = tl - k / FPS / 7
            x1, _ = pos_at(r['st'], max(ts, 0))
            a = 1.0 if k == 0 else 0.10
            block(cr, x1, W1, INK, "1 KG" if k == 0 else None, alpha=a, shadow=(k == 0))
        x1, x2 = pos_at(r['st'], tl)
        block(cr, x2, r['w2'], CHERRY, r['label'])
        # chispas
        idx = np.nonzero((r['evt'] <= tl) & (r['evt'] > tl - 0.18))[0][-6:]
        for j in idx:
            te, kind = r['ev'][j]
            xa, xb = pos_at(r['st'], te)
            if kind == 'b': spark(cr, xa + W1, FLOOR - W1 - 10, tl - te)
            else: spark(cr, WALL, FLOOR - W1 - 10, tl - te, 0.8)
        count = int((r['evt'] <= tl).sum())
        # banners
        last = r['evt'][-1]
        if ri < 3:
            banner(cr, r['tag'], 470, 66, 0.0, tl, t_out=last + 0.05)
            if tl > last + 0.25:
                banner(cr, "%s CLACKS" % f"{count:,}", 470, 96, last + 0.25, tl, col=CHERRY)
        else:
            first = r['evt'][0]
            banner(cr, r['tag'], 430, 66, 0.0, tl, t_out=1.5)
            banner(cr, "HOW MANY CLACKS THIS TIME?", 470, 60, 1.6, tl, col=CHERRY, t_out=first + 0.6)
            banner(cr, "WAIT FOR IT…", 470, 70, first + 0.75, tl, t_out=last + 0.1)
            if tl > last + 0.3:
                banner(cr, "%s CLACKS!" % f"{count:,}", 470, 110, last + 0.3, tl, col=CHERRY)
        # contador
        tc = r['evt'][count - 1] if count else -9
        p = 1 + 0.10 * max(0, 1 - (tl - tc) / 0.12) if ri < 3 else 1 + 0.06 * (count > 0 and tl - tc < 0.1)
        text(cr, "CLACKS", W / 2, 1335, 46, INK, alpha=0.75)
        cr.save(); cr.translate(W / 2, 1530); cr.scale(p, p)
        text(cr, f"{count:,}", 0, 0, 200, INK, outline=(CREAM, 12))
        cr.restore()
    # marcador de rondas terminadas
    done = []
    for i, r in enumerate(ROUNDS):
        if t >= r['start'] + r['evt'][-1] + 0.25: done.append(i)
    if t < OUTRO:
        for n, i in enumerate(done):
            cx = 290 + (n % 2) * 500; cy = 1680 + (n // 2) * 92
            cr.set_source_rgba(*CREAM, 0.85); rrect(cr, cx - 230, cy - 38, 460, 76, 38); cr.fill()
            text(cr, "%s → %s" % (ROUNDS[i]['label'], f"{RESULTS[i]:,}"), cx, cy + 14, 38, INK)
    # final
    if t >= OUTRO:
        to = t - OUTRO
        cr.set_source_rgba(*INK, 1.0 * ease(to / 0.4)); cr.paint()
        digs = ["3", "31", "314", "3141"]
        for k, d in enumerate(digs):
            a = pop((to - 0.2 - k * 0.25) / 0.3)
            text(cr, d, W / 2, 470 + k * 150, 120, BG_TOP, alpha=a)
        a = pop((to - 1.5) / 0.4)
        cr.save(); cr.translate(W / 2, 1180); s = 0.6 + 0.4 * a; cr.scale(s, s)
        text(cr, "π = 3.14159…", 0, 0, 130, CREAM, alpha=a)
        cr.restore()
        a = pop((to - 2.1) / 0.4)
        text(cr, "100× THE MASS", W / 2, 1370, 60, BG_TOP, alpha=a)
        text(cr, "= ONE MORE DIGIT OF π", W / 2, 1450, 60, BG_TOP, alpha=a)
        text(cr, "CHAOS LAB", W / 2, 1760, 40, CREAM, alpha=0.6 * a)
        f = ease((to - 3.6) / 0.8)
        if f > 0: cr.set_source_rgba(0, 0, 0, f); cr.paint()
    return surf


def raw(surf):
    return np.ndarray((H, W, 4), np.uint8, surf.get_data())[:, :, :3].tobytes()  # BGRA -> bgr24 al tomar 3


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(total=TOTAL, results=RESULTS, rounds=[(r['start'], float(r['evt'][0]), float(r['evt'][-1])) for r in ROUNDS])))
        sys.exit()
    out = sys.argv[1]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    n = int(round(TOTAL * FPS))
    for i in range(n):
        s = frame(i / FPS)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data())
        p.stdin.write(np.ascontiguousarray(a[:, :, :3]).tobytes())
    p.stdin.close(); p.wait()
    with open('timeline.json', 'w') as f:
        json.dump(dict(total=TOTAL, outro=OUTRO, rounds=[dict(start=r['start'], ev=r['ev']) for r in ROUNDS]), f)

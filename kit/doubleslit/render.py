"""DOUBLE SLIT, ONE ELECTRON AT A TIME: las franjas de interferencia aparecen punto a punto;
luego se enciende un detector de rendija y las franjas desaparecen (2 bandas).
Uso: python3 render.py out.mp4          (vídeo con audio)
     python3 render.py --still 1 8 ...  (PNGs de fotogramas clave)"""
import sys, math, subprocess, os
import numpy as np, cairo
from scipy.ndimage import gaussian_filter

W, H, FPS = 1080, 1920, 30
TOTAL = 32.0
FONT = "Inter"
rng = np.random.default_rng(7)

BG0 = (0.020, 0.067, 0.047); BG1 = (0.035, 0.110, 0.078)
PHOS = (0.486, 1.0, 0.698); PINK = (1.0, 0.31, 0.64); CREAM = (0.98, 0.96, 0.88); DIM = (0.35, 0.55, 0.45)

GUN = (540, 450)
BAR_Y = 800
SLITS = [540 - 85, 540 + 85]
SLIT_W = 26
SX0, SY0, SW, SH = 90, 1130, 900, 480     # pantalla detectora
SCY = SY0 + SH / 2
PHASE_B = 20.0
FINAL = 28.2


# ---------- distribución de impactos ----------
def interf_pdf(x):          # x relativo al centro, en px
    s = 92.0                # separación de franjas
    a = s * 4.6             # primer cero de la envolvente
    u = np.pi * x / a
    env = np.where(np.abs(u) < 1e-9, 1.0, (np.sin(u) / np.where(np.abs(u) < 1e-9, 1, u)) ** 2)
    return np.cos(np.pi * x / s) ** 2 * env


def sample_interf(n):
    out = []
    while len(out) < n:
        x = rng.uniform(-SW / 2 + 8, SW / 2 - 8, n * 3)
        k = rng.uniform(0, 1, n * 3) < interf_pdf(x)
        out.extend(x[k].tolist())
    return np.array(out[:n])


def sample_bands(n):
    side = rng.integers(0, 2, n)
    x = np.where(side == 0, -160, 160) + rng.normal(0, 62, n)
    return np.clip(x, -SW / 2 + 8, SW / 2 - 8), side


def times_phase(t0, t1, first, r0, k, cap):
    ts = list(first)
    ta = t = first[-1]
    while t < t1:
        r = min(cap, r0 * math.exp(k * (t - ta)))
        t += rng.exponential(1.0 / r)
        if t < t1: ts.append(t)
    return np.array(ts)


firstA = [0.25, 0.95, 1.55, 2.1, 2.55, 2.95, 3.3, 3.6, 3.85, 4.1, 4.3, 4.5]
tA = times_phase(0, 18.6, firstA, 5.0, 0.62, 1100)
xA = sample_interf(len(tA))
sideA = (rng.uniform(0, 1, len(tA)) < 0.5).astype(int)
firstB = [PHASE_B + 0.6, PHASE_B + 1.15, PHASE_B + 1.6, PHASE_B + 2.0, PHASE_B + 2.35]
tB = times_phase(PHASE_B, 27.3, firstB, 6.0, 1.5, 1500)
xB, sideB = sample_bands(len(tB))


def ys(n):
    y = rng.normal(0, 105, n)
    bad = np.abs(y) > SH / 2 - 12
    y[bad] = rng.uniform(-150, 150, bad.sum())
    return y


yA, yB = ys(len(tA)), ys(len(tB))
NA, NB = len(tA), len(tB)


def flight(t_hit, t):   # duración del vuelo según el ritmo
    return 0.75 if t_hit < 4.6 else (0.5 if t_hit < 8 else 0.32)


# ---------- dibujo ----------
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3


def text(cr, s, x, y, size, col, alpha=1.0, outline=None, weight=cairo.FONT_WEIGHT_BOLD):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); cr.set_font_size(size)
    e = cr.text_extents(s)
    if e.width > W - 90:
        size *= (W - 90) / e.width; cr.set_font_size(size); e = cr.text_extents(s)
    cr.move_to(x - e.width / 2 - e.x_bearing, y)
    if outline:
        cr.text_path(s); cr.set_source_rgba(*outline, alpha); cr.set_line_width(10)
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke_preserve(); cr.set_source_rgba(*col, alpha); cr.fill()
    else:
        cr.set_source_rgba(*col, alpha); cr.show_text(s)


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()


def glow_dot(cr, x, y, r, col, a=1.0):
    g = cairo.RadialGradient(x, y, 0, x, y, r * 3.5)
    g.add_color_stop_rgba(0, *col, 0.55 * a); g.add_color_stop_rgba(1, *col, 0)
    cr.set_source(g); cr.arc(x, y, r * 3.5, 0, 2 * math.pi); cr.fill()
    cr.set_source_rgba(1, 1, 1, a); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()


def buffer_img(xs, yv, col):
    """Devuelve ImageSurface (SW x SH) con los impactos acumulados."""
    B = np.zeros((SH, SW), np.float32)
    if len(xs):
        ix = np.clip((xs + SW / 2).astype(int), 1, SW - 2); iy = np.clip((yv + SH / 2).astype(int), 1, SH - 2)
        for dx, dy, w in [(0, 0, 1.0), (1, 0, .6), (-1, 0, .6), (0, 1, .6), (0, -1, .6), (1, 1, .3), (-1, -1, .3), (1, -1, .3), (-1, 1, .3)]:
            np.add.at(B, (iy + dy, ix + dx), w)
    n = len(xs)
    Bs = gaussian_filter(B, 1.2 if n < 3000 else 2.0)
    ref = max(np.percentile(Bs[Bs > 0], 99.5) if n > 50 else 0.12, 0.12)
    v = 1 - np.exp(-Bs * (2.4 / ref))
    hot = np.clip((v - 0.75) / 0.25, 0, 1)
    rgb = np.empty((SH, SW, 3), np.float32)
    for c in range(3):
        rgb[..., c] = v * (col[c] * (1 - hot) + 1.0 * hot)
    a = np.clip(v * 1.15, 0, 1)
    img = np.zeros((SH, SW, 4), np.uint8)
    img[..., 0] = (rgb[..., 2] * 255).clip(0, 255); img[..., 1] = (rgb[..., 1] * 255).clip(0, 255)
    img[..., 2] = (rgb[..., 0] * 255).clip(0, 255); img[..., 3] = (a * 255).clip(0, 255)
    # premultiplicado ya (rgb <= a aprox.)
    return cairo.ImageSurface.create_for_data(memoryview(img).cast('B'), cairo.FORMAT_ARGB32, SW, SH, SW * 4), img


BG = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
_c = cairo.Context(BG)
g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG1); g.add_color_stop_rgb(1, *BG0)
_c.set_source(g); _c.paint()
_c.set_source_rgba(*PHOS, 0.05); _c.set_line_width(1)
for x in range(0, W, 60): _c.move_to(x + .5, 0); _c.line_to(x + .5, H)
for y in range(0, H, 60): _c.move_to(0, y + .5); _c.line_to(W, y + .5)
_c.stroke()
vg = cairo.RadialGradient(W / 2, H / 2, 300, W / 2, H / 2, 1250)
vg.add_color_stop_rgba(0, 0, 0, 0, 0); vg.add_color_stop_rgba(1, 0, 0, 0, 0.55)
_c.set_source(vg); _c.paint()

FINAL_A = None


def draw_apparatus(cr, t, det_on, a=1.0):
    # cañón
    cr.save(); cr.translate(*GUN)
    rrect(cr, -55, -95, 110, 95, 18); cr.set_source_rgba(0.12, 0.22, 0.17, a); cr.fill_preserve()
    cr.set_source_rgba(*PHOS, 0.8 * a); cr.set_line_width(4); cr.stroke()
    rrect(cr, -18, -6, 36, 30, 6); cr.set_source_rgba(*PHOS, 0.9 * a); cr.fill()
    cr.restore()
    text(cr, "ELECTRON GUN", GUN[0], GUN[1] - 115, 26, DIM, a)
    # barrera
    cr.set_source_rgba(0.75, 0.82, 0.78, a)
    edges = [0, SLITS[0] - SLIT_W / 2, SLITS[0] + SLIT_W / 2, SLITS[1] - SLIT_W / 2, SLITS[1] + SLIT_W / 2, W]
    for i in (0, 2, 4):
        cr.rectangle(edges[i] + (60 if i == 0 else 0), BAR_Y - 9, edges[i + 1] - edges[i] - (60 if i in (0, 4) else 0), 18)
    cr.fill()
    # detectores de rendija
    if det_on > 0:
        for sx in SLITS:
            rrect(cr, sx - 34, BAR_Y - 64, 68, 36, 9)
            cr.set_source_rgba(*PINK, det_on * a); cr.fill()
            cr.set_source_rgba(1, 1, 1, det_on * a); cr.arc(sx, BAR_Y - 46, 7, 0, 2 * math.pi); cr.fill()
    # pantalla
    rrect(cr, SX0 - 14, SY0 - 14, SW + 28, SH + 28, 22)
    cr.set_source_rgba(0.01, 0.04, 0.03, 0.85 * a); cr.fill_preserve()
    cr.set_source_rgba(*PHOS, 0.45 * a); cr.set_line_width(3); cr.stroke()
    text(cr, "DETECTOR SCREEN", W / 2, SY0 + SH + 58, 26, DIM, a)


def draw_waves(cr, t, k):
    lam = 46.0
    cr.save(); cr.rectangle(0, BAR_Y + 10, W, SY0 - BAR_Y - 10); cr.clip()
    ph = (t * 90) % lam
    for sx in SLITS:
        for i in range(16):
            r = ph + i * lam
            al = k * 0.35 * max(0, 1 - r / 700)
            cr.set_source_rgba(*PHOS, al); cr.set_line_width(3)
            cr.arc(sx, BAR_Y, r, 0.05, math.pi - 0.05); cr.stroke()
    cr.restore()


def banner(cr, s, t, t0, t1, col, y=185, size=64, sub=None):
    if t < t0 or t > t1: return
    a = min(1, (t - t0) / 0.18, (t1 - t) / 0.25)
    sc = 0.85 + 0.15 * pop((t - t0) / 0.25)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc)
    text(cr, s, 0, 0, size, col, a, outline=(0.01, 0.05, 0.03))
    if sub: text(cr, sub, 0, 62, 36, CREAM, a, outline=(0.01, 0.05, 0.03))
    cr.restore()


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(s)
    cr.set_source_surface(BG); cr.paint()
    inB = t >= PHASE_B
    det_on = ease((t - (PHASE_B - 1.0)) / 0.4)
    app_a = 1 - ease((t - FINAL) / 0.5)

    if app_a > 0:
        cr.push_group()
        draw_apparatus(cr, t, det_on)
        if 14.6 < t < 19.4:
            draw_waves(cr, t, min(1, (t - 14.6) / 0.6, (19.4 - t) / 0.6))
        # impactos acumulados
        if not inB:
            n = np.searchsorted(tA, t)
            clear = 1 - ease((t - (PHASE_B - 0.9)) / 0.7)
            surf, _keep = buffer_img(xA[:n], yA[:n], PHOS)
            cr.set_source_surface(surf, SX0, SY0); cr.paint_with_alpha(clear)
            ts, xs, yv, sd = tA, xA, yA, sideA
            cnt = n
        else:
            n = np.searchsorted(tB, t)
            surf, _keep = buffer_img(xB[:n], yB[:n], PHOS)
            cr.set_source_surface(surf, SX0, SY0); cr.paint()
            ts, xs, yv, sd = tB, xB, yB, sideB
            cnt = n
        # electrones en vuelo
        lo = np.searchsorted(ts, t)
        hi = np.searchsorted(ts, t + 0.8)
        idx = np.arange(lo, hi)
        if len(idx) > 140: idx = idx[np.linspace(0, len(idx) - 1, 140).astype(int)]
        for i in idx:
            fl = flight(ts[i], t)
            p = 1 - (ts[i] - t) / fl
            if p < 0 or p > 1: continue
            sx = SLITS[sd[i]]
            hx, hy = SX0 + SW / 2 + xs[i], SCY + yv[i]
            fs = (BAR_Y - GUN[1]) / (hy - GUN[1])
            if p < fs:
                q = p / fs; x = GUN[0] + (sx - GUN[0]) * q; y = GUN[1] + (BAR_Y - GUN[1]) * q
            else:
                q = (p - fs) / (1 - fs); x = sx + (hx - sx) * q; y = BAR_Y + (hy - BAR_Y) * q
            big = ts[i] < 4.6 or (inB and ts[i] < PHASE_B + 2.4)
            glow_dot(cr, x, y, 7 if big else 4, PHOS, 1.0 if big else 0.8)
            if inB and p >= fs and (p - fs) < 0.12:
                cr.set_source_rgba(*PINK, 0.9); cr.arc(sx, BAR_Y - 46, 22 * (1 - (p - fs) / 0.12) + 8, 0, 2 * math.pi)
                cr.set_line_width(4); cr.stroke()
        # destellos de impacto recientes
        r0 = np.searchsorted(ts, t - 0.25); r1 = np.searchsorted(ts, t)
        rec = np.arange(r0, r1)
        if len(rec) > 60: rec = rec[-60:]
        for i in rec:
            k = 1 - (t - ts[i]) / 0.25
            glow_dot(cr, SX0 + SW / 2 + xs[i], SCY + yv[i], 3 + 5 * k, PHOS, k)
        cr.pop_group_to_source(); cr.paint_with_alpha(app_a)

        # contador
        lab = "ELECTRONS FIRED" if not inB else "ELECTRONS FIRED · DETECTOR ON"
        text(cr, lab, W / 2, 1745, 30, DIM if not inB else PINK, app_a)
        text(cr, f"{cnt:,}", W / 2, 1830, 76, CREAM, app_a)

    # textos
    banner(cr, "ONE ELECTRON AT A TIME", t, 0.0, 4.4, CREAM, size=62, sub="through two tiny slits")
    banner(cr, "2 SLITS… SO 2 STRIPES?", t, 4.8, 8.6, PINK, size=68)
    banner(cr, "WAIT…", t, 9.6, 11.4, CREAM, size=80)
    banner(cr, "WHY ARE THERE STRIPES?!", t, 11.4, 14.6, PINK, size=66)
    banner(cr, "EACH ONE MOVES LIKE A WAVE", t, 14.8, 19.0, CREAM, size=58, sub="through BOTH slits at once")
    banner(cr, "NOW LET'S CHECK WHICH SLIT", t, 19.0, 21.9, PINK, size=58, sub="each electron goes through")
    banner(cr, "WILL THE STRIPES COME BACK?", t, 22.1, 25.3, CREAM, size=60)
    banner(cr, "NOPE. JUST 2 BANDS.", t, 25.6, 28.2, PINK, size=70)

    # final: comparación
    if t >= FINAL:
        k = ease((t - FINAL) / 0.6)
        global FINAL_A
        if FINAL_A is None:
            FINAL_A = (buffer_img(xA, yA, PHOS), buffer_img(xB, yB, PHOS))
        sc = 0.86
        for j, (lab, col, y0) in enumerate([("DETECTOR OFF", PHOS, 330), ("DETECTOR ON", PINK, 950)]):
            surf = FINAL_A[j][0]
            cr.save(); cr.translate(W / 2 - SW * sc / 2, y0 + 40 * (1 - k)); cr.scale(sc, sc)
            rrect(cr, -10, -10, SW + 20, SH + 20, 20); cr.set_source_rgba(0.01, 0.04, 0.03, 0.9 * k); cr.fill_preserve()
            cr.set_source_rgba(*col, 0.7 * k); cr.set_line_width(4); cr.stroke()
            cr.set_source_surface(surf, 0, 0); cr.paint_with_alpha(k)
            cr.restore()
            text(cr, lab, W / 2, y0 - 30 + 40 * (1 - k), 48, col, k, outline=(0.01, 0.05, 0.03))
        k2 = ease((t - FINAL - 0.9) / 0.5)
        text(cr, "MEASURING THE PATH", W / 2, 1530, 60, CREAM, k2, outline=(0.01, 0.05, 0.03))
        text(cr, "ERASES THE STRIPES", W / 2, 1605, 60, CREAM, k2, outline=(0.01, 0.05, 0.03))
        text(cr, "the double-slit experiment", W / 2, 1690, 34, DIM, k2, weight=cairo.FONT_WEIGHT_NORMAL)

    fade = ease((t - (TOTAL - 0.9)) / 0.9)
    if fade > 0: cr.set_source_rgba(0, 0, 0, fade); cr.paint()
    return s


# ---------- audio ----------
SR = 48000


def audio():
    n = int(TOTAL * SR); a = np.zeros(n)
    tt = np.arange(n) / SR
    # zumbido del cañón
    hum = 0.05 * np.sin(2 * np.pi * 55 * tt) + 0.03 * np.sin(2 * np.pi * 110.5 * tt)
    hum *= np.clip(tt / 0.3, 0, 1) * np.clip((FINAL - tt) / 0.8, 0, 1)
    a += hum
    click_len = int(0.012 * SR)
    ct = np.arange(click_len) / SR
    noise = rng.normal(0, 1, click_len)
    base_click = noise * np.exp(-ct / 0.0018)
    penta = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]

    def add(sig, t0, gain=1.0):
        i = int(t0 * SR)
        if i >= n: return
        m = min(len(sig), n - i); a[i:i + m] += gain * sig[:m]

    for ts, xs, phaseB in ((tA, xA, False), (tB, xB, True)):
        for j, th in enumerate(ts):
            # ritmo local
            r = 1.0 / max(1e-3, (ts[min(j + 8, len(ts) - 1)] - th) / 8) if j + 8 < len(ts) else 50
            g = 0.55 / math.sqrt(1 + r / 6)
            add(base_click, th, g)
            if r < 25:
                f = 440 * 2 ** (penta[int((xs[j] + SW / 2) / SW * 9.99)] / 12) * 2
                L = int(0.35 * SR); st = np.arange(L) / SR
                add(np.sin(2 * np.pi * f * st) * np.exp(-st / 0.09) * 0.22, th, 1.0)
            if phaseB and r < 25:
                # pitido del detector al pasar por la rendija
                L = int(0.06 * SR); st = np.arange(L) / SR
                add(np.sin(2 * np.pi * 1760 * st) * np.exp(-st / 0.02) * 0.12, th - 0.32 * 0.45)
    # pad de ondas
    m = (tt > 14.6) & (tt < 19.6)
    env = np.clip((tt - 14.6) / 0.8, 0, 1) * np.clip((19.6 - tt) / 0.8, 0, 1)
    pad = sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 0.5 * tt)) for f in (220, 277.2, 329.6, 440)) * 0.05
    a += pad * env * m
    # riser antes de preguntas
    for t0, d in ((4.8, 0.7), (11.4, 0.6), (22.1, 0.6)):
        L = int(d * SR); st = np.arange(L) / SR
        add(np.sin(2 * np.pi * (300 * st + 500 * st ** 2 / d)) * (st / d) ** 2 * 0.18, t0 - d)
    # detector ON
    for k, f in enumerate((660, 990)):
        L = int(0.18 * SR); st = np.arange(L) / SR
        add(np.sin(2 * np.pi * f * st) * np.exp(-st / 0.07) * 0.3, PHASE_B - 1.0 + k * 0.16)
    # whoosh de limpieza
    L = int(0.8 * SR); st = np.arange(L) / SR
    wn = gaussian_filter(rng.normal(0, 1, L), 6) * np.sin(np.pi * st / 0.8) ** 2 * 0.6
    add(wn, PHASE_B - 0.9)
    # acorde final
    L = int(3.6 * SR); st = np.arange(L) / SR
    ch = sum(np.sin(2 * np.pi * f * st) * np.exp(-st / 1.4) for f in (261.6, 329.6, 392.0, 523.3, 659.3)) * 0.12
    add(ch, FINAL + 0.9)
    a *= np.clip((TOTAL - tt) / 0.9, 0, 1)
    a = np.tanh(a * 1.3)
    a = a / np.abs(a).max() * 0.9
    st = np.stack([a, a], 1)
    return (st * 32767).astype(np.int16)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    if sys.argv[1] == "--still":
        for v in sys.argv[2:]:
            frame(float(v)).write_to_png(f"still_{v}.png")
        sys.exit()
    out = sys.argv[1]
    wav = out + ".wav"
    import wave
    w = wave.open(wav, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(audio().tobytes()); w.close()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)):
        s = frame(f / FPS); s.flush()
        p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait(); os.remove(wav)

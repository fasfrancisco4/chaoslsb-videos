"""PÉNDULOS ACOPLADOS: dos péndulos unidos por un muelle; solo se empuja el rojo.
Acto 1 (iguales): la energía pasa entera al azul y el rojo se para (y vuelve).
Acto 2 (azul 40 % más largo): el traspaso queda a medias, el rojo nunca se para.
Acto 3: 5 péndulos iguales en cadena, la energía viaja por la fila.
Sonido: cada bola suena al pasar por abajo con volumen = su energía (se oye el traspaso).
Uso: python3 render.py out.mp4 | python3 render.py --still t1 t2 ..."""
import sys, math, subprocess, json, wave
import numpy as np, cairo
from scipy.integrate import solve_ivp
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
FONT = "Inter"
BG_T = (0.99, 0.96, 0.88); BG_B = (0.96, 0.89, 0.76)
INK = (0.11, 0.14, 0.27); RED = (0.91, 0.28, 0.20); BLUE = (0.16, 0.36, 0.86)
GREEN = (0.18, 0.62, 0.42); GOLD = (0.95, 0.66, 0.10); GREY = (0.55, 0.55, 0.58)
CHAIN = [RED, (0.95, 0.55, 0.12), GOLD, GREEN, BLUE]

W0 = 2 * math.pi / 1.0  # periodo 1 s
K = 6.05
A0 = math.radians(28)
T1, T1E = 0.5, 11.3          # acto 1
T2, T2E = 12.0, 21.6         # acto 2
T3, T3E = 22.2, 29.0         # acto 3
TOTAL = 29.8
L_PX = 690; PIV = 430


def simulate(ws, k, dur, a0=None):
    n = len(ws)
    def f(t, y):
        th, om = y[:n], y[n:]
        acc = -np.array(ws) ** 2 * np.sin(th)
        for i in range(n - 1):
            d = th[i] - th[i + 1]; acc[i] -= k * d; acc[i + 1] += k * d
        return np.concatenate([om, acc])
    y0 = np.zeros(2 * n); y0[0] = A0 if a0 is None else a0
    ts = np.arange(0, dur, 1 / 600)
    sol = solve_ivp(f, (0, dur), y0, t_eval=ts, rtol=1e-9, atol=1e-11, method='DOP853')
    th, om = sol.y[:n], sol.y[n:]
    E = 0.5 * om ** 2 + (np.array(ws)[:, None] ** 2) * (1 - np.cos(th))
    E = E / E.sum(0, keepdims=True)
    return ts, th, E


W2 = W0 / math.sqrt(1.4)
S1 = simulate([W0, W0], K, T1E - T1 + 0.5)
S2 = simulate([W0, W2], K, T2E - T2 + 0.5)
K3 = 9.0
S3 = simulate([W0] * 5, K3, T3E - T3 + 1.0, math.radians(14))


def sample(S, t):
    ts, th, E = S
    i = min(max(int(t * 600), 0), len(ts) - 1)
    return th[:, i], E[:, i]


def extrema_times(S, lo=0.08):
    ts, th, E = S; e = E[0]
    out = []
    for i in range(1, len(e) - 1):
        if e[i] < lo and e[i] <= e[i - 1] and e[i] <= e[i + 1]: out.append(ts[i])
    return out


def cluster(xs):
    out = []
    for x in xs:
        if out and x - out[-1][-1] < 1.5: out[-1].append(x)
        else: out.append([x])
    return [float(np.mean(c)) for c in out]


STOP1 = cluster(extrema_times(S1))
MIN2 = float(S2[2][0].min())


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def pop(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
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


def banner(cr, s, y, size, col, a, fg=(1, 1, 1)):
    if a <= 0: return
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    e = cr.text_extents(s); w = e.width + 72; h = size + 44
    sc = 0.85 + 0.15 * back(a)
    cr.save(); cr.translate(W / 2, y); cr.scale(sc, sc)
    rrect(cr, -w / 2, -h / 2, w, h, h / 2); cr.set_source_rgba(*col, a); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, alpha=a)
    cr.restore()


def spring(cr, x0, y0, x1, y1, coils=11, amp=16):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; nx, ny = -uy, ux
    cr.move_to(x0, y0)
    m = coils * 2
    for j in range(1, m):
        s = 0.08 + 0.84 * j / m; o = amp * (1 if j % 2 else -1)
        cr.line_to(x0 + dx * s + nx * o, y0 + dy * s + ny * o)
    cr.line_to(x1, y1)
    cr.set_source_rgb(*GREY); cr.set_line_width(5); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()


def pend(cr, px, th, L, col, r=46, glow=0.0):
    bx, by = px + L * math.sin(th), PIV + L * math.cos(th)
    cr.set_source_rgb(*INK); cr.set_line_width(7); cr.move_to(px, PIV); cr.line_to(bx, by); cr.stroke()
    if glow > 0:
        g = cairo.RadialGradient(bx, by, r, bx, by, r * 2.6); g.add_color_stop_rgba(0, *col, 0.35 * glow); g.add_color_stop_rgba(1, *col, 0)
        cr.arc(bx, by, r * 2.6, 0, 2 * math.pi); cr.set_source(g); cr.fill()
    cr.arc(bx + 5, by + 7, r, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, 0.12); cr.fill()
    rg = cairo.RadialGradient(bx - r * 0.35, by - r * 0.35, r * 0.1, bx, by, r)
    rg.add_color_stop_rgb(0, *[min(1, c + 0.3) for c in col]); rg.add_color_stop_rgb(1, *col)
    cr.arc(bx, by, r, 0, 2 * math.pi); cr.set_source(rg); cr.fill()
    return bx, by


def ebar(cr, x, y, w, e, col, lab):
    text(cr, lab, x, y - 18, 30, col, 'l')
    text(cr, f"{e * 100:.0f}%", x + w, y - 18, 30, INK, 'r')
    rrect(cr, x, y, w, 30, 15); cr.set_source_rgba(*INK, 0.10); cr.fill()
    rrect(cr, x, y, max(30, w * e), 30, 15); cr.set_source_rgb(*col); cr.fill()


def bg(cr):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG_T); g.add_color_stop_rgb(1, *BG_B)
    cr.set_source(g); cr.paint()
    cr.set_source_rgba(*INK, 0.05)
    for yy in range(60, H, 60):
        for xx in range(60, W, 60):
            cr.arc(xx, yy, 2.2, 0, 2 * math.pi); cr.fill()


def two_pend(cr, S, t0, t, L2, ghost=False):
    tt = max(t - t0, 0)
    th, E = sample(S, tt)
    if t < t0: th = np.array([A0 * ease((t - (t0 - 0.45)) / 0.4) if t > t0 - 0.45 else 0.0, 0.0]); E = np.array([1.0, 0.0])
    P = [330, 750]
    cr.set_source_rgb(*INK); rrect(cr, 180, PIV - 22, 720, 26, 13); cr.fill()
    for px in P:
        cr.arc(px, PIV - 9, 12, 0, 2 * math.pi); cr.set_source_rgb(*GOLD); cr.fill()
    att = 0.42 * L_PX
    a1 = (P[0] + att * math.sin(th[0]), PIV + att * math.cos(th[0]))
    a2 = (P[1] + att * math.sin(th[1]), PIV + att * math.cos(th[1]))
    spring(cr, *a1, *a2)
    for a in (a1, a2):
        cr.arc(*a, 9, 0, 2 * math.pi); cr.set_source_rgb(*INK); cr.fill()
    pend(cr, P[0], th[0], L_PX, RED, glow=E[0])
    pend(cr, P[1], th[1], L2, BLUE, glow=E[1])
    return E


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
    bg(cr)
    if t < T2 - 0.35:
        a = 1 - ease((t - (T2 - 0.7)) / 0.35)
        cr.push_group()
        E = two_pend(cr, S1, T1, t, L_PX)
        text(cr, "2 IDENTICAL PENDULUMS + 1 SPRING", W / 2, 180, 46, INK)
        text(cr, "I ONLY PUSH RED", W / 2, 250, 50, RED)
        ebar(cr, 110, 1560, 400, E[0], RED, "RED ENERGY")
        ebar(cr, 570, 1560, 400, E[1], BLUE, "BLUE ENERGY")
        n = sum(1 for x in STOP1 if x < t - T1)
        text(cr, "TIMES RED FULLY STOPPED", W / 2, 1712, 30, INK, alpha=0.6)
        text(cr, str(n), W / 2, 1805, 84, INK)
        cr.pop_group_to_source(); cr.paint_with_alpha(a)
        banner(cr, "WILL BLUE EVER MOVE?", 1240, 54, INK, win(t, 1.2, 3.0))
        if STOP1:
            s0 = T1 + STOP1[0]
            banner(cr, "RED STOPPED?!", 1240, 64, RED, win(t, s0 - 0.25, s0 + 1.6))
            text(cr, "ALL ITS ENERGY JUMPED TO BLUE", W / 2, 1350, 38, INK, alpha=win(t, s0 + 0.1, s0 + 1.8))
            banner(cr, "…THEN IT ALL COMES BACK", 1240, 52, BLUE, win(t, T1 + 6.3, T1 + 8.3))
    elif t < T3 - 0.35:
        a = ease((t - (T2 - 0.35)) / 0.35) * (1 - ease((t - (T3 - 0.7)) / 0.35))
        L2 = L_PX * 1.4 ** 0.5 * 1.0
        L2 = L_PX * 1.4
        cr.push_group()
        E = two_pend(cr, S2, T2, t, L2)
        text(cr, "NOW BLUE IS 40% LONGER", W / 2, 180, 50, BLUE)
        text(cr, "SAME SPRING · SAME PUSH", W / 2, 250, 40, INK, alpha=0.75)
        ebar(cr, 110, 1600, 400, E[0], RED, "RED ENERGY")
        ebar(cr, 570, 1600, 400, E[1], BLUE, "BLUE ENERGY")
        ts, th, EE = S2; i = min(int(max(t - T2, 0) * 600), len(ts) - 1)
        lo = EE[0][:i + 1].min() if t > T2 else 1.0
        text(cr, "RED'S LOWEST ENERGY", W / 2, 1712, 30, INK, alpha=0.6)
        text(cr, f"{lo * 100:.0f}%", W / 2, 1805, 84, INK)
        cr.pop_group_to_source(); cr.paint_with_alpha(a)
        banner(cr, "WILL RED STOP AGAIN?", 330, 54, RED, win(t, T2 + 0.4, T2 + 3.4))
        banner(cr, "NOPE. NEVER.", 330, 64, INK, win(t, T2 + 5.6, T2 + 8.8))
        text(cr, "DIFFERENT RHYTHMS CAN'T TRADE IT ALL", W / 2, 1490, 36, INK, alpha=win(t, T2 + 6.0, T2 + 9.0))
    else:
        a = ease((t - (T3 - 0.35)) / 0.35)
        tt = max(t - T3, 0)
        th, E = sample(S3, tt)
        cr.push_group()
        P = [190 + 175 * i for i in range(5)]
        LP = 560
        cr.set_source_rgb(*INK); rrect(cr, 110, PIV - 22, 860, 26, 13); cr.fill()
        att = 0.42 * LP
        A = [(P[i] + att * math.sin(th[i]), PIV + att * math.cos(th[i])) for i in range(5)]
        for i in range(4): spring(cr, *A[i], *A[i + 1], coils=7, amp=12)
        for i in range(5):
            cr.arc(P[i], PIV - 9, 10, 0, 2 * math.pi); cr.set_source_rgb(*GOLD); cr.fill()
            cr.arc(*A[i], 8, 0, 2 * math.pi); cr.set_source_rgb(*INK); cr.fill()
            pend(cr, P[i], th[i], LP, CHAIN[i], r=40, glow=min(1, E[i] * 1.5))
        text(cr, "5 IDENTICAL PENDULUMS", W / 2, 180, 50, INK)
        text(cr, "PUSH ONLY THE FIRST…", W / 2, 250, 40, RED, alpha=0.85)
        # barras verticales de energía
        for i in range(5):
            x = P[i] - 30; y0 = 1480; hh = 200
            rrect(cr, x, y0, 60, hh, 14); cr.set_source_rgba(*INK, 0.10); cr.fill()
            h = max(28, hh * E[i]); rrect(cr, x, y0 + hh - h, 60, h, 14); cr.set_source_rgb(*CHAIN[i]); cr.fill()
        text(cr, "ENERGY", W / 2, 1460, 28, INK, alpha=0.6)
        cr.pop_group_to_source(); cr.paint_with_alpha(a)
        banner(cr, "WATCH THE ENERGY TRAVEL", 1320, 52, GREEN, win(t, T3 + 0.6, T3 + 3.2))
        banner(cr, "IT REACHES THE LAST ONE!", 1320, 52, BLUE, win(t, T3 + 3.9, T3 + 6.5))
        text(cr, "NO ENERGY LOST · JUST PASSED ALONG", W / 2, 1800, 38, INK, alpha=ease((t - T3 - 4.4) / 0.4))
    fo = ease((t - (TOTAL - 0.8)) / 0.8)
    if fo > 0: cr.set_source_rgba(0, 0, 0, fo); cr.paint()
    return s


def raw(i):
    s = frame(i / FPS); return bytes(np.ndarray((H, W, 4), np.uint8, s.get_data())[:, :, :3].copy().data)


# ---------------- sonido: campanas de vidrio por paso por el fondo (volumen = energía) + dron
SR = 48000


def sound(path):
    n = int((TOTAL + 1) * SR); Lc = np.zeros(n); Rc = np.zeros(n)

    def add(x, t0, g=1.0, pan=0.0):
        a = int(t0 * SR); b = min(n, a + len(x))
        if a >= n or b <= a or a < 0: return
        Lc[a:b] += x[:b - a] * g * (1 - pan) / 2 * 1.4; Rc[a:b] += x[:b - a] * g * (1 + pan) / 2 * 1.4

    def glass(f, dur, g, t0, pan=0.0):
        tt = np.arange(int(dur * SR)) / SR
        x = (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3) + 0.5 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 7)
             + 0.25 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt * 12)) * (1 - np.exp(-tt * 600))
        add(x, t0, g, pan)

    def crossings(S, t0, tend, notes, pans):
        ts, th, E = S
        for j in range(th.shape[0]):
            z = th[j]
            for i in range(1, len(z)):
                if z[i - 1] * z[i] < 0 and t0 + ts[i] < tend:
                    e = E[j, i]
                    if e > 0.02: glass(notes[j], 1.2, 0.35 * e ** 0.7, t0 + ts[i], pans[j])

    crossings(S1, T1, T2 - 0.4, [440.0, 659.26], [-0.5, 0.5])   # A4 / E5
    crossings(S2, T2, T3 - 0.4, [392.0, 493.88], [-0.5, 0.5])   # G4 / B4
    crossings(S3, T3, TOTAL, [523.25, 587.33, 659.26, 783.99, 880.0], [-0.7, -0.35, 0, 0.35, 0.7])
    # dron suave que cambia de acorde por acto
    for (a, b, fs) in ((0, T2, [110.0, 164.81]), (T2, T3, [98.0, 146.83]), (T3, TOTAL, [130.81, 196.0])):
        m = int((b - a) * SR); tt = np.arange(m) / SR
        env = np.minimum(1, tt / 1.0) * np.minimum(1, (b - a - tt) / 0.6)
        x = sum(np.sin(2 * np.pi * f * tt) * (1 + 0.3 * np.sin(2 * np.pi * 0.2 * tt)) for f in fs)
        add(x * env * 0.06, a)
    # golpecitos de soltar y de "parada"
    for t0 in (T1, T2, T3):
        glass(220.0, 0.6, 0.3, t0)
    for s0 in STOP1:
        if T1 + s0 < T2: glass(1318.5, 1.5, 0.18, T1 + s0)
    for k, f in enumerate([523.25, 659.26, 783.99, 1046.5]): glass(f, 2.5, 0.18, T3 + 5.3 + 0.12 * k)
    for f in [261.63, 392.0, 523.25, 659.26]: glass(f, 3.0, 0.15, TOTAL - 2.6)
    st = np.column_stack([Lc, Rc])[:int(TOTAL * SR)]
    nf = int(0.9 * SR); st[-nf:] *= np.linspace(1, 0, nf)[:, None]
    st = np.tanh(st * 1.3); st *= 0.9 / np.max(np.abs(st))
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        for s in sys.argv[2:]:
            frame(float(s)).write_to_png('still_%s.png' % s)
        print(json.dumps(dict(total=TOTAL, stops=STOP1, min2=MIN2)))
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

"""Magnetic pendulum fractal Short. usage: render.py DATA_DIR OUT.mp4|--frames t1,t2,..."""
import numpy as np, cairo, sys, json, subprocess, math
from PIL import Image
import sim

D = sys.argv[1]
W, H, FPS = 1080, 1920, 30
T_END = 30.5
BG = (0.082, 0.063, 0.051)
CREAM = (0.965, 0.918, 0.847)
MCOL = np.array([[255, 79, 139], [184, 240, 74], [79, 195, 255]], float)
MNAME = ['PINK', 'LIME', 'BLUE']
PS, PX0, PY0 = 1000, 40, 470          # plate square
FONT = 'Inter'

acts = np.load(f'{D}/acts.npz')
DT = float(acts['dt'])
t1, t2 = acts['t1'], acts['t2']
m1, s1 = int(acts['m1']), float(acts['s1'])
m2, s2 = acts['m2'].astype(int), acts['s2']
RATE1, RATE2 = 2.1, 2.6
A1_END, A2_0, A2_END, A3_0 = 9.0, 9.0, 16.0, 16.0
T1S = s1 / RATE1
T2S = A2_0 + s2 / RATE2
REV0, REV1 = 16.4, 22.2
Z0, Z1 = 23.0, 27.6
FIN = 27.6

maps = {}
for k in 'ABC':
    z = np.load(f'{D}/map{k}.npz')
    cx = float(z['cx']) if 'cx' in z else 0.0
    cy = float(z['cy']) if 'cy' in z else 0.0
    half = float(z['half']) if 'half' in z else 2.2
    idx, tt = z['idx'], z['t']
    shade = 0.45 + 0.55 * np.clip(1 - tt / 21.0, 0, 1) ** 0.8
    rgb = MCOL[idx] * shade[..., None]
    maps[k] = dict(cx=cx, cy=cy, half=half, idx=idx, t=tt, rgb=rgb, N=idx.shape[0],
                   img=Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)))
ZC = (maps['B']['cx'], maps['B']['cy'])
tA = maps['A']['t']
QUANT = np.quantile(tA, np.linspace(0, 1, 201))
NTOT = tA.size


def sstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def view(t):
    """centre, half-size of the world square shown on the plate."""
    if t < Z0:
        return (0.0, 0.0), 2.2
    u = sstep(Z0, Z1, t) if t < FIN else 1 - sstep(FIN + 0.2, FIN + 1.3, t)
    h0, hf = 2.2, 2.2 / 16
    h = h0 * (hf / h0) ** u
    w = (h - hf) / (h0 - hf)
    return (ZC[0] + (0 - ZC[0]) * w, ZC[1] + (0 - ZC[1]) * w), h


def w2p(x, y, c, h):
    s = PS / (2 * h)
    return PX0 + PS / 2 + (x - c[0]) * s, PY0 + PS / 2 - (y - c[1]) * s


def tau_at(t):
    u = np.clip((t - REV0) / (REV1 - REV0), 0, 1)
    return np.interp(u * 200, np.arange(201), QUANT), u


def map_frame(t):
    c, h = view(t)
    for k in 'CBA':
        m = maps[k]
        if (abs(c[0] - m['cx']) + h <= m['half'] * 1.001 and abs(c[1] - m['cy']) + h <= m['half'] * 1.001) or k == 'A':
            break
    N = m['N']
    def px(x, y):
        return ((x - (m['cx'] - m['half'])) / (2 * m['half']) * N,
                ((m['cy'] + m['half']) - y) / (2 * m['half']) * N)
    x0, y0 = px(c[0] - h, c[1] + h)
    x1, y1 = px(c[0] + h, c[1] - h)
    if t < REV1 + 0.05 and k == 'A':
        tau, u = tau_at(t)
        rgb = m['rgb'].copy()
        mask = m['t'] <= tau
        front = mask & (m['t'] > tau - 1.2)
        rgb[front] = rgb[front] * 0.45 + 255 * 0.55
        base = np.array([30, 24, 20], float)
        rgb[~mask] = base
        img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    else:
        img = m['img']
    out = img.transform((PS, PS), Image.EXTENT, (x0, y0, x1, y1), Image.BILINEAR)
    return np.asarray(out)


def surf_from_rgb(rgb):
    a = np.empty((rgb.shape[0], rgb.shape[1], 4), np.uint8)
    a[..., 0] = rgb[..., 2]; a[..., 1] = rgb[..., 1]; a[..., 2] = rgb[..., 0]; a[..., 3] = 255
    return cairo.ImageSurface.create_for_data(memoryview(a).cast('B'), cairo.FORMAT_ARGB32, rgb.shape[1], rgb.shape[0]), a


def text(cr, s, x, y, size, col=CREAM, alpha=1.0, weight=cairo.FONT_WEIGHT_BOLD, outline=True, anchor='c'):
    if alpha <= 0:
        return
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    cr.set_font_size(size)
    ext = cr.text_extents(s)
    if anchor == 'c':
        tx = x - ext.width / 2 - ext.x_bearing
    else:
        tx = x
    cr.move_to(tx, y)
    cr.text_path(s)
    if outline:
        cr.set_source_rgba(0.04, 0.03, 0.02, 0.85 * alpha)
        cr.set_line_width(size * 0.16)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.stroke_preserve()
    cr.set_source_rgba(col[0], col[1], col[2], alpha)
    cr.fill()


def fade(t, a, b, f=0.25):
    return float(np.clip(min((t - a) / f, (b - t) / f), 0, 1))


def pop(t, a):
    u = np.clip((t - a) / 0.3, 0, 1)
    return 1 + 0.25 * math.sin(u * math.pi) if u < 1 else 1.0


def mcol(i, k=1.0):
    c = MCOL[i] / 255
    return (c[0] * k, c[1] * k, c[2] * k)


def draw_magnets(cr, c, h, alpha=1.0, glow=None):
    s = PS / (2 * h)
    r = 0.11 * s
    for i, (mx, my) in enumerate(sim.MAGS):
        x, y = w2p(mx, my, c, h)
        if x < -100 or x > W + 100 or y < -100 or y > H + 100:
            continue
        g = glow[i] if glow is not None else 0
        rg = cairo.RadialGradient(x, y, r * 0.5, x, y, r * (3.2 + 2 * g))
        cc = mcol(i)
        rg.add_color_stop_rgba(0, cc[0], cc[1], cc[2], (0.35 + 0.5 * g) * alpha)
        rg.add_color_stop_rgba(1, cc[0], cc[1], cc[2], 0)
        cr.set_source(rg); cr.arc(x, y, r * (3.2 + 2 * g), 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(0.05, 0.04, 0.03, alpha); cr.arc(x, y, r * 1.12, 0, 2 * math.pi); cr.fill()
        rg = cairo.RadialGradient(x - r * .35, y - r * .35, r * .1, x, y, r)
        rg.add_color_stop_rgba(0, min(1, cc[0] + .35), min(1, cc[1] + .35), min(1, cc[2] + .35), alpha)
        rg.add_color_stop_rgba(1, cc[0] * .7, cc[1] * .7, cc[2] * .7, alpha)
        cr.set_source(rg); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()


def draw_bob(cr, x, y, r, tint=None, alpha=1.0):
    cr.set_source_rgba(0, 0, 0, 0.35 * alpha); cr.arc(x + r * .35, y + r * .45, r * 1.05, 0, 2 * math.pi); cr.fill()
    rg = cairo.RadialGradient(x - r * .4, y - r * .4, r * .1, x, y, r)
    if tint is None:
        rg.add_color_stop_rgba(0, 1, 1, 1, alpha); rg.add_color_stop_rgba(1, .55, .56, .6, alpha)
    else:
        rg.add_color_stop_rgba(0, min(1, tint[0] + .5), min(1, tint[1] + .5), min(1, tint[2] + .5), alpha)
        rg.add_color_stop_rgba(1, tint[0] * .65, tint[1] * .65, tint[2] * .65, alpha)
    cr.set_source(rg); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()


def draw_trail(cr, pts, c, h, col, alpha, width):
    if len(pts) < 2:
        return
    n = len(pts)
    P = [w2p(p[0], p[1], c, h) for p in pts]
    seg = 12
    for k in range(0, n - 1, seg):
        a = alpha * ((k + seg) / n) ** 1.6
        cr.set_source_rgba(col[0], col[1], col[2], a)
        cr.set_line_width(width)
        cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(*P[k])
        for q in P[k + 1:min(n, k + seg + 1)]:
            cr.line_to(*q)
        cr.stroke()


def close_calls(tr, r=0.3):
    x, y = tr[:, 0], tr[:, 1]
    d = np.array([np.hypot(x - mx, y - my) for mx, my in sim.MAGS])
    ins = d < r
    ev = []
    for i in range(3):
        e = np.where(ins[i, 1:] & ~ins[i, :-1])[0]
        ev += [((k + 1) * DT, i) for k in e]
    return sorted(ev)


CC1 = [(st / RATE1, i) for st, i in close_calls(t1) if st <= s1 + 0.01]


def plate(cr, alpha):
    cr.set_source_rgba(0.125, 0.098, 0.082, alpha)
    rr = 26
    x, y, w, hh = PX0, PY0, PS, PS
    cr.new_sub_path()
    cr.arc(x + w - rr, y + rr, rr, -math.pi / 2, 0); cr.arc(x + w - rr, y + hh - rr, rr, 0, math.pi / 2)
    cr.arc(x + rr, y + hh - rr, rr, math.pi / 2, math.pi); cr.arc(x + rr, y + rr, rr, math.pi, 1.5 * math.pi)
    cr.close_path(); cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.035 * alpha); cr.set_line_width(1.5)
    for k in range(1, 10):
        cr.move_to(x + k * w / 10, y + 8); cr.line_to(x + k * w / 10, y + hh - 8)
        cr.move_to(x + 8, y + k * hh / 10); cr.line_to(x + w - 8, y + k * hh / 10)
    cr.stroke()
    cx, cy = x + w / 2, y + hh / 2
    cr.set_source_rgba(1, 1, 1, 0.12 * alpha); cr.arc(cx, cy, 6, 0, 2 * math.pi); cr.fill()


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    rg = cairo.RadialGradient(W / 2, 960, 100, W / 2, 960, 1300)
    rg.add_color_stop_rgb(0, 0.13, 0.10, 0.08); rg.add_color_stop_rgb(1, BG[0] * .6, BG[1] * .6, BG[2] * .6)
    cr.set_source(rg); cr.paint()
    c, h = view(t)
    mapa = float(np.clip((t - (REV0 - 0.4)) / 0.4, 0, 1))
    plate(cr, 1.0)
    keep = None
    if mapa > 0:
        rgb = map_frame(t)
        ms, keep = surf_from_rgb(rgb)
        cr.save()
        cr.rectangle(PX0, PY0, PS, PS); cr.clip()
        cr.set_source_surface(ms, PX0, PY0); cr.paint_with_alpha(mapa)
        cr.restore()
    # label above plate
    text(cr, 'MAGNETIC PENDULUM  ·  TOP VIEW', W / 2, PY0 - 22, 30, (0.75, 0.70, 0.64), 0.9 * fade(t, -1, FIN, 0.4),
         cairo.FONT_WEIGHT_NORMAL, outline=False)
    glow = np.zeros(3)
    # ---------------- act 1
    if t < A1_END + 0.3:
        al = float(np.clip((A1_END + 0.3 - t) / 0.4, 0, 1))
        st = min(t * RATE1, 29.9)
        k = int(st / DT)
        settled = t >= T1S
        if settled:
            glow[m1] = 0.6 + 0.4 * math.exp(-(t - T1S) * 2)
        draw_magnets(cr, c, h, 1.0, glow)
        tr = t1[max(0, k - int(4.0 / DT)):k + 1:2]
        draw_trail(cr, tr, c, h, mcol(m1) if settled else CREAM, 0.8 * al, 6)
        bx, by = w2p(t1[k, 0], t1[k, 1], c, h)
        cx0, cy0 = w2p(0, 0, c, h)
        cr.set_source_rgba(1, 1, 1, 0.18 * al); cr.set_line_width(2); cr.move_to(cx0, cy0); cr.line_to(bx, by); cr.stroke()
        draw_bob(cr, bx, by, 24, mcol(m1) if settled else None, al)
        q = fade(t, 0.15, T1S - 0.15, 0.2)
        text(cr, 'WHICH MAGNET', W / 2, 250, 84, CREAM, q)
        text(cr, 'WILL IT PICK?', W / 2, 350, 84, (1.0, 0.85, 0.35), q)
        if settled:
            sc = pop(t, T1S)
            text(cr, MNAME[m1] + '!', W / 2, 330, 120 * sc, mcol(m1), fade(t, T1S, A1_END, 0.15))
        n = sum(1 for tc, _ in CC1 if tc <= t)
        text(cr, f'CLOSE CALLS: {n}', W / 2, 1600, 52, CREAM, fade(t, 0.0, A1_END, 0.3))
        # magnet legend
        a = fade(t, 0.0, A1_END, 0.3)
        for i in range(3):
            x = W / 2 + (i - 1) * 230
            cr.set_source_rgba(*mcol(i), a); cr.arc(x - 60, 1690, 14, 0, 2 * math.pi); cr.fill()
            text(cr, MNAME[i], x - 36, 1702, 36, mcol(i), a, outline=False, anchor='l')
    # ---------------- act 2
    if A2_0 <= t < A2_END + 0.3:
        al = float(np.clip(min((t - A2_0) / 0.3, (A2_END + 0.3 - t) / 0.4), 0, 1))
        st = min((t - A2_0) * RATE2, 29.9)
        k = int(st / DT)
        for i in range(6):
            if t >= T2S[i]:
                glow[m2[i]] = max(glow[m2[i]], 0.4 + 0.6 * math.exp(-(t - T2S[i]) * 3))
        draw_magnets(cr, c, h, 1.0, glow)
        for i in range(6):
            sett = t >= T2S[i]
            tr = t2[max(0, k - int(1.8 / DT)):k + 1:2, :, i]
            draw_trail(cr, tr, c, h, mcol(m2[i]) if sett else CREAM, 0.45 * al, 3.5)
        for i in range(6):
            sett = t >= T2S[i]
            bx, by = w2p(t2[k, 0, i], t2[k, 1, i], c, h)
            draw_bob(cr, bx, by, 17, mcol(m2[i]) if sett else None, al)
        q = fade(t, A2_0 + 0.1, A2_0 + 3.6, 0.2)
        text(cr, 'SAME START, 6 TIMES', W / 2, 250, 76, CREAM, q)
        text(cr, 'each one nudged just 0.001', W / 2, 335, 48, (1.0, 0.85, 0.35), q, cairo.FONT_WEIGHT_NORMAL)
        q2 = fade(t, A2_0 + 3.8, T2S.max() + 0.05, 0.2)
        text(cr, 'WHERE WILL THEY GO?', W / 2, 300, 80, (1.0, 0.85, 0.35), q2)
        if t >= T2S.max():
            nd = len(set(m2.tolist()))
            sc = pop(t, T2S.max())
            text(cr, f'{nd} DIFFERENT', W / 2, 250, 92 * sc, CREAM, fade(t, T2S.max(), A2_END, 0.15))
            text(cr, 'ENDINGS!', W / 2, 355, 92 * sc, (1.0, 0.85, 0.35), fade(t, T2S.max(), A2_END, 0.15))
        a = fade(t, A2_0, A2_END, 0.3)
        text(cr, '6 PENDULUMS · 0.001 APART', W / 2, 1600, 44, CREAM, a)
        for i in range(3):
            cnt = sum(1 for j in range(6) if m2[j] == i and t >= T2S[j])
            x = W / 2 + (i - 1) * 230
            cr.set_source_rgba(*mcol(i), a); cr.arc(x - 50, 1690, 16, 0, 2 * math.pi); cr.fill()
            text(cr, f'× {cnt}', x - 24, 1704, 42, mcol(i), a, outline=False, anchor='l')
    # ---------------- act 3
    if t >= A3_0:
        ma = 1.0 if t < Z0 else (float(np.clip(1 - (t - Z0) / 1.5, 0, 1)) if t < FIN else float(sstep(FIN + 0.8, FIN + 1.4, t)))
        if t >= A2_END + 0.3:
            draw_magnets(cr, c, h, ma, None)
        q = fade(t, A3_0 + 0.2, REV0 + 3.0, 0.25)
        text(cr, 'NOW TRY EVERY', W / 2, 250, 84, CREAM, q)
        text(cr, 'STARTING POINT', W / 2, 350, 84, (1.0, 0.85, 0.35), q)
        q = fade(t, REV0 + 3.2, Z0 - 0.1, 0.25)
        text(cr, 'EACH PIXEL = ONE', W / 2, 250, 72, CREAM, q)
        text(cr, 'PENDULUM', W / 2, 340, 72, (1.0, 0.85, 0.35), q)
        tau, u = tau_at(t)
        if t < Z0:
            n = int(round(u * NTOT / 100.0) * 100) if u < 1 else 360000
            text(cr, f'SETTLED: {n:,} / 360,000', W / 2, 1600, 48, CREAM, fade(t, REV0 - 0.2, Z0, 0.3))
        q = fade(t, Z0 - 0.05, Z0 + 2.2, 0.2)
        text(cr, 'LOOK CLOSER…', W / 2, 300, 88, CREAM, q)
        q = fade(t, Z0 + 2.4, FIN, 0.2)
        text(cr, 'SWIRLS INSIDE', W / 2, 250, 84, CREAM, q)
        text(cr, 'SWIRLS!', W / 2, 350, 84, (1.0, 0.85, 0.35), q)
        if Z0 - 0.2 <= t < FIN + 0.3:
            zf = 2.2 / h
            text(cr, f'ZOOM ×{zf:.1f}', W / 2, 1600, 56, CREAM, fade(t, Z0 - 0.2, FIN + 0.3, 0.25))
        if t >= FIN:
            a = float(np.clip((t - FIN) / 0.5, 0, 1))
            cr.set_source_rgba(0.03, 0.02, 0.02, 0.0 * a); cr.rectangle(0, 0, W, H); cr.fill()
            text(cr, 'THE MAGNETIC', W / 2, 250, 86, CREAM, a)
            text(cr, 'PENDULUM FRACTAL', W / 2, 350, 86, (1.0, 0.85, 0.35), a)
            text(cr, 'color = the magnet each start lands on', W / 2, 1600, 40, CREAM, a, cairo.FONT_WEIGHT_NORMAL)
    # fade to black
    fb = float(np.clip((t - (T_END - 0.8)) / 0.8, 0, 1))
    if fb > 0:
        cr.set_source_rgba(0, 0, 0, fb); cr.rectangle(0, 0, W, H); cr.fill()
    surf.flush()
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    return buf


def events():
    ev = dict(T_END=T_END, cc1=CC1, m1=m1, T1S=T1S, T2S=T2S.tolist(), m2=m2.tolist(),
              REV0=REV0, REV1=REV1, Z0=Z0, Z1=Z1, FIN=FIN, A2_0=A2_0)
    # act-1 speed per frame
    sp = []
    for f in range(int(A1_END * FPS)):
        k = int(min(f / FPS * RATE1, 29.9) / DT)
        sp.append(float(np.hypot(t1[k, 2], t1[k, 3])))
    ev['speed1'] = sp
    sp2 = []
    for f in range(int((A2_END - A2_0) * FPS)):
        k = int(min(f / FPS * RATE2, 29.9) / DT)
        sp2.append(float(np.mean(np.hypot(t2[k, 2], t2[k, 3]))))
    ev['speed2'] = sp2
    return ev


if __name__ == '__main__':
    if sys.argv[2] == '--frames':
        for s in sys.argv[3].split(','):
            b = frame(float(s))
            Image.fromarray(b[..., [2, 1, 0]]).save(f'{sys.argv[4]}/f_{s}.png')
    else:
        json.dump(events(), open(f'{D}/events.json', 'w'))
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                              '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
        for f in range(int(T_END * FPS)):
            p.stdin.write(frame(f / FPS).tobytes())
        p.stdin.close(); p.wait()

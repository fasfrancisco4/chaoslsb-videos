"""3-body problem Short: pick your color, who gets ejected? then the figure-8 orbit.
usage: render.py DATA_DIR OUT.mp4 | render.py DATA_DIR --frames 1.0,5.0 OUTDIR"""
import numpy as np, cairo, math, sys, json, subprocess
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import sim

D = sys.argv[1]
W, H, FPS = 1080, 1920, 30
T_END = 30.0
FONT = 'Inter'
CREAM = (0.97, 0.94, 0.88)
BG = (0.043, 0.04, 0.06)
COLS = [(1.0, 0.76, 0.24), (0.47, 0.83, 1.0), (1.0, 0.33, 0.48)]   # GOLD, ICE, ROSE
NAMES = ['GOLD', 'ICE', 'ROSE']

ch = np.load(f'{D}/chaos.npz'); CT, CY = ch['t'], ch['Y']
ei = np.load(f'{D}/eight.npz'); ET, EY = ei['t'], ei['Y']
EJ = sim.ejection(CY)[1]
TK = 32.8                       # sim time of the final triple encounter (the kick)
ENC = [(CT[k], i, j) for k, i, j in sim.encounters(CY, 0.25)]
CHAOS_END = 22.4                # video time chaos section ends
EIGHT_START = 23.2


# ---------- time map (video -> sim) ----------
def rate(v):
    if v < 16.6:
        return (TK - 1.15) / 16.6 * (1 + 0.0 * v)
    if v < 17.2:
        u = (v - 16.6) / 0.6; return (1 - u) * (TK - 1.15) / 16.6 + u * 0.55
    if v < 19.2:
        return 0.55
    u = min(1, (v - 19.2) / 0.8); return 0.55 + u * 2.4


_vs = np.linspace(0, CHAOS_END + 1, 4000)
_rs = np.array([rate(v) for v in _vs])
_ss = np.concatenate([[0], np.cumsum((_rs[1:] + _rs[:-1]) / 2 * np.diff(_vs))])


def simt(v):
    return float(np.interp(v, _vs, _ss))


def state(s):
    k = np.searchsorted(CT, s)
    k = min(max(k, 1), len(CT) - 1)
    a = (s - CT[k - 1]) / (CT[k] - CT[k - 1])
    return (1 - a) * CY[k - 1, :6].reshape(3, 2) + a * CY[k, :6].reshape(3, 2), k


# ---------- helpers ----------
def sstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def fade(t, a, b, f=0.25):
    return float(np.clip(min((t - a) / f, (b - t) / f), 0, 1))


def pop(t, a):
    u = np.clip((t - a) / 0.3, 0, 1)
    return 1 + 0.22 * math.sin(u * math.pi) if u < 1 else 1.0


def text(cr, s, x, y, size, col=CREAM, alpha=1.0, weight=cairo.FONT_WEIGHT_BOLD, outline=True, scale=1.0):
    if alpha <= 0:
        return
    cr.save(); cr.translate(x, y); cr.scale(scale, scale)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    cr.set_font_size(size)
    ext = cr.text_extents(s)
    cr.move_to(-ext.width / 2 - ext.x_bearing, 0)
    cr.text_path(s)
    if outline:
        cr.set_source_rgba(0.02, 0.02, 0.03, 0.9 * alpha)
        cr.set_line_width(size * 0.16); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.stroke_preserve()
    cr.set_source_rgba(col[0], col[1], col[2], alpha)
    cr.fill(); cr.restore()


rng = np.random.default_rng(5)
STARS = np.column_stack([rng.uniform(0, W, 260), rng.uniform(0, H, 260), rng.uniform(0.5, 2.0, 260), rng.uniform(0.15, 0.6, 260)])
NEB = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(250, 520), c) for c in
       [(0.35, 0.12, 0.25), (0.10, 0.18, 0.32), (0.30, 0.20, 0.08), (0.12, 0.10, 0.28), (0.28, 0.08, 0.18)]]


def background(cr, t, par=(0, 0)):
    cr.set_source_rgb(*BG); cr.paint()
    for x, y, r, c in NEB:
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.32); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
        cr.set_source(g); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()
    for x, y, r, a in STARS:
        tw = 0.75 + 0.25 * math.sin(t * 2.3 + x * 0.05)
        cr.set_source_rgba(1, 0.97, 0.92, a * tw)
        cr.arc((x + par[0] * r * 0.4) % W, (y + par[1] * r * 0.4) % H, r, 0, 2 * math.pi); cr.fill()


def glow_star(cr, x, y, col, r=17, a=1.0, boost=1.0):
    R = r * 5.5 * boost
    g = cairo.RadialGradient(x, y, 0, x, y, R)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.55 * a)
    g.add_color_stop_rgba(0.25, col[0], col[1], col[2], 0.18 * a)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    cr.set_source(g); cr.arc(x, y, R, 0, 2 * math.pi); cr.fill()
    g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, 0, x, y, r)
    g.add_color_stop_rgba(0, 1, 1, 0.97, a)
    g.add_color_stop_rgba(0.55, min(1, col[0] * 1.1 + 0.1), min(1, col[1] * 1.1 + 0.1), min(1, col[2] * 1.1 + 0.1), a)
    g.add_color_stop_rgba(1, col[0] * 0.8, col[1] * 0.8, col[2] * 0.8, a)
    cr.set_source(g); cr.arc(x, y, r, 0, 2 * math.pi); cr.fill()


def trail(cr, pts, col, width, alpha=1.0):
    n = len(pts)
    if n < 2:
        return
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    step = max(1, n // 160)
    idx = list(range(0, n - 1, step)) + [n - 1]
    for a, b in zip(idx[:-1], idx[1:]):
        u = b / (n - 1)
        cr.set_source_rgba(col[0], col[1], col[2], alpha * u ** 1.6 * 0.9)
        cr.set_line_width(width * (0.25 + 0.75 * u))
        cr.move_to(*pts[a]); cr.line_to(*pts[b]); cr.stroke()


# ---------- camera ----------
CX, CY0 = W / 2, H * 0.50


from scipy.ndimage import gaussian_filter1d, minimum_filter1d, maximum_filter1d
_cv = np.arange(0, CHAOS_END + 1.5, 1 / FPS)
_csc, _ccx, _ccy = [], [], []
for _v in _cv:
    _s = simt(_v); _p, _ = state(_s)
    if _s < TK + 0.3:
        lo = _p.min(0); hi = _p.max(0); c = (lo + hi) / 2
        ext = max((hi[0] - lo[0]) / 2 / 430, (hi[1] - lo[1]) / 2 / 560)
        sc = np.clip(1 / (ext + 0.35 / 330), 110, 330)
    else:
        o = [j for j in range(3) if j != EJ]; c = _p[o].mean(0); sc = 150.0
    _csc.append(sc); _ccx.append(c[0]); _ccy.append(c[1])
_csc = gaussian_filter1d(minimum_filter1d(np.array(_csc), 31), 12)
_ccx = gaussian_filter1d(np.array(_ccx), 14); _ccy = gaussian_filter1d(np.array(_ccy), 14)
_cs_list = [simt(v) for v in _cv]


def cam_scale(s):
    return float(np.interp(s, _cs_list, _csc))


def cam_center(s):
    return np.array([np.interp(s, _cs_list, _ccx), np.interp(s, _cs_list, _ccy)])


def w2p(q, s):
    sc = cam_scale(s); c = cam_center(s)
    return CX + (q[0] - c[0]) * sc, CY0 - (q[1] - c[1]) * sc


def chaos(cr, t):
    s = simt(t)
    p, k = state(s)
    background(cr, t)
    TL = 4.5   # trail length in sim time
    k0 = np.searchsorted(CT, max(0, s - TL))
    for i in range(3):
        seg = CY[k0:k, 2 * i:2 * i + 2]
        pts = [w2p(q, s) for q in seg] + [w2p(p[i], s)]
        trail(cr, pts, COLS[i], 7)
    # encounter flashes
    for (te, i, j) in ENC:
        if te <= s < te + 0.35:
            u = (s - te) / 0.35
            m = (p[i] + p[j]) / 2; x, y = w2p(m, s)
            cr.set_source_rgba(1, 1, 1, 0.5 * (1 - u)); cr.set_line_width(4)
            cr.arc(x, y, 30 + 90 * u, 0, 2 * math.pi); cr.stroke()
    boost = 1 + 1.4 * math.exp(-((s - TK) / 0.25) ** 2)
    for i in range(3):
        x, y = w2p(p[i], s)
        glow_star(cr, x, y, COLS[i], boost=boost if i == EJ or True else 1)
        # ejected star indicator if offscreen
        if i == EJ and y < 40 and t < CHAOS_END:
            cr.set_source_rgba(*COLS[i], 0.95)
            xx = min(max(x, 80), W - 80)
            cr.move_to(xx, 330); cr.line_to(xx - 26, 372); cr.line_to(xx + 26, 372); cr.close_path(); cr.fill()
            dist = np.linalg.norm(p[i] - p[[j for j in range(3) if j != i]].mean(0))
            text(cr, 'GONE FOREVER', xx if 200 < xx < W - 200 else W / 2, 420, 40, COLS[i])
    # kick shockwave
    if TK - 0.05 <= s < TK + 1.2:
        u = (s - TK + 0.05) / 1.25
        m = p.mean(0); x, y = w2p(m, s)
        cr.set_source_rgba(1, 0.95, 0.85, 0.7 * (1 - u)); cr.set_line_width(10 * (1 - u) + 2)
        cr.arc(x, y, 40 + 520 * u, 0, 2 * math.pi); cr.stroke()
    return s, p


def n_enc(s):
    return sum(1 for te, _, _ in ENC if te <= s)


def ui_chaos(cr, t, s):
    a = fade(t, -1, 3.0, 0.3)
    text(cr, '3 STARS.', W / 2, 250, 108, CREAM, a, scale=pop(t, 0.0))
    text(cr, 'ZERO STABILITY.', W / 2, 370, 92, COLS[2], a, scale=pop(t, 0.5))
    a = fade(t, 3.0, 8.2, 0.3)
    text(cr, 'PICK YOUR COLOR', W / 2, 235, 96, CREAM, a, scale=pop(t, 3.0))
    text(cr, 'WHICH STAR GETS KICKED OUT?', W / 2, 320, 54, CREAM, a * 0.95)
    for i in range(3):
        x = W / 2 + (i - 1) * 300; y = 410
        aa = a * sstep(3.2 + 0.25 * i, 3.5 + 0.25 * i, t)
        if aa > 0:
            cr.set_source_rgba(*COLS[i], 0.22 * aa); cr.rectangle(x - 130, y - 48, 260, 76); cr.fill()
            cr.set_source_rgba(*COLS[i], aa); cr.set_line_width(4); cr.rectangle(x - 130, y - 48, 260, 76); cr.stroke()
            text(cr, NAMES[i], x, y + 8, 52, COLS[i], aa, scale=pop(t, 3.2 + 0.25 * i))
    a = fade(t, 8.6, 12.4, 0.3)
    text(cr, 'NO PATTERN.', W / 2, 260, 88, CREAM, a, scale=pop(t, 8.6))
    text(cr, 'NO FORMULA CAN PREDICT IT.', W / 2, 345, 52, COLS[1], a)
    a = fade(t, 12.6, 15.4, 0.25)
    text(cr, 'IS ICE ESCAPING?!', W / 2, 270, 88, COLS[1], a, scale=pop(t, 12.6))
    a = fade(t, 15.4, 17.0, 0.2)
    text(cr, 'NOPE. IT CAME BACK.', W / 2, 270, 80, CREAM, a, scale=pop(t, 15.4))
    a = fade(t, 17.0, 19.0, 0.2)
    text(cr, 'SOMEONE IS LEAVING…', W / 2, 270, 80, CREAM, a, scale=pop(t, 17.0))
    if a > 0:
        text(cr, 'SLOW MOTION', W / 2, 345, 40, CREAM, a * 0.7, weight=cairo.FONT_WEIGHT_NORMAL)
    a = fade(t, 19.0, CHAOS_END + 0.3, 0.2)
    text(cr, f'{NAMES[EJ]} EJECTED!', W / 2, 1520, 116, COLS[EJ], a, scale=pop(t, 19.0) * 1.08)
    text(cr, 'GOLD + ICE LOCK INTO A PAIR', W / 2, 1610, 46, CREAM, a * 0.9)
    # bottom counter
    a = fade(t, -1, 18.95, 0.3)
    if a > 0:
        cr.set_source_rgba(0, 0, 0, 0.45 * a); cr.rectangle(140, 1700, W - 280, 130); cr.fill()
        n = n_enc(s)
        text(cr, 'CLOSE ENCOUNTERS', W / 2 - 110, 1755, 34, CREAM, a * 0.75, weight=cairo.FONT_WEIGHT_NORMAL, outline=False)
        text(cr, f'{n}', W / 2 + 230, 1772, 64, COLS[0], a, outline=False, scale=1 + 0.18 * max(0, 1 - (s - max([te for te, _, _ in ENC if te <= s] or [-9])) / 0.25))
        text(cr, f'YEAR {int(s * 40):,}', W / 2 - 110, 1805, 30, CREAM, a * 0.6, weight=cairo.FONT_WEIGHT_NORMAL, outline=False)


def eight(cr, t):
    s = (t - EIGHT_START) * 1.25 + 0.6
    k = int(np.clip(np.searchsorted(ET, s), 1, len(ET) - 1))
    background(cr, t)
    sc = 430.0
    def P(q):
        return W / 2 + q[0] * sc, H * 0.5 - q[1] * sc
    # faint full path
    a0 = sstep(EIGHT_START + 1.0, EIGHT_START + 3.0, t)
    if a0 > 0:
        cr.set_source_rgba(1, 1, 1, 0.12 * a0); cr.set_line_width(3)
        kk = np.searchsorted(ET, 6.33)
        for j, q in enumerate(EY[:kk, 0:2]):
            (cr.move_to if j == 0 else cr.line_to)(*P(q))
        cr.stroke()
    k0 = np.searchsorted(ET, max(0, s - 2.0))
    for i in range(3):
        pts = [P(q) for q in EY[k0:k, 2 * i:2 * i + 2]]
        trail(cr, pts, COLS[i], 9)
    for i in range(3):
        x, y = P(EY[k, 2 * i:2 * i + 2]); glow_star(cr, x, y, COLS[i], r=19)
    a = fade(t, EIGHT_START + 0.2, T_END + 1, 0.4)
    text(cr, 'BUT ONE DANCE', W / 2, 330, 84, CREAM, a, scale=pop(t, EIGHT_START + 0.2))
    text(cr, 'NEVER BREAKS', W / 2, 430, 84, COLS[0], a, scale=pop(t, EIGHT_START + 0.5))
    a = fade(t, EIGHT_START + 1.8, T_END + 1, 0.4)
    text(cr, 'THE FIGURE-8 ORBIT', W / 2, 1490, 76, COLS[1], a, scale=pop(t, EIGHT_START + 1.8))
    text(cr, '3 equal stars chasing each other forever', W / 2, 1565, 40, CREAM, a * 0.85, weight=cairo.FONT_WEIGHT_NORMAL)
    text(cr, 'discovered 1993 · proven 2000', W / 2, 1625, 34, CREAM, a * 0.6, weight=cairo.FONT_WEIGHT_NORMAL, outline=False)
    return s


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    if t < CHAOS_END + 0.4:
        s, p = chaos(cr, t)
        ui_chaos(cr, t, s)
    if t > CHAOS_END - 0.4:
        # crossfade to the figure-8
        a = sstep(CHAOS_END - 0.4, EIGHT_START, t)
        if a > 0:
            s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c2 = cairo.Context(s2)
            eight(c2, t)
            cr.set_source_surface(s2); cr.paint_with_alpha(a)
    # fade in/out
    k = min(1, t / 0.15) if t < 0.15 else 1
    k = min(k, max(0, (T_END - t) / 1.0))
    if k < 1:
        cr.set_source_rgba(0, 0, 0, 1 - k); cr.paint()
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    return buf


def events():
    ev = {'T_END': T_END, 'enc': [], 'speed': [], 'kick': None, 'eight_start': EIGHT_START, 'ej': int(EJ)}
    prev = 0
    for f in range(int(T_END * FPS)):
        v = f / FPS
        if v < CHAOS_END:
            s = simt(v)
            for te, i, j in ENC:
                if prev <= te < s:
                    ev['enc'].append([v, i, j])
            if ev['kick'] is None and s >= TK:
                ev['kick'] = v
            k = int(np.clip(np.searchsorted(CT, s), 0, len(CT) - 1))
            vel = CY[k, 6:].reshape(3, 2)
            ev['speed'].append([float(np.linalg.norm(vel[i])) * rate(v) for i in range(3)])
            prev = s
        else:
            ev['speed'].append([0, 0, 0])
    ev['pass8'] = []
    # figure-8: crossing events (body passes through origin) in video time
    for f in range(int((T_END - EIGHT_START) * FPS)):
        v = EIGHT_START + f / FPS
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

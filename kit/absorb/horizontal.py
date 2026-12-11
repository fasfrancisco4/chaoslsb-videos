# Landscape extended colour battle: 6 teams x 60 balls, 100 s battle, bigger eats smaller, oversize (r>28) bursts into 6,
# live % bars, eliminations, lead changes, slow-motion finish.
# usage: python3 horizontal.py keys|render [outdir] [times...]  -> clip.mp4 + clip.wav
import numpy as np, cairo, subprocess, sys, math, wave, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from absorb_sim_h import simulate, shares, X0, X1, Y0, Y1, NT
W, H, FPS = 1280, 720, 30
OUT = sys.argv[2] if len(sys.argv) > 2 else '.'
SEED = 3
SIM = simulate(SEED, rmax=28, pieces=6, vs=0.4)
FR = SIM['frames']; EV = SIM['events']; SP = SIM['splits']
REC = 30
T0 = 3.0; TLIM = 100.0; SLOW0 = 97.5; SLOWK = 2.4
V_SLOW0 = T0 + SLOW0; V_END = V_SLOW0 + (TLIM - SLOW0) * SLOWK   # 106.5
TOTAL = 115.0; NF = int(TOTAL * FPS)
NAMES = ['RED', 'ORANGE', 'YELLOW', 'GREEN', 'BLUE', 'PURPLE']
COL = [(1.0, 0.36, 0.33), (1.0, 0.62, 0.22), (0.98, 0.88, 0.32), (0.36, 0.88, 0.55), (0.36, 0.64, 1.0), (0.80, 0.48, 0.98)]
FG = (0.95, 0.94, 0.97)
FONT = 'Fira Sans'

def simt(T):
    if T < T0: return 0.0
    if T < V_SLOW0: return T - T0
    if T < V_END: return SLOW0 + (T - V_SLOW0) / SLOWK
    return TLIM
def vt(s): return T0 + s if s < SLOW0 else V_SLOW0 + (s - SLOW0) * SLOWK
def fidx(s): return min(int(round(s * REC)), len(FR) - 1)
SH = np.array([shares(f) for f in FR]); SH /= SH.sum(1, keepdims=True)
FINAL = SH[fidx(TLIM)]; WIN = int(FINAL.argmax())
lead_raw = SH.argmax(1)
cur = lead_raw[0]; CHANGES = []
for f in range(len(lead_raw)):
    if lead_raw[f] != cur and (lead_raw[f:f + 30] == lead_raw[f]).all(): CHANGES.append((f / REC, int(lead_raw[f]))); cur = lead_raw[f]
STLEAD = np.zeros(len(FR), int); cur = lead_raw[0]; ci = 0
for f in range(len(FR)):
    while ci < len(CHANGES) and CHANGES[ci][0] <= f / REC: cur = CHANGES[ci][1]; ci += 1
    STLEAD[f] = cur
ELIM = {k: (np.argmax(SH[:, k] == 0) / REC) for k in range(NT) if (SH[:fidx(TLIM), k] == 0).any()}
LASTCH = CHANGES[-1][0] if CHANGES else 0
print('final', np.round(FINAL, 3), 'win', NAMES[WIN], 'changes', CHANGES, 'elim', ELIM)
MSGS = [(T0 + 1.0, T0 + 5.0, 'TOO BIG?  IT BURSTS!', FG)]
for k, te in ELIM.items(): MSGS.append((vt(te), vt(te) + 2.6, f'{NAMES[k]} IS OUT!', COL[k]))
for (tc, k) in CHANGES:
    if tc < SLOW0 - 1: MSGS.append((vt(tc), vt(tc) + 2.2, f'NEW LEADER: {NAMES[k]}', COL[k]))
MSGS.append((T0 + 62, T0 + 66, 'WHO LEADS WHEN THE CLOCK HITS 0?', FG))
MSGS.append((V_SLOW0, V_END, 'FINAL SECONDS · SLOW MOTION', (1, 0.8, 0.75)))
MSGS.sort()

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, 0.12, 0.08, 0.17); bg.add_color_stop_rgb(1, 0.05, 0.03, 0.08)
def rrect(x, y, w, h, rad):
    c.new_sub_path(); c.arc(x + w - rad, y + rad, rad, -math.pi / 2, 0); c.arc(x + w - rad, y + h - rad, rad, 0, math.pi / 2)
    c.arc(x + rad, y + h - rad, rad, math.pi / 2, math.pi); c.arc(x + rad, y + rad, rad, math.pi, 1.5 * math.pi); c.close_path()
def text(s, x, y, size, rgb, a=1, weight=1, anchor='c', outline=False):
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y)
    if outline:
        c.text_path(s); c.set_source_rgba(0, 0, 0, 0.5 * a); c.set_line_width(7); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*rgb, a); c.fill()
    else:
        c.set_source_rgba(*rgb, a); c.show_text(s)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def crown(px, py, s):
    c.set_source_rgb(1.0, 0.82, 0.28)
    c.move_to(px, py); c.line_to(px + 40 * s, py); c.line_to(px + 43 * s, py - 24 * s); c.line_to(px + 31 * s, py - 11 * s)
    c.line_to(px + 20 * s, py - 28 * s); c.line_to(px + 9 * s, py - 11 * s); c.line_to(px - 3 * s, py - 24 * s); c.close_path(); c.fill()
grid = [(x, y) for x in range(X0 + 26, X1, 52) for y in range(Y0 + 26, Y1, 52)]
AW, AH = X1 - X0, Y1 - Y0

def draw(f):
    T = f / FPS; s = simt(T); x, y, r, col, al, last = FR[fidx(s)]
    c.set_source(bg); c.paint()
    rrect(X0 - 8, Y0 - 8, AW + 16, AH + 16, 24); c.set_source_rgb(0.16, 0.11, 0.22); c.fill_preserve()
    c.set_source_rgba(0.85, 0.7, 1.0, 0.35); c.set_line_width(4); c.stroke()
    c.set_source_rgba(0.9, 0.8, 1.0, 0.06)
    for gx, gy in grid: c.arc(gx, gy, 2.5, 0, 6.283); c.new_sub_path()
    c.fill()
    ended = T >= V_END
    for (ts, sx, sy, sr, sc) in SP:
        if ts > s: break
        u = (s - ts) / 0.45
        if 0 <= u < 1:
            c.arc(sx, sy, sr * (0.6 + 1.0 * ease(u)), 0, 6.283); c.set_source_rgba(*COL[sc], 0.7 * (1 - u)); c.set_line_width(6 * (1 - u) + 3); c.stroke()
    idx = np.where(al)[0]; idx = idx[np.argsort(r[idx])]
    dimk = ease((T - V_END - 0.4) / 0.6) if ended else 0
    for i in idx:
        cc = COL[col[i]]; ri = float(r[i]); xi = float(x[i]); yi = float(y[i])
        dim = 1 - 0.65 * dimk if col[i] != WIN else 1
        k = [v * dim + 0.1 * (1 - dim) for v in cc]
        if ri > 9:
            g = cairo.RadialGradient(xi - ri * 0.35, yi - ri * 0.4, ri * 0.1, xi, yi, ri)
            g.add_color_stop_rgb(0, min(1, k[0] * 1.15 + 0.08), min(1, k[1] * 1.15 + 0.08), min(1, k[2] * 1.15 + 0.08)); g.add_color_stop_rgb(1, k[0] * 0.75, k[1] * 0.75, k[2] * 0.75)
            c.set_source(g)
        else: c.set_source_rgb(*k)
        c.arc(xi, yi, ri, 0, 6.283); c.fill()
        age = s - last[i]
        if 0 <= age < 0.3 and not ended and T >= T0:
            c.arc(xi, yi, ri + 3 + 5 * age / 0.3, 0, 6.283); c.set_source_rgba(1, 1, 1, 0.45 * (1 - age / 0.3)); c.set_line_width(3); c.stroke()
        if ended and col[i] == WIN:
            c.arc(xi, yi, ri + 3, 0, 6.283); c.set_source_rgba(1, 0.96, 0.85, 0.5 * ease((T - V_END - 0.3) / 0.4)); c.set_line_width(3); c.stroke()
    # intro labels
    if T < T0 + 0.4:
        a = ease(T / 0.3) * ease((T0 + 0.4 - T) / 0.4)
        for k in range(NT):
            cx = X0 + AW / 6 * (2 * (k % 3) + 1); cy = Y0 + AH / 4 * (2 * (k // 3) + 1)
            c.set_source_rgba(0.05, 0.03, 0.08, 0.75 * a); rrect(cx - 80, cy - 26, 160, 50, 16); c.fill()
            text(NAMES[k], cx, cy + 11, 30, COL[k], a)
    # header
    msg = None
    for m in MSGS:
        if m[0] <= T < m[1]: msg = m
    if T < T0:
        text('PICK YOUR COLOR', (X0 + X1) / 2, 64, 46, FG, ease(T / 0.3))
    elif ended:
        a = ease((T - V_END - 0.3) / 0.35); sc = 1 + 0.25 * (1 - ease((T - V_END - 0.3) / 0.25))
        c.save(); c.translate((X0 + X1) / 2, 64); c.scale(sc, sc); text(f'{NAMES[WIN]} WINS!', 0, 0, 54, COL[WIN], a, 1, 'c', True); c.restore()
    elif msg:
        a = ease((T - msg[0]) / 0.2) * ease((msg[1] - T) / 0.25); sc = 1 + 0.2 * (1 - ease((T - msg[0]) / 0.2))
        c.save(); c.translate((X0 + X1) / 2, 64); c.scale(sc, sc); text(msg[2], 0, 0, 42, msg[3], a, 1, 'c', True); c.restore()
    else:
        text('BIGGER EATS SMALLER', (X0 + X1) / 2, 56, 40, FG, 1)
        text('6 colors · 100 seconds · most area wins', (X0 + X1) / 2, 84, 22, (0.85, 0.8, 0.92), 1, 0)
    # right panel
    px0 = 904
    rem = max(0.0, TLIM - s)
    urgent = rem < 10 and not ended and T >= T0
    rrect(px0, 14, 362, 72, 36); c.set_source_rgb(*((0.75, 0.22, 0.28) if urgent else (0.10, 0.07, 0.14))); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(3); c.stroke()
    ts_ = f'{rem:0.1f} s' if rem < 10 else f'{int(math.ceil(rem - 1e-9))} s'
    text('TIME', px0 + 30, 58, 22, FG, 0.7, 1, 'l'); text(ts_, px0 + 330, 64, 40, FG, 1, 1, 'r')
    sh = SH[fidx(s)] if not ended else FINAL
    ld = STLEAD[fidx(s)] if not ended else WIN
    nch = sum(1 for (tc, k) in CHANGES if tc <= s)
    for k in range(NT):
        yy = 108 + k * 92
        out = sh[k] == 0 and T > T0
        if k == ld and T >= T0:
            rrect(px0, yy - 6, 362, 84, 16); c.set_source_rgba(*COL[k], 0.18); c.fill()
        c.arc(px0 + 26, yy + 22, 11, 0, 6.283); c.set_source_rgba(*COL[k], 0.35 if out else 1); c.fill()
        text(NAMES[k], px0 + 46, yy + 31, 26, COL[k], 0.4 if out else 1, 1, 'l')
        if k == ld and T >= T0: crown(px0 + 200, yy + 30, 0.7)
        text('OUT' if out else f'{sh[k] * 100:0.0f}%', px0 + 346, yy + 32, 30, FG, 0.45 if out else 1, 1, 'r')
        rrect(px0 + 16, yy + 46, 330, 18, 9); c.set_source_rgba(1, 1, 1, 0.08); c.fill()
        if sh[k] > 0:
            rrect(px0 + 16, yy + 46, max(18, 330 * sh[k]), 18, 9); c.set_source_rgb(*COL[k]); c.fill()
    text(f'LEAD CHANGES: {nch}', px0 + 181, 668 + 22, 22, FG, 0.65, 1)
    if ended:
        a = ease((T - V_END - 0.5) / 0.4)
        rrect(140, 330, 630, 120, 30); c.set_source_rgba(0.05, 0.03, 0.08, 0.8 * a); c.fill()
        text(f'{FINAL[WIN] * 100:0.0f}% of the arena', 455, 380, 36, COL[WIN], a)
        text(f'took the lead {TLIM - LASTCH:0.1f} s before the buzzer', 455, 422, 26, FG, a * 0.85, 0)
    k_ = min(ease(T / 0.5), ease((TOTAL - T) / 1.0))
    if k_ < 1: c.set_source_rgba(0, 0, 0, 1 - k_); c.paint()

# ---------- sound: kalimba tines in E aeolian, soft puffs for bursts, drone + pulse, ticks, gong ----------
def audio(path):
    SR = 48000; n = int(TOTAL * SR); L_ = np.zeros(n); R_ = np.zeros(n); t = np.arange(n) / SR
    rng = np.random.default_rng(9)
    def add(sig, t0, pan=0.0):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if 0 <= i < n and j > i:
            L_[i:j] += sig[:j - i] * math.sqrt((1 - pan) / 2) * 1.414; R_[i:j] += sig[:j - i] * math.sqrt((1 + pan) / 2) * 1.414
    aeol = [0, 2, 3, 5, 7, 8, 10]
    def note(d, base=329.63): return base * 2 ** ((aeol[d % 7] + 12 * (d // 7)) / 12)
    def tine(f0, dur=0.45, amp=0.1):
        tt = np.arange(int(dur * SR)) / SR
        return amp * (np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 8) + 0.3 * np.sin(2 * np.pi * 5.4 * f0 * tt) * np.exp(-tt * 40)) * np.minimum(1, tt * 2000)
    per = {}
    for (te, ex, ey, er, ecol, acol, ar) in EV:
        if te > TLIM: break
        tv = vt(te); fb = int(tv * FPS); per[fb] = per.get(fb, 0) + 1
        if per[fb] > 3: continue
        d = [0, 2, 4, 1, 3, 5][acol] + (7 if er < 9 else 0)
        pan = float(np.clip((ex - (X0 + X1) / 2) / 450, -0.8, 0.8))
        add(tine(note(d), 0.45, 0.06 + 0.06 * min(1, er / 20)), tv, pan)
    lp = np.ones(40) / 40
    for (ts, sx, sy, sr, sc) in SP:
        if ts > TLIM: break
        tv = vt(ts); fb = int(tv * FPS) // 3
        if per.get(('b', fb)): continue
        per[('b', fb)] = 1
        Lb = int(0.35 * SR); nz = np.convolve(rng.normal(0, 1, Lb), lp, 'same'); tt = np.arange(Lb) / SR
        pan = float(np.clip((sx - (X0 + X1) / 2) / 450, -0.8, 0.8))
        add((0.5 * nz + 0.4 * np.sin(2 * np.pi * (90 + 60 * np.exp(-tt * 20)) * tt)) * np.exp(-tt * 12) * np.minimum(1, tt * 400) * 0.35, tv, pan)
    for k, te in ELIM.items():
        tv = vt(te); tt = np.arange(int(0.9 * SR)) / SR
        for j, fq in enumerate([196.0, 146.83]):
            add(0.18 * (np.sin(2 * np.pi * fq * tt) + 0.3 * np.sin(4 * np.pi * fq * tt)) * np.exp(-tt * 4) * np.minimum(1, tt * 200), tv + 0.22 * j)
    for (tc, k) in CHANGES:
        if tc < SLOW0 - 1: add(tine(note(7 + [0, 2, 4, 1, 3, 5][k]), 0.8, 0.12), vt(tc)); add(tine(note(11 + [0, 2, 4, 1, 3, 5][k]), 0.8, 0.09), vt(tc) + 0.1)
    # drone + pulse bed
    vt_arr = np.where(t < V_SLOW0, 1.0, np.where(t < V_END, 1 / SLOWK, 0.0))
    ph = 2 * np.pi * np.cumsum(82.41 * np.where(t < V_SLOW0, 1, np.where(t < V_END, 0.94, 1))) / SR
    drone = (np.sin(ph) + 0.5 * np.sin(1.5 * ph) + 0.25 * np.sin(2 * ph)) * 0.035
    drone *= np.minimum(1, t / 1.0) * np.where(t < V_END, 1, np.clip(1 - (t - V_END) / 0.5, 0, 1))
    beat = 60 / 96; pulse = np.zeros(n); tb = T0
    while tb < V_END:
        tt = np.arange(int(0.3 * SR)) / SR; i = int(tb * SR)
        sig = 0.09 * np.sin(2 * np.pi * 55 * tt * (1 + 0.5 * np.exp(-tt * 30))) * np.exp(-tt * 9) * np.minimum(1, tt * 300)
        pulse[i:i + len(sig)] += sig[:max(0, n - i)]
        tb += beat * (SLOWK if tb >= V_SLOW0 else 1)
    L_ += drone + pulse; R_ += drone + pulse
    for sv in np.arange(TLIM - 10, TLIM, 0.5):
        tt = np.arange(int(0.05 * SR)) / SR
        add((0.16 if sv % 1 == 0 else 0.09) * np.sin(2 * np.pi * (1600 if sv % 1 == 0 else 1200) * tt) * np.exp(-tt * 110), vt(sv))
    tt = np.arange(int(0.6 * SR)) / SR; add(0.3 * np.sin(2 * np.pi * (60 + 60 * np.exp(-tt * 14)) * tt) * np.exp(-tt * 6), T0)
    tt = np.arange(int(5 * SR)) / SR
    add(0.35 * np.sin(2 * np.pi * (55 + 30 * np.exp(-tt * 8)) * tt) * np.exp(-tt * 1.6), V_END)
    for j, d in enumerate([0, 2, 4, 7, 9, 11, 14]):
        add(tine(note(d), 1.8, 0.14), V_END + 0.3 + 0.09 * j, -0.6 + 0.2 * j)
    for d in [0, 2, 4, 7]:
        add(0.05 * np.sin(2 * np.pi * note(d, 164.81) * tt) * np.minimum(1, tt * 20) * np.exp(-tt * 0.7), V_END + 0.8)
    st = np.stack([L_, R_], 1)
    rms = np.sqrt((st ** 2).mean()); st *= 10 ** (-17.5 / 20) / rms
    st = 0.89 * np.tanh(st / 0.89)
    fade = np.minimum(np.clip(t / 0.5, 0, 1), np.clip((TOTAL - t) / 1.0, 0, 1)); st *= fade[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    if sys.argv[1] == 'keys':
        for ts in sys.argv[3:]:
            draw(int(float(ts) * FPS)); surf.write_to_png(f'{OUT}/key_{ts}.png')
        sys.exit()
    audio(f'{OUT}/clip.wav')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', f'{OUT}/clip.mp4'], stdin=subprocess.PIPE)
    for f in range(NF):
        draw(f); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()

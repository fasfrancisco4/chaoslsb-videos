# Landscape extended flip race: 6 double pendulums at 169 deg, 0.01 deg apart, most flips in 102 s wins.
# usage: python3 horizontal.py keys|render  [outdir]   (writes clip.mp4 + clip.wav into outdir)
import numpy as np, cairo, subprocess, sys, math, wave, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim import simulate
W, H, FPS = 1280, 720, 30
N = 6; BASE, STEP = 169, 0.01
T0 = 3.0                       # race start (pendulums held before)
TOTAL = 115.0
NF = int(TOTAL * FPS)
OUT = sys.argv[2] if len(sys.argv) > 2 else '.'

th_run = simulate(N, BASE, STEP, 104, FPS, 1.0, sub=12)
k1 = np.floor((th_run[:, 0] + np.pi) / (2 * np.pi)); k2 = np.floor((th_run[:, 1] + np.pi) / (2 * np.pi))
inc_run = np.vstack([np.zeros((1, N)), np.abs(np.diff(k1, axis=0)) + np.abs(np.diff(k2, axis=0))])
# choose race length with a unique winner and a tight finish
best = None
for R in [102, 100, 99, 101, 98, 97, 103]:
    fin = inc_run[:R * FPS + 1].sum(0); srt = np.sort(fin)
    if srt[-1] > srt[-2]:
        best = R; break
RACE = best
TEND_RACE = T0 + RACE
pad = int(T0 * FPS)
th = np.concatenate([np.repeat(th_run[:1], pad, 0), th_run], 0)[:NF]
inc = np.concatenate([np.zeros((pad, N)), inc_run], 0)[:NF]
if len(th) < NF:
    th = np.concatenate([th, np.repeat(th[-1:], NF - len(th), 0)]); inc = np.concatenate([inc, np.zeros((NF - len(inc), N))])
inc[int(TEND_RACE * FPS) + 1:] = 0
flips = inc.cumsum(0)
fin = flips[-1]; WIN = int(np.argmax(fin)); MARGIN = int(fin[WIN] - np.sort(fin)[-2])
lead = [-1] * NF
for f in range(NF):
    m = flips[f].max()
    if m > 0 and (flips[f] == m).sum() == 1: lead[f] = int(np.argmax(flips[f]))
lchg = np.zeros(NF, int); prev = -1; cnt = 0; lchg_t = []
for f in range(NF):
    if lead[f] != -1 and lead[f] != prev:
        if prev != -1: cnt += 1; lchg_t.append(f / FPS)
        prev = lead[f]
    lchg[f] = cnt
print('RACE', RACE, 'final', fin, 'winner', WIN, 'margin', MARGIN, 'lead changes', cnt)

BG0 = (0.075, 0.085, 0.135); BG1 = (0.035, 0.04, 0.07)
PANEL = (0.12, 0.135, 0.20); FG = (0.92, 0.93, 0.96); ARM = (0.86, 0.88, 0.93)
COLS = [(1.0, 0.45, 0.40), (0.36, 0.70, 1.0), (0.66, 0.90, 0.32), (1.0, 0.47, 0.80), (1.0, 0.73, 0.26), (0.67, 0.52, 1.0)]
NAMES = ['CORAL', 'SKY', 'LIME', 'PINK', 'AMBER', 'VIOLET']
HALF = 135; L = 58
CELLS = [(30 + HALF + c * 288, 122 + HALF + r * 290) for r in range(2) for c in range(3)]
FONT = 'Fira Sans'
x1 = np.zeros((NF, N)); y1 = np.zeros((NF, N)); x2 = np.zeros((NF, N)); y2 = np.zeros((NF, N))
for i, (cx, cy) in enumerate(CELLS):
    x1[:, i] = cx + L * np.sin(th[:, 0, i]); y1[:, i] = cy + L * np.cos(th[:, 0, i])
    x2[:, i] = x1[:, i] + L * np.sin(th[:, 1, i]); y2[:, i] = y1[:, i] + L * np.cos(th[:, 1, i])

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def text(c, s, x, y, size, col, alpha=1, weight=cairo.FONT_WEIGHT_BOLD, anchor='c'):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size)
    e = c.text_extents(s)
    px = x - e.width / 2 - e.x_bearing if anchor == 'c' else (x - e.x_bearing if anchor == 'l' else x - e.width - e.x_bearing)
    c.move_to(px, y); c.set_source_rgba(*col, alpha); c.show_text(s)

def ease(a): a = min(1, max(0, a)); return a * a * (3 - 2 * a)
def win(t, a, b, fade=0.25): return ease((t - a) / fade) * ease((b - t) / fade)

def crown(c, px, py, s, a=1):
    c.set_source_rgba(1.0, 0.80, 0.25, a)
    c.move_to(px, py); c.line_to(px + 40 * s, py); c.line_to(px + 43 * s, py - 24 * s); c.line_to(px + 31 * s, py - 11 * s)
    c.line_to(px + 20 * s, py - 28 * s); c.line_to(px + 9 * s, py - 11 * s); c.line_to(px - 3 * s, py - 24 * s); c.close_path(); c.fill()

rng = np.random.default_rng(21)
conf = [(rng.uniform(-1, 1) * 420, rng.uniform(-1.5, -0.5) * 600, rng.uniform(0, 6.28), rng.uniform(-8, 8), int(rng.integers(0, 3))) for _ in range(110)]
# header messages (start, end, line1, line2)
MSGS = [(0.0, T0, 'PICK YOUR COLOR', None),
        (T0, 9.0, 'SAME START…', '6 double pendulums, only 0.01° apart'),
        (9.0, 16.0, f'MOST FLIPS IN {RACE} SECONDS WINS', '1 flip = an arm swings over the top'),
        (T0 + 32, T0 + 37, 'THE LEAD KEEPS CHANGING…', None),
        (T0 + RACE / 2 - 0.5, T0 + RACE / 2 + 4, 'HALFWAY!', None),
        (T0 + 72, T0 + 77, 'STILL ANYONE’S RACE', None),
        (TEND_RACE - 10, TEND_RACE, 'FINAL 10 SECONDS', None)]

grad = cairo.LinearGradient(0, 0, 0, H); grad.add_color_stop_rgb(0, *BG0); grad.add_color_stop_rgb(1, *BG1)
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)

def draw(f):
    t = f / FPS
    c.set_source(grad); c.paint()
    end = t >= TEND_RACE; endk = ease((t - TEND_RACE) / 0.6)
    # header
    shown = False
    if end:
        text(c, f'{NAMES[WIN]} WINS!', 450, 66, 56, COLS[WIN], endk); shown = True
    else:
        for (a0, a1, l1, l2) in MSGS:
            a = win(t, a0, a1)
            if a > 0:
                shown = True
                if l2: text(c, l1, 450, 52, 40, FG, a); text(c, l2, 450, 84, 22, FG, 0.7 * a, cairo.FONT_WEIGHT_NORMAL)
                else: text(c, l1, 450, 70, 46, FG, a)
        if not shown:
            text(c, 'FLIP RACE', 450, 70, 46, FG, 0.9)
    # timer bar
    prog = min(1, max(0, (t - T0) / RACE))
    c.set_source_rgba(*FG, 0.12); rrect(c, 30, 100, 850, 8, 4); c.fill()
    c.set_source_rgba(*FG, 0.75); rrect(c, 30, 100, max(8, 850 * prog), 8, 4); c.fill()
    # panels
    for i, (cx, cy) in enumerate(CELLS):
        col = COLS[i]
        dim = 1 - 0.6 * endk if (end and i != WIN) else 1
        recent = 0
        for back in range(0, 8):
            if f - back >= 0 and inc[f - back, i] > 0: recent = max(recent, 1 - back / 8)
        c.set_source_rgb(*PANEL); rrect(c, cx - HALF, cy - HALF, 2 * HALF, 2 * HALF, 22); c.fill()
        wk = endk if (end and i == WIN) else 0
        c.set_line_width(3 + 5 * recent + 6 * wk)
        c.set_source_rgba(*col, (0.35 + 0.65 * max(recent, wk)) * dim); rrect(c, cx - HALF, cy - HALF, 2 * HALF, 2 * HALF, 22); c.stroke()
        n = 40
        for j in range(max(1, f - n), f + 1):
            al = 1 - (f - j) / n
            c.set_source_rgba(*col, 0.6 * al * dim); c.set_line_width(1.5 + 4.5 * al)
            c.move_to(x2[j - 1, i], y2[j - 1, i]); c.line_to(x2[j, i], y2[j, i]); c.stroke()
        c.set_source_rgba(*ARM, 0.9 * dim); c.set_line_width(5)
        c.move_to(cx, cy); c.line_to(x1[f, i], y1[f, i]); c.line_to(x2[f, i], y2[f, i]); c.stroke()
        c.set_source_rgba(*ARM, dim); c.arc(cx, cy, 6, 0, 6.2832); c.fill()
        c.set_source_rgba(*col, dim); c.arc(x1[f, i], y1[f, i], 9, 0, 6.2832); c.fill()
        c.arc(x2[f, i], y2[f, i], 14, 0, 6.2832); c.fill()
        c.set_source_rgba(1, 1, 1, 0.45 * dim); c.arc(x2[f, i] - 4, y2[f, i] - 4, 4, 0, 6.2832); c.fill()
        text(c, NAMES[i], cx - HALF + 16, cy - HALF + 32, 22, col, dim, anchor='l')
        sc = 1 + 0.3 * recent
        c.save(); c.translate(cx + HALF - 16, cy - HALF + 40); c.scale(sc, sc)
        text(c, str(int(flips[f, i])), 0, 0, 36, FG, dim, anchor='r'); c.restore()
        if (lead[f] == i and not end and t > T0) or (end and i == WIN):
            crown(c, cx - HALF + 16, cy + HALF - 16, 0.9)
            text(c, 'WINNER' if end else 'LEADING', cx - HALF + 62, cy + HALF - 18, 20, FG, 0.8, anchor='l')
    # right scoreboard
    rx = 910
    text(c, 'FLIPS', 1080, 50, 30, FG, 0.75)
    text(c, f'LEAD CHANGES: {lchg[f]}', 1080, 84, 22, FG, 0.6, cairo.FONT_WEIGHT_NORMAL)
    tot = max(1, flips[f].max())
    ranks = np.argsort(-flips[f], kind='stable')
    for i in range(N):
        y = 128 + i * 66
        col = COLS[i]; dim = 1 - 0.6 * endk if (end and i != WIN) else 1
        text(c, NAMES[i], rx, y + 18, 20, col, dim, anchor='l')
        bw = 270 * flips[f, i] / tot
        c.set_source_rgba(*FG, 0.08); rrect(c, rx, y + 26, 270, 24, 12); c.fill()
        c.set_source_rgba(*col, dim); rrect(c, rx, y + 26, max(24, bw), 24, 12); c.fill()
        text(c, str(int(flips[f, i])), rx + 330, y + 46, 26, FG, dim, anchor='r')
    # countdown / result box
    by = 540
    c.set_source_rgba(*PANEL, 1); rrect(c, rx, by, 340, 140, 22); c.fill()
    if end:
        text(c, f'{int(fin[WIN])} FLIPS', 1080, by + 62, 40, COLS[WIN], endk)
        text(c, f'won by {MARGIN}', 1080, by + 104, 26, FG, 0.8 * endk, cairo.FONT_WEIGHT_NORMAL)
    elif t < T0:
        text(c, 'GET READY', 1080, by + 60, 30, FG, 0.8)
        text(c, str(int(math.ceil(T0 - t))), 1080, by + 116, 44, FG, 1)
    else:
        rem = TEND_RACE - t
        urgent = rem <= 10
        text(c, 'TIME LEFT', 1080, by + 40, 22, FG, 0.6)
        if urgent:
            pulse = 1 + 0.2 * (1 - (rem % 1))
            c.save(); c.translate(1080, by + 112); c.scale(pulse, pulse)
            text(c, str(max(1, int(math.ceil(rem)))), 0, 0, 60, (1.0, 0.45, 0.4), 1); c.restore()
        else:
            text(c, f'{rem:.0f} s', 1080, by + 108, 54, FG, 1)
    if end:
        tt = t - TEND_RACE; cx, cy = CELLS[WIN]
        for (vx, vy, ph, sp, shape) in conf:
            px = cx + vx * tt * 0.6; py = cy + vy * tt + 600 * tt * tt
            if 0 < px < W and 0 < py < H:
                c.save(); c.translate(px, py); c.rotate(ph + sp * tt)
                c.set_source_rgba(*([COLS[WIN], (1, 0.8, 0.25), FG][shape]), 0.9)
                c.rectangle(-6, -3.5, 12, 7); c.fill(); c.restore()
    k = min(ease(t / 0.5), ease((TOTAL - t) / 1.0))
    if k < 1: c.set_source_rgba(0, 0, 0, 1 - k); c.paint()

# ---------------- sound: marimba in D lydian, panned by column, soft pad, wood-block countdown ----------
def audio(path):
    SR = 48000; n = int(TOTAL * SR); L_ = np.zeros(n); R_ = np.zeros(n); t = np.arange(n) / SR
    def add(sig, t0, pan=0.0):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if 0 <= i < n:
            L_[i:j] += sig[:j - i] * math.sqrt((1 - pan) / 2) * 1.414; R_[i:j] += sig[:j - i] * math.sqrt((1 + pan) / 2) * 1.414
    lyd = [0, 2, 4, 6, 7, 9, 11]
    def note(deg, base=293.66): return base * 2 ** ((lyd[deg % 7] + 12 * (deg // 7)) / 12)
    def marimba(f0, dur=0.7, amp=0.16):
        tt = np.arange(int(dur * SR)) / SR
        return amp * (np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 6) + 0.35 * np.sin(2 * np.pi * 3.93 * f0 * tt) * np.exp(-tt * 28)
                      + 0.15 * np.sin(2 * np.pi * 9.2 * f0 * tt) * np.exp(-tt * 60)) * np.minimum(1, tt * 800)
    degs = [[0, 2, 4, 7], [1, 3, 5, 8], [2, 4, 6, 9], [4, 6, 8, 11], [3, 5, 7, 10], [5, 7, 9, 12]]
    cnt = [0] * N; per = {}
    for f in range(NF):
        for i in range(N):
            if inc[f, i] > 0:
                per[f] = per.get(f, 0) + 1
                if per[f] > 3: continue
                d = degs[i][cnt[i] % 4]; cnt[i] += 1
                add(marimba(note(d)), f / FPS + rng.uniform(0, 0.008), pan=[-0.6, 0, 0.6][i % 3])
    # pad: slowly changing lydian chords
    chords = [[0, 4, 7, 11], [1, 4, 8, 11], [-2, 2, 5, 9], [0, 4, 6, 11]]
    pad = np.zeros(n)
    for k in range(int(TOTAL / 8) + 1):
        s0 = int(k * 8 * SR); e0 = min(n, int((k + 1) * 8 * SR) + SR)
        if s0 >= n: break
        tt = np.arange(e0 - s0) / SR; env = np.minimum(1, tt / 1.5) * np.minimum(1, (len(tt) / SR - tt) / 1.5)
        for d in chords[k % 4]:
            fq = note(d, 146.83)
            pad[s0:e0] += 0.022 * env * (np.sin(2 * np.pi * fq * tt) + 0.3 * np.sin(2 * np.pi * 2.003 * fq * tt))
    padenv = np.clip(t / 1.0, 0, 1) * np.where(t < TEND_RACE, 1, 0.6)
    L_ += pad * padenv; R_ += pad * padenv
    # start: soft rising swell + chime at race start
    tt = np.arange(int(0.9 * SR)) / SR
    add(0.25 * np.sin(2 * np.pi * note(7) * tt) * np.exp(-tt * 4), T0)
    # wood blocks during last 10 s
    for k in range(10):
        tt = np.arange(int(0.08 * SR)) / SR
        add(0.3 * np.sin(2 * np.pi * (1100 if k < 9 else 1400) * tt) * np.exp(-tt * 70), TEND_RACE - 10 + k)
    # end: low gong + lydian arpeggio
    tt = np.arange(int(4 * SR)) / SR
    add(0.35 * np.sin(2 * np.pi * 73.4 * tt) * np.exp(-tt * 1.5) * np.minimum(1, tt * 200), TEND_RACE)
    for j, d in enumerate([0, 2, 4, 6, 7, 9, 11, 14]):
        add(marimba(note(d), 1.6, 0.2), TEND_RACE + 0.3 + j * 0.1, pan=-0.5 + j / 7)
    for d in [0, 4, 6, 11]:
        add(0.06 * np.sin(2 * np.pi * note(d) * tt) * np.exp(-tt * 0.7) * np.minimum(1, tt * 20), TEND_RACE + 1.1)
    st = np.stack([L_, R_], 1)
    rms = np.sqrt((st ** 2).mean()); st *= 10 ** (-17.5 / 20) / rms
    st = 0.89 * np.tanh(st / 0.89)
    fade = np.minimum(np.clip(t / 0.5, 0, 1), np.clip((TOTAL - t) / 1.0, 0, 1)); st *= fade[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    if sys.argv[1] == 'keys':
        for s in [1, 6, 40, 108, 110]:
            draw(int(s * FPS)); surf.write_to_png(f'{OUT}/key_{s}.png')
        sys.exit()
    audio(f'{OUT}/clip.wav')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', f'{OUT}/clip.mp4'], stdin=subprocess.PIPE)
    for f in range(NF):
        draw(f); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()

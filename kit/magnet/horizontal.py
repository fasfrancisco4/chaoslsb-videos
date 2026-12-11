"""Magnetic pendulum -> fractal, landscape extended (1280x720).
Act 1 one pendulum, act 2 six pendulums 0.001 apart, act 3 3-magnet basin map revealed by settling time,
act 4 the same with 4 magnets.  Needs data from:  python sim_h.py DATA_DIR
usage: horizontal.py DATA_DIR frames OUTDIR t... | DATA_DIR video OUT.mp4 | DATA_DIR audio OUT.wav"""
import numpy as np, cairo, subprocess, sys, math, wave
from PIL import Image
import sim_h

D = sys.argv[1]
W, H, FPS = 1280, 720, 30
A = np.load(f'{D}/acts.npz'); MP3 = np.load(f'{D}/map3.npz'); MP4 = np.load(f'{D}/map4.npz')
DT = float(A['dt']); T1 = A['t1'][:, :, 0]; T2 = A['t2']
M1, S1 = int(A['m1']), float(A['s1']); M2, S2 = A['m2'], A['s2']
COLS = [(1.0, 0.45, 0.42), (0.25, 0.85, 0.80), (1.0, 0.80, 0.30), (0.68, 0.52, 1.0)]
NAMES = ["CORAL", "TEAL", "GOLD", "VIOLET"]
BGC = np.array([0.045, 0.055, 0.10])
CREAM = (1, 0.96, 0.88)
SA = 190.0  # px per unit in acts 1-2
SM = H / (2 * float(MP3['yr']))  # px per unit in map acts
# timeline
A1_REL = 2.5; A1_SET = A1_REL + S1; A1_END = 22.0
A2_START = 22.0; A2_REL = 25.0; A2_SIM = 16.0; A2_END = A2_REL + A2_SIM + 4.5   # 45.5
A3_START = A2_END; A3_REV0 = A3_START + 3.5; A3_REV1 = A3_REV0 + 18.0; A3_END = A3_REV1 + 7.5   # 74.5
A4_START = A3_END; A4_REV0 = A4_START + 3.5; A4_REV1 = A4_REV0 + 18.0; TEND = A4_REV1 + 10.5
NF = int(round(TEND * FPS))


def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
BGP = cairo.RadialGradient(W / 2, H / 2, 100, W / 2, H / 2, 800)
BGP.add_color_stop_rgb(0, 0.07, 0.08, 0.14); BGP.add_color_stop_rgb(1, 0.025, 0.03, 0.06)


def text(s, x, y, size, rgba, weight=1, anchor='c'):
    c.select_font_face("Fira Sans", 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > W - 100: size *= (W - 100) / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.6 * rgba[3]); c.set_line_width(7); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()


def popup(T, t0, t1, msg, y, size, col, weight=1):
    if T < t0 or T > t1: return
    a = ease((T - t0) / 0.25) * ease((t1 - T) / 0.3); sc = 1 + 0.2 * (1 - ease((T - t0) / 0.2))
    text(msg, W / 2, y, int(size * sc), (*col, a), weight)


def scr(x, y, s=SA): return W / 2 + x * s, H / 2 - y * s


def magnets(M, s, alpha=1.0, glow=None):
    for i, (mx, my) in enumerate(M):
        X, Y = scr(mx, my, s); col = COLS[i]
        g = cairo.RadialGradient(X, Y, 4, X, Y, 60)
        ga = 0.35 + (0.4 * glow[i] if glow is not None else 0)
        g.add_color_stop_rgba(0, *col, ga * alpha); g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g); c.arc(X, Y, 60, 0, 6.283); c.fill()
        c.arc(X, Y, 17, 0, 6.283); c.set_source_rgba(*(col if s == SA else (0.05, 0.05, 0.08)), alpha); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.8 * alpha); c.set_line_width(3); c.stroke()


def trail(tr, i_now, secs, col, alpha=1.0, width=3.5):
    n = int(secs / DT); i0 = max(0, i_now - n); step = 4
    pts = tr[i0:i_now + 1:step]
    if len(pts) < 2: return
    nseg = 10; L = len(pts)
    for s_ in range(nseg):
        a0 = s_ * (L - 1) // nseg; a1 = (s_ + 1) * (L - 1) // nseg
        if a1 <= a0: continue
        X, Y = scr(*pts[a0])
        c.move_to(X, Y)
        for p in pts[a0 + 1:a1 + 1]: c.line_to(*scr(*p))
        c.set_source_rgba(*col, alpha * (0.1 + 0.9 * (s_ + 1) / nseg)); c.set_line_width(width); c.set_line_join(1); c.stroke()


def bob(x, y, col, r=13, alpha=1.0):
    X, Y = scr(x, y)
    c.move_to(W / 2, H / 2); c.line_to(X, Y); c.set_source_rgba(1, 1, 1, 0.12 * alpha); c.set_line_width(2); c.stroke()
    g = cairo.RadialGradient(X, Y, 2, X, Y, r * 2.6); g.add_color_stop_rgba(0, *col, 0.45 * alpha); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(X, Y, r * 2.6, 0, 6.283); c.fill()
    c.arc(X, Y, r, 0, 6.283); c.set_source_rgba(*col, alpha); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.9 * alpha); c.set_line_width(3); c.stroke()


def nearest(x, y, M): return int(np.argmin([(x - mx) ** 2 + (y - my) ** 2 for mx, my in M]))


def close_calls(tr, M, r=0.3, until=None):
    ev = []; inside = False; prev = -1
    n = len(tr) if until is None else int(until / DT)
    d = np.min([np.hypot(tr[:n, 0] - mx, tr[:n, 1] - my) for mx, my in M], axis=0)
    for i in range(0, n, 2):
        if d[i] < r and not inside: inside = True; ev.append(i * DT)
        elif d[i] > r * 1.4: inside = False
    return ev


CC1 = close_calls(T1, sim_h.M3, until=S1 - 0.6)


# --- maps: per-pixel colour (shade by settling time) ---
def prep_map(MP):
    idx, t = MP['idx'], MP['t']
    col = np.array(COLS)[idx]
    shade = 0.35 + 0.65 * np.exp(-np.maximum(t - 3, 0) / 7.0)
    col = col * shade[..., None]
    from scipy.ndimage import uniform_filter
    col = uniform_filter(col, size=(2, 2, 1))
    order = np.sort(t.ravel())
    return col, t, order


MAP3 = prep_map(MP3); MAP4 = prep_map(MP4)
NPIX = MAP3[1].size


def reveal_tau(T, r0, r1, tmax):
    u = min(max((T - r0) / (r1 - r0), 0), 1)
    return (u ** 1.6) * (tmax + 1.5)


def map_image(MAP, tau, dim=1.0):
    col, t, _ = MAP
    a = np.clip((tau - t) / 1.2, 0, 1)[..., None]
    img = BGC + (col - BGC) * a * dim
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    arr = np.asarray(im)
    buf = np.empty((H, W, 4), np.uint8); buf[..., 0] = arr[..., 2]; buf[..., 1] = arr[..., 1]; buf[..., 2] = arr[..., 0]; buf[..., 3] = 255
    return buf


def draw(f):
    T = f / FPS
    c.set_source(BGP); c.paint()
    if T < A1_END + 0.5:                       # ---------- ACT 1
        al = ease((A1_END + 0.5 - T) / 0.6)
        ts = max(0.0, T - A1_REL); i = min(int(ts / DT), len(T1) - 1)
        x, y = T1[i]
        glow = [0, 0, 0]
        if T > A1_SET: glow[M1] = 0.5 + 0.5 * math.exp(-(T - A1_SET) * 2)
        magnets(sim_h.M3, SA, al, glow)
        k = nearest(x, y, sim_h.M3)
        bc = tuple(np.array(CREAM) * 0.6 + np.array(COLS[k]) * 0.4) if T < A1_SET else COLS[M1]
        trail(T1, i, 5.0, bc, al)
        bob(x, y, bc, alpha=al)
        if T < 4.5:
            a = ease(T / 0.5 + 0.2) * ease((4.5 - T) / 0.4)
            text("3 MAGNETS · 1 PENDULUM", W / 2, 70, 50, (*CREAM, a))
        if 4.5 <= T < A1_SET:
            a = ease((T - 4.5) / 0.3) * ease((A1_SET - T) / 0.3)
            text("WHICH MAGNET WILL IT PICK?", W / 2, 70, 50, (*CREAM, a))
        popup(T, A1_SET, A1_END, f"{NAMES[M1]}!", 76, 64, COLS[M1])
        ncc = sum(1 for e in CC1 if e + A1_REL <= T)
        if T > A1_REL and T < A1_END:
            text("CLOSE CALLS", 60, 640, 22, (*CREAM, 0.8 * al), 0, 'l')
            text(f"{ncc}", 60, 690, 46, (*CREAM, al), 1, 'l')
            text(f"{min(ts, S1):4.1f} s", W - 60, 690, 40, (*CREAM, al), 1, 'r')
    elif T < A2_END + 0.5:                     # ---------- ACT 2
        al = ease((T - A2_START + 0.5) / 0.6) * ease((A2_END + 0.5 - T) / 0.6)
        ts = max(0.0, T - A2_REL); i = min(int(ts / DT), len(T2) - 1)
        glow = [0, 0, 0]
        for b in range(6):
            if ts > S2[b]: glow[M2[b]] = max(glow[M2[b]], math.exp(-(ts - S2[b]) * 1.5))
        magnets(sim_h.M3, SA, al, glow)
        tints = [(1, 1, 1), (0.85, 0.9, 1), (1, 0.92, 0.85), (0.9, 1, 0.9), (1, 0.88, 0.95), (0.92, 0.92, 0.92)]
        for b in range(6):
            bc = COLS[M2[b]] if ts > S2[b] else tints[b]
            trail(T2[:, :, b], i, 3.0, bc, al * 0.8, 3)
        for b in range(6):
            bc = COLS[M2[b]] if ts > S2[b] else tints[b]
            bob(*T2[i, :, b], bc, r=10, alpha=al)
        if T < A2_REL + 2.5:
            a = ease((T - A2_START) / 0.4) * ease((A2_REL + 2.5 - T) / 0.4)
            text("NOW 6 PENDULUMS", W / 2, 66, 50, (*CREAM, a))
            text("each one starts just 0.001 apart", W / 2, 108, 30, (0.6, 1, 0.9, a), 0)
        elif T < A2_REL + 11:
            a = ease((T - A2_REL - 2.5) / 0.4) * ease((A2_REL + 11 - T) / 0.4)
            text("SAME MAGNET... RIGHT?", W / 2, 70, 50, (*CREAM, a))
        nd = len(set(int(M2[b]) for b in range(6) if ts > S2[b]))
        popup(T, A2_REL + max(S2) + 0.3, A2_END, "3 DIFFERENT ENDINGS!", 76, 60, (1, 0.85, 0.45))
        if T > A2_REL:
            text("DIFFERENT ENDINGS", 60, 640, 22, (*CREAM, 0.8 * al), 0, 'l')
            text(f"{nd}", 60, 690, 46, (*CREAM, al), 1, 'l')
            text(f"{min(ts, A2_SIM):4.1f} s", W - 60, 690, 40, (*CREAM, al), 1, 'r')
    else:                                      # ---------- ACTS 3 & 4
        four = T >= A4_START
        MAP = MAP4 if four else MAP3; M = sim_h.M4 if four else sim_h.M3
        r0, r1 = (A4_REV0, A4_REV1) if four else (A3_REV0, A3_REV1)
        st = A4_START if four else A3_START
        tau = reveal_tau(T, r0, r1, float(MAP[1].max()))
        dim = 1.0
        if not four and T > A3_END - 1.0: dim = ease((A3_END - T) / 1.0)
        buf = map_image(MAP, tau, dim)
        im = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, W, H)
        c.set_source_surface(im); c.paint_with_alpha(ease((T - st) / 0.8))
        magnets(M, SM, ease((T - st) / 0.8) * (dim if not four else 1.0))
        band = cairo.LinearGradient(0, 0, 0, 150); band.add_color_stop_rgba(0, 0, 0, 0, 0.55); band.add_color_stop_rgba(1, 0, 0, 0, 0)
        c.set_source(band); c.rectangle(0, 0, W, 150); c.fill()
        band = cairo.LinearGradient(0, H - 110, 0, H); band.add_color_stop_rgba(0, 0, 0, 0, 0); band.add_color_stop_rgba(1, 0, 0, 0, 0.5)
        c.set_source(band); c.rectangle(0, H - 110, W, 110); c.fill()
        settled = int(np.searchsorted(MAP[2], tau - 0.6))
        ftxt = "EVERY STARTING POINT, COLOURED BY ITS MAGNET" if not four else "NOW WITH 4 MAGNETS"
        if T < r0 + 3.0:
            a = ease((T - st) / 0.4) * ease((r0 + 3.0 - T) / 0.4)
            if not four:
                text("WHAT IF WE TRY", W / 2, 64, 46, (*CREAM, a)); text("EVERY STARTING POINT?", W / 2, 116, 46, (*CREAM, a))
            else:
                text(ftxt, W / 2, 70, 52, (*CREAM, a))
        if r0 <= T < r1 + 0.5 and T > r0 + 3.0:
            a = ease((T - r0 - 3.0) / 0.4) * ease((r1 + 0.5 - T) / 0.4)
            text("darker = took longer to settle", W / 2, 60, 28, (0.6, 1, 0.9, a), 0)
        if T >= r1 + 0.3:
            a = ease((T - r1 - 0.3) / 0.4) * (ease((A3_END - 1.0 - T) / 0.4) if not four else ease((TEND - 0.8 - T) / 0.4) + 0)
            if not four:
                text("THE MAGNETIC PENDULUM FRACTAL", W / 2, 70, 50, (*CREAM, a))
                text("tiny nudge · different magnet", W / 2, 112, 30, (1, 0.85, 0.45, a), 0)
            else:
                text("4 MAGNETS · SWIRLS INSIDE SWIRLS", W / 2, 70, 50, (*CREAM, a))
                text(f"{2 * NPIX:,} pendulums tested", W / 2, 112, 30, (1, 0.85, 0.45, a), 0)
        if r0 <= T < (A3_END - 1.0 if not four else TEND - 1.5):
            a = ease((T - r0) / 0.4)
            text("SETTLED", 60, 640, 22, (*CREAM, 0.85 * a), 0, 'l')
            text(f"{min(settled, NPIX):,} / {NPIX:,}", 60, 690, 40, (*CREAM, a), 1, 'l')
    if T < 0.5: c.set_source_rgba(0, 0, 0, 1 - T / 0.5); c.paint()
    if T > TEND - 1.0: c.set_source_rgba(0, 0, 0, min(1, T - TEND + 1.0)); c.paint()


# ---------------- audio ----------------
def audio(path):
    SR = 48000; n = int(round(TEND * SR)); L = np.zeros(n); R = np.zeros(n); tt = np.arange(n) / SR
    NOTE = [293.66, 369.99, 440.0, 493.88]   # D4 F#4 A4 B4 (D major add6), one per magnet
    PAN = [-0.5, 0.5, 0.0, 0.3]

    def add(t0, sig, pan=0.0):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if 0 <= i < n:
            L[i:j] += sig[:j - i] * math.sqrt((1 - pan) / 2) * 1.41; R[i:j] += sig[:j - i] * math.sqrt((1 + pan) / 2) * 1.41

    def fmbell(f, a, d=2.0, dec=2.5):
        t = np.arange(int(d * SR)) / SR
        mod = 1.4 * f * np.exp(-t * 3) * np.sin(2 * np.pi * 1.4 * f * t)
        return a * np.sin(2 * np.pi * f * t + mod / f) * np.exp(-t * dec) * np.minimum(1, t * 300)

    def theremin(tr, t_rel, dur, M, amp, base=146.83):
        i0 = int(t_rel * SR); i1 = min(n, int((t_rel + dur) * SR))
        ts = (np.arange(i1 - i0) / SR)
        k = np.minimum((ts / DT).astype(int), len(tr) - 1)
        x, y = tr[k, 0], tr[k, 1]
        d = np.min([np.hypot(x - mx, y - my) for mx, my in M], axis=0)
        sp = np.hypot(np.gradient(x), np.gradient(y)) * SR
        sp = sp / (sp.max() + 1e-9)
        f = base * (1 + 0.6 * np.exp(-d * 2))
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * (0.2 + 0.8 * sp) * amp
        s *= np.minimum(1, ts / 0.3) * np.clip((dur - ts) / 1.0, 0, 1)
        return i0, s

    i0, s = theremin(T1, A1_REL, S1 + 1.0, sim_h.M3, 0.07); L[i0:i0 + len(s)] += s; R[i0:i0 + len(s)] += s
    for e in CC1: add(A1_REL + e, fmbell(880, 0.035, 0.3, 14), 0.0)
    add(A1_SET, fmbell(NOTE[M1], 0.22, 3.0, 1.5), PAN[M1]); add(A1_SET, fmbell(NOTE[M1] / 2, 0.12, 3.0, 1.2), PAN[M1])
    add(0.6, fmbell(220, 0.1, 2.0, 2.0))
    for b in range(6):
        i0, s = theremin(T2[:, :, b], A2_REL, S2[b] + 1.0, sim_h.M3, 0.028, base=146.83 * (1 + 0.012 * b))
        pan = -0.6 + 0.24 * b
        L[i0:i0 + len(s)] += s * math.sqrt((1 - pan) / 2) * 1.41; R[i0:i0 + len(s)] += s * math.sqrt((1 + pan) / 2) * 1.41
        add(A2_REL + S2[b], fmbell(NOTE[M2[b]], 0.14, 2.0, 2.0), PAN[M2[b]])
    for k in range(3): add(A2_REL + max(S2) + 0.3 + 0.12 * k, fmbell(NOTE[k] * 2, 0.08, 2.0, 2.0), PAN[k])
    add(A2_START, fmbell(220, 0.1, 2.0, 2.0))
    # reveal: arpeggio whose notes follow which basin is being revealed
    for MAP, M, r0, r1, st, nm in ((MAP3, sim_h.M3, A3_REV0, A3_REV1, A3_START, 3), (MAP4, sim_h.M4, A4_REV0, A4_REV1, A4_START, 4)):
        add(st, fmbell(196, 0.12, 3.0, 1.5))
        idx = (MP3 if nm == 3 else MP4)['idx'].ravel(); tm = MAP[1].ravel(); tmax = float(tm.max())
        step = 0.125; Tk = r0
        prev = 0.0; j = 0
        while Tk < r1:
            tau = reveal_tau(Tk + step, r0, r1, tmax)
            m = (tm > prev) & (tm <= tau); prev = tau
            cnt = m.sum()
            if cnt > 0:
                share = np.bincount(idx[m], minlength=nm)
                k = int(np.argmax(share)) if j % 2 == 0 else int(np.argsort(share)[-2] if nm > 1 else 0)
                oc = 2 if j % 4 == 3 else 1
                amp = 0.05 * min(1, 0.3 + math.sqrt(cnt / NPIX * 40))
                add(Tk, fmbell(NOTE[k] * oc, amp, 0.8, 5), PAN[k])
            Tk += step; j += 1
        for k in range(nm): add(r1 + 0.3, fmbell(NOTE[k], 0.1, 4.0, 0.9), PAN[k])
        add(r1 + 0.3, fmbell(NOTE[0] / 2, 0.12, 4.0, 0.8))
    # gentle pad
    env = np.clip(tt / 2, 0, 1)
    L += env * 0.018 * (np.sin(2 * np.pi * 73.42 * tt) + 0.6 * np.sin(2 * np.pi * 110.0 * tt + 0.5))
    R += env * 0.018 * (np.sin(2 * np.pi * 73.6 * tt) + 0.6 * np.sin(2 * np.pi * 110.2 * tt + 0.5))
    fade = np.clip(tt / 0.5, 0, 1) * np.clip((TEND - tt) / 1.0, 0, 1)
    st_ = np.stack([L, R], 1) * fade[:, None]
    st_ = st_ / np.abs(st_).max(); st_ = np.tanh(st_ * 2.2); st_ *= 0.85 / np.abs(st_).max()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st_ * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    mode = sys.argv[2]
    if mode == 'frames':
        for s in sys.argv[4:]:
            draw(int(float(s) * FPS)); surf.write_to_png(f"{sys.argv[3]}/f_{s}.png")
    elif mode == 'audio':
        audio(sys.argv[3])
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', sys.argv[3]], stdin=subprocess.PIPE)
        for f in range(NF):
            draw(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait(); print('frames', NF, TEND)

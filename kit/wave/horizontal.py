"""Pendulum wave - landscape 'best of' extended version (1280x720).
Cycle 1: 30 pendulums in a wide row (top view).  Cycle 2: 36 pendulums on a ring, radial swing.
usage: horizontal.py frames OUTDIR t1 t2 ... | video OUT.mp4 | audio OUT.wav"""
import numpy as np, cairo, subprocess, sys, math, wave
W, H, FPS = 1280, 720, 30
# ---- cycle definitions ----
C1 = dict(N=30, N0=30, TC=44.0, T0=1.2)
C2 = dict(N=36, N0=36, TC=50.0, T0=52.0)
for C in (C1, C2):
    C['F'] = np.array([(C['N0'] + k) / C['TC'] for k in range(C['N'])]); C['TE'] = C['T0'] + C['TC']
T_MORPH0, T_MORPH1 = C1['TE'] + 2.6, C2['T0'] - 0.6
TEND = C2['TE'] + 7.0
NF = int(round(TEND * FPS))
# row geometry (cycle 1)
RX = np.linspace(95, W - 95, C1['N']); RCY = 380; RAMP = 165
# ring geometry (cycle 2)
GCX, GCY, GR0, GAMP = W / 2, 398, 168, 90
GANG = -math.pi / 2 + np.arange(C2['N']) * (2 * math.pi * 0.955 / C2['N'])


def phase(C, T):
    t = min(max(0.0, T - C['T0']), C['TC'])
    return 2 * math.pi * C['F'] * t


def pos1(T):
    return RX.copy(), RCY - RAMP * np.cos(phase(C1, T))


def pos2(T):
    r = GR0 + GAMP * np.cos(phase(C2, T))
    return GCX + r * np.cos(GANG), GCY + r * np.sin(GANG)


def lerpc(stops, u):
    u = min(max(u, 0), 0.9999) * (len(stops) - 1); k = int(u); f = u - k
    a, b = stops[k], stops[k + 1]; return tuple(a[j] + (b[j] - a[j]) * f for j in range(3))


PAL1 = [(0.55, 0.42, 1.0), (0.92, 0.38, 0.85), (1.0, 0.50, 0.45), (1.0, 0.78, 0.35)]
PAL2 = [(0.45, 0.85, 1.0), (0.30, 0.95, 0.75), (0.70, 1.0, 0.45), (1.0, 0.95, 0.60)]
COL1 = [lerpc(PAL1, k / (C1['N'] - 1)) for k in range(C1['N'])]
COL2 = [lerpc(PAL2, k / (C2['N'] - 1)) for k in range(C2['N'])]
GOLD = (1.0, 0.86, 0.45); CREAM = (1.0, 0.96, 0.88)


def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)


def bgpat(top, bot):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot); return g


BG1 = bgpat((0.07, 0.07, 0.20), (0.02, 0.02, 0.07))
BG2 = bgpat((0.16, 0.05, 0.16), (0.04, 0.01, 0.05))
VIG = cairo.RadialGradient(W / 2, H / 2, 250, W / 2, H / 2, 800)
VIG.add_color_stop_rgba(0, 0, 0, 0, 0); VIG.add_color_stop_rgba(1, 0, 0, 0, 0.5)


def text(s, x, y, size, rgba, weight=1, anchor='c', outline=True, maxw=W - 100, font="Fira Sans"):
    c.select_font_face(font, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    if outline:
        c.set_source_rgba(0, 0, 0, 0.55 * rgba[3]); c.set_line_width(7); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()


def popup(T, t0, t1, msg, y, size, col, weight=1):
    if T < t0 or T > t1: return
    a = ease((T - t0) / 0.25) * ease((t1 - T) / 0.3); sc = 1 + 0.2 * (1 - ease((T - t0) / 0.2))
    text(msg, W / 2, y, int(size * sc), (*col, a), weight)


def spline(px, py):
    c.move_to(px[0], py[0])
    for i in range(len(px) - 1):
        p0 = max(i - 1, 0); p3 = min(i + 2, len(px) - 1)
        c.curve_to(px[i] + (px[i + 1] - px[p0]) / 6, py[i] + (py[i + 1] - py[p0]) / 6,
                   px[i + 1] - (px[p3] - px[i]) / 6, py[i + 1] - (py[p3] - py[i]) / 6, px[i + 1], py[i + 1])


def bob(x, y, col, r):
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.08, x, y, r)
    g.add_color_stop_rgb(0, min(1, col[0] + 0.35), min(1, col[1] + 0.35), min(1, col[2] + 0.35))
    g.add_color_stop_rgb(0.6, *col); g.add_color_stop_rgb(1, col[0] * 0.5, col[1] * 0.5, col[2] * 0.5)
    c.arc(x + 3, y + 4, r, 0, 6.283); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.arc(x, y, r, 0, 6.283); c.set_source(g); c.fill()


def cycle_text(T, C, m_list, chaos, quest, accent):
    TC, T0, TE = C['TC'], C['T0'], C['TE']
    for m in m_list:
        tm = T0 + TC / m
        popup(T, tm - 0.6, tm + 0.85, f"{m} GROUPS", 92, 46, accent)
    popup(T, chaos[0], chaos[1], "...TOTAL CHAOS?", 92, 46, (1, 0.6, 0.5))
    if quest[0] <= T < quest[1]:
        a = ease((T - quest[0]) / 0.3) * ease((quest[1] - T) / 0.3)
        text("WILL THEY EVER LINE UP AGAIN?", W / 2, 92, 46, (*CREAM, a), 1)
    for i, n in enumerate(("3", "2", "1")):
        popup(T, TE - 3 + i, TE - 2.1 + i, n, 100, 80, accent)
    popup(T, TE, TE + 2.8, "BACK IN LINE!", 96, 64, CREAM)


def draw(f):
    T = f / FPS
    # morph factor between row (0) and ring (1)
    mu = ease((T - T_MORPH0) / (T_MORPH1 - T_MORPH0))
    c.set_source(BG1); c.paint()
    if mu > 0:
        c.save(); c.set_source(BG2); c.paint_with_alpha(mu); c.restore()
    c.set_source(VIG); c.paint()
    if mu < 1:
        C, N, cols, accent = C1, C1['N'], COL1, GOLD
        x1, y1 = pos1(T)
        if mu > 0:  # morph: fade the row out while the ring fades in
            pass
        a1 = 1 - mu
        # guides
        c.set_dash([8, 12]); c.set_line_width(2)
        for gy, al in ((RCY, 0.22), (RCY - RAMP, 0.09), (RCY + RAMP, 0.09)):
            c.move_to(60, gy); c.line_to(W - 60, gy); c.set_source_rgba(0.85, 0.85, 1, al * a1); c.stroke()
        c.set_dash([])
        for j in range(6, 0, -1):
            gx, gy = pos1(T - j * 0.05)
            spline(gx, gy); c.set_line_width(3); c.set_source_rgba(*accent, (0.04 + 0.02 * (6 - j)) * a1); c.stroke()
        glow = 0.16 + (0.45 * math.exp(-(T - C['TE']) * 1.5) if T >= C['TE'] else 0)
        spline(x1, y1); c.set_line_width(14); c.set_source_rgba(*accent, glow * 0.5 * a1); c.stroke()
        spline(x1, y1); c.set_line_width(3.5); c.set_source_rgba(*accent, 0.75 * a1); c.stroke()
        for k in range(N):
            c.move_to(x1[k], RCY); c.line_to(x1[k], y1[k]); c.set_line_width(2); c.set_source_rgba(1, 1, 1, 0.25 * a1); c.stroke()
            c.arc(x1[k], RCY, 3.5, 0, 6.283); c.set_source_rgba(0.9, 0.9, 1, 0.5 * a1); c.fill()
        for k in range(N):
            bob(x1[k], y1[k], cols[k], 13 * (1 - 0.6 * mu))
        if mu > 0:
            c.set_source(BG2); c.paint_with_alpha(0)  # no-op keeps API symmetric
    if mu > 0:
        C, N, cols, accent = C2, C2['N'], COL2, (0.55, 1.0, 0.85)
        x2, y2 = pos2(T)
        a2 = mu
        c.set_line_width(2); c.set_dash([8, 12])
        for rr, al in ((GR0, 0.22), (GR0 - GAMP, 0.09), (GR0 + GAMP, 0.09)):
            c.arc(GCX, GCY, rr * (0.5 + 0.5 * mu), 0, 6.283); c.set_source_rgba(0.9, 1, 0.95, al * a2); c.stroke()
        c.set_dash([])
        for j in range(6, 0, -1):
            gx, gy = pos2(T - j * 0.05)
            spline(gx, gy); c.set_line_width(3); c.set_source_rgba(*accent, (0.04 + 0.02 * (6 - j)) * a2); c.stroke()
        glow = 0.16 + (0.45 * math.exp(-(T - C['TE']) * 1.5) if T >= C['TE'] else 0)
        spline(x2, y2); c.set_line_width(14); c.set_source_rgba(*accent, glow * 0.5 * a2); c.stroke()
        spline(x2, y2); c.set_line_width(3.5); c.set_source_rgba(*accent, 0.75 * a2); c.stroke()
        for k in range(N):
            px, py = GCX + GR0 * math.cos(GANG[k]), GCY + GR0 * math.sin(GANG[k])
            c.move_to(px, py); c.line_to(x2[k], y2[k]); c.set_line_width(2); c.set_source_rgba(1, 1, 1, 0.25 * a2); c.stroke()
        for k in range(N):
            bob(x2[k], y2[k], cols[k], 12 * (0.4 + 0.6 * mu))
        c.arc(GCX, GCY, 30, 0, 6.283); c.set_source_rgba(1, 1, 1, 0.06 * a2); c.fill()
    # ---- text ----
    if T < 4.0:
        a = ease((4.0 - T) / 0.4) * ease(T / 0.4 + 0.3)
        text("30 PENDULUMS", W / 2, 88, 58, (*CREAM, a), 1)
        text("each one swings a little faster than its neighbour", W / 2, 128, 28, (*GOLD, a), 0)
    elif T < T_MORPH0:
        a = ease((T - 4.0) / 0.4) * 0.85
        text("ROUND 1 · 30 PENDULUMS IN A ROW", 40, 40, 22, (*CREAM, a * 0.8), 1, anchor='l', outline=False)
    cycle_text(T, C1, (4, 3, 2), (C1['T0'] + 26.0, C1['T0'] + 30.0), (C1['T0'] + 31.0, C1['T0'] + 40.0), GOLD)
    if T_MORPH0 - 0.2 <= T < C2['T0'] + 3.0:
        a = ease((T - T_MORPH0 + 0.2) / 0.4) * ease((C2['T0'] + 3.0 - T) / 0.4)
        text("ROUND 2", W / 2, 50, 30, (0.55, 1.0, 0.85, a), 1)
        text("36 PENDULUMS IN A RING", W / 2, 100, 46, (*CREAM, a), 1)
    elif T >= C2['T0'] + 3.0 and T < C2['TE'] + 3.2:
        a = ease((T - C2['T0'] - 3.0) / 0.4)
        text("ROUND 2 · 36 PENDULUMS IN A RING", 40, 40, 22, (*CREAM, a * 0.8), 1, anchor='l', outline=False)
    ac2 = (0.55, 1.0, 0.85)
    cycle_text(T, C2, (6, 5, 4, 3, 2), (C2['T0'] + 29.5, C2['T0'] + 34.0), (C2['T0'] + 35.0, C2['T0'] + 46.0), ac2)
    if T >= C2['TE'] + 3.0:
        a = ease((T - C2['TE'] - 3.0) / 0.5)
        text("NO CHAOS AT ALL", W / 2, 80, 52, (*CREAM, a), 1)
        text("just 36 clocks ticking at different speeds", W / 2, 122, 28, (*ac2, a), 0)
    # bottom counters
    if T < T_MORPH0 + 1.0:
        C, colA, colB, al = C1, COL1[0], COL1[-1], 1 - ease((T - T_MORPH0) / 1.0)
    else:
        C, colA, colB, al = C2, COL2[0], COL2[-1], ease((T - T_MORPH1) / 1.0)
    if al > 0.01:
        tt = min(max(0, T - C['T0']), C['TC'])
        text(f"{tt:4.1f} s", 60, 668, 40, (*CREAM, al), 1, anchor='l')
        text(f"SLOWEST  {int(tt * C['F'][0] + 1e-6):2d}/{C['N0']} swings", W - 60, 650, 22, (*colA, al), 1, anchor='r', outline=False)
        text(f"FASTEST  {int(tt * C['F'][-1] + 1e-6):2d}/{C['N0'] + C['N'] - 1} swings", W - 60, 678, 22, (*colB, al), 1, anchor='r', outline=False)
        bw = 560; bx = W / 2 - bw / 2
        c.rectangle(bx, 692, bw, 6); c.set_source_rgba(1, 1, 1, 0.12 * al); c.fill()
        c.rectangle(bx, 692, bw * tt / C['TC'], 6); c.set_source_rgba(*GOLD, 0.9 * al); c.fill()
    # fades
    if T < 0.5: c.set_source_rgba(0, 0, 0, 1 - T / 0.5); c.paint()
    if T > TEND - 1.0: c.set_source_rgba(0, 0, 0, min(1, (T - TEND + 1.0))); c.paint()


# ---------------- audio ----------------
def audio(path):
    SR = 48000; n = int(round(TEND * SR)); L = np.zeros(n); R = np.zeros(n); tt = np.arange(n) / SR

    def add(t, sig, pan=0.0):
        i = int(t * SR); j = min(n, i + len(sig))
        if 0 <= i < n:
            L[i:j] += sig[:j - i] * math.sqrt((1 - pan) / 2) * 1.41; R[i:j] += sig[:j - i] * math.sqrt((1 + pan) / 2) * 1.41

    def marimba(f, a, d=0.5):  # wooden mallet: fundamental + 4x partial, quick decay
        t = np.arange(int(d * SR)) / SR
        s = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.4 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t * 30)
        return a * s * np.minimum(1, t * 600)

    def glass(f, a, d=0.7):  # glassy kalimba: fundamental + inharmonic 5.4x shimmer
        t = np.arange(int(d * SR)) / SR
        s = np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + 0.25 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 18) \
            + 0.2 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 9)
        return a * s * np.minimum(1, t * 800)

    LYD = [0, 2, 4, 6, 7, 9, 11]       # C lydian, round 1
    MIX = [0, 2, 4, 5, 7, 9, 10]       # A mixolydian, round 2

    def note(base, sc, k):
        o, s = divmod(k, len(sc)); return base * 2 ** ((12 * o + sc[s]) / 12)

    for C, base, sc, inst, pans in ((C1, 130.81, LYD, marimba, (RX - W / 2) / (W / 2) * 0.8),
                                    (C2, 110.0, MIX, glass, 0.7 * np.cos(GANG))):
        cache = [inst(note(base, sc, k), 0.05 * (220 / note(base, sc, k)) ** 0.35) for k in range(C['N'])]
        for k in range(C['N']):
            nmax = int(C['N0'] + k)
            for m in range(1, nmax):
                add(C['T0'] + m / C['F'][k], cache[k], pans[k])
        for i in range(3): add(C['TE'] - 3 + i, inst(base * 4, 0.14, 0.4))
        for k in range(0, C['N'], 2): add(C['TE'], inst(note(base, sc, k), 0.07, 2.5), pans[k])
        t3 = np.arange(int(3 * SR)) / SR
        add(C['TE'], 0.12 * np.exp(-t3 * 1.0) * np.sin(2 * np.pi * base / 2 * t3))
    # soft pad drone following the rounds
    pad = np.zeros(n)
    for f0, s0, s1 in ((65.41, 0, C1['TE'] + 2), (55.0, C2['T0'] - 1, C2['TE'] + 2)):
        env = np.clip((tt - s0) / 2, 0, 1) * np.clip((s1 - tt) / 2, 0, 1)
        pad += env * 0.03 * (np.sin(2 * np.pi * f0 * tt) + 0.5 * np.sin(2 * np.pi * f0 * 1.5 * tt + 1) + 0.3 * np.sin(2 * np.pi * f0 * 2.003 * tt))
    # swell under chaos/question in each round
    for C in (C1, C2):
        env = np.clip((tt - C['T0'] - C['TC'] * 0.55) / (C['TC'] * 0.4), 0, 1) * (tt < C['TE'])
        pad += env * 0.025 * np.sin(2 * np.pi * 220 * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * tt))
    L += pad; R += pad
    fade = np.clip(tt / 0.5, 0, 1) * np.clip((TEND - tt) / 1.0, 0, 1)
    st = np.stack([L, R], 1) * fade[:, None]
    st = st / np.abs(st).max(); st = np.tanh(st * 2.2)
    st *= 0.85 / np.abs(st).max()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        for s in sys.argv[3:]:
            draw(int(float(s) * FPS)); surf.write_to_png(f"{sys.argv[2]}/f_{s}.png")
    elif sys.argv[1] == 'audio':
        audio(sys.argv[2])
    else:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
        for f in range(NF):
            draw(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait(); print('frames', NF, TEND)

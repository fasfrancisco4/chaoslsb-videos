# Landscape extended "every bounce = a new ball": round 1 ring, round 2 hexagon; soft glow pop (no flash); final comparison.
# uso: python3 sim_h.py sim.pkl ; python3 horizontal.py sim.pkl OUTDIR [stills t1,t2,..]
import numpy as np, cairo, subprocess, sys, math, pickle, random, wave, os
FPS = 30; W, H = 1280, 720
RS = pickle.load(open(sys.argv[1], 'rb')); OUT = sys.argv[2]
STILLS = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
FINAL = 12.0
TL = [(0, f) for f in range(len(RS[0]['frames']))] + [(1, f) for f in range(len(RS[1]['frames']))] + [(2, k) for k in range(int(FINAL * FPS))]
NF = len(TL); DUR = NF / FPS; START = [0, len(RS[0]['frames']), len(RS[0]['frames']) + len(RS[1]['frames'])]
print('duration', DUR)
PALS = [[(0.80, 1.0, 0.45), (1.0, 0.93, 0.40), (1.0, 0.68, 0.30), (1.0, 0.42, 0.30), (0.95, 0.30, 0.45)],
        [(0.45, 1.0, 0.90), (0.35, 0.75, 1.0), (0.55, 0.50, 1.0), (0.85, 0.45, 1.0), (1.0, 0.50, 0.80)]]
def pal(st, u):
    u = min(max(u, 0), 0.9999) * (len(st) - 1); i = int(u); t = u - i
    a, b = st[i], st[i + 1]; return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
for ri, m in enumerate(RS):
    nfin = m['frames'][-1]['n']; m['COL'] = [pal(PALS[ri], (i / max(1, nfin - 1)) ** 0.7) for i in range(nfin)]; m['NFIN'] = nfin
    m['mil'] = {}
    for d in m['frames']:
        for k in (10, 100, 250, 500, 750):
            if d['n'] >= k and k not in m['mil']: m['mil'][k] = d['T']
    rnd = random.Random(11 + ri); TB = m['T_BURST']; vs = m['verts']; NV = len(vs)
    m['cracks'] = []
    for i in range(16):
        k = rnd.randrange(NV); L = rnd.uniform(14, 34); pts = []
        for j in range(6): pts.append((k, rnd.uniform(-0.6, 0.6) * j * 2.0, j / 5 * L))
        m['cracks'].append((TB - 4.0 + i * 0.24, pts))
    nfr = 30; m['frags'] = [(i * NV // nfr, (i + 1) * NV // nfr, rnd.uniform(300, 650), rnd.uniform(-5, 5)) for i in range(nfr)]
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
bg = cairo.RadialGradient(850, 365, 60, 850, 365, 900)
bg.add_color_stop_rgb(0, 0.10, 0.09, 0.24); bg.add_color_stop_rgb(1, 0.025, 0.02, 0.07)
FONT = "Fira Sans"
def text(s, x, y, size, rgba, weight=1, maxw=380):
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    c.move_to(x - e.width / 2 - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0.02, 0.02, 0.06, 0.85 * rgba[3]); c.set_line_width(max(4, size * 0.12)); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
PX = 205  # left panel centre
def outline(m, ox, oy, scale=1.0):
    CX, CY = m['CX'], m['CY']; vs = m['verts']
    for k, (x, y) in enumerate(vs):
        X = CX + (x - CX) * scale + ox; Y = CY + (y - CY) * scale + oy
        c.line_to(X, Y) if k else c.move_to(X, Y)
    c.close_path()
def container(m, T, ox, oy):
    TB = m['T_BURST']; CX, CY = m['CX'], m['CY']; vs = m['verts']; NV = len(vs); R = m['R']
    strain = ease((T - (TB - 5)) / 5)
    pulse = 0.5 + 0.5 * math.sin(T * (6 + 14 * strain))
    base = (0.75, 0.92, 1.0); hot = (1.0, 0.45, 0.25)
    col = tuple(base[k] + (hot[k] - base[k]) * strain for k in range(3))
    sc = 1 + 6 / R
    if T < TB:
        outline(m, ox, oy, sc); c.set_line_width(22 + 16 * strain * pulse); c.set_source_rgba(*col, 0.08 + 0.18 * strain * pulse); c.stroke()
        outline(m, ox, oy, sc); c.set_line_width(11); c.set_source_rgb(*col); c.set_line_join(1); c.stroke()
        c.set_line_width(4); c.set_source_rgba(0.08, 0.02, 0.05, 0.95)
        for t0, pts in m['cracks']:
            if T < t0: continue
            g = ease((T - t0) / 0.25); n = max(2, int(len(pts) * g))
            for j, (k, off, dep) in enumerate(pts[:n]):
                x, y = vs[(k + int(off)) % NV]; dx, dy = x - CX, y - CY; d = math.hypot(dx, dy)
                rr = d + 11 - dep * 0.55
                X, Y = CX + dx / d * rr + ox, CY + dy / d * rr + oy
                c.line_to(X, Y) if j else c.move_to(X, Y)
            c.stroke()
    else:
        tt = T - TB
        for a0, a1, v, w in m['frags']:
            mid = vs[(a0 + a1) // 2 % NV]; dx, dy = mid[0] - CX, mid[1] - CY; d = math.hypot(dx, dy); ux, uy = dx / d, dy / d
            mx, my = ux * v * tt, uy * v * tt + 600 * tt * tt
            c.save(); c.translate(mid[0] * 1 + ox + mx, mid[1] + oy + my); c.rotate(w * tt); c.translate(-mid[0], -mid[1])
            for j in range(a0, a1 + 1):
                x, y = vs[j % NV]; X, Y = CX + (x - CX) * sc, CY + (y - CY) * sc
                c.line_to(X, Y) if j > a0 else c.move_to(X, Y)
            c.set_line_width(11); c.set_source_rgba(1, 0.5, 0.3, max(0, 1 - tt / 2.5)); c.stroke(); c.restore()
NAMES = ["ROUND 1 · THE RING", "ROUND 2 · THE HEXAGON"]
Q = [("WILL THE RING", "HOLD?"), ("WILL THE HEXAGON", "HOLD?")]
def draw(gi):
    ri, f = TL[gi]
    if ri == 2: return draw_final(gi - START[2])
    m = RS[ri]; fr = m['frames']; d = fr[f]; T = d['T']; P = d['P']; rad = d['rad']; n = d['n']; TB = m['T_BURST']; CX, CY = m['CX'], m['CY']
    sh = 0.0
    if T >= TB: sh = 12 * math.exp(-(T - TB) * 2.5)
    elif T > TB - 4.5: sh = 2.0 * ease((T - (TB - 4.5)) / 4)
    ox = sh * math.sin(T * 71); oy = sh * math.sin(T * 53 + 1)
    c.set_source(bg); c.paint()
    if T < TB:
        outline(m, ox, oy); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    container(m, T, ox, oy)
    COL = m['COL']
    for i in range(n):
        x, y = P[i, 0] + ox, P[i, 1] + oy
        if x < -30 or x > W + 30 or y < -30 or y > H + 30: continue
        cr, cg, cb = COL[i]
        c.arc(x, y, rad, 0, 6.2832); c.set_source_rgb(cr, cg, cb); c.fill()
        c.arc(x - rad * 0.3, y - rad * 0.32, rad * 0.32, 0, 6.2832); c.set_source_rgba(1, 1, 1, 0.5); c.fill()
    if n == 1 and T < 4:
        c.arc(P[0, 0] + ox, P[0, 1] + oy, rad + 9 + 3 * math.sin(T * 9), 0, 6.2832); c.set_source_rgba(1, 1, 1, 0.55); c.set_line_width(3); c.stroke()
    # soft glow on pop (no flash): radial glow around the container, max alpha 0.2
    if TB <= T < TB + 1.2:
        g = 0.2 * math.exp(-(T - TB) * 3.0)
        rg = cairo.RadialGradient(CX, CY, 50, CX, CY, m['R'] * 1.5); rg.add_color_stop_rgba(0, 1, 0.8, 0.55, g); rg.add_color_stop_rgba(1, 1, 0.6, 0.4, 0)
        c.set_source(rg); c.paint()
    # left panel
    c.set_source_rgba(0, 0, 0, 0.22); c.rectangle(0, 0, 410, H); c.fill()
    text(NAMES[ri], PX, 50, 28, (0.85, 0.9, 1, 0.85), 0)
    rule = "EVERY BOUNCE" if True else ""
    text("EVERY BOUNCE", PX, 104, 40, (1, 0.97, 0.88, 0.95), 1)
    text("= ONE NEW BALL", PX, 148, 40, (*PALS[ri][2], 0.95), 1)
    # middle: question / milestones / popped
    mid = 300
    if T < TB:
        if T >= TB - 6.5:
            a = ease((T - (TB - 6.5)) / 0.3); sc = 1 + 0.05 * math.sin(T * 7) * ease((T - (TB - 4)) / 2)
            text(Q[ri][0], PX, mid, int(40 * sc), (1, 0.95, 0.88, a), 1)
            text(Q[ri][1], PX, mid + 62, int(60 * sc), (1, 0.45 + 0.3 * math.sin(T * 9) ** 2, 0.35, a), 1)
        else:
            shown = False
            for k in (10, 100, 250, 500, 750):
                t0 = m['mil'].get(k)
                if t0 is not None and t0 <= T < t0 + 1.4:
                    a = ease((T - t0) / 0.15) * ease((t0 + 1.4 - T) / 0.3); s = 1 + 0.25 * (1 - ease((T - t0) / 0.15))
                    text(f"{k}!", PX, mid + 40, int(96 * s), (*pal(PALS[ri], min(1, k / m['NFIN'])), a), 1); shown = True
            if not shown and 5 < T < TB - 7:
                text("NO GRAVITY · NO TRICKS", PX, mid + 20, 26, (0.85, 0.85, 1, 0.6 * ease((T - 5) / 0.5) * ease((TB - 7 - T) / 0.4)), 0)
    else:
        a = ease((T - TB) / 0.18) * ease((TB + 3.0 - T) / 0.4); s = 1 + 0.25 * (1 - ease((T - TB) / 0.16))
        if T < TB + 3.0: text("IT POPPED!", PX, mid + 30, int(66 * s), (1, 0.82, 0.35, a), 1)
        if SL := (m['SLOW'][0] <= T < m['SLOW'][1]):
            text("SLOW MOTION", PX, mid + 90, 26, (1, 0.9, 0.7, 0.8), 0)
    # counter + pressure
    fin = ease((T - (TB + 3.4)) / 0.5)
    text("BALLS", PX, 470, 28, (0.8, 0.85, 1, 0.8), 0)
    text(f"{n:,}", PX, 560, 92, (1, 0.98, 0.92, 1), 1)
    pr = (min(1.0, n / m['NFIN']) * 0.85 + 0.15 * ease((T - (TB - 5)) / 5)) * (1 - ease((T - TB) / 0.6))
    bx, by, bw, bh = 55, 600, 300, 24
    c.rectangle(bx, by, bw, bh); c.set_source_rgba(1, 1, 1, 0.12); c.fill()
    hot = ease((pr - 0.7) / 0.3); fl = 0.6 + 0.4 * math.sin(T * 14) if pr > 0.97 and T < TB else 1
    c.rectangle(bx, by, bw * pr, bh); c.set_source_rgba(1, 0.85 - 0.5 * hot, 0.45 - 0.25 * hot, 0.6 + 0.4 * fl); c.fill()
    text("PRESSURE", PX, 660, 24, (0.8, 0.85, 1, 0.75), 0)
    if fin > 0:
        c.set_source_rgba(0.02, 0.02, 0.06, 0.6 * fin); c.rectangle(430, 0, W - 430, H); c.fill()
        text("1 BALL", 850, 250, 70, (1, 0.96, 0.85, fin), 1, 700)
        text("↓", 850, 340, 64, (*PALS[ri][3], fin), 1, 700)
        text(f"{m['NFIN']:,} BALLS", 850, 440, 84, (*PALS[ri][1], fin), 1, 700)
        text(f"in {TB:.0f} seconds of bouncing", 850, 500, 30, (0.9, 0.9, 1, 0.85 * fin), 0, 700)
    lt = f / FPS; nf_ = len(fr)
    g = 0
    if gi < 15: g = 1 - gi / 15
    if ri == 1 and lt < 0.4: g = max(g, 1 - lt / 0.4)
    if f > nf_ - 12: g = max(g, (f - (nf_ - 12)) / 12)
    if g > 0: c.set_source_rgba(0, 0, 0, g); c.paint()
def draw_final(k):
    lt = k / FPS
    c.set_source(bg); c.paint()
    a = ease(lt / 0.5)
    text("TWO CONTAINERS · ONE RULE", W / 2, 110, 46, (1, 0.97, 0.9, a), 1, 1000)
    for ri, x in ((0, 400), (1, 880)):
        m = RS[ri]; ak = ease((lt - 0.8 - ri * 1.0) / 0.5)
        # mini container drawing
        c.save(); c.translate(x, 330); s = 0.42
        for j, (vx, vy) in enumerate(m['verts']):
            X, Y = (vx - m['CX']) * s, (vy - m['CY']) * s
            c.line_to(X, Y) if j else c.move_to(X, Y)
        c.close_path(); c.set_source_rgba(*PALS[ri][1], 0.9 * ak); c.set_line_width(6); c.stroke()
        P = m['frames'][int(m['T_BURST'] * FPS * 0.0 + (m['T_BURST'] - 0.6) * FPS)]['P']
        for i in range(0, len(P)):
            X, Y = (P[i, 0] - m['CX']) * s, (P[i, 1] - m['CY']) * s
            c.arc(X, Y, m['frames'][0]['rad'] * s * 1.05, 0, 6.283); cr, cg, cb = m['COL'][i]; c.set_source_rgba(cr, cg, cb, ak); c.fill()
        c.restore()
        text(["RING", "HEXAGON"][ri], x, 520, 40, (1, 1, 1, ak), 1, 400)
        text(f"{m['NFIN']:,} BALLS", x, 580, 52, (*PALS[ri][1], ak), 1, 400)
        text(f"popped after {m['T_BURST']:.0f} s", x, 622, 26, (0.85, 0.85, 1, 0.8 * ak), 0, 400)
    ak = ease((lt - 3.5) / 0.6)
    text("BOTH STARTED WITH 1 BALL", W / 2, 690, 32, (1, 0.8, 0.45, ak), 1, 1000)
    g = 0
    if lt < 0.4: g = 1 - lt / 0.4
    if lt > FINAL - 1.0: g = max(g, (lt - (FINAL - 1.0)) / 1.0)
    if g > 0: c.set_source_rgba(0, 0, 0, min(1, g)); c.paint()
# ---------- sound: soft FM bells in E minor hexatonic, wooden ticks, low strain drone, soft thump ----------
def audio(path):
    SR = 48000; n = int(DUR * SR); out = np.zeros(n + SR); rng = np.random.default_rng(9)
    def add(x, t0, g=1.0):
        i = int(t0 * SR); j = min(len(out), i + len(x))
        if 0 <= i < len(out): out[i:j] += g * x[:j - i]
    SCALE = [0, 2, 3, 5, 7, 10]
    def note(k, base=164.81): return base * 2 ** ((12 * (k // 6) + SCALE[k % 6]) / 12)
    def bell(f, d=0.5, dec=9):
        t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t + 0.8 * np.exp(-t * 8) * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * dec) * np.minimum(1, t / 0.003)
    cache = {}
    for ri, m in enumerate(RS):
        fr = m['frames']; simT = np.array([d['T'] for d in fr]); off = START[ri] / FPS
        def disp(t): return off + np.interp(t, simT, np.arange(len(fr)) / FPS)
        last = -1; cnt = 0
        for T, nb in m['spawns']:
            td = disp(T); slot = int(td * 16)
            if slot == last: cnt += 1
            else: cnt = 0; last = slot
            if cnt > 0: continue
            k = min(17, int(2.6 * math.log(nb + 1, 2))) + random.Random(nb).randint(0, 2)
            f0 = note(k, 164.81 if ri == 0 else 196.0)
            key = round(f0, 2)
            if key not in cache: cache[key] = bell(f0)
            add(cache[key], td, 0.2 / (1 + nb / 250) ** 0.3)
        tick = np.sin(2 * np.pi * 900 * np.arange(1200) / SR) * np.exp(-np.arange(1200) / 120)
        for f, d in enumerate(fr):
            if d['nh'] and d['T'] < m['T_BURST'] and f % 2 == 0: add(tick, off + f / FPS, 0.05 * min(3, math.sqrt(d['nh'])))
        TB = m['T_BURST']; t0 = disp(TB - 5); t1 = disp(TB); L = int((t1 - t0) * SR); t = np.arange(L) / SR
        e = (t / t.max()) ** 1.6
        add((np.sin(2 * np.pi * (48 + 30 * e) * t) * 0.5 + np.sin(2 * np.pi * (96 + 60 * e) * t) * 0.15) * e * 0.4, t0)
        for i, (tc, _) in enumerate(m['cracks']):
            L2 = 3000; cr = np.convolve(rng.standard_normal(L2), np.ones(4) / 4, 'same') * np.exp(-np.arange(L2) / 500); add(cr, disp(tc), 0.18)
        tb = disp(TB); L = int(2.5 * SR); t = np.arange(L) / SR
        thump = np.sin(2 * np.pi * (70 * np.exp(-t * 2.5) + 28) * t) * np.exp(-t * 2.5) * 0.9 + np.convolve(rng.standard_normal(L), np.ones(40) / 40, 'same') * np.exp(-t * 3) * 1.2
        add(thump, tb)
        for k in range(24): add(bell(note(9 + k % 9, 164.81 if ri == 0 else 196.0), 0.8, 5), tb + 0.15 + k * 0.1 + rng.uniform(0, 0.04), 0.09)
        tf = disp(TB + 3.4); L = int(5 * SR); t = np.arange(L) / SR
        ch = sum(np.sin(2 * np.pi * note(k, 82.4 if ri == 0 else 98.0) * t) + 0.3 * np.sin(4 * np.pi * note(k, 82.4 if ri == 0 else 98.0) * t) for k in (6, 9, 10, 12, 15)) * np.minimum(1, t / 0.4) * np.exp(-t * 0.6) * 0.07
        add(ch, tf)
    t0 = START[2] / FPS; L = int(FINAL * SR); t = np.arange(L) / SR
    pad = sum(np.sin(2 * np.pi * note(k, 82.4) * t) for k in (6, 8, 10, 12)) * np.minimum(1, t / 1.0) * 0.05
    add(pad, t0)
    for k, tt in enumerate([0.8, 1.8, 3.5]): add(bell(note(12 + 2 * k, 164.81), 2.0, 2.5), t0 + tt, 0.16)
    a = out[:n]; t = np.arange(n) / SR
    a = a * np.clip(t / 0.5, 0, 1) * np.clip((DUR - t) / 1.0, 0, 1)
    a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 10 ** (-18 / 20)
    a = np.tanh(a / 0.85) * 0.85
    st = (np.stack([a, a], 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
def frame_bytes():
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4); return buf[:, :, [2, 1, 0]].tobytes()
if STILLS:
    for s in STILLS:
        draw(min(NF - 1, int(s * FPS))); surf.flush(); surf.write_to_png(os.path.join(OUT, f"still_{s:.1f}.png"))
else:
    audio(os.path.join(OUT, 'clip.wav')); print('audio done', flush=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', os.path.join(OUT, 'clip.mp4')], stdin=subprocess.PIPE)
    for gi in range(NF):
        draw(gi); surf.flush(); p.stdin.write(frame_bytes())
    p.stdin.close(); print('ffmpeg', p.wait())

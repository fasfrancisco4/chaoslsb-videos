# uso: python3 render.py sim.pkl video out.mp4 audio.wav  |  python3 render.py sim.pkl stills prefix f1,f2,...
import numpy as np, cairo, subprocess, sys, math, pickle, random
FPS = 30; W, H = 1080, 1920
m = pickle.load(open(sys.argv[1], 'rb')); mode = sys.argv[2]
fr = m['frames']; CX, CY, R = m['CX'], m['CY'], m['R']; TB = m['T_BURST']; NF = len(fr); T_END = m['T_END']
NFIN = fr[-1]['n']
STOPS = [(1.0, 0.95, 0.82), (1.0, 0.72, 0.50), (1.0, 0.40, 0.58), (0.66, 0.42, 1.0), (0.32, 0.88, 1.0)]
def pal(u):
    u = min(max(u, 0), 0.9999) * (len(STOPS) - 1); i = int(u); t = u - i
    a, b = STOPS[i], STOPS[i + 1]; return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
COL = [pal((i / max(1, NFIN - 1)) ** 0.7) for i in range(NFIN)]
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
bg = cairo.RadialGradient(CX, CY, 80, CX, CY, 1250)
bg.add_color_stop_rgb(0, 0.27, 0.07, 0.15); bg.add_color_stop_rgb(1, 0.07, 0.02, 0.05)
def text(s, x, y, size, rgba, weight=1, maxw=W - 120):
    c.select_font_face("Inter", 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    c.move_to(x - e.width / 2 - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0.08, 0.01, 0.04, 0.9 * rgba[3]); c.set_line_width(max(6, size * 0.16)); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
def popup(T, t0, t1, msg, y, size, col, weight=1):
    if T < t0 or T > t1: return
    a = ease((T - t0) / 0.18) * ease((t1 - T) / 0.3); sc = 1 + 0.3 * (1 - ease((T - t0) / 0.16))
    text(msg, W / 2, y, int(size * sc), (*col, a), weight)
rnd = random.Random(11)
CRACKS = []
for i in range(16):
    a = rnd.uniform(0, 2 * math.pi); pts = []; L = rnd.uniform(40, 110)
    for k in range(7):
        rr = R + 6 - 22 + (k / 6) * (44 + L * 0.0); pts.append((a + rnd.uniform(-0.035, 0.035) * (k > 0), rr + (k / 6) * L * 0.6))
    CRACKS.append((16.4 + i * 0.24, pts))
NFRAG = 30
FRAGS = []
for i in range(NFRAG):
    a0 = 2 * math.pi * i / NFRAG + rnd.uniform(-0.03, 0.03); a1 = 2 * math.pi * (i + 1) / NFRAG
    FRAGS.append((a0, a1, rnd.uniform(500, 1000), rnd.uniform(-6, 6)))
DUST = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.8, 2.2), rnd.uniform(0, 6)) for _ in range(70)]
MIL = [(10, '10!'), (100, '100!'), (250, '250!'), (500, '500!')]
mil_t = {}
for f, d in enumerate(fr):
    for k, s in MIL:
        if d['n'] >= k and k not in mil_t: mil_t[k] = d['T']
def ring(T, ox, oy):
    strain = ease((T - 15.5) / (TB - 15.5))
    pulse = 0.5 + 0.5 * math.sin(T * (8 + 20 * strain))
    col = (1.0, 0.94 - 0.6 * strain, 0.86 - 0.7 * strain)
    if T < TB:
        c.set_line_width(26 + 18 * strain * pulse); c.set_source_rgba(col[0], col[1], col[2], 0.10 + 0.2 * strain * pulse)
        c.arc(CX + ox, CY + oy, R + 6, 0, 6.2832); c.stroke()
        c.set_line_width(12); c.set_source_rgb(*col); c.arc(CX + ox, CY + oy, R + 6, 0, 6.2832); c.stroke()
        c.set_line_width(5); c.set_source_rgba(0.12, 0.0, 0.03, 0.95)
        for t0, pts in CRACKS:
            if T < t0: continue
            g = ease((T - t0) / 0.25); n = max(2, int(len(pts) * g))
            for k, (a, rr) in enumerate(pts[:n]):
                rr2 = R + 6 - 7 + (rr - (R + 6 - 22)) * 0.32
                x, y = CX + ox + rr2 * math.cos(a), CY + oy + rr2 * math.sin(a)
                c.line_to(x, y) if k else c.move_to(x, y)
            c.stroke()
    else:
        tt = T - TB
        for a0, a1, v, w in FRAGS:
            am = (a0 + a1) / 2; dx = math.cos(am) * v * tt; dy = math.sin(am) * v * tt + 900 * tt * tt
            c.save(); c.translate(CX + ox + dx + (R + 6) * math.cos(am), CY + oy + dy + (R + 6) * math.sin(am)); c.rotate(w * tt)
            c.translate(-(R + 6) * math.cos(am), -(R + 6) * math.sin(am))
            c.set_line_width(12); c.set_source_rgba(1, 0.35, 0.2, max(0, 1 - tt / 2.5)); c.arc(0, 0, R + 6, a0, a1 - 0.02); c.stroke(); c.restore()
def draw(f):
    d = fr[f]; T = d['T']; P = d['P']; rad = d['rad']; n = d['n']
    sh = 0.0
    if T >= TB: sh = 22 * math.exp(-(T - TB) * 2.2)
    elif T > 16: sh = 2.5 * ease((T - 16) / 4)
    ox = sh * math.sin(T * 71); oy = sh * math.sin(T * 53 + 1)
    c.set_source(bg); c.paint()
    for x, y, rr, ph in DUST:
        c.arc(x, y, rr, 0, 6.283); c.set_source_rgba(1, 0.85, 0.9, 0.12 + 0.1 * math.sin(T * 1.3 + ph)); c.fill()
    if T < TB:
        c.arc(CX + ox, CY + oy, R, 0, 6.2832); c.set_source_rgba(0, 0, 0, 0.22); c.fill()
    ring(T, ox, oy)
    for i in range(n):
        x, y = P[i, 0] + ox, P[i, 1] + oy
        if x < -40 or x > W + 40 or y < -40 or y > H + 40: continue
        cr, cg, cb = COL[i]
        c.arc(x, y, rad, 0, 6.2832); c.set_source_rgb(cr, cg, cb); c.fill()
        c.arc(x - rad * 0.32, y - rad * 0.34, rad * 0.32, 0, 6.2832); c.set_source_rgba(1, 1, 1, 0.55); c.fill()
    if n == 1 and T < 3:
        c.arc(P[0, 0] + ox, P[0, 1] + oy, rad + 10 + 4 * math.sin(T * 9), 0, 6.2832); c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(3); c.stroke()
    # top texts
    if T < 6.2:
        a = ease(T / 0.15) * ease((6.2 - T) / 0.4)
        text('EVERY BOUNCE', W / 2, 215, 92, (1, 0.95, 0.85, a), 1)
        text('= ONE NEW BALL', W / 2, 325, 92, (1, 0.55, 0.68, a), 1)
    for k, s in MIL:
        if k in mil_t and k > 10: popup(T, mil_t[k], mil_t[k] + 1.1, s, 300, 150, pal(min(1, k / NFIN)), 1)
    if T < TB:
        if T >= 14.6:
            a = ease((T - 14.6) / 0.25); sc = 1 + 0.06 * math.sin(T * 7) * ease((T - 16) / 2)
            text('WILL THE RING', W / 2, 215, int(96 * sc), (1, 0.95, 0.85, a), 1)
            text('HOLD?', W / 2, 335, int(118 * sc), (1, 0.42 + 0.3 * math.sin(T * 9) ** 2, 0.35, a), 1)
        elif T >= 7.2:
            text('NO GRAVITY  ·  NO TRICKS', W / 2, 430, 40, (1, 0.85, 0.9, 0.55 * ease((T - 7.2) / 0.4) * ease((14.4 - T) / 0.3)), 0)
    popup(T, TB, TB + 1.6, 'IT POPPED!', 300, 140, (1, 0.85, 0.35), 1)
    # counter + pressure
    fin = ease((T - 23.4) / 0.5)
    if T < 23.6:
        a = 1 - ease((T - 23.0) / 0.5)
        text('BALLS', W / 2, 1515, 44, (1, 0.85, 0.9, 0.8 * a), 0)
        text(f'{n:,}', W / 2, 1650, 130, (1, 0.97, 0.9, a), 1)
        pr = (min(1.0, n / NFIN) * 0.85 + 0.15 * ease((T - 16) / (TB - 16))) * (1 - ease((T - TB) / 0.6))
        bx, by, bw, bh = 190, 1712, 700, 26
        c.rectangle(bx, by, bw, bh); c.set_source_rgba(1, 1, 1, 0.12 * a); c.fill()
        hot = ease((pr - 0.7) / 0.3); fl = 0.5 + 0.5 * math.sin(T * 18) if pr > 0.97 and T < TB else 1
        c.rectangle(bx, by, bw * pr, bh); c.set_source_rgba(1, 0.8 - 0.5 * hot, 0.5 - 0.3 * hot, a * (0.6 + 0.4 * fl)); c.fill()
        text('PRESSURE', W / 2, 1790, 32, (1, 0.85, 0.9, 0.65 * a), 0)
    if fin > 0:
        text('1 BALL', W / 2, 760, 120, (1, 0.95, 0.82, fin), 1)
        text('↓', W / 2, 900, 110, (1, 0.6, 0.7, fin), 1)
        text(f'{NFIN:,} BALLS', W / 2, 1060, 140, (0.4, 0.9, 1, fin), 1)
        text('in 20 seconds of bouncing', W / 2, 1170, 46, (1, 0.88, 0.92, 0.85 * fin), 0)
    if TB <= T < TB + 0.25:
        c.set_source_rgba(1, 0.95, 0.85, 0.7 * (1 - (T - TB) / 0.25)); c.paint()
    if T < 0.25: c.set_source_rgba(0, 0, 0, 1 - T / 0.25); c.paint()
    if T > T_END - 1.0: c.set_source_rgba(0, 0, 0, ease((T - (T_END - 1.0)) / 0.9)); c.paint()
def frame_bytes():
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4); return buf[:, :, [2, 1, 0]].tobytes()
if mode == 'stills':
    from PIL import Image
    for s in sys.argv[4].split(','):
        f = int(float(s) * FPS) if '.' in s else int(s); f = min(f, NF - 1); draw(f); surf.flush()
        Image.frombytes('RGB', (W, H), frame_bytes()).resize((540, 960)).save(f'{sys.argv[3]}_{s}.png')
else:
    out, wav = sys.argv[3], sys.argv[4]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF):
        draw(f); surf.flush(); p.stdin.write(frame_bytes())
    p.stdin.close(); p.wait()

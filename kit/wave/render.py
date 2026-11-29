import numpy as np, cairo, subprocess, sys, math
from sim import *
TEND_SIM = T0 + TCYC              # 26.35 realignment
THOLD = TEND_SIM + 2.3; TEND = THOLD + 1.0; NF = int(round(TEND * FPS))
STOPS = [(0.72, 0.36, 0.20), (0.86, 0.55, 0.25), (0.95, 0.76, 0.36), (0.99, 0.93, 0.74)]
def grad(u):
    u = min(max(u, 0), 0.9999) * (len(STOPS) - 1); k = int(u); f = u - k
    a, b = STOPS[k], STOPS[k + 1]; return tuple(a[j] + (b[j] - a[j]) * f for j in range(3))
COLS = [grad(k / (N - 1)) for k in range(N)]
ACC = (0.55, 0.95, 0.88)      # mint accent for text
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, 0.05, 0.22, 0.23); bg.add_color_stop_rgb(1, 0.01, 0.07, 0.08)
vig = cairo.RadialGradient(CX, H / 2, 300, CX, H / 2, 1250); vig.add_color_stop_rgba(0, 0, 0, 0, 0); vig.add_color_stop_rgba(1, 0, 0, 0, 0.55)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def text(s, x, y, size, rgba, weight=1, anchor='c', outline=True, maxw=W - 120):
    c.select_font_face("Inter", 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    if outline:
        c.set_source_rgba(0, 0, 0, 0.55 * rgba[3]); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
def popup(T, t0, t1, msg, y, size, col, weight=1):
    if T < t0 or T > t1: return
    a = ease((T - t0) / 0.25) * ease((t1 - T) / 0.3); sc = 1 + 0.25 * (1 - ease((T - t0) / 0.2))
    text(msg, W / 2, y, int(size * sc), (*col, a), weight, maxw=W - 90)
def spline(px, py):
    c.move_to(px[0], py[0])
    for i in range(len(px) - 1):
        p0 = max(i - 1, 0); p3 = min(i + 2, len(px) - 1)
        c.curve_to(px[i] + (px[i + 1] - px[p0]) / 6, py[i] + (py[i + 1] - py[p0]) / 6,
                   px[i + 1] - (px[p3] - px[i]) / 6, py[i + 1] - (py[p3] - py[i]) / 6, px[i + 1], py[i + 1])
def bob(x, y, col, r=24):
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.08, x, y, r)
    g.add_color_stop_rgb(0, min(1, col[0] * 1.1 + 0.25), min(1, col[1] * 1.1 + 0.25), min(1, col[2] * 1.1 + 0.25))
    g.add_color_stop_rgb(0.6, *col); g.add_color_stop_rgb(1, col[0] * 0.55, col[1] * 0.55, col[2] * 0.55)
    c.arc(x + 4, y + 6, r, 0, 6.283); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.arc(x, y, r, 0, 6.283); c.set_source(g); c.fill()
def draw(f):
    T = f / FPS
    c.set_source(bg); c.paint(); c.set_source(vig); c.paint()
    # guides: pivot line and amplitude edges
    c.set_dash([10, 14]); c.set_line_width(2)
    for gx, al in ((CX, 0.22), (CX - AMP, 0.10), (CX + AMP, 0.10)):
        c.move_to(gx, Y0 - 60); c.line_to(gx, Y1 + 60); c.set_source_rgba(0.8, 1, 0.95, al); c.stroke()
    c.set_dash([])
    final = T >= TEND_SIM
    # ghost ribbons
    for j in range(7, 0, -1):
        px = xs(T - j * 0.045)
        spline(px, YS); c.set_line_width(3); c.set_source_rgba(*ACC, 0.05 + 0.02 * (7 - j)); c.stroke()
    px = xs(T)
    glow = 0.18 + (0.5 * math.exp(-(T - TEND_SIM) * 1.5) if final else 0)
    spline(px, YS); c.set_line_width(18); c.set_source_rgba(*ACC, glow * 0.5); c.stroke()
    spline(px, YS); c.set_line_width(3.5); c.set_source_rgba(*ACC, 0.75); c.stroke()
    # strings + pivots
    for k in range(N):
        c.arc(CX, YS[k], 5, 0, 6.283); c.set_source_rgba(0.85, 0.95, 0.92, 0.6); c.fill()
        c.move_to(CX, YS[k]); c.line_to(px[k], YS[k]); c.set_line_width(2); c.set_source_rgba(0.95, 0.9, 0.8, 0.35); c.stroke()
    # ping rings at right turn
    t = min(max(0, T - T0), TCYC)
    for k in range(N):
        if T < T0: break
        since = (t * FREQ[k] % 1) / FREQ[k]
        if final: since = T - TEND_SIM
        if since < 0.35:
            r = 24 + since * 160; a = 0.6 * (1 - since / 0.35)
            c.arc(px[k], YS[k], r, 0, 6.283); c.set_line_width(3); c.set_source_rgba(*COLS[k], a); c.stroke()
    for k in range(N): bob(px[k], YS[k], COLS[k])
    # ---- text ----
    if T < 3.6:
        a = ease((3.6 - T) / 0.4)
        text("18 PENDULUMS", W / 2, 205, 104, (1, 0.93, 0.78, a), 1)
        text("each one a little shorter than the last", W / 2, 285, 44, (*ACC, a), 0)
    else:
        a = ease((T - 3.6) / 0.4)
        text("18 PENDULUMS · 18 LENGTHS", W / 2, 175, 48, (1, 0.93, 0.78, a * 0.9), 1)
    for m, lab in ((4, "4 GROUPS"), (3, "3 GROUPS"), (2, "2 GROUPS")):
        tm = T0 + TCYC / m
        popup(T, tm - 0.6, tm + 0.9, lab, 330, 76, ACC)
    popup(T, 15.4, 18.0, "…TOTAL CHAOS?", 330, 76, (1, 0.62, 0.45))
    if 18.3 <= T < 23.2:
        a = ease((T - 18.3) / 0.3) * ease((23.2 - T) / 0.3)
        text("WILL THEY EVER", W / 2, 300, 84, (1, 0.93, 0.78, a), 1)
        text("LINE UP AGAIN?", W / 2, 395, 84, (1, 0.93, 0.78, a), 1)
    for i, n in enumerate(("3", "2", "1")):
        popup(T, TEND_SIM - 3 + i, TEND_SIM - 2.05 + i, n, 360, 150, ACC)
    if final:
        popup(T, TEND_SIM, THOLD + 0.6, "BACK IN LINE!", 320, 110, (1, 0.93, 0.78))
    # bottom counter
    tt = min(max(0, T - T0), TCYC)
    text(f"{tt:4.1f} s", 120, 1720, 64, (1, 0.93, 0.78, 1), 1, anchor='l')
    text(f"LONGEST  {int(tt*FREQ[0]+1e-6):2d}/{N0} swings", W - 110, 1695, 38, (*COLS[0], 1), 1, anchor='r', outline=False)
    text(f"SHORTEST  {int(tt*FREQ[-1]+1e-6):2d}/{N0+N-1} swings", W - 110, 1745, 38, (*COLS[-1], 1), 1, anchor='r', outline=False)
    bw = W - 220; c.rectangle(110, 1790, bw, 10); c.set_source_rgba(1, 1, 1, 0.12); c.fill()
    c.rectangle(110, 1790, bw * tt / TCYC, 10); c.set_source_rgba(*ACC, 0.9); c.fill()
    if T > THOLD:
        c.set_source_rgba(0, 0, 0, ease((T - THOLD) / (TEND - THOLD))); c.paint()

if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        for s in sys.argv[3:]:
            draw(int(float(s) * FPS)); surf.write_to_png(f"{sys.argv[2]}/f_{s}.png")
    else:
        out = sys.argv[2]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for f in range(NF):
            draw(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait(); print('frames', NF)

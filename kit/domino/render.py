import numpy as np, cairo, subprocess, sys, math, random
from sim import *
T_FIN = T_END + 1.2; T_OUT = T_END + 5.2; NF = int(round(T_OUT * FPS))
GY = 1450; SMAX = 70.0
D = np.array([-0.42, 0.30])            # oblique depth direction (world, up-left)
rnd = random.Random(7)
PIPS = [(rnd.randint(1, 6), rnd.randint(0, 6)) for _ in range(N)]
PIPS[-1] = (6, 6)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
# ---------- camera ----------
def raw_target(T):
    k = int(np.searchsorted(start, T, side='right')) - 1; k = max(k, 0)
    def tg(j):
        if j >= N - 1:
            j = N - 1; s = min(SMAX, 760 / h[j]); cx = piv[j] + 0.36 * h[j]; return math.log(s), cx
        s = min(SMAX, 0.60 * 1180 / h[j + 1]); cx = 0.5 * (back[j] + piv[j + 1]) + 0.1 * h[j]
        return math.log(s), cx
    a = tg(k); b = tg(k + 1)
    if k < N - 1:
        dur = start[k + 1] - start[k]; u = ease((T - start[k]) / dur)
    else: u = 0
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u)
L0, L1 = -3.0, piv[-1] + h[-1] * 1.05
WIDE = (math.log(980 / (L1 - L0)), 0.5 * (L0 + L1))
R0 = start[12] - 0.1           # reveal window
dts = 1 / FPS; cam = []; ls, cx = raw_target(0)
for f in range(NF):
    T = f / FPS; tl, tc = raw_target(T); a = 1 - math.exp(-dts / 0.28)
    ls += (tl - ls) * a; cx += (tc - cx) * a
    wv = ease((T - R0) / 0.7) * (1 - ease((T - R0 - 2.4) / 0.8))
    wv = max(wv, ease((T - T_FIN) / 1.6))
    cam.append((lerp(ls, WIDE[0], wv), lerp(cx, WIDE[1], wv), wv))
# ---------- events ----------
hits = [(start[i], i) for i in range(N)] + [(T_END, N)]
def shake(T):
    ox = oy = 0.0
    for t0, i in hits:
        if T < t0 or i < 13: continue
        amp = (4 + 2.2 * (i - 13)) if i < N else 34
        e = math.exp(-(T - t0) * 7); ox += amp * e * math.sin((T - t0) * 71); oy += amp * e * math.sin((T - t0) * 53 + 1)
    return ox, oy
dust = []
for j in range(260):
    xx = piv[-1] + rnd.uniform(0.05, 1.05) * h[-1]
    dust.append((xx, rnd.uniform(-1, 1), rnd.uniform(0.04, 0.16) * h[-1], rnd.uniform(0.02, 0.06) * h[-1], rnd.uniform(0.0, 0.25)))
# ---------- drawing ----------
sky = cairo.LinearGradient(0, 0, 0, GY)
sky.add_color_stop_rgb(0, 0.38, 0.62, 0.84); sky.add_color_stop_rgb(0.7, 0.72, 0.85, 0.93); sky.add_color_stop_rgb(1, 0.99, 0.91, 0.78)
gnd = cairo.LinearGradient(0, GY, 0, H)
gnd.add_color_stop_rgb(0, 0.86, 0.68, 0.45); gnd.add_color_stop_rgb(1, 0.62, 0.44, 0.27)
def text(s, x, y, size, rgba, weight=1, maxw=W - 110, stroke=(0.08, 0.10, 0.20)):
    c.select_font_face("Inter", 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    c.move_to(x - e.width / 2 - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(*stroke, 0.8 * rgba[3]); c.set_line_width(max(6, size * 0.16)); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
def popup(T, t0, t1, msg, y, size, col, weight=1):
    if T < t0 or T > t1: return
    a = ease((T - t0) / 0.22) * ease((t1 - T) / 0.3); sc = 1 + 0.22 * (1 - ease((T - t0) / 0.2))
    text(msg, W / 2, y, int(size * sc), (*col, a), weight)
def draw(f):
    T = f / FPS; lsc, cxw, wv = cam[f]; s = math.exp(lsc); ox, oy = shake(T)
    def P(p): return (W / 2 + (p[0] - cxw) * s + ox, GY - p[1] * s + oy)
    c.set_source(sky); c.paint()
    c.arc(800, 470, 120, 0, 6.283); c.set_source_rgba(1, 0.97, 0.85, 0.55); c.fill()
    c.arc(800, 470, 82, 0, 6.283); c.set_source_rgba(1, 0.99, 0.93, 0.9); c.fill()
    c.rectangle(0, GY + oy, W, H); c.set_source(gnd); c.fill()
    c.rectangle(0, GY + oy - 3, W, 6); c.set_source_rgba(0.45, 0.30, 0.18, 0.8); c.fill()
    # ruler ticks (cm scale): 1 / 10 / 100 units
    c.select_font_face("Inter", 0, 1)
    for step, lab in ((1, '1 cm'), (10, '10 cm'), (100, '1 m')):
        sp = step * s
        if sp < 14: continue
        al = min(1, (sp - 14) / 40) * 0.7
        x0 = math.floor((cxw - W / 2 / s) / step) * step
        xx = x0; cnt = 0
        while xx < cxw + W / 2 / s + step and cnt < 400:
            X, Y = P((xx, 0)); ln = 10 + 26 * min(1, sp / 300)
            c.move_to(X, GY + oy + 4); c.line_to(X, GY + oy + 4 + ln); c.set_line_width(2 + 2 * min(1, sp / 300))
            c.set_source_rgba(0.35, 0.22, 0.12, al); c.stroke(); xx += step; cnt += 1
        if 180 < sp < 900:
            c.set_font_size(30); c.set_source_rgba(0.30, 0.18, 0.10, al)
            X, _ = P((x0 + step, 0)); X2, _ = P((x0 + 2 * step, 0))
            e = c.text_extents(lab); c.move_to((X + X2) / 2 - e.width / 2, GY + oy + 92); c.show_text(lab)
            c.move_to(X, GY + oy + 82); c.line_to(X2, GY + oy + 82); c.set_line_width(2); c.stroke()
    ang, k = angles(T)
    # marble
    mt = min(T, T_HIT0); mr = 0.32; mx = back[0] - mr - (T_HIT0 - mt) * 5.0 - max(0, T - T_HIT0) * 0.0
    if T > T_HIT0: mx = back[0] - mr - (T - T_HIT0) * 0.6
    X, Y = P((mx, mr)); rr = mr * s
    if rr > 0.8:
        g = cairo.RadialGradient(X - rr * 0.35, Y - rr * 0.4, rr * 0.1, X, Y, rr)
        g.add_color_stop_rgb(0, 1, 0.75, 0.75); g.add_color_stop_rgb(0.6, 0.90, 0.20, 0.25); g.add_color_stop_rgb(1, 0.45, 0.05, 0.1)
        c.arc(X, Y, rr, 0, 6.283); c.set_source(g); c.fill()
    # dominoes: right to left
    for i in range(N - 1, -1, -1):
        hh = h[i] * s
        if hh < 0.6: continue
        phi = ang[i]; pv = np.array([piv[i], 0.0]); u = uvec(phi); w = wvec(phi)
        X0, _ = P(pv)
        if X0 < -h[i] * s * 1.2 - 50 or X0 - h[i] * s * 0.3 > W + 60: continue
        fr = [pv, pv + h[i] * u, pv + h[i] * u - th[i] * w, pv - th[i] * w]   # front(side) face
        dd = D * dep[i]
        faces = []
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            n = fr[b] - fr[a]; n = np.array([n[1], -n[0]])   # outward (clockwise order)
            if np.dot(n, D) > 0: faces.append((a, b))
        for a, b in faces:
            q = [fr[a], fr[b], fr[b] + dd, fr[a] + dd]
            c.move_to(*P(q[0]))
            for p in q[1:]: c.line_to(*P(p))
            c.close_path()
            big = (a, b) == (2, 3)
            col = (0.11, 0.11, 0.14) if big else (0.30, 0.30, 0.36)
            if i == N - 1: col = (0.16, 0.10, 0.08) if big else (0.40, 0.28, 0.18)
            c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgba(0, 0, 0, 0.5); c.set_line_width(max(0.5, min(2, hh * 0.01))); c.stroke()
            if big and hh > 18:
                A = fr[3]; ea = dd; eb = fr[2] - fr[3]   # depth axis, height axis (bottom->top)
                def Q(a_, b_): return P(A + a_ * ea + b_ * eb)
                c.move_to(*Q(0.12, 0.5)); c.line_to(*Q(0.88, 0.5))
                c.set_source_rgba(0.85, 0.82, 0.75, 0.8); c.set_line_width(max(1, hh * 0.008)); c.stroke()
                pipcol = (1.0, 0.80, 0.30) if i == N - 1 else (0.97, 0.95, 0.90)
                LAY = {0: [], 1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)], 4: [(0, 0), (0, 2), (2, 0), (2, 2)],
                       5: [(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)], 6: [(0, 0), (0, 2), (1, 0), (1, 2), (2, 0), (2, 2)]}
                for half, nval in ((0, PIPS[i][0]), (1, PIPS[i][1])):
                    for r_, c_ in LAY[nval]:
                        aa = 0.25 + 0.25 * c_; bb = half * 0.5 + 0.11 + 0.14 * r_
                        c.save(); M = cairo.Matrix(*(np.array(P(A + ea) ) - np.array(P(A))), *(np.array(P(A + eb)) - np.array(P(A))), *P(A + aa * ea + bb * eb))
                        c.transform(M); c.scale(0.13, 0.065); c.arc(0, 0, 1, 0, 6.283); c.restore()
                        c.set_source_rgb(*pipcol); c.fill()
        c.move_to(*P(fr[0]))
        for p in fr[1:]: c.line_to(*P(p))
        c.close_path(); c.set_source_rgb(*((0.22, 0.22, 0.27) if i < N - 1 else (0.30, 0.20, 0.12))); c.fill_preserve()
        c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(max(0.5, min(2, hh * 0.01))); c.stroke()
    # dust
    if T > T_END:
        dt = T - T_END
        for xx, sd, rise, rad, dl in dust:
            u_ = dt - dl
            if u_ <= 0: continue
            X, Y = P((xx + sd * u_ * 0.05 * h[-1], rad * 0.5 + rise * (1 - math.exp(-u_ * 2))))
            al = 0.45 * math.exp(-u_ * 0.9); rr = rad * s * (1 + u_ * 0.8)
            c.arc(X, Y, rr, 0, 6.283); c.set_source_rgba(0.93, 0.82, 0.64, al); c.fill()
    # ---------- text ----------
    popup(T, 0.0, 4.5, "EACH DOMINO IS", 205, 74, (1, 1, 1))
    popup(T, 0.0, 4.5, "1.3× BIGGER THAN THE LAST", 300, 74, (1.0, 0.86, 0.36))
    popup(T, R0 + 0.5, R0 + 3.1, "THE LAST ONE IS 247× BIGGER", 250, 70, (1.0, 0.86, 0.36))
    popup(T, start[N - 4], start[N - 1] + 1.6, "WILL THE GIANT FALL?", 260, 92, (1, 1, 1))
    popup(T, T_END + 0.05, T_END + 1.6, "TIMBER!", 300, 140, (1.0, 0.86, 0.36))
    popup(T, T_FIN + 0.9, T_OUT, "1 CM  →  2.5 M", 230, 96, (1, 1, 1))
    popup(T, T_FIN + 1.3, T_OUT, "22 dominoes · 1 chain reaction", 330, 52, (1.0, 0.86, 0.36), 0)
    # counter
    if T < T_FIN + 0.4:
        kk = max(k, 0) + (1 if k >= 0 else 0)
        al = 1 - ease((T - T_FIN) / 0.4)
        text(f"DOMINO {max(kk,1)} / {N}", W / 2, 1700, 62, (1, 1, 1, al))
        text(f"SIZE ×{h[max(k,0)]:.1f}", W / 2, 1785, 48, (1.0, 0.86, 0.36, al))
    # fades
    if T > T_OUT - 0.9:
        c.set_source_rgba(0, 0, 0, ease((T - (T_OUT - 0.9)) / 0.9)); c.paint()
if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        for t in map(float, sys.argv[2:]):
            draw(int(t * FPS)); surf.write_to_png(f'/tmp/claude-0/kf_{t:05.1f}.png')
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(NF):
        draw(f); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait()

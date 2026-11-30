import numpy as np, cairo, subprocess, sys, math, pickle, random
FPS = 30; W, H = 1080, 1920; GY = 1560
m = pickle.load(open(sys.argv[1], 'rb')); mode = sys.argv[2]   # 'video' out.mp4 | 'stills' prefix f1,f2..
fr = m['frames']; NB = m['NB']; binfo = m['blocks']; SW = m['SW']; PY = m['PY']
BW, BH = 64, 40; NF = len(fr); T_OUT = NF / FPS
PAL = [(0.56, 0.89, 0.77), (1.0, 0.70, 0.54), (0.73, 0.64, 1.0), (1.0, 0.88, 0.54)]
def bcol(r): return PAL[(r // 4) % 4] if r < 28 else (1.0, 0.45, 0.55)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
TXT = m.get('texts', {'pops': []}); DT = m['down_t']; T_SURV = TXT.get('surv', 99); SLOW = TXT.get('slow', (99, 0))
bg = cairo.LinearGradient(0, 0, 0, GY)
bg.add_color_stop_rgb(0, 0.05, 0.13, 0.17); bg.add_color_stop_rgb(1, 0.11, 0.27, 0.29)
gr = cairo.LinearGradient(0, GY, 0, H); gr.add_color_stop_rgb(0, 0.16, 0.18, 0.22); gr.add_color_stop_rgb(1, 0.07, 0.08, 0.10)
def text(s, x, y, size, rgba, weight=1, maxw=W - 110):
    c.select_font_face("Inter", 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    c.move_to(x - e.width / 2 - e.x_bearing, y); c.text_path(s)
    c.set_source_rgba(0.02, 0.06, 0.08, 0.85 * rgba[3]); c.set_line_width(max(6, size * 0.17)); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
def popup(T, t0, t1, msg, y, size, col, weight=1):
    if T < t0 or T > t1: return
    a = ease((T - t0) / 0.2) * ease((t1 - T) / 0.3); sc = 1 + 0.25 * (1 - ease((T - t0) / 0.18))
    text(msg, W / 2, y, int(size * sc), (*col, a), weight)
hits = m['hits']                 # frame-times of ball impacts with strength
def shake(T):
    ox = oy = 0.0
    for t0, amp in hits:
        if T < t0: continue
        e = math.exp(-(T - t0) * 6); ox += amp * e * math.sin((T - t0) * 67); oy += amp * e * math.sin((T - t0) * 51 + 1)
    return ox, oy
rnd = random.Random(5)
stars = [(rnd.uniform(0, W), rnd.uniform(0, GY - 300), rnd.uniform(0.6, 1.8), rnd.uniform(0, 6)) for _ in range(90)]
def ball(x, y, R, lab, a=1.0):
    g = cairo.RadialGradient(x - R * 0.35, y - R * 0.4, R * 0.1, x, y, R)
    g.add_color_stop_rgba(0, 0.62, 0.66, 0.72, a); g.add_color_stop_rgba(1, 0.17, 0.19, 0.24, a)
    c.arc(x, y, R, 0, 6.2832); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(0.04, 0.05, 0.07, a); c.set_line_width(3); c.stroke()
    c.select_font_face("Inter", 0, 1); fs = R * 0.42 if len(lab) < 6 else R * 0.34
    c.set_font_size(fs); e = c.text_extents(lab); c.move_to(x - e.width / 2 - e.x_bearing, y + e.height / 2)
    c.set_source_rgba(1, 0.86, 0.35, a); c.show_text(lab)
def chain(x0, y0, x1, y1, a=1.0):
    L = math.hypot(x1 - x0, y1 - y0); n = int(L / 22); ang = math.atan2(y1 - y0, x1 - x0)
    c.save(); c.translate(x0, y0); c.rotate(ang)
    for k in range(n):
        c.save(); c.translate(k * 22 + 11, 0)
        c.scale(1, 0.45 if k % 2 else 1.0)
        c.arc(0, 0, 9, 0, 6.2832) if k % 2 else None
        if k % 2: c.set_source_rgba(0.55, 0.6, 0.66, a); c.set_line_width(4); c.stroke()
        else:
            c.rectangle(-12, -6, 24, 12); c.set_source_rgba(0.75, 0.79, 0.84, a); c.set_line_width(4); c.stroke()
        c.restore()
    c.restore()
def draw(f):
    d = fr[f]; T = d['T']; ox, oy = shake(T)
    c.set_source(bg); c.paint()
    for x, y, r, ph in stars:
        c.arc(x, y, r, 0, 6.283); c.set_source_rgba(0.8, 0.95, 1, 0.25 + 0.2 * math.sin(T * 1.5 + ph)); c.fill()
    # faint blueprint grid
    c.set_line_width(1); c.set_source_rgba(0.6, 0.9, 0.95, 0.05)
    for gx in range(0, W, 60): c.move_to(gx + 0.5, 0); c.line_to(gx + 0.5, GY)
    for gy in range(GY, 0, -60): c.move_to(0, gy + 0.5); c.line_to(W, gy + 0.5)
    c.stroke()
    c.save(); c.translate(ox, oy)
    c.rectangle(-60, GY, W + 120, H); c.set_source(gr); c.fill()
    c.rectangle(-60, GY - 2, W + 120, 5); c.set_source_rgb(1, 0.82, 0.3); c.fill()
    # blocks
    hl = ease((T - T_SURV) / 0.6)
    order = [k for k in range(NB) if DT[k] is not None] + [k for k in range(NB) if DT[k] is None]
    for k in order:
        x, y, a = d['blocks'][k]
        w, r = binfo[k]; col = bcol(r); surv = DT[k] is None
        al = 1 - 0.5 * hl if not surv else 1.0
        c.save(); c.translate(x, GY - y); c.rotate(-a)
        c.rectangle(-w / 2 + 1, -BH / 2 + 1, w - 2, BH - 2); c.set_source_rgba(*col, al); c.fill_preserve()
        c.set_source_rgba(col[0] * 0.45, col[1] * 0.45, col[2] * 0.5, al); c.set_line_width(2.5); c.stroke()
        c.rectangle(-w / 2 + 5, -BH / 2 + 5, w - 10, 5); c.set_source_rgba(1, 1, 1, 0.35 * al); c.fill()
        if surv and hl > 0:
            pul = 0.65 + 0.35 * math.sin((T - T_SURV) * 6)
            c.rectangle(-w / 2 + 1, -BH / 2 + 1, w - 2, BH - 2); c.set_source_rgba(1, 1, 0.9, 0.95 * hl * pul); c.set_line_width(5); c.stroke()
        c.restore()
    # balls
    for i, x, y, a in d['balls']:
        s = SW[i]; chain(s['px'], GY - PY, x, GY - y); ball(x, GY - y, s['R'], s['lab'])
    for i, s in enumerate(SW):           # retract animation
        rt = m['ret_frameT'][i]
        if rt is not None and rt <= T < rt + 0.9:
            u = ease((T - rt) / 0.9); x, y = s['ret_pos']; yy = y + u * 1400
            chain(s['px'], GY - PY, x, GY - yy); ball(x, GY - yy, s['R'], s['lab'])
    c.restore()
    for i, x, y, a in d['balls']:
        R = SW[i]['R']; sy = GY - y
        fh = m['first_hit'][i]
        if x < -R * 0.6 and sy > 60 and (fh is None or T < fh):
            al = min(1, (-R * 0.6 - x) / 80)
            c.move_to(22, sy); c.line_to(62, sy - 30); c.line_to(62, sy + 30); c.close_path()
            c.set_source_rgba(1, 0.82, 0.3, al); c.fill()
            c.select_font_face("Inter", 0, 1); c.set_font_size(34); c.move_to(76, sy + 12); c.set_source_rgba(1, 0.82, 0.3, al); c.show_text(SW[i]['lab'])
    if SLOW[0] <= T < SLOW[0] + SLOW[1]:
        al = ease((T - SLOW[0]) / 0.2) * ease((SLOW[0] + SLOW[1] - T) / 0.2)
        c.arc(830, 120, 12, 0, 6.283); c.set_source_rgba(1, 0.3, 0.3, al * (0.6 + 0.4 * math.sin(T * 12))); c.fill()
        c.select_font_face("Inter", 0, 1); c.set_font_size(40); c.move_to(854, 134); c.set_source_rgba(1, 1, 1, al); c.show_text('SLOW-MO')
    # HUD
    for (t0, t1, msg, y, size, col) in TXT['pops']:
        popup(T, t0, t1, msg, y, size, col)
    nd = d['ndown']; cnt = f"BLOCKS DOWN  {nd} / {NB}"
    a = ease(T / 0.3)
    c.rectangle(170, 1690, 740, 110); c.set_source_rgba(0, 0, 0, 0.35 * a); c.fill()
    text(cnt, W / 2, 1765, 58, (1, 1, 1, a))
    bar = nd / NB; c.rectangle(200, 1810, 680 * bar, 10); c.set_source_rgba(1, 0.82, 0.3, a); c.fill()
    fo = ease((T - (T_OUT - 1.2)) / 1.1)
    if fo > 0: c.set_source_rgba(0, 0, 0, fo); c.paint()
if mode == 'video':
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', sys.argv[4], '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', sys.argv[3]], stdin=subprocess.PIPE)
    for f in range(NF):
        draw(f); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait()
else:
    for t in sys.argv[4].split(','):
        f = min(NF - 1, int(float(t) * FPS)); draw(f); surf.write_to_png(f"{sys.argv[3]}_{t}.png")

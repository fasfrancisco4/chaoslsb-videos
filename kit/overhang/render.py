"""Harmonic-series block overhang with no glue: 1 -> 4 -> 31 -> 227 -> 272,400,600 blocks (10 lengths).
usage: render.py keys OUTDIR t1 ... | video OUT.mp4"""
import numpy as np, cairo, subprocess, sys, math, wave, os
from scipy.signal import butter, sosfilt
W, H, FPS = 1080, 1920, 30; SR = 48000; FONT = "Inter"
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def seg(T, a, b): return ease((T - a) / (b - a))
def fade(T, a, b=None, d=0.2): return seg(T, a, a + d) * (1 - seg(T, b - d, b) if b else 1)
def mix(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))
def text(s, x, y, size, rgb, a=1, anchor='c', maxw=W - 110, out=None):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    ox = {'c': e.width / 2, 'l': 0, 'r': e.width}[anchor]
    c.move_to(x - ox - e.x_bearing, y); c.text_path(s)
    if out: c.set_source_rgba(*out, a); c.set_line_width(size * 0.22); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
def rr(x, y, w, h, r):
    r = min(r, w / 2, h / 2); c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def label(s, cx, cy, size, bg, fg, a=1, pad=34):
    if a <= 0.01: return
    c.select_font_face(FONT, 0, 1); c.set_font_size(size); w = min(c.text_extents(s).width, W - 170)
    rr(cx - w / 2 - pad, cy - size * 0.8, w + 2 * pad, size * 1.6, size * .8); c.set_source_rgba(*bg, a); c.fill()
    text(s, cx, cy + size * 0.36, size, fg, a, maxw=w)
def countdown(T, t0, n, x, y, r, rgb, fg):
    u = (T - t0) / n
    if not 0 <= u < 1: return
    c.set_source_rgba(*rgb, .25); c.set_line_width(14); c.new_sub_path(); c.arc(x, y, r, 0, 7); c.stroke()
    c.set_source_rgb(*rgb); c.new_sub_path(); c.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - u)); c.stroke()
    text(str(n - int(u * n)), x, y + r * .36, r, fg)
# ---- audio helpers ----
rg = np.random.default_rng(3)
def tt(d): return np.arange(int(d * SR)) / SR
def bp(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
class Mix:
    def __init__(s, dur): s.N = int(dur * SR); s.L = np.zeros(s.N); s.R = np.zeros(s.N)
    def add(s, x, t, g=1., pan=0.):
        i = int(t * SR); x = x[:max(0, s.N - i)]
        if len(x) == 0 or i < 0: return
        s.L[i:i + len(x)] += x * g * math.cos((pan + 1) * math.pi / 4); s.R[i:i + len(x)] += x * g * math.sin((pan + 1) * math.pi / 4)
    def save(s, path, fo=.7):
        S = np.stack([s.L, s.R], 1); d = int(.11 * SR); S[d:] += .16 * S[:-d, ::-1]
        S /= np.percentile(np.abs(S), 99.8); S = np.tanh(S * 1.1); S *= .84 / np.abs(S).max(); k = int(fo * SR); S[-k:] *= np.linspace(1, 0, k)[:, None]
        with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32767).astype(np.int16).tobytes())
# ================= OVERHANG =================
TEND = 29.8; CUT, SKIP = 8.2, 1.2             # skip one waltz bar of hold
TH = 0.12                                  # block thickness / length (20 cm x 2.4 cm)
HN = np.concatenate([[0], np.cumsum(1 / np.arange(1, 4001))])
def D(n):
    if n <= 4000: i = int(n); return (HN[i] + (n - i) * (HN[min(i + 1, 4000)] - HN[i])) / 2
    return (math.log(n) + 0.5772156649 + 1 / (2 * n)) / 2
NMAX = 272400600
INK = (.17, .13, .27); BG1 = (.86, .82, .97); BG2 = (.98, .90, .93); PINK = (.93, .20, .42); TEAL = (.02, .52, .52); WHITE = (1, 1, 1); GOLD = (1, .80, .25)
PAL = [(.95, .36, .38), (.99, .66, .24), (.98, .85, .36), (.36, .75, .52), (.27, .61, .86), (.58, .42, .82)]
TIP = 1.7; BACK = 3.2
def nblocks(T):
    if T < 3.8: return 1.
    if T < 6.8: return min(4., 1 + (T - 3.8))
    if T < 13.4: return 4.
    if T < 16.4: u = (T - 13.4) / 3; return min(31., 4 * (31 / 4) ** (u ** .85))
    if T < 17.9: return 31.
    if T < 21.2: u = (T - 17.9) / 3.3; return 31 * (227 / 31) ** ease(u)
    if T < 22.9: return 227.
    if T < 27.2: u = (T - 22.9) / 4.3; return 227 * (NMAX / 227) ** (ease(u) * .6 + u * .4)
    return float(NMAX)
def view(n, T):
    S = min(400, 490 / D(n), 830 / (n * TH))
    y0 = 1180 + 150 * seg(400 - S, 0, 180); x0 = 430
    e = seg(T, 22.9, 26.6); return S * (1 - .06 * e), x0 + 60 * e, y0 - 90 * e
# tipping of the single block pushed to 0.60: rotates around the edge, then free fall
def tip_sim():
    dt = 1 / 600; th = .01; w = 0.; out = []; g = 12.; d = .10; I = 1 / 12 + d * d; st = None
    for i in range(int(2 * 600)):
        if th < .95: w += g * d * math.cos(th) / I * dt; th += w * dt; cx = d * math.cos(th); cy = -d * math.sin(th); v = [-d * math.sin(th) * w + .25, -d * math.cos(th) * w]; p = [cx, cy]
        else: v[1] -= g * dt; p[0] += v[0] * dt; p[1] += v[1] * dt; th += w * dt
        out.append((p[0], p[1], th))
    return out
TIPS = tip_sim()
def block(x, y, w, h, rgb, lw=4):
    c.set_source_rgb(*rgb)
    if h < 7: c.rectangle(x, y, w, h + .4); c.fill(); return
    rr(x, y, w, h, h * .18); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(min(lw, h * .1)); c.stroke()
    c.set_source_rgba(1, 1, 1, .35); c.rectangle(x + h * .3, y + h * .17, w - h * .6, h * .14); c.fill()
def hline(y, s, a, col):
    if a <= .01 or y < 430 or y > 1200: return
    a *= seg(y, 430, 500) * (1 - seg(y, 1120, 1200))
    c.set_source_rgba(*col, .6 * a); c.set_line_width(3); c.set_dash([14, 12]); c.move_to(560, y); c.line_to(700, y); c.stroke(); c.set_dash([])
    text(s, 715, y + 12, 34, col, a, 'l', 300)
def frame(T):
    if T >= CUT: T += SKIP
    n = nblocks(T); S, x0, y0 = view(n, T); ni = int(n); m = S / .2          # px per metre
    sky = seg(T, 23.2, 26.2); fg = mix(INK, WHITE, sky)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *mix(BG1, (.03, .03, .12), sky)); g.add_color_stop_rgb(1, *mix(BG2, (.13, .12, .33), sky)); c.set_source(g); c.paint()
    if sky > 0:
        r = np.random.default_rng(8)
        for _ in range(150):
            X, Y, q = r.uniform(0, W), r.uniform(0, 1500), r.uniform(1, 3); c.set_source_rgba(1, 1, 1, sky * r.uniform(.3, .9)); c.arc(X, Y, q, 0, 7); c.fill()
    # ground / Earth: table top is 0.8 m high
    gy = y0 + .8 * m; Rp = 6.371e6 * m
    c.set_source_rgb(*mix((.72, .66, .88), (.16, .48, .78), sky))
    if Rp > 60000: c.rectangle(0, gy, W, H); c.fill()
    else:
        c.save(); c.arc(x0, gy + Rp, Rp, 0, 7); c.clip(); c.paint()
        k = Rp / 877; c.set_source_rgb(.34, .72, .45)
        for X, Y, a, b, q in ((-330, 320, 230, 130, .5), (170, 250, 260, 110, -.2), (380, 520, 150, 190, .3), (-90, 640, 200, 120, 0)):
            c.save(); c.translate(x0 + X * k, gy + Y * k); c.rotate(q); c.scale(a * k, b * k); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
        c.restore(); c.set_source_rgba(.6, .85, 1, .35); c.set_line_width(22); c.arc(x0, gy + Rp, Rp + 11, 0, 7); c.stroke()
    # table
    if S > 1.5:
        tw = max(700, 0) if S > 200 else 2.6 * S; c.set_source_rgb(.36, .26, .42)
        rr(x0 - max(tw, 2.6 * S), y0, max(tw, 2.6 * S), .30 * S, .04 * S); c.fill(); c.set_source_rgb(.28, .19, .34); c.rectangle(x0 - .75 * S, y0 + .28 * S, .3 * S, 4 * S); c.fill(); c.rectangle(x0 - 2.3 * S, y0 + .28 * S, .3 * S, 4 * S); c.fill()
    # edge line
    top = y0 - n * TH * S
    if T < 22.9:
        c.set_source_rgba(*INK, .45); c.set_line_width(4); c.set_dash([12, 12]); c.move_to(x0, y0); c.line_to(x0, top - 70); c.stroke(); c.set_dash([])
    # blocks
    hh = TH * S
    if T < BACK:
        if T < TIP: r = .5 - .3 * (1 - seg(T, 0, 1.0)) + .10 * seg(T, 1.35, TIP); block(x0 + (r - 1) * S, y0 - hh, S, hh, PAL[0]); over = r
        else:
            X, Y, th = TIPS[min(len(TIPS) - 1, int((T - TIP) * 600))]; c.save(); c.translate(x0 + X * S, y0 - Y * S); c.rotate(th); block(-S / 2, -hh, S, hh, PAL[0]); c.restore(); over = 0
        top = y0 - hh
    elif ni < 600 and n < 600:
        f = n - ni; a = ease(min(1, f / .5)); b = ease(max(0, (f - .5) / .5)); drop = 400 * (1 - seg(T, BACK, BACK + .35)) if T < 3.8 else 0
        shift = (b / (2 * (ni + 1))) if f > 0 else 0; lift = a if f > 0 else 0
        right = D(ni) + shift; over = right; y = y0 - (ni + lift) * hh - drop; top = y
        for k in range(1, ni + 1):
            block(x0 + (right - 1) * S, y, S, hh, PAL[(k - 1) % 6]); right -= 1 / (2 * k); y += hh
        if f > 0: block(x0 + (shift - 1 - 1.6 * (1 - a)) * S, y0 - hh, S, hh, PAL[ni % 6])
    else:
        over = D(n); w = max(7, S * 1.); g = cairo.LinearGradient(0, top, 0, y0)
        for i in range(25): g.add_color_stop_rgb(i / 24, *PAL[i % 6])
        c.set_source(g); c.move_to(x0 + over * S - w / 2, top); c.line_to(x0 + over * S + w / 2, top); c.line_to(x0 + w / 2, y0); c.line_to(x0 - w / 2, y0); c.fill()
    # overhang bracket
    if over > .03 and T < 22.9:
        yb = top - 40; x1 = x0 + over * S; c.set_source_rgb(*PINK); c.set_line_width(8); c.move_to(x0, yb); c.line_to(x1, yb); c.stroke()
        for x in (x0, x1): c.move_to(x, yb - 16); c.line_to(x, yb + 16); c.stroke()
        text(f"{over:.2f}" + (" LENGTHS" if T > 3.2 else ""), max(x0 + over * S / 2, 300), yb - 28, 50, PINK, 1)
    # ---- titles ----
    q = INK
    text("HOW FAR CAN BLOCKS", W / 2, 225, 78, q, 1 - seg(T, 9.2, 9.4)); text("HANG WITH NO GLUE?", W / 2, 315, 78, PINK, 1 - seg(T, 9.2, 9.4))
    label("HALF A LENGTH… ANY FURTHER?", W / 2, 800, 46, WHITE, INK, fade(T, .35, TIP)); label("IT FALLS!", W / 2, 800, 64, PINK, WHITE, fade(T, TIP + .25, BACK, .12))
    label("SO SLIDE MORE BLOCKS UNDER IT", W / 2, 440, 44, WHITE, INK, fade(T, 3.4, 6.7))
    a = fade(T, 6.9, 9.4)
    if a > 0: label("4 BLOCKS: THE TOP ONE IS", W / 2, 440, 46, TEAL, WHITE, a); label("100% PAST THE EDGE!", W / 2, 535, 60, PINK, WHITE, a)
    a = fade(T, 9.4, 13.4); text("HOW MANY BLOCKS", W / 2, 225, 80, q, a); text("TO REACH 2 LENGTHS?", W / 2, 315, 80, PINK, a)
    for i, (s, col) in enumerate((("A  8", PAL[4]), ("B  16", PAL[5]), ("C  31", TEAL))): label(s, 235 + 305 * i, 460, 62, col, WHITE, fade(T, 9.6 + .15 * i, 13.4))
    countdown(T, 10.3, 3, W / 2, 660, 72, PINK, INK)
    a = fade(T, 13.5, 17.7); text("31 BLOCKS" if T > 16.35 else "GOING FOR 2…", W / 2, 240, 100, TEAL if T > 16.35 else q, a); text("= 2 LENGTHS OF THIN AIR", W / 2, 325, 54, q, fade(T, 16.4, 17.7))
    a = fade(T, 17.7, 22.8); text("227 BLOCKS" if T > 21.15 else "AND 3 LENGTHS?", W / 2, 240, 100, TEAL if T > 21.15 else PINK, a); text("= 3 LENGTHS. IT GETS HARDER…", W / 2, 325, 54, q, fade(T, 21.25, 22.8))
    a = fade(T, 22.9, 27.2); text("NOW… 10 LENGTHS?", W / 2, 240, 96, mix(PINK, GOLD, sky), a)
    for h, s in ((25, "8-STORY BUILDING"), (330, "TALLEST TOWERS"), (8849, "EVEREST"), (1e5, "EDGE OF SPACE"), (4e5, "SPACE STATION"), (2e6, "2,000 KM")): hline(gy - h * m, s, fade(T, 23.0), fg)
    a = seg(T, 27.2, 27.5)
    if a: 
        text("272,400,600 BLOCKS", W / 2, 225, 92, GOLD, a); text("a tower 6,500 km tall…", W / 2, 305, 56, WHITE, a); label("THAT LEANS JUST 2 METERS!", W / 2, 400, 54, PINK, WHITE, seg(T, 28.2, 28.4))
    # ---- counter ----
    if T > 3.2 or T < TIP:
        rr(110, 1490, W - 220, 150, 40); c.set_source_rgba(*mix(INK, (.02, .02, .08), sky), .92); c.fill()
        nn = int(n + (.5 if n < 12 else 1e-6)); text("BLOCKS", 160, 1537, 32, (.75, .7, .9), 1, 'l'); text(f"{nn:,}", 160, 1610, 64, WHITE, 1, 'l', 480)
        text("OVERHANG", W - 160, 1537, 32, (.75, .7, .9), 1, 'r'); text(f"{over:.2f}×", W - 160, 1610, 64, GOLD, 1, 'r')
    text("20 cm blocks · perfect balance, ideal bricks", W / 2, 1690, 30, fg, .65 * (fade(T, 18.5, 22.8) + seg(T, 27.5, 28)))
    c.set_source_rgba(0, 0, 0, seg(T, 30.3, 30.95)); c.paint()
def audio(path):
    M = Mix(TEND); add0 = M.add
    def add(x, t, g=1., pan=0.):
        if t < CUT or t >= CUT + SKIP: add0(x, t if t < CUT else t - SKIP, g, pan)
    M.add = add; G = 196.; maj = [0, 2, 4, 5, 7, 9, 11]
    def nt(k): return G * 2 ** ((maj[k % 7] + 12 * (k // 7)) / 12)
    def reed(f, d, vib=5.5):                # accordion-like: two detuned reeds
        t = tt(d); s = 0
        for det in (.997, 1.004):
            ph = 2 * np.pi * f * det * t + .04 * np.sin(2 * np.pi * vib * t)
            s = s + sum(np.sin(k * ph) * a for k, a in ((1, 1), (2, .45), (3, .5), (4, .18), (5, .22), (7, .08)))
        return s * .3 * np.minimum(1, t / .03) * np.minimum(1, (d - t) / .08)
    def knock(f=620, g=1): t = tt(.16); return g * (np.sin(2 * np.pi * f * t) * np.exp(-t * 48) + .6 * np.sin(2 * np.pi * f * 2.6 * t) * np.exp(-t * 70) + .4 * bp(rg.normal(0, 1, len(t)), 800, 4000) * np.exp(-t * 120))
    def thud(): t = tt(.7); return np.sin(2 * np.pi * (46 * t + 3 * (1 - np.exp(-t * 20)))) * np.exp(-t * 7)
    def slide(d): t = tt(d); return bp(rg.normal(0, 1, len(t)), 700, 2600) * np.sin(np.pi * t / d) ** .7
    # waltz bed: oom-pah-pah; chords I vi IV V
    b = .4; ch = [(0, 2, 4), (-2, 0, 2), (3, 5, 7), (1, 4, 6)]; t = 0.; bar = 0
    while t < 22.4:
        if not (TIP <= t < BACK) and not 10.2 < t < 13.3:
            k = ch[bar % 4]; M.add(reed(nt(k[0] - 7) / 1, .36), t, .5, -.2)
            for j in (1, 2):
                for q in k: M.add(reed(nt(q), .16), t + j * b, .16, .25)
            mel = [4, 6, 7, 9, 8, 7, 5, 4][bar % 8]; M.add(reed(nt(mel + 7), .75), t, .17, .1)
        t += 3 * b; bar += 1
    M.add(slide(1.), 0, .5); M.add(slide(.35), 1.35, .5)
    x = tt(1.2); M.add(np.sin(2 * np.pi * np.cumsum(700 * np.exp(-x * 1.5)) / SR) * .5 * (1 - x / 1.2), TIP + .15, .5); M.add(thud(), TIP + 1.2, 1.); M.add(knock(300), TIP + 1.2, .8); M.add(knock(500), BACK + .33, 1.)
    last = 1; f = 0
    for i in range(int(3.8 * SR / 400), int(22.9 * SR / 400)):
        T = i * 400 / SR; n = int(nblocks(T) + 1e-6)
        if n > last:
            if n <= 40 or T - f > .03: M.add(knock(420 + 520 * (n % 6) / 6 + 160 * math.log(n), 1), T, .8 if n < 32 else .45, .5 * math.sin(n)); f = T
            if n <= 4: M.add(slide(.45), T - 1.0, .35); 
            last = n
    for j, k in enumerate((7, 9, 11, 14)): M.add(reed(nt(k), 1.6 - .1 * j), 6.85 + .1 * j, .3, -.4 + .27 * j)
    for j in range(6): M.add(knock(900 if j % 2 == 0 else 640), 10.3 + j * .5, .9); 
    x = tt(3.); M.add(reed(nt(-7), 3.) * (x / 3), 10.3, .5); M.add(reed(nt(-3), 3.) * (x / 3), 10.3, .4)
    for t0 in (16.4, 21.2):
        for j, k in enumerate((7, 9, 11, 14)): M.add(reed(nt(k), 1.1), t0 + .05 * j, .3, -.4 + .27 * j)
        M.add(thud(), t0, .8)
    # zoom-out: rising glide bundle + ever faster knocks
    d = 4.3; x = tt(d); f0 = 98 * 2 ** (x / d * 2.5); s = sum(np.sin(2 * np.pi * np.cumsum(f0 * r) / SR) * a for r, a in ((1, 1), (1.5, .6), (2, .5), (3, .3), (4.02, .2))); M.add(s * (x / d) ** 1.2, 22.9, .5)
    M.add(bp(rg.normal(0, 1, len(x)), 400, 5000) * (x / d) ** 2, 22.9, .35)
    t = 22.9
    while t < 27.1: u = (t - 22.9) / d; M.add(knock(500 + 1100 * u), t, .35 + .2 * u, rg.uniform(-.7, .7)); t += .2 * (1 - u) + .035
    M.add(thud(), 27.2, 1.5)
    for k in (-7, 0, 2, 4, 7, 9, 11): M.add(reed(nt(k), 3.5, 4) * np.exp(-tt(3.5) * .6), 27.2, .24, rg.uniform(-.5, .5))
    for j, k in enumerate((14, 11, 9, 7)): M.add(reed(nt(k), .5), 28.2 + j * .2, .25)
    M.save(path)
def main():
    if sys.argv[1] == 'keys':
        od = sys.argv[2]; os.makedirs(od, exist_ok=True)
        for ts in sys.argv[3:]: frame(float(ts)); surf.write_to_png(f"{od}/k_{float(ts):05.2f}.png")
        return
    out = sys.argv[2]; wav = out + '.wav'; audio(wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(int(TEND * FPS)): frame(f / FPS); surf.flush(); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait(); os.remove(wav)
if __name__ == '__main__': main()

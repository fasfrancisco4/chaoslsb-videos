# Langton's ant, landscape extended: act 1 classic ant -> highway; act 2 4-colour turmite LLRR (symmetric growth)
# uso: python3 horizontal.py video out.mp4 | python3 horizontal.py stills t1,t2,... | python3 horizontal.py audio out.wav
import numpy as np, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.interpolate import PchipInterpolator
W, H, FPS, DUR = 1280, 720, 30, 114.0
NF = int(DUR * FPS)
N = 420
A2 = 55.0  # act 2 start
KT1 = [0, 0.5, 4, 9, 15, 22, 30, 37, 40.5, 44, 49, 53]
KS1 = [0, 1, 14, 80, 700, 2600, 5600, 8600, 9977, 10900, 12400, 13000]
KT2 = [0, 1.5, 5, 12, 18, 23, 31, 40, 48, 58]
KS2 = [0, 1, 40, 700, 15000, 201000, 201000, 600000, 1138500, 1138500]
S1 = PchipInterpolator(KT1, KS1); S2 = PchipInterpolator(KT2, KS2)
TOT1, TOT2 = KS1[-1], KS2[-1]

def run(rule, steps):
    g = np.zeros((N, N), np.int8); x = y = N // 2; d = 0; dx = [0, 1, 0, -1]; dy = [-1, 0, 1, 0]
    k = len(rule); tr = [1 if c == 'R' else -1 for c in rule]
    pos = np.zeros((steps + 1, 3), np.int32); ns = np.zeros(steps, np.int8); turns = np.zeros(steps, np.int8)
    pos[0] = (x, y, d); gl = g.tolist()
    for i in range(steps):
        s = gl[y][x]; d = (d + tr[s]) % 4; turns[i] = tr[s] > 0; s2 = (s + 1) % k; gl[y][x] = s2; ns[i] = s2
        x += dx[d]; y += dy[d]; pos[i + 1] = (x, y, d)
    return pos, ns, turns

pos1, ns1, tu1 = run('RL', TOT1)
pos2, ns2, tu2 = run('LLRR', TOT2)
BG = np.array([9, 21, 27], np.uint8)
STOPS = [(0, (120, 230, 255)), (0.35, (90, 160, 255)), (0.7, (170, 130, 255)), (1.0, (240, 140, 230))]
HWY = np.array([255, 176, 60])
def grad(u):
    for (u0, c0), (u1, c1) in zip(STOPS, STOPS[1:]):
        if u <= u1:
            f = (u - u0) / (u1 - u0); return np.array(c0) + (np.array(c1) - np.array(c0)) * f
    return np.array(STOPS[-1][1])
col1 = np.zeros((TOT1, 3), np.uint8)
for i in range(TOT1):
    c = HWY + (np.array([255, 230, 120]) - HWY) * min(1, (i - 9977) / 3000) if i >= 9977 else grad(i / 9977)
    col1[i] = c if ns1[i] else (BG * 0.7 + c * 0.3)
P2 = np.array([BG, [40, 190, 175], [255, 112, 92], [255, 226, 168]], np.uint8)
col2 = P2[ns2]
VX, VY, VW, VH = 450, 20, 810, 680
F = "/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-%s.ttf"
def font(w, s): return ImageFont.truetype(F % w, s)
fT = font('Black', 44); fH = font('ExtraBold', 40); fM = font('Bold', 26); fS = font('SemiBold', 24); fN = font('Black', 78)
WHITE = (240, 248, 250); ACC = (255, 200, 80); MINT = (110, 240, 210); CORAL = (255, 130, 105)
def steps_at(t):
    if t < A2: return 1, min(TOT1, int(S1(t)))
    return 2, min(TOT2, int(S2(min(t - A2, KT2[-1]))))
def cams_for(act):
    pos = pos1 if act == 1 else pos2
    cmin = np.minimum.accumulate(pos[:, :2], 0); cmax = np.maximum.accumulate(pos[:, :2], 0)
    return cmin, cmax
CM = {1: cams_for(1), 2: cams_for(2)}
cams = []; c = None; pa = 1
for f in range(NF):
    t = f / FPS; act, s = steps_at(t)
    if act != pa: c = None; pa = act
    lo = CM[act][0][s] - 1; hi = CM[act][1][s] + 2
    cx, cy = (lo + hi) / 2; w = max((hi - lo)[0] * 1.2, (hi - lo)[1] * 1.2 * VW / VH, 13)
    tgt = np.array([cx, cy, w], float); c = tgt if c is None else c + (tgt - c) * 0.07; cams.append(c.copy())
def fade(t, a, b, r=0.3): return max(0, min(1, (t - a) / r, (b - t) / r))
def ctext(d, txt, fnt, color, cx, y, alpha=1.0):
    tw = d.textlength(txt, font=fnt); d.text((cx - tw / 2, y), txt, font=fnt, fill=tuple(color) + (int(255 * alpha),))
PX = 225  # left panel centre
BAN1 = [(1, 4.8, ["WATCH IT", "MOVE…"], WHITE), (15, 21.5, ["PURE", "CHAOS…"], WHITE), (25.5, 36.5, ["WILL IT EVER", "FIND ORDER?"], ACC),
        (37, 40.4, ["WAIT…"], ACC), (40.5, 48.2, ["IT'S BUILDING", "A HIGHWAY!"], tuple(HWY))]
BAN2 = [(A2 + 1, A2 + 7, ["NEW RULE:", "4 COLOURS"], WHITE), (A2 + 9, A2 + 19, ["WHAT WILL", "IT DRAW?"], ACC),
        (A2 + 23, A2 + 31, ["A PERFECT", "MIRROR IMAGE!"], MINT), (A2 + 33, A2 + 45, ["AND IT KEEPS", "GROWING…"], CORAL)]
def main(frames=None, out=None):
    C = np.zeros((N, N, 3), np.uint8); C[:] = BG; done = 0; cur = 1
    pipe = None
    if out: pipe = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                     '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    last = NF - 1 if frames is None else max(frames)
    for f in range(last + 1):
        t = f / FPS; act, s = steps_at(t)
        if act != cur: C[:] = BG; done = 0; cur = act
        if s > done:
            pos, colr = (pos1, col1) if act == 1 else (pos2, col2)
            C[pos[done:s, 1], pos[done:s, 0]] = colr[done:s]; done = s
        if frames is not None and f not in frames: continue
        cx, cy, cw = cams[f]; k = cw / VW; px = 1 / k
        gx = cx - cw / 2 + (np.arange(VW) + 0.5) * k; gy = cy - VH * k / 2 + (np.arange(VH) + 0.5) * k
        ci = np.clip(np.floor(gx), 0, N - 1).astype(int); ri = np.clip(np.floor(gy), 0, N - 1).astype(int)
        view = C[ri[:, None], ci[None, :]].astype(np.float32)
        if px > 8:
            a = min(1, (px - 8) / 8) * 0.45
            m = ((gx % 1) * px < 1.6)[None, :] | ((gy % 1) * px < 1.6)[:, None]
            view[m] = view[m] * (1 - a) + np.array([4, 10, 14]) * a
        frame = np.zeros((H, W, 3), np.float32); frame[:] = BG
        frame[VY:VY + VH, VX:VX + VW] = view
        img = Image.fromarray(frame.astype(np.uint8)); d = ImageDraw.Draw(img, 'RGBA')
        d.rectangle([VX - 3, VY - 3, VX + VW + 2, VY + VH + 2], outline=(60, 90, 100, 255), width=3)
        pos = pos1 if act == 1 else pos2
        ax, ay, ad = pos[s]; sx = VX + (ax + 0.5 - (cx - cw / 2)) * px; sy = VY + (ay + 0.5 - (cy - VH * k / 2)) * px
        if VX < sx < VX + VW and VY < sy < VY + VH:
            r = max(7, px * 0.42)
            for i, al in [(3.0, 40), (2.0, 70), (1.4, 120)]: d.ellipse([sx - r * i, sy - r * i, sx + r * i, sy + r * i], fill=(255, 250, 225, al))
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 255, 255, 255))
            if px > 18:
                dv = [(0, -1), (1, 0), (0, 1), (-1, 0)][ad]; pr = (-dv[1], dv[0]); tip = (sx + dv[0] * r * 0.8, sy + dv[1] * r * 0.8)
                d.polygon([tip, (sx - dv[0] * r * 0.4 + pr[0] * r * 0.5, sy - dv[1] * r * 0.4 + pr[1] * r * 0.5),
                           (sx - dv[0] * r * 0.4 - pr[0] * r * 0.5, sy - dv[1] * r * 0.4 - pr[1] * r * 0.5)], fill=(20, 30, 40, 255))
        # left panel
        ctext(d, "1 ANT · 2 RULES" if act == 1 else "1 ANT · 4 RULES", fT, WHITE, PX, 36)
        rules = [((30, 50, 58), "on DARK → turn RIGHT"), ((120, 200, 255), "on COLOUR → turn LEFT")] if act == 1 else \
                [((30, 50, 58), "DARK → LEFT"), (tuple(P2[1]), "TEAL → LEFT"), (tuple(P2[2]), "CORAL → RIGHT"), (tuple(P2[3]), "CREAM → RIGHT")]
        y0 = 110 if act == 1 else 104
        for i, (sw, txt) in enumerate(rules):
            yy = y0 + i * (44 if act == 1 else 36); tw = d.textlength(txt, font=fM); x = PX - (tw + 44) / 2
            d.rounded_rectangle([x, yy + 3, x + 30, yy + 31], 6, fill=sw + (255,), outline=(150, 180, 190, 255), width=2)
            d.text((x + 44, yy), txt, font=fM, fill=(215, 230, 235, 255))
        ctext(d, "STEPS", fS, (130, 165, 175), PX, 530)
        ctext(d, f"{s:,}", fN, WHITE, PX, 558)
        if act == 1 and t >= 40.5: ctext(d, "HIGHWAY MODE", fS, HWY, PX, 655)
        if act == 2: ctext(d, "ROUND 2", fS, CORAL, PX, 655)
        else: ctext(d, "ROUND 1", fS, (120, 200, 255), PX, 655) if t < 40.5 else None
        for a, b, lines, colr in (BAN1 if act == 1 else BAN2):
            al = fade(t, a, b)
            if al > 0:
                hh = 50 * len(lines); top = 380 - hh / 2
                d.rounded_rectangle([30, top - 16, 420, top + hh + 16], 20, fill=(4, 12, 16, int(225 * al)), outline=tuple(colr) + (int(140 * al),), width=3)
                for j, ln in enumerate(lines): ctext(d, ln, fH, colr, PX, top + j * 50, al)
        # end cards (over viewport)
        def card(t0, t1, lines):
            al = fade(t, t0, t1, 0.5)
            if al <= 0: return
            d.rectangle([VX, VY, VX + VW, VY + VH], fill=(5, 12, 16, int(185 * al)))
            yy = VY + VH / 2 - 40 * len(lines)
            for txt, fnt, colr in lines: ctext(d, txt, fnt, colr, VX + VW / 2, yy, al); yy += fnt.size + 26
        card(48.6, 54.0, [("LANGTON'S ANT", font('Black', 62), WHITE), ("~10,000 STEPS OF CHAOS", fH, (150, 200, 255)), ("THEN ORDER. FOREVER.", fH, tuple(HWY))])
        card(A2 + 48, 200, [("4 COLOURS · LLRR", font('Black', 62), WHITE), (f"{TOT2:,} STEPS", fH, CORAL), ("PERFECT MIRROR SYMMETRY", fH, MINT), ("from 4 simple rules", fS, (160, 190, 200))])
        im = np.asarray(img).astype(np.float32)
        g = 1.0
        if t < 0.5: g = t / 0.5
        if t > DUR - 1.0: g = max(0, (DUR - t) / 1.0)
        if 53.6 < t < A2: g = min(g, max(0, (A2 - 0.2 - t) / 1.2) if t < A2 - 0.2 else 0)
        if A2 <= t < A2 + 0.6: g = min(g, (t - A2) / 0.6)
        im = (im * g).clip(0, 255).astype(np.uint8)
        if pipe: pipe.stdin.write(im.tobytes())
        else: Image.fromarray(im).save(f'still_{t:.1f}.png')
    if pipe: pipe.stdin.close(); pipe.wait()

def audio(outp):
    SR = 48000; n = int(SR * DUR); a = np.zeros(n); t = np.arange(n) / SR
    def add(x, t0):
        i = int(t0 * SR); j = min(n, i + len(x))
        if 0 <= i < n: a[i:j] += x[:j - i]
    def marimba(f, d=0.35):
        tt = np.arange(int(d * SR)) / SR
        return (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-tt * 40)) * np.exp(-tt * 11) * np.minimum(1, tt / 0.002)
    def bell(f, d=0.6):
        tt = np.arange(int(d * SR)) / SR
        return np.sin(2 * np.pi * f * tt + 1.2 * np.exp(-tt * 6) * np.sin(2 * np.pi * 3.5 * f * tt)) * np.exp(-tt * 7) * np.minimum(1, tt / 0.003)
    DOR = [0, 2, 3, 5, 7, 9, 10]
    def nf(base, k): return base * 2 ** ((12 * (k // 7) + DOR[k % 7]) / 12)
    cache = {}
    tick = 1 / 14; last = -1
    for tk in np.arange(0, DUR - 1.2, tick):
        act, s = steps_at(tk)
        key = (act, s)
        if s == last or s == 0: continue
        last = s
        if act == 1:
            x, y, _ = pos1[s]; hw = s >= 9977
            k = ((s - 9977) % 104) % 11 if hw else (x * 3 + y * 5) % 11
            k += 3 if tu1[s - 1] else 0
            f0 = nf(146.83 * (1.5 if hw else 1), k); kk = ('m', round(f0, 2))
            if kk not in cache: cache[kk] = marimba(f0)
            add(cache[kk] * 0.22, tk)
        else:
            x, y, _ = pos2[s]; k = (abs(x - N // 2) * 2 + (y * 3)) % 10 + 2 * int(ns2[s - 1])
            f0 = nf(196.0, k); kk = ('b', round(f0, 2))
            if kk not in cache: cache[kk] = bell(f0)
            add(cache[kk] * 0.16, tk)
    # pads
    def pad(fs, t0, t1, amp):
        L = int((t1 - t0) * SR); tt = np.arange(L) / SR
        e = np.minimum(1, tt / 1.5) * np.minimum(1, (t1 - t0 - tt) / 1.5)
        x = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.003 * f * tt) for f in fs) * e * amp
        add(x, t0)
    pad([73.42, 110, 146.83, 174.6], 0.3, 25, 0.035)
    pad([73.42, 110, 155.6, 174.6], 25, 40.4, 0.04)          # tension
    env = np.clip((t - 26) / 14, 0, 1) * (t < 40.4)
    a += 0.05 * env * np.sin(2 * np.pi * (55 + 25 * env) * t) * (1 + 0.4 * np.sin(2 * np.pi * 5 * t))
    pad([73.42, 110, 146.83, 185, 220], 40.5, 53.5, 0.04)
    for b in np.arange(40.5, 52.5, 0.5):
        L = int(0.3 * SR); tt = np.arange(L) / SR; add(np.sin(2 * np.pi * (60 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12) * 0.4, b)
    pad([98, 146.83, 196, 233.1], A2 + 0.5, A2 + 23, 0.035)
    pad([98, 146.83, 196, 246.9, 293.7], A2 + 23, DUR - 0.5, 0.04)
    for tt0, fs in [(40.5, [293.7, 370, 440, 587.3]), (48.6, [293.7, 349.2, 440, 523.3]), (A2 + 23, [392, 493.9, 587.3, 740]), (A2 + 48, [392, 466.2, 587.3, 698.5, 784])]:
        for j, f0 in enumerate(fs): add(bell(f0, 3.0) * 0.10, tt0 + 0.06 * j)
    rng = np.random.default_rng(5)
    for tt0 in [15, 25.5, 40.5, A2 + 1, A2 + 9, A2 + 23, A2 + 36]:
        m = int(0.6 * SR); w = np.convolve(rng.standard_normal(m), np.ones(60) / 60, 'same') * np.sin(np.linspace(0, np.pi, m)) ** 2; add(w * 0.25, tt0 - 0.3)
    fin(a, outp, SR)

def fin(a, outp, SR):
    n = len(a); t = np.arange(n) / SR; dur = n / SR
    a = a * np.clip(t / 0.5, 0, 1) * np.clip((dur - t) / 1.0, 0, 1)
    a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 10 ** (-18 / 20)
    a = np.tanh(a / 0.89) * 0.89 if np.abs(a).max() > 0.89 else a
    st = (np.stack([a, a], 1) * 32767).astype(np.int16)
    with wave.open(outp, 'w') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

if __name__ == '__main__':
    if sys.argv[1] == 'stills': main(frames=[int(float(x) * FPS) for x in sys.argv[2].split(',')])
    elif sys.argv[1] == 'audio': audio(sys.argv[2])
    else: main(out=sys.argv[2])

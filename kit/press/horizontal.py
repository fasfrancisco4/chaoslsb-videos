# Landscape "PRESS TEST": egg (brown), mystery rock -> geode, watermelon (yellow inside), tungsten cube (press breaks)
# each object: slow press + slow-motion replay of the key moment; final scoreboard.
# uso: python3 horizontal.py OUTDIR [stills t1,t2,...]   (writes OUTDIR/clip.mp4 + OUTDIR/clip.wav)
import numpy as np, cairo, subprocess, sys, os, wave, colorsys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Body, FLOOR, FPS, SUB
import scenes
OUT = sys.argv[1]; STILLS = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 and sys.argv[2] == 'stills' else None
W, H = 1280, 720
SC = 0.62; WX0, WY0, SX0 = 540.0, 496.0, 840.0   # world (540,496) -> screen (840,0)
HOLD0, DESC1, HOLD1, RET1, RT = 2.5, 9.8, 10.6, 12.1, 12.8
GAP = 110
def plate_y(t, top, depth=40):
    y0 = top - GAP; ymin = FLOOR - depth
    if t < HOLD0: return y0
    if t < DESC1: return y0 + (ymin - y0) * ((t - HOLD0) / (DESC1 - HOLD0)) ** 1.1
    if t < HOLD1: return ymin
    if t < RET1: return ymin + (y0 - 260 - ymin) * ((t - HOLD1) / (RET1 - HOLD1)) ** 1.5
    return y0 - 260
# ---------- objects (recoloured variants of scenes.py) ----------
def egg_brown():
    out = list(scenes.egg()); P = out[0]; grp = np.array(out[2])
    col = [c for c in out[1]]
    for i in range(len(P)):
        if grp[i] == 0: col[i] = (0.78, 0.52, 0.32, 1) if scenes.h01(P[i:i + 1])[0] > 0.1 else (0.62, 0.38, 0.22, 1)
    out[1] = col; out[8] = [(0.78, 0.52, 0.32, 1) if scenes.h01(P[i:i + 1])[0] > 0.1 else (0.66, 0.42, 0.25, 1) for i in range(len(P))]
    out[7] = "EGG"; return out
def donut_choc():
    out = list(scenes.donut()); P = out[0]; grp = np.array(out[2]); hv = scenes.h01(P)
    col = list(out[1])
    for i in range(len(P)):
        if grp[i] == 1 and hv[i] >= 0.09: col[i] = (0.42, 0.22, 0.13, 1) if hv[i] > 0.2 else (0.52, 0.29, 0.17, 1)
    out[1] = col; return out
def geode():
    return list(scenes.geode())
def melon_yellow():
    out = list(scenes.watermelon()); P = out[0]; cy = FLOOR - 178 - 1
    col = []
    for c in out[1]:
        if abs(c[0] - 0.96) < 1e-6: col.append((1.0, 0.80 + 0.08 * (c[1] - 0.16) / 0.12, 0.18, 1))
        else: col.append(c)
    ang = np.arctan2(P[:, 1] - cy, P[:, 0] - scenes.CX)
    hid = [(0.10, 0.38, 0.12, 1) if np.sin(9 * a + 0.6 * np.sin(3 * a)) > 0 else (0.32, 0.62, 0.22, 1) for a in ang]
    out[1] = col; out = out[:8] + [hid]; return out
def tungsten():
    return list(scenes.tungsten())
OBJ = [donut_choc, geode, melon_yellow, tungsten]
INFO = {
    "GIANT DONUT": dict(q="SQUISH OR SPLAT?", msg=("DONUT PANCAKE!", (1, 0.6, 0.78)), maxt=2.1, burst=0, reveal=10 ** 9, snd="wet"),
    "MYSTERY ROCK": dict(q="WHAT'S INSIDE?", msg=("IT WAS A GEODE!", (0.82, 0.62, 1)), maxt=27.5, burst=70, reveal=6, snd="rock"),
    "WATERMELON": dict(q="WHAT COLOUR IS INSIDE?", msg=("IT'S YELLOW INSIDE!", (1, 0.88, 0.25)), maxt=6.8, burst=0, reveal=40, snd="wet"),
    "TUNGSTEN CUBE": dict(q="WILL IT DENT?", msg=("THE PRESS BROKE!", (1, 0.5, 0.32)), maxt=99.9, burst=0, reveal=0, snd="metal"),
}
RESULT = {}
# ---------- simulation pass ----------
import pickle
CACHE = os.path.join(OUT, 'sims.pkl')
SIMS = []
if os.path.exists(CACHE): SIMS, RESULT = pickle.load(open(CACHE, 'rb'))
for oi, fn in enumerate(OBJ if not SIMS else []):
    out = fn(); P, col, grp, groups, bonds, sp, iters, name = out[:8]; hid = np.array(out[8]) if len(out) > 8 else None
    inf = INFO[name]; IND = name == "TUNGSTEN CUBE"
    b = Body(P, col, grp, groups, bonds, sp, iters)
    if name not in ("TUNGSTEN CUBE", "GIANT DONUT"):
        for _ in range(40): b.step(-1e9)
    b.reset_rest(); top = b.p[:, 1].min()
    nballs = int((b.grp == 1).sum()) if name == "MYSTERY ROCK" else 0
    st = dict(revealed=hid is None, cy=None, ct=None, tons=0.0, msg=None, label=name, shake=0.0, crack=0.0, stall=0, debris=[], sparks=[], smoke=[], crackpaths=[])
    if IND:
        r2 = np.random.default_rng(12)
        for sx in (330, 560, 700, 450):
            x, y = sx, 130; path = [(x, y)]
            for _ in range(9): x += r2.uniform(-45, 45); y -= r2.uniform(8, 18); path.append((x, y))
            st["crackpaths"].append(path)
    frames = []; tb = 0; ev = None
    RF = int(RT * FPS)
    for f in range(RF):
        t = f / FPS; broke = 0; b.hits = 0
        for s in range(SUB):
            ts = t + s / (FPS * SUB); py = plate_y(ts, top)
            if IND and st["cy"] is not None and ts < HOLD1: py = min(py, st["cy"] + 5)
            if not IND: broke += b.step(py)
        contact = int((b.p[:, 1] < py + 3).sum())
        if contact and st["cy"] is None: st["cy"] = py; st["ct"] = t
        if st["cy"] is not None and py - st["cy"] > inf["burst"]: b.allow = True
        tb += broke
        if st["cy"] is not None and t < HOLD1:
            if IND: st["tons"] = min(99.9, (t - st["ct"]) * 38)
            else: st["tons"] = max(st["tons"], inf["maxt"] * max(0, (py - st["cy"]) / max(1, FLOOR - 40 - st["cy"])) ** 2)
        reveal_now = 0
        if not st["revealed"] and tb > inf["reveal"]:
            st["revealed"] = True; reveal_now = 1
        if not IND and st["revealed"] and st["msg"] is None and tb > inf["reveal"]:
            st["msg"] = inf["msg"]; ev = f if ev is None else ev; reveal_now = 1
            RESULT[name] = st["tons"]
            if name == "MYSTERY ROCK":
                st["label"] = f"{nballs:,} AMETHYST CRYSTALS"
                m = b.grp == 1; ctr = b.p[m].mean(0); d = b.p[m] - ctr; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                b.alive[(b.grp[b.ij[:, 0]] == 1) | (b.grp[b.ij[:, 1]] == 1)] = False
                spd = np.random.default_rng(1).uniform(1.5, 4.5, m.sum())[:, None]; kick = d * spd; kick[:, 1] -= np.abs(kick[:, 1]) * 0.6 + 2
                b.prev[m] = b.p[m] - kick
            if name == "WATERMELON": st["label"] = "YELLOW WATERMELON"
        if name == "GIANT DONUT" and st["ct"] is not None and t - st["ct"] > 2.1 and st["msg"] is None:
            st["msg"] = inf["msg"]; ev = f; reveal_now = 1; RESULT[name] = st["tons"]
        bang = 0
        if IND and st["ct"] is not None:
            dt = t - st["ct"]; st["shake"] = (3 + 6 * min(1, dt / 3)) if 0.4 < dt and t < HOLD1 else 0
            st["stall"] = 1 if t < HOLD1 and dt < 2.6 else 0
            if dt > 1.6: st["crack"] = min(1, (dt - 1.6) / 0.9)
            if 0.8 < dt < 2.6: st["msg"] = ("NOT EVEN A DENT…", (0.75, 0.85, 1))
            r3 = np.random.default_rng(f)
            if dt >= 2.6 and not st["debris"]:
                bang = 1; ev = f; st["msg"] = inf["msg"]; st["label"] = "TUNGSTEN 1 · PRESS 0"
                st["debris"] = [[x, py - 60, r3.uniform(-9, 9), r3.uniform(-14, -4), r3.uniform(30, 80), r3.uniform(20, 45), 0, r3.uniform(-0.3, 0.3)] for x in r3.uniform(200, 880, 9)]
                st["sparks"] = [[x, py - 20, r3.uniform(-22, 22), r3.uniform(-26, 6), r3.uniform(0.5, 1.2)] for x in r3.uniform(250, 830, 110)]
            for q in st["debris"]:
                q[0] += q[2]; q[1] += q[3]; q[3] += 1.6; q[6] += q[7]
                if q[1] > FLOOR - q[5] / 2: q[1] = FLOOR - q[5] / 2; q[3] *= -0.3; q[2] *= 0.7; q[7] *= 0.6
            for q in st["sparks"]: q[0] += q[2]; q[1] += q[3]; q[3] += 1.2; q[4] -= 1 / FPS
            st["sparks"] = [q for q in st["sparks"] if q[4] > 0]
            if st["debris"]:
                if t < HOLD1 + 1.2:
                    for _ in range(3): st["smoke"].append([r3.uniform(470, 610), r3.uniform(py - 400, py - 140), r3.uniform(20, 40), 1.0])
                for q in st["smoke"]: q[1] -= 2.5; q[2] += 1.2; q[3] -= 0.02
                st["smoke"] = [q for q in st["smoke"] if q[3] > 0]
        alive = b.alive[b.tri_e].all(1) if len(b.tri) else np.zeros(0, bool)
        frames.append(dict(P=b.p.astype(np.float32).copy(), alive=alive.copy(), py=py, tons=st["tons"], msg=st["msg"], label=st["label"],
                           revealed=st["revealed"], shake=st["shake"], crack=st["crack"], debris=[q[:] for q in st["debris"]],
                           sparks=[q[:] for q in st["sparks"]], smoke=[q[:] for q in st["smoke"]], contact=contact, broke=broke,
                           hits=b.hits, bang=bang, stall=st["stall"], reveal=reveal_now, mov=abs(plate_y(t + 1 / FPS, top) - plate_y(t, top)), ct=st["ct"]))
    if IND: RESULT[name] = 99.9
    SIMS.append(dict(name=name, frames=frames, b=b, hid=hid, ev=ev if ev is not None else int(8 * FPS), ct=st["ct"], nballs=nballs, crackpaths=st["crackpaths"]))
    print(name, "sim done, ev", ev, "ct", st["ct"], flush=True)
if not os.path.exists(CACHE): pickle.dump((SIMS, RESULT), open(CACHE, 'wb'))
# ---------- timeline ----------
TL = []   # (obj, simframe float, mode)  mode 0 live, 1 replay, 2 final
for oi, S in enumerate(SIMS):
    nf = len(S["frames"])
    for f in range(nf): TL.append((oi, float(f), 0))
    if S["name"] == "TUNGSTEN CUBE": a = S["ct"] * FPS + 0.8 * FPS; L = 2.9 * FPS; spd = 1 / 3
    else: a = S["ev"] - 0.7 * FPS; L = 2.8 * FPS; spd = 1 / 4
    k = 0.0
    while k < L: TL.append((oi, min(nf - 1.001, a + k), 1)); k += spd
REPLAY_SPD = {i: (1 / 3 if S["name"] == "TUNGSTEN CUBE" else 1 / 4) for i, S in enumerate(SIMS)}
for k in range(int(13 * FPS)): TL.append((3, float(len(SIMS[3]["frames"]) - 1), 2))
NF = len(TL); DUR = NF / FPS
print("duration", DUR, flush=True)
# ---------- drawing ----------
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
bg = cairo.LinearGradient(0, 0, 0, H); bg.add_color_stop_rgb(0, 0.17, 0.14, 0.22); bg.add_color_stop_rgb(1, 0.04, 0.035, 0.06)
AMB = (1, 0.74, 0.28); FONT = "Fira Sans"
def steel(x0, x1, dk=1.0):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    for s, v in ((0, .35), (.25, .75), (.5, .55), (.8, .85), (1, .3)): g.add_color_stop_rgb(s, v * dk, v * dk, v * dk * 1.05)
    return g
def text(s, x, y, size, rgba, weight=1, maxw=470, align='c'):
    c.select_font_face(FONT, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw: size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    xx = x - e.width / 2 - e.x_bearing if align == 'c' else x - e.x_bearing
    c.move_to(xx, y); c.set_source_rgba(*rgba); c.show_text(s)
from scipy.spatial import ConvexHull
def draw_world(S, fr, sf, replay):
    b = S["b"]; P = fr["P"]; name = S["name"]; py = fr["py"]; hid = S["hid"]
    c.save(); c.translate(SX0, 0); c.scale(SC, SC); c.translate(-WX0, -WY0)
    c.set_source(steel(90, 990, 0.6)); c.rectangle(90, FLOOR, 900, 200); c.fill()
    c.set_source_rgba(1, 1, 1, 0.25); c.rectangle(90, FLOOR, 900, 4); c.fill()
    hide = not fr["revealed"] and hid is not None
    if hide and name == "MYSTERY ROCK":
        hv = P[ConvexHull(P).vertices]; c.move_to(*hv[0])
        for q in hv[1:]: c.line_to(*q)
        c.close_path(); c.set_source_rgba(0.40, 0.36, 0.32, 1); c.fill()
    for i in np.nonzero(b.free)[0]:
        if hide: c.set_source_rgba(*hid[i]); c.arc(P[i, 0], P[i, 1], b.sp * 0.78, 0, 6.29)
        else: c.set_source_rgba(*b.col[i]); c.arc(P[i, 0], P[i, 1], b.dr[i], 0, 6.29)
        c.fill()
    alive = fr["alive"]
    c.set_line_width(1.2)
    for k in np.nonzero(alive)[0]:
        a, bb, cc = b.tri[k]; col = hid[a] if hide else b.col[a]
        c.move_to(*P[a]); c.line_to(*P[bb]); c.line_to(*P[cc]); c.close_path()
        c.set_source_rgba(*col); c.fill_preserve(); c.stroke()
    used = np.zeros(b.n, bool)
    if len(b.tri): used[b.tri[alive].ravel()] = True
    for i in np.nonzero(~used & ~b.free)[0]:
        c.set_source_rgba(*b.col[i]); c.arc(P[i, 0], P[i, 1], b.sp * 0.42, 0, 6.29); c.fill()
    if name == "TUNGSTEN CUBE":
        m = P.mean(0); c.select_font_face(FONT, 0, 1); c.set_font_size(120); e = c.text_extents("W")
        c.move_to(m[0] - e.width / 2 - e.x_bearing, m[1] + e.height / 2 - 10); c.set_source_rgba(0.25, 0.26, 0.3, 0.9); c.show_text("W")
        c.set_font_size(34); e = c.text_extents("74"); c.move_to(m[0] + 62 - e.width / 2, m[1] - 48); c.show_text("74")
    sx = fr["shake"] * np.sin(sf * 2.7) * (0.6 + 0.4 * np.sin(sf * 1.3))
    c.set_source(steel(470 + sx, 610 + sx)); c.rectangle(470 + sx, -200, 140, py - 130 + 200); c.fill()
    c.set_source(steel(150 + sx, 930 + sx)); c.rectangle(150 + sx, py - 130, 780, 130); c.fill()
    c.save(); c.rectangle(150 + sx, py - 130, 780, 30); c.clip()
    for x in range(100, 960, 60):
        c.set_source_rgb(0.95, 0.68, 0.12); x += sx; c.move_to(x, py - 130); c.line_to(x + 30, py - 130); c.line_to(x, py - 100); c.line_to(x - 30, py - 100); c.close_path(); c.fill()
    c.restore()
    if fr["crack"] > 0:
        c.set_source_rgba(0.05, 0.05, 0.05, 0.9); c.set_line_width(5)
        for path in S["crackpaths"]:
            n = max(2, int(len(path) * min(1, fr["crack"]))); c.move_to(path[0][0] + sx, py - 130 + path[0][1])
            for x, y in path[1:n]: c.line_to(x + sx, py - 130 + y)
            c.stroke()
    for q in fr["debris"]:
        c.save(); c.translate(q[0], q[1]); c.rotate(q[6]); c.set_source(steel(-q[4] / 2, q[4] / 2, 0.9)); c.rectangle(-q[4] / 2, -q[5] / 2, q[4], q[5]); c.fill()
        c.set_source_rgb(0.95, 0.68, 0.12); c.rectangle(-q[4] / 2, -q[5] / 2, q[4], min(q[5], 8)); c.fill(); c.restore()
    for q in fr["sparks"]:
        a = max(0, min(1, q[4] * 2)); c.set_line_width(5); c.set_source_rgba(1, 0.75 + 0.25 * a, 0.3 * a, a)
        c.move_to(q[0], q[1]); c.line_to(q[0] - q[2] * 1.5, q[1] - q[3] * 1.5); c.stroke()
    for q in fr["smoke"]:
        a = max(0, q[3]); c.set_source_rgba(0.75, 0.75, 0.8, 0.2 * a); c.arc(q[0], q[1], q[2], 0, 6.29); c.fill()
    c.restore()
def lerp_frame(S, sf):
    fs = S["frames"]; i = int(sf); u = sf - i
    if u < 1e-6 or i + 1 >= len(fs): return fs[i]
    fr = dict(fs[i]); fr["P"] = fs[i]["P"] * (1 - u) + fs[i + 1]["P"] * u; fr["py"] = fs[i]["py"] * (1 - u) + fs[i + 1]["py"] * u
    return fr
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
SEG_START = {}
for gi, (oi, sf, mode) in enumerate(TL): SEG_START.setdefault((oi, mode), gi)
def draw(gi):
    oi, sf, mode = TL[gi]; S = SIMS[oi]; fr = lerp_frame(S, sf); t = sf / FPS
    lt = (gi - SEG_START[(oi, mode)]) / FPS
    c.set_source(bg); c.paint()
    # soft spotlight behind the press area
    rg = cairo.RadialGradient(SX0, 470, 40, SX0, 470, 520); rg.add_color_stop_rgba(0, 1, 0.8, 0.6, 0.07); rg.add_color_stop_rgba(1, 1, 0.8, 0.6, 0)
    c.set_source(rg); c.paint()
    draw_world(S, fr, sf, mode == 1)
    # left panel
    c.set_source_rgba(0, 0, 0, 0.28); c.rectangle(0, 0, 500, H); c.fill()
    text(f"PRESS TEST · OBJECT {oi + 1} OF 4", 250, 62, 26, (1, 1, 1, 0.7), 0)
    for k in range(4):
        c.set_source_rgba(*(AMB if k == oi else (1, 1, 1)), 0.95 if k <= oi else 0.25); c.arc(250 - 60 + k * 40, 90, 8, 0, 6.29); c.fill()
    lab = fr["label"]
    text(lab, 250, 170, 52, (1, 1, 1, min(1, lt / 0.3) if mode == 0 else 1), 1)
    if fr["msg"]:
        m, colr = fr["msg"]; text(m, 250, 270, 46, (*colr, 1), 1)
    elif mode == 0 and t > 0.4:
        q = INFO[S["name"]]["q"]; text(q, 250, 270, 34, (*AMB, 0.85 + 0.15 * np.sin(t * 6)), 1)
    # tons gauge
    tons = fr["tons"]; mx = INFO[S["name"]]["maxt"]
    red = S["name"] == "TUNGSTEN CUBE" and tons >= 99.8
    c.select_font_face("DejaVu Sans Mono", 0, 1)
    text("MAX TONS" if red else f"{tons:5.1f} TONS", 250, 420, 56, (1, 0.3, 0.25, 0.7 + 0.3 * np.sin(sf * 0.9)) if red else (1, 1, 1, 0.95), 1)
    gx, gy, gw, gh = 70, 450, 360, 22
    c.set_source_rgba(1, 1, 1, 0.12); c.rectangle(gx, gy, gw, gh); c.fill()
    u = min(1, tons / 100.0) ** 0.5
    c.set_source_rgba(*(AMB if not red else (1, 0.3, 0.25)), 0.9); c.rectangle(gx, gy, gw * u, gh); c.fill()
    for tk, lbl in ((1, "1"), (10, "10"), (50, "50"), (100, "100")):
        x = gx + gw * (tk / 100) ** 0.5; c.set_source_rgba(1, 1, 1, 0.5); c.rectangle(x - 1.5, gy + gh, 3, 8); c.fill()
        text(lbl, x, gy + gh + 30, 20, (1, 1, 1, 0.55), 0)
    if mode == 1:
        spd = "¼" if REPLAY_SPD[oi] < 0.3 else "⅓"
        c.set_source_rgba(0, 0, 0, 0.45); c.rectangle(1010, 22, 250, 46); c.fill()
        text(f"SLOW-MO ×{spd}", 1135, 56, 30, (1, 0.85, 0.5, 0.9 + 0.1 * np.sin(lt * 6)), 1, 240)
        c.set_source_rgba(1, 0.35, 0.3, 0.6 + 0.4 * np.sin(lt * 5)); c.arc(1030, 45, 7, 0, 6.29); c.fill()
    if mode == 2:
        a = ease(lt / 0.8)
        c.set_source_rgba(0.03, 0.025, 0.05, 0.93 * a); c.paint()
        text("PRESS TEST RESULTS", W / 2, 120, 54, (1, 1, 1, a), 1, 1000)
        rows = [("GIANT DONUT", f"PANCAKE at {max(q['tons'] for q in SIMS[0]['frames']):.1f} TONS", (1, 0.6, 0.78)),
                ("MYSTERY ROCK", f"GEODE · {SIMS[1]['nballs']} CRYSTALS", (0.82, 0.62, 1)),
                ("WATERMELON", "YELLOW INSIDE!", (1, 0.9, 0.3)),
                ("TUNGSTEN CUBE", "NO DENT · PRESS BROKE", (1, 0.5, 0.32))]
        for k, (n_, r_, cl) in enumerate(rows):
            ak = ease((lt - 0.8 - k * 0.9) / 0.4)
            y = 230 + k * 92
            c.set_source_rgba(1, 1, 1, 0.07 * ak); c.rectangle(170, y - 50, 940, 74); c.fill()
            text(n_, 200, y, 38, (1, 1, 1, ak), 1, 420, 'l'); text(r_, 650, y, 38, (*cl, ak), 1, 450, 'l')
        ak = ease((lt - 5.0) / 0.5)
        text("TUNGSTEN 1 · PRESS 0", W / 2, 640, 48, (*AMB, ak), 1, 1000)
    # fades
    g = 0.0
    if gi < 15: g = max(g, 1 - gi / 15)
    if gi > NF - 31: g = max(g, (gi - (NF - 31)) / 30)
    if mode == 0 and oi > 0 and lt < 0.3: g = max(g, 1 - lt / 0.3)
    if mode == 0 and t > RT - 0.35: g = max(g, (t - (RT - 0.35)) / 0.35)
    if mode == 1 and lt < 0.3: g = max(g, 1 - lt / 0.3)
    nxt = TL[gi + 1] if gi + 1 < NF else None
    if mode == 1 and nxt and nxt[2] == 0:   # end of replay
        rem = (SEG_START[(nxt[0], 0)] - gi) / FPS; g = max(g, 1 - rem / 0.35)
    if g > 0: c.set_source_rgba(0, 0, 0, min(1, g)); c.paint()
# ---------- sound ----------
def audio(path):
    SR = 48000; n = int(DUR * SR); out = np.zeros(n + SR); rng = np.random.default_rng(7)
    from scipy.signal import butter, lfilter
    def bp(x, lo, hi): b_, a_ = butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b_, a_, x)
    def lp(x, fc): b_, a_ = butter(2, fc / (SR / 2)); return lfilter(b_, a_, x)
    def add(x, t0, g=1.0):
        i = int(t0 * SR); j = min(len(out), i + len(x))
        if 0 <= i < len(out): out[i:j] += g * x[:j - i]
    def tone(f, d, dec, amp=1.0, harm=((1, 1),)):
        tt = np.arange(int(d * SR)) / SR; return amp * sum(a * np.sin(2 * np.pi * f * h * tt) for h, a in harm) * np.exp(-tt * dec) * np.minimum(1, tt / 0.004)
    LYD = [0, 2, 4, 6, 7, 9, 11]
    def nf(k, base=220.0): return base * 2 ** ((12 * (k // 7) + LYD[k % 7]) / 12)
    # continuous: press drone (soft saw-ish via few harmonics), follows plate movement + contact
    movE = np.zeros(NF); conE = np.zeros(NF); stall = np.zeros(NF)
    for gi, (oi, sf, mode) in enumerate(TL):
        if mode == 2: continue
        fr = SIMS[oi]["frames"][int(sf)]
        movE[gi] = 1.0 if fr["mov"] > 0.05 else 0; conE[gi] = min(1, fr["contact"] / 60); stall[gi] = fr["stall"]
    def env(v): e = np.interp(np.arange(n) / SR * FPS, np.arange(NF), v); return lp(e, 6)
    mE, cE, sE = env(movE), env(conE), env(stall)
    f0 = 55 * (1 - 0.12 * cE - 0.1 * sE); ph = 2 * np.pi * np.cumsum(f0) / SR
    drone = lp(sum(np.sin(k * ph) / k ** 1.3 for k in range(1, 7)), 500) * 0.20 * mE * (0.7 + 0.6 * cE)
    out[:n] += drone + lp(rng.standard_normal(n), 220) * 0.5 * cE * mE
    whine = np.sin(2 * np.pi * np.cumsum(600 + 900 * sE * np.clip(np.cumsum(sE) / SR / 3, 0, 1)) / SR) * 0.04 * sE
    out[:n] += whine
    # tension tick during descent before contact (metronome on woodblock-ish tone)
    prev = None
    for gi, (oi, sf, mode) in enumerate(TL):
        if mode != 0: continue
        S = SIMS[oi]; fr = S["frames"][int(sf)]; t = sf / FPS
        if HOLD0 <= t and (S["ct"] is None or t < S["ct"]) and int(sf) % 15 == 0:
            add(tone(1400, 0.08, 60, 0.12, ((1, 1), (2.7, 0.3))), gi / FPS)
    # per-event sounds
    MAT = {"egg": (1800, 8000, 80), "rock": (180, 2600, 28), "wet": (200, 1800, 40), "metal": (400, 3000, 30)}
    lastsf = {}
    for gi, (oi, sf, mode) in enumerate(TL):
        if mode == 2: continue
        key = (oi, mode); p = lastsf.get(key, -1); lastsf[key] = sf
        fi = int(sf)
        if int(p) == fi: continue
        S = SIMS[oi]; fr = S["frames"][fi]; tg = gi / FPS; slow = mode == 1; snd = INFO[S["name"]]["snd"]
        lo, hi, dec = MAT[snd]
        if slow: lo, hi, dec = lo * 0.5, hi * 0.5, dec / 3
        if fr["broke"]:
            a = min(1.0, np.sqrt(fr["broke"]) / 10); L = int((0.1 if not slow else 0.3) * SR)
            add(bp(rng.standard_normal(L), lo, hi) * np.exp(-np.arange(L) / SR * dec) * a * 0.9, tg)
        if fr["hits"]:
            for _ in range(min(10, fr["hits"])):
                fq = rng.uniform(1600, 4200) * (0.5 if slow else 1); add(tone(fq, 0.12, 60 if not slow else 20, 0.07), tg + rng.uniform(0, 1 / FPS))
        pc = S["frames"][fi - 1]["contact"] if fi > 0 else 0
        if fr["contact"] and not pc:
            L = int(0.5 * SR); tt = np.arange(L) / SR
            add(np.sin(2 * np.pi * 50 * tt) * np.exp(-tt * 8) * 0.7 + lp(rng.standard_normal(L), 800) * np.exp(-tt * 25) * 0.8, tg)
        if fr["crack"] > 0 and S["frames"][fi - 1]["crack"] == 0:
            L = int(0.6 * SR); tt = np.arange(L) / SR; add(bp(rng.standard_normal(L), 600, 6000) * np.exp(-tt * 12) * 0.9, tg)
        if fr["bang"]:
            L = int(2.4 * SR); tt = np.arange(L) / SR; k_ = 0.6 if slow else 1.0
            boom = lp(rng.standard_normal(L), 260 * k_) * np.exp(-tt * 2.2) * 2.2 + np.sin(2 * np.pi * 40 * k_ * tt) * np.exp(-tt * 2) * 1.0
            clang = sum(np.sin(2 * np.pi * fq * k_ * tt) * np.exp(-tt * dk) for fq, dk in ((587, 2.5), (880, 3.5), (1318, 4.5))) * 0.18
            add(boom + clang, tg)
        if fr["reveal"] and not slow:
            for j, kk in enumerate([7, 9, 11, 14, 16, 18]):   # lydian arpeggio sting (glockenspiel)
                add(tone(nf(kk), 1.6, 3.5, 0.13, ((1, 1), (2.76, 0.25), (5.4, 0.1))), tg + 0.09 * j)
        if fr["bang"] and not slow:
            for j, kk in enumerate([0, 4, 7, 11, 14]): add(tone(nf(kk, 146.8), 2.5, 1.5, 0.12, ((1, 1), (2, 0.3))), tg + 0.4 + 0.12 * j)
    # replay whoosh + low pad during replays; final chord
    for (oi, mode), gi in SEG_START.items():
        if mode == 1:
            L = int(0.8 * SR); w = lp(rng.standard_normal(L), 1500) * np.sin(np.linspace(0, np.pi, L)) ** 2; add(w * 0.35, gi / FPS - 0.3)
            Lp = int(REPLAY_SPD[oi] and 8 * SR); tt = np.arange(Lp) / SR
            padx = sum(np.sin(2 * np.pi * nf(k, 110) * tt) for k in (0, 4, 7)) * np.minimum(1, tt / 1) * np.minimum(1, (Lp / SR - tt) / 1.5) * 0.035
            add(padx, gi / FPS)
        if mode == 2:
            t0 = gi / FPS; L = int(10 * SR); tt = np.arange(L) / SR
            ch = sum(np.sin(2 * np.pi * nf(k, 110) * tt) + 0.3 * np.sin(4 * np.pi * nf(k, 110) * tt) for k in (0, 4, 7, 11, 14)) * np.minimum(1, tt / 1.5) * 0.045
            add(ch, t0)
            for k in range(4): add(tone(nf(7 + 2 * k, 220), 1.5, 3, 0.14, ((1, 1), (2.76, 0.2))), t0 + 0.8 + 0.9 * k)
            add(tone(nf(14, 220), 2.5, 2, 0.15, ((1, 1), (2.76, 0.2))), t0 + 5.0)
    a = out[:n]; t = np.arange(n) / SR
    a = a * np.clip(t / 0.5, 0, 1) * np.clip((DUR - t) / 1.0, 0, 1)
    a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 10 ** (-18 / 20)
    a = np.tanh(a / 0.85) * 0.85
    st = (np.stack([a, a], 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
# ---------- main ----------
if STILLS:
    for s in STILLS:
        gi = min(NF - 1, int(s * FPS)); draw(gi); surf.write_to_png(os.path.join(OUT, f"still_{s:.1f}.png"))
else:
    audio(os.path.join(OUT, "clip.wav")); print("audio done", flush=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", os.path.join(OUT, "clip.mp4")], stdin=subprocess.PIPE)
    for gi in range(NF):
        draw(gi); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); print("ffmpeg", ff.wait())

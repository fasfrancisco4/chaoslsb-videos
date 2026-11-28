# 4-marble "pick your color" race down a tall obstacle course (camera follows leader)
import numpy as np, math
W, H, FPS = 1080, 1920, 30
XL, XR = 70, 1010          # side walls
BR = 24                    # ball radius
G = 1500.0
SUB = 20                   # substeps per frame

def build_course(seed=0):
    rng = np.random.default_rng(seed)
    segs = []   # (x1,y1,x2,y2)
    pegs = []   # (x,y,r)
    bars = []   # (cx,cy,len,omega,phase)
    bumpers = []  # (x,y,r) bouncy
    y = 260
    # start funnel
    segs += [(XL, y - 60, 470, y + 120), (XR, y - 60, 610, y + 120)]
    y += 260
    # zigzag ramps
    for k in range(3):
        if k % 2 == 0:
            segs.append((XL, y, XR - 130, y + 170))
        else:
            segs.append((XR, y, XL + 130, y + 170))
        y += 270
    y += 40
    # peg field
    for r in range(8):
        off = 60 if r % 2 else 0
        for x in np.arange(XL + 70 + off, XR - 40, 120):
            pegs.append((x, y, 13))
        y += 95
    y += 80
    # spinning bars
    for k in range(3):
        cx = 300 if k % 2 == 0 else 780
        bars.append((cx, y, 280, (1.3 + 0.25 * k) * (1 if k % 2 == 0 else -1), k * 0.9))
        cx2 = 790 if k % 2 == 0 else 290
        bumpers.append((cx2, y + 40, 40))
        y += 300
    # funnel
    segs += [(XL, y, 480, y + 230), (XR, y, 600, y + 230)]
    y += 330
    # bumpy ramps
    for k in range(3):
        if k % 2 == 0:
            segs.append((XL, y, XR - 140, y + 170))
        else:
            segs.append((XR, y, XL + 140, y + 170))
        y += 260
    y += 40
    # final peg field with bumpers
    for r in range(6):
        off = 60 if r % 2 else 0
        for x in np.arange(XL + 70 + off, XR - 40, 120):
            pegs.append((x, y, 13))
        y += 100
    y += 60
    # last split ramp into finish
    segs += [(XL, y, 470, y + 160), (XR, y, 610, y + 160)]
    y += 340
    finish = y
    segs += [(XL, -400, XL, finish + 600), (XR, -400, XR, finish + 600)]
    return dict(segs=np.array(segs, float), pegs=np.array(pegs, float), bars=bars,
                bumpers=np.array(bumpers, float), finish=finish)

def simulate(seed, T=40):
    C = build_course()
    rng = np.random.default_rng(seed)
    segs, pegs, bumpers = C['segs'], C['pegs'], C['bumpers']
    n = 4
    p = np.array([[400 + 95 * i + rng.uniform(-8, 8), 120 + rng.uniform(-10, 10)] for i in range(n)])
    rng.shuffle(p)
    v = rng.normal(0, 30, (n, 2))
    dt = 1 / FPS / SUB
    frames, events = [], []
    done = [None] * n
    order = []
    lastcd = np.zeros((n, 200))  # crude cooldown for sounds
    lastev = {}
    for f in range(int(T * FPS)):
        t0 = f / FPS
        for s in range(SUB):
            t = t0 + s * dt
            v[:, 1] += G * dt
            v *= 0.99993
            p += v * dt
            for i in range(n):
                if done[i] is not None:
                    v[i] = 0; p[i] = [XL + 150 + 235 * order.index(i), C['finish'] + 260]
                    continue
                # segments (thickness 8)
                a = segs[:, :2]; b = segs[:, 2:]
                ab = b - a; L2 = (ab ** 2).sum(1)
                u = np.clip(((p[i] - a) * ab).sum(1) / L2, 0, 1)
                q = a + ab * u[:, None]
                d = p[i] - q; dist = np.hypot(d[:, 0], d[:, 1])
                hit = np.where(dist < BR + 5)[0]
                for h in hit:
                    nrm = d[h] / max(dist[h], 1e-6)
                    p[i] += nrm * (BR + 5 - dist[h])
                    vn = (v[i] * nrm).sum()
                    if vn < 0:
                        vt = v[i] - vn * nrm
                        v[i] = vt * 0.99985 - 0.35 * vn * nrm
                        if -vn > 160: _ev(events, lastev, t, 'wall', i, -vn)
                # pegs
                d = p[i] - pegs[:, :2]; dist = np.hypot(d[:, 0], d[:, 1])
                hit = np.where(dist < BR + pegs[:, 2])[0]
                for h in hit:
                    nrm = d[h] / dist[h]
                    p[i] += nrm * (BR + pegs[h, 2] - dist[h])
                    vn = (v[i] * nrm).sum()
                    if vn < 0:
                        v[i] -= 1.55 * vn * nrm
                        v[i, 0] += rng.normal(0, 8)
                        if -vn > 80: _ev(events, lastev, t, 'peg', i, -vn, int(h))
                # bumpers (bouncy, add kick)
                if len(bumpers):
                    d = p[i] - bumpers[:, :2]; dist = np.hypot(d[:, 0], d[:, 1])
                    hit = np.where(dist < BR + bumpers[:, 2])[0]
                    for h in hit:
                        nrm = d[h] / dist[h]
                        p[i] += nrm * (BR + bumpers[h, 2] - dist[h])
                        vn = (v[i] * nrm).sum()
                        if vn < 0:
                            v[i] -= vn * nrm + max(-vn, 500) * 0.95 * nrm * 1.0
                            _ev(events, lastev, t, 'bump', i, -vn, int(h))
                # spinning bars
                for bi, (cx, cy, ln, om, ph) in enumerate(C['bars']):
                    ang = ph + om * t
                    ux, uy = math.cos(ang), math.sin(ang)
                    rx, ry = p[i, 0] - cx, p[i, 1] - cy
                    s_ = max(-ln / 2, min(ln / 2, rx * ux + ry * uy))
                    qx, qy = cx + ux * s_, cy + uy * s_
                    dx, dy = p[i, 0] - qx, p[i, 1] - qy
                    dd = math.hypot(dx, dy)
                    if dd < BR + 9:
                        nx, ny = dx / max(dd, 1e-6), dy / max(dd, 1e-6)
                        p[i] += np.array([nx, ny]) * (BR + 9 - dd)
                        sv = np.array([-om * (qy - cy), om * (qx - cx)])
                        rel = v[i] - sv
                        vn = rel[0] * nx + rel[1] * ny
                        if vn < 0:
                            rel = rel - 1.3 * vn * np.array([nx, ny])
                            v[i] = rel + sv
                            if -vn > 150: _ev(events, lastev, t, 'bar', i, -vn, bi)
            # ball-ball
            for i in range(n):
                for j in range(i + 1, n):
                    if done[i] is not None or done[j] is not None: continue
                    d = p[i] - p[j]; dist = math.hypot(*d)
                    if 0 < dist < 2 * BR:
                        nrm = d / dist
                        corr = (2 * BR - dist) / 2
                        p[i] += nrm * corr; p[j] -= nrm * corr
                        rv = ((v[i] - v[j]) * nrm).sum()
                        if rv < 0:
                            imp = -0.9 * rv
                            v[i] += nrm * imp; v[j] -= nrm * imp
                            if -rv > 120: _ev(events, lastev, t, 'ball', i, -rv, j)
            # speed cap
            sp = np.hypot(v[:, 0], v[:, 1])
            m = sp > 1700
            v[m] *= (1700 / sp[m])[:, None]
            for i in range(n):
                if done[i] is None and p[i, 1] > C['finish']:
                    done[i] = t; order.append(i); v[i] = 0; p[i] = [XL + 150 + 235 * (len(order) - 1), C['finish'] + 260]; events.append((t, 'finish', i, 0, len(order) - 1))
        frames.append(p.copy())
        if len(order) == n and t0 > done[order[-1]] + 0.1:
            break
    return dict(C=C, frames=np.array(frames), events=events, done=done, order=order)

def _ev(events, lastev, t, kind, i, sp, k=0):
    key = (kind, i, k)
    if t - lastev.get(key, -1) > 0.08:
        lastev[key] = t; events.append((t, kind, i, sp, k))

def stats(S):
    F = S['frames']; fin = S['C']['finish']
    lead = np.argmax(F[:, :, 1], 1)
    changes = int((np.diff(lead) != 0).sum())
    return changes

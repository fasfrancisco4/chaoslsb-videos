# Wide zig-zag marble course for the landscape (horizontal.py) version: 6 marbles, optional mirrored course.
import numpy as np, math
XL, XR = 60, 1700
BR = 24
G = 1500.0
SUB = 16
FPS = 30

def build_course(mirror=False):
    segs, pegs, bars, bumpers = [], [], [], []
    y = 230
    mid = (XL + XR) / 2
    segs += [(XL, y - 80, mid - 90, y + 150), (XR, y - 80, mid + 90, y + 150)]
    y += 300
    for k in range(3):
        if k % 2 == 0: segs.append((XL, y, XR - 150, y + 230))
        else: segs.append((XR, y, XL + 150, y + 230))
        y += 330
    y += 30
    for r in range(7):
        off = 60 if r % 2 else 0
        for x in np.arange(XL + 75 + off, XR - 40, 120): pegs.append((x, y, 13))
        y += 95
    y += 90
    for k in range(3):
        if k % 2 == 0:
            bars.append((400, y, 330, 1.4 + 0.2 * k, k * 0.9)); bars.append((1360, y, 330, -(1.3 + 0.2 * k), k * 1.7))
            bumpers.append((880, y + 30, 42))
        else:
            bars.append((880, y, 330, -(1.5 + 0.2 * k), k * 0.6))
            bumpers.append((330, y + 40, 42)); bumpers.append((1430, y + 40, 42))
        y += 300
    segs += [(XL, y, mid - 90, y + 330), (XR, y, mid + 90, y + 330)]
    y += 430
    for k in range(2):
        if k % 2 == 0: segs.append((XL, y, XR - 150, y + 230))
        else: segs.append((XR, y, XL + 150, y + 230))
        y += 330
    y += 40
    for r in range(5):
        off = 60 if r % 2 else 0
        for x in np.arange(XL + 75 + off, XR - 40, 120): pegs.append((x, y, 13))
        y += 100
    y += 60
    segs += [(XL, y, mid - 90, y + 230), (XR, y, mid + 90, y + 230)]
    y += 380
    finish = y
    segs += [(XL, -600, XL, finish + 600), (XR, -600, XR, finish + 600)]
    segs = np.array(segs, float); pegs = np.array(pegs, float); bumpers = np.array(bumpers, float)
    if mirror:
        m = lambda x: XL + XR - x
        segs[:, 0] = m(segs[:, 0]); segs[:, 2] = m(segs[:, 2])
        pegs[:, 0] = m(pegs[:, 0]); bumpers[:, 0] = m(bumpers[:, 0])
        bars = [(m(cx), cy, ln, -om, math.pi - ph) for (cx, cy, ln, om, ph) in bars]
    return dict(segs=segs, pegs=pegs, bars=bars, bumpers=bumpers, finish=finish)

def tray_pos(rank, finish):
    return [XL + 230 + 250 * rank, finish + 250]

def _ev(events, lastev, t, kind, i, sp, k=0):
    key = (kind, i, k)
    if t - lastev.get(key, -1) > 0.08:
        lastev[key] = t; events.append((t, kind, i, sp, k))

def simulate(seed, n=6, T=80, mirror=False):
    C = build_course(mirror)
    rng = np.random.default_rng(seed)
    segs, pegs, bumpers = C['segs'], C['pegs'], C['bumpers']
    mid = (XL + XR) / 2
    p = np.array([[mid - 2.5 * 70 + 70 * i + rng.uniform(-8, 8), 110 + rng.uniform(-12, 12)] for i in range(n)])
    rng.shuffle(p)
    v = rng.normal(0, 30, (n, 2))
    dt = 1 / FPS / SUB
    frames, events = [], []
    done = [None] * n; order = []; lastev = {}
    a = segs[:, :2]; b = segs[:, 2:]; ab = b - a; L2 = (ab ** 2).sum(1)
    for f in range(int(T * FPS)):
        t0 = f / FPS
        for s in range(SUB):
            t = t0 + s * dt
            act = [i for i in range(n) if done[i] is None]
            v[act, 1] += G * dt
            v[act] *= 0.99993
            p[act] += v[act] * dt
            for i in act:
                u = np.clip(((p[i] - a) * ab).sum(1) / L2, 0, 1)
                d = p[i] - (a + ab * u[:, None]); dist = np.hypot(d[:, 0], d[:, 1])
                for h in np.where(dist < BR + 5)[0]:
                    nrm = d[h] / max(dist[h], 1e-6)
                    p[i] += nrm * (BR + 5 - dist[h])
                    vn = (v[i] * nrm).sum()
                    if vn < 0:
                        v[i] = (v[i] - vn * nrm) * 0.99985 - 0.35 * vn * nrm
                        if -vn > 160: _ev(events, lastev, t, 'wall', i, -vn)
                near = np.abs(pegs[:, 1] - p[i, 1]) < 60
                if near.any():
                    idx = np.where(near)[0]
                    d = p[i] - pegs[idx, :2]; dist = np.hypot(d[:, 0], d[:, 1])
                    for k in np.where(dist < BR + pegs[idx, 2])[0]:
                        h = idx[k]; nrm = d[k] / dist[k]
                        p[i] += nrm * (BR + pegs[h, 2] - dist[k])
                        vn = (v[i] * nrm).sum()
                        if vn < 0:
                            v[i] -= 1.55 * vn * nrm; v[i, 0] += rng.normal(0, 8)
                            if -vn > 80: _ev(events, lastev, t, 'peg', i, -vn, int(h))
                d = p[i] - bumpers[:, :2]; dist = np.hypot(d[:, 0], d[:, 1])
                for h in np.where(dist < BR + bumpers[:, 2])[0]:
                    nrm = d[h] / dist[h]
                    p[i] += nrm * (BR + bumpers[h, 2] - dist[h])
                    vn = (v[i] * nrm).sum()
                    if vn < 0:
                        v[i] += (-vn + max(-vn, 500) * 0.95) * nrm
                        _ev(events, lastev, t, 'bump', i, -vn, int(h))
                for bi, (cx, cy, ln, om, ph) in enumerate(C['bars']):
                    if abs(p[i, 1] - cy) > ln / 2 + 40: continue
                    ang = ph + om * t; ux, uy = math.cos(ang), math.sin(ang)
                    rx, ry = p[i, 0] - cx, p[i, 1] - cy
                    s_ = max(-ln / 2, min(ln / 2, rx * ux + ry * uy))
                    qx, qy = cx + ux * s_, cy + uy * s_
                    dx, dy = p[i, 0] - qx, p[i, 1] - qy; dd = math.hypot(dx, dy)
                    if dd < BR + 9:
                        nx, ny = dx / max(dd, 1e-6), dy / max(dd, 1e-6)
                        p[i] += np.array([nx, ny]) * (BR + 9 - dd)
                        sv = np.array([-om * (qy - cy), om * (qx - cx)])
                        rel = v[i] - sv; vn = rel[0] * nx + rel[1] * ny
                        if vn < 0:
                            v[i] = rel - 1.3 * vn * np.array([nx, ny]) + sv
                            if -vn > 150: _ev(events, lastev, t, 'bar', i, -vn, bi)
            for ii in range(len(act)):
                for jj in range(ii + 1, len(act)):
                    i, j = act[ii], act[jj]
                    d = p[i] - p[j]; dist = math.hypot(*d)
                    if 0 < dist < 2 * BR:
                        nrm = d / dist; corr = (2 * BR - dist) / 2
                        p[i] += nrm * corr; p[j] -= nrm * corr
                        rv = ((v[i] - v[j]) * nrm).sum()
                        if rv < 0:
                            v[i] += nrm * (-0.9 * rv); v[j] -= nrm * (-0.9 * rv)
                            if -rv > 120: _ev(events, lastev, t, 'ball', i, -rv, j)
            sp = np.hypot(v[:, 0], v[:, 1]); m = sp > 1700
            v[m] *= (1700 / sp[m])[:, None]
            for i in act:
                if p[i, 1] > C['finish']:
                    done[i] = t; order.append(i); v[i] = 0; p[i] = tray_pos(len(order) - 1, C['finish'])
                    events.append((t, 'finish', i, 0, len(order) - 1))
        frames.append(p.copy())
        if len(order) == n and t0 > done[order[-1]] + 0.1: break
    return dict(C=C, frames=np.array(frames), events=events, done=done, order=order)

if __name__ == '__main__':
    import sys, time
    for sd in map(int, sys.argv[2:]):
        t0 = time.time(); S = simulate(sd, mirror=sys.argv[1] == 'm')
        print(sys.argv[1], sd, 'order', S['order'], 'done', [round(S['done'][i], 2) if S['done'][i] else None for i in S['order']], 'fin', S['C']['finish'], 'cpu', round(time.time() - t0), flush=True)

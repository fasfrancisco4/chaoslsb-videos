# Landscape colour battle sim: 6 teams in a wide arena; bigger absorbs smaller of another colour, oversize bursts.
import numpy as np
X0, X1, Y0, Y1 = 24, 884, 98, 700
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2
NT = 6

def simulate(seed=1, per=60, maxt=100.0, rec=30, sub=3, vs=0.5, grav=8, rmax=60, pieces=12, rlo=7, rhi=12, EX=700):
    rng = np.random.default_rng(seed)
    N = per * NT; col = np.repeat(np.arange(NT), per)
    r = rng.uniform(rlo, rhi, N)
    gw, gh = (X1 - X0) / 3, (Y1 - Y0) / 2
    gx = col % 3; gy = col // 3
    x = X0 + gx * gw + rng.uniform(25, gw - 25, N); y = Y0 + gy * gh + rng.uniform(25, gh - 25, N)
    ang = rng.uniform(0, 2 * np.pi, N); sp = rng.uniform(180, 300, N) * vs
    vx = np.cos(ang) * sp; vy = np.sin(ang) * sp
    for _ in range(60):
        dx = x[:, None] - x[None]; dy = y[:, None] - y[None]; d = np.hypot(dx, dy) + np.eye(N) * 1e6
        ov = np.clip(r[:, None] + r[None] + 2 - d, 0, None)
        x += (ov * dx / d).sum(1) * 0.5; y += (ov * dy / d).sum(1) * 0.5
        x = np.clip(x, X0 + r, X1 - r); y = np.clip(y, Y0 + r, Y1 - r)
    padf = lambda v, fill: np.concatenate([v, np.full(EX, fill, dtype=v.dtype)])
    x, y, r, vx, vy = [padf(v, 0.0) for v in (x, y, r, vx, vy)]; col = padf(col, 0)
    alive = np.zeros(N + EX, bool); alive[:N] = True; last = np.full(N + EX, -99.0)
    splits = []; events = []
    dt = 1 / (rec * sub); frames = []; t = 0.0; nf = int(round(maxt * rec)) + 1
    for f in range(nf):
        frames.append((x.astype(np.float32), y.astype(np.float32), r.astype(np.float32), col.copy(), alive.copy(), last.astype(np.float32)))
        for s in range(sub):
            t += dt
            a = np.where(alive)[0]
            gxx = CX - x[a]; gyy = CY - y[a]; gd = np.hypot(gxx, gyy) + 1
            vx[a] += gxx / gd * grav * dt; vy[a] += gyy / gd * grav * dt
            spd = np.hypot(vx[a], vy[a]) + 1e-6; tgt = 250 * vs * (9 / r[a]) ** 0.45
            k = 1 + (tgt / spd - 1) * 0.03; vx[a] *= k; vy[a] *= k
            x[a] += vx[a] * dt; y[a] += vy[a] * dt
            for arr, v, lo, hi in ((x, vx, X0, X1), (y, vy, Y0, Y1)):
                m = arr[a] - r[a] < lo; arr[a[m]] = lo + r[a[m]]; v[a[m]] = np.abs(v[a[m]])
                m = arr[a] + r[a] > hi; arr[a[m]] = hi - r[a[m]]; v[a[m]] = -np.abs(v[a[m]])
            xa, ya, ra = x[a], y[a], r[a]
            dx = xa[:, None] - xa[None]; dy = ya[:, None] - ya[None]
            hitm = (dx * dx + dy * dy) < (ra[:, None] + ra[None]) ** 2
            hitm = np.triu(hitm, 1)
            Ii, Jj = np.nonzero(hitm)
            used = set()
            for i, j in zip(a[Ii], a[Jj]):
                if i in used or j in used or not (alive[i] and alive[j]): continue
                if col[i] != col[j]:
                    if r[j] > r[i] or (r[j] == r[i] and rng.random() < .5): i, j = j, i
                    Ai, Aj = r[i] ** 2, r[j] ** 2; A = Ai + Aj
                    x[i] = (x[i] * Ai * 1.6 + x[j] * Aj) / (Ai * 1.6 + Aj); y[i] = (y[i] * Ai * 1.6 + y[j] * Aj) / (Ai * 1.6 + Aj)
                    vx[i] = (vx[i] * Ai + vx[j] * Aj) / A; vy[i] = (vy[i] * Ai + vy[j] * Aj) / A
                    events.append((t, x[j], y[j], r[j], col[j], col[i], r[i]))
                    r[i] = np.sqrt(A); alive[j] = False; last[i] = t
                    x[i] = np.clip(x[i], X0 + r[i], X1 - r[i]); y[i] = np.clip(y[i], Y0 + r[i], Y1 - r[i])
                    used.add(i); used.add(j)
                else:
                    ddx = x[i] - x[j]; ddy = y[i] - y[j]; dd = np.hypot(ddx, ddy) + 1e-6
                    nx, ny = ddx / dd, ddy / dd; ov = r[i] + r[j] - dd
                    mi, mj = r[i] ** 2, r[j] ** 2
                    x[i] += nx * ov * mj / (mi + mj); y[i] += ny * ov * mj / (mi + mj)
                    x[j] -= nx * ov * mi / (mi + mj); y[j] -= ny * ov * mi / (mi + mj)
                    rv = (vx[i] - vx[j]) * nx + (vy[i] - vy[j]) * ny
                    if rv < 0:
                        p = 2 * rv / (mi + mj); vx[i] -= p * mj * nx; vy[i] -= p * mj * ny; vx[j] += p * mi * nx; vy[j] += p * mi * ny
            for i in np.where(alive & (r > rmax))[0]:
                A = r[i] ** 2; m = pieces; rr = np.sqrt(A / m)
                splits.append((t, x[i], y[i], r[i], col[i]))
                alive[i] = False
                free = np.where(~alive)[0][:m]
                for kk, j in enumerate(free):
                    th = 2 * np.pi * kk / m + rng.uniform(-.2, .2); ring = r[i] * rng.uniform(.35, .8)
                    x[j] = np.clip(x[i] + np.cos(th) * ring, X0 + rr, X1 - rr); y[j] = np.clip(y[i] + np.sin(th) * ring, Y0 + rr, Y1 - rr)
                    vx[j] = vx[i] * .3 + np.cos(th) * 330 * vs; vy[j] = vy[i] * .3 + np.sin(th) * 330 * vs
                    r[j] = rr; col[j] = col[i]; alive[j] = True; last[j] = t
    return dict(frames=frames, events=events, splits=splits)

def shares(fr):
    x, y, r, col, al, _ = fr
    return np.array([(r[al & (col == c)].astype(np.float64) ** 2).sum() for c in range(NT)])

if __name__ == '__main__':
    import sys, time, pickle
    sd = int(sys.argv[1]); t0 = time.time()
    import os
    kw = eval(os.environ.get('KW', '{}'))
    S = simulate(sd, **kw)
    sh = np.array([shares(f) for f in S['frames']]); sh /= sh.sum(1, keepdims=True)
    lead = sh.argmax(1); chg = np.where(np.diff(lead) != 0)[0]
    print(sd, os.environ.get('KW'), 'cpu', round(time.time() - t0), 'final', np.round(sh[-1], 3), 'lead changes', len(chg), 'last at', chg[-6:] / 30 if len(chg) else None,
          'events', len(S['events']), 'splits', len(S['splits']), flush=True)
    with open(sys.argv[2], 'wb') as fh: pickle.dump(S, fh)

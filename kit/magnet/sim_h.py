"""Magnetic pendulum, generalised to n magnets (landscape 'best of' version).
usage: python sim_h.py OUT_DIR   -> precomputes acts + 3- and 4-magnet basin maps (low-res)."""
import numpy as np, sys, os

K, B, H = 0.30, 0.16, 0.30


def mags(n, ang0):
    return np.array([[np.cos(ang0 + i * 2 * np.pi / n), np.sin(ang0 + i * 2 * np.pi / n)] for i in range(n)])


M3 = mags(3, np.pi / 2)
M4 = mags(4, np.pi / 4)


def acc(x, y, vx, vy, M):
    ax = -K * x - B * vx
    ay = -K * y - B * vy
    for mx, my in M:
        dx = mx - x; dy = my - y
        d2 = dx * dx + dy * dy + H * H
        d3 = d2 * np.sqrt(d2)
        ax = ax + dx / d3; ay = ay + dy / d3
    return ax, ay


def step(s, dt, M):
    x, y, vx, vy = s
    a1 = acc(x, y, vx, vy, M)
    x2, y2, u2, w2 = x + .5 * dt * vx, y + .5 * dt * vy, vx + .5 * dt * a1[0], vy + .5 * dt * a1[1]
    a2 = acc(x2, y2, u2, w2, M)
    x3, y3, u3, w3 = x + .5 * dt * u2, y + .5 * dt * w2, vx + .5 * dt * a2[0], vy + .5 * dt * a2[1]
    a3 = acc(x3, y3, u3, w3, M)
    x4, y4, u4, w4 = x + dt * u3, y + dt * w3, vx + dt * a3[0], vy + dt * a3[1]
    a4 = acc(x4, y4, u4, w4, M)
    return (x + dt / 6 * (vx + 2 * u2 + 2 * u3 + u4), y + dt / 6 * (vy + 2 * w2 + 2 * w3 + w4),
            vx + dt / 6 * (a1[0] + 2 * a2[0] + 2 * a3[0] + a4[0]), vy + dt / 6 * (a1[1] + 2 * a2[1] + 2 * a3[1] + a4[1]))


def trajectory(x0, y0, M, T=36.0, dt=0.005):
    x0 = np.atleast_1d(np.array(x0, float)); y0 = np.atleast_1d(np.array(y0, float))
    n = int(T / dt)
    s = (x0.copy(), y0.copy(), 0 * x0, 0 * x0)
    out = np.zeros((n + 1, 2, len(x0)), np.float32)
    out[0] = [s[0], s[1]]
    for i in range(n):
        s = step(s, dt, M); out[i + 1] = [s[0], s[1]]
    return out


def settle(tr, M, dt, r=0.35):
    x, y = tr[-1, 0], tr[-1, 1]
    m = int(np.argmin([(x - mx) ** 2 + (y - my) ** 2 for mx, my in M]))
    d = np.hypot(tr[:, 0] - M[m, 0], tr[:, 1] - M[m, 1])
    o = np.where(d > r)[0]
    return m, (o[-1] + 1) * dt if len(o) else 0.0


def basin(M, xr, yr, nx, ny, T=45.0, dt=0.02, settle_r=0.35):
    xs = np.linspace(-xr, xr, nx); ys = np.linspace(yr, -yr, ny)
    X, Y = np.meshgrid(xs, ys)
    s = (X.copy(), Y.copy(), np.zeros_like(X), np.zeros_like(X))
    last = np.zeros_like(X)
    for i in range(int(T / dt)):
        s = step(s, dt, M)
        if i % 5 == 0:
            d = np.min([(s[0] - mx) ** 2 + (s[1] - my) ** 2 for mx, my in M], axis=0)
            last[d > settle_r ** 2] = (i + 1) * dt
    d = np.array([(s[0] - mx) ** 2 + (s[1] - my) ** 2 for mx, my in M])
    return np.argmin(d, axis=0), last


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    DT = 0.005
    if not os.path.exists(f'{out}/acts.npz'):
        t1 = trajectory([0.766], [-1.625], M3, T=36, dt=DT)
        offs = np.arange(6) * 0.001
        t2 = trajectory(-0.7454 + offs, 1.8066 + 0 * offs, M3, T=36, dt=DT)
        m1, s1 = settle(t1[:, :, 0], M3, DT)
        ms, ss = zip(*[settle(t2[:, :, i], M3, DT) for i in range(6)])
        np.savez(f'{out}/acts.npz', t1=t1, t2=t2, m1=m1, s1=s1, m2=np.array(ms), s2=np.array(ss), dt=DT)
        print('act1', m1, s1, 'act2', ms, ss, flush=True)
    XR, YR = 2.6, 2.6 * 9 / 16
    for name, M in (('3', M3), ('4', M4)):
        f = f'{out}/map{name}.npz'
        if not os.path.exists(f):
            idx, t = basin(M, XR, YR, 480, 270)
            np.savez(f, idx=idx, t=t, xr=XR, yr=YR)
            print('map', name, 'done', t.max(), flush=True)

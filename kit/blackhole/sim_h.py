"""Black hole swallowing dots - landscape extended version: 3 rounds (1, 2, 3 holes), different start patterns."""
import numpy as np
W, H, FPS = 1280, 720, 30
CX, CY = W / 2, H / 2


def pattern(kind, rng):
    if kind == 'grid':
        nx, ny, sp = 92, 50, 13.0
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        x = CX + (gx.ravel() - (nx - 1) / 2) * sp; y = CY + (gy.ravel() - (ny - 1) / 2) * sp
        u = gy.ravel() / (ny - 1)
    elif kind == 'hex':
        nx, ny, sp = 88, 56, 13.5
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        x = CX + (gx.ravel() - (nx - 1) / 2 + 0.5 * (gy.ravel() % 2)) * sp
        y = CY + (gy.ravel() - (ny - 1) / 2) * sp * 0.866
        u = gx.ravel() / (nx - 1)
    else:  # sunflower (golden angle), stretched to 16:9
        n = 5200; k = np.arange(n) + 1
        r = np.sqrt(k / n); a = k * 2.39996323
        x = CX + r * np.cos(a) * 610; y = CY + r * np.sin(a) * 345
        u = r
    p = np.stack([x, y], 1).astype(float); p += rng.normal(0, 0.4, p.shape)
    return p, u


def holes_at(nh, t, R=165, om=0.55):
    if nh == 1: return np.array([[CX, CY]])
    a = om * t + np.arange(nh) * 2 * np.pi / nh
    return np.stack([CX + R * 1.25 * np.cos(a), CY + R * np.sin(a)], 1)


def simulate(kind, nh, T_EAT=27.0, seed=3, k0=0.022, k1=0.0085):
    rng = np.random.default_rng(seed)
    p, u = pattern(kind, rng); N = len(p); home = p.copy()
    GM0 = 1.5e6
    d = p - [CX, CY]; r = np.hypot(*d.T) + 1e-6
    tang = np.stack([-d[:, 1], d[:, 0]], 1) / r[:, None]
    v = tang * (0.6 * np.sqrt(GM0 / np.maximum(r, 60)))[:, None] * rng.uniform(0.9, 1.1, N)[:, None]
    alive = np.ones(N, bool); eat_t = np.full(N, np.inf)
    frames = []; rhs = []; eats = []; hs = []
    nf = int(T_EAT * FPS); sub = 5; dt = 1 / FPS / sub; ate = 0
    for f in range(nf):
        t = f / FPS
        frac = ate / N; GM = GM0 * (1 + 1.2 * frac) / nh; rh = (26 + 30 * frac) / np.sqrt(nh) * (1 if nh == 1 else 1.15)
        k = k0 + k1 * t + (0 if t < T_EAT - 4 else 1.5 * (t - (T_EAT - 4)) ** 2)
        cnt = 0
        HP = holes_at(nh, t)
        if t > T_EAT - 1.3:
            a = np.where(alive)[0]
            dd = ((p[a, None, :] - HP[None]) ** 2).sum(2); j = dd.argmin(1)
            p[a] = HP[j] + (p[a] - HP[j]) * 0.86
        for s in range(sub):
            ts = t + s * dt; HP = holes_at(nh, ts)
            a = alive
            acc = np.zeros((a.sum(), 2))
            for hx, hy in HP:
                d = p[a] - [hx, hy]; r2 = (d ** 2).sum(1) + 300; acc -= GM * d / (r2 * np.sqrt(r2))[:, None]
            v[a] += acc * dt; v[a] *= (1 - k * dt); p[a] += v[a] * dt
            new = np.zeros(N, bool)
            for hx, hy in HP:
                new |= alive & (np.hypot(p[:, 0] - hx, p[:, 1] - hy) < rh)
            if new.any():
                alive[new] = False; eat_t[new] = t; cnt += new.sum(); ate += new.sum()
        frames.append(p.astype(np.float32).copy()); rhs.append(rh); eats.append(cnt); hs.append(holes_at(nh, t))
    return dict(frames=frames, rh=np.array(rhs), eats=np.array(eats), eat_t=eat_t, u=u, home=home, N=N,
                alive_end=alive.copy(), holes=np.array(hs), nh=nh)


ROUNDS = [('grid', 1, 0.008, 0.0035), ('hex', 2, 0.022, 0.013), ('sun', 3, 0.022, 0.013)]

if __name__ == "__main__":
    import sys, time
    for kind, nh, a, b in ROUNDS:
        t0 = time.time(); S = simulate(kind, nh, k0=a, k1=b)
        left = S['N'] - np.cumsum(S['eats'])
        print(kind, nh, S['N'], [int(left[s * FPS]) for s in range(0, 27, 3)], 'end', int(left[-1]), 'last', S['eat_t'][np.isfinite(S['eat_t'])].max(), round(time.time() - t0, 1))

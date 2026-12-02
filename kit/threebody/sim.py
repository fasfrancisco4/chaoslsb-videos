"""3-body problem sim. usage: sim.py OUT_DIR [seed]  -> chaos.npz, eight.npz"""
import numpy as np, sys
from scipy.integrate import solve_ivp
EPS2 = 0.02 ** 2
M = np.array([1.0, 1.0, 1.0])


def rhs(t, y):
    p = y[:6].reshape(3, 2); v = y[6:]
    d = p[None, :, :] - p[:, None, :]
    r3 = ((d ** 2).sum(-1) + EPS2) ** 1.5
    a = (M[None, :, None] * d / r3[..., None]).sum(1)
    return np.concatenate([v, a.ravel()])


def init(seed):
    r = np.random.default_rng(seed)
    p = r.uniform(-1, 1, (3, 2)); v = r.uniform(-0.35, 0.35, (3, 2))
    p -= p.mean(0); v -= v.mean(0)
    return np.concatenate([p.ravel(), v.ravel()])


def run(y0, T, n):
    ts = np.linspace(0, T, n)
    s = solve_ivp(rhs, (0, T), y0, t_eval=ts, method='DOP853', rtol=1e-10, atol=1e-12)
    return s.t, s.y.T


def ejection(Y):
    """first index where a body is >3.5 from the other two's COM and unbound; return (idx, body)"""
    for k in range(len(Y)):
        p = Y[k, :6].reshape(3, 2); v = Y[k, 6:].reshape(3, 2)
        for i in range(3):
            o = [j for j in range(3) if j != i]
            c = p[o].mean(0); cv = v[o].mean(0)
            d = np.linalg.norm(p[i] - c)
            if d > 3.5:
                mu = 2 / 3.0
                e = 0.5 * mu * np.sum((v[i] - cv) ** 2) - 2 / d
                if e > 0:
                    return k, i
    return None


def encounters(Y, thr=0.25):
    cnt = 0; near = np.zeros(3, bool); ev = []
    for k in range(len(Y)):
        p = Y[k, :6].reshape(3, 2)
        for q, (i, j) in enumerate([(0, 1), (0, 2), (1, 2)]):
            d = np.linalg.norm(p[i] - p[j])
            if d < thr and not near[q]:
                near[q] = True; cnt += 1; ev.append((k, i, j))
            elif d > thr * 1.6:
                near[q] = False
    return ev


if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'search':
        for seed in range(400):
            t, Y = run(init(seed), 60, 3000)
            e = ejection(Y)
            if e:
                tt = t[e[0]]; n = len(encounters(Y[:e[0]]))
                if 25 < tt < 55 and n >= 10:
                    print(seed, round(tt, 1), e[1], n, flush=True)
        sys.exit()
    seed = int(sys.argv[2]); T = float(sys.argv[3])
    t, Y = run(init(seed), T, 20000)
    np.savez(f'{out}/chaos.npz', t=t, Y=Y)
    # figure-eight (Chenciner-Montgomery / Moore)
    x1 = np.array([0.97000436, -0.24308753]); v3 = np.array([-0.93240737, -0.86473146])
    y0 = np.concatenate([x1, -x1, [0, 0], -v3 / 2, -v3 / 2, v3])
    t2, Y2 = run(y0, 6.3259 * 3, 6000)
    np.savez(f'{out}/eight.npz', t=t2, Y=Y2)
    print('ejection', ejection(Y), 'enc', len(encounters(Y)))

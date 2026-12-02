"""Precompute everything the render needs: act-1 bob, act-2 six bobs, three basin maps."""
import numpy as np, sys, os, sim
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
DT = 0.005
A1 = (0.766, -1.625)
A2 = (-0.7454, 1.8066)
ZC = tuple(float(v) for v in sys.argv[2].split(',')) if len(sys.argv) > 2 else (0.0, 1.6)


def settle(tr, r=0.35):
    m = sim.final_mag(tr)
    d = np.hypot(tr[:, 0] - sim.MAGS[m, 0], tr[:, 1] - sim.MAGS[m, 1])
    o = np.where(d > r)[0]
    return m, (o[-1] + 1) * DT


if not os.path.exists(f'{out}/acts.npz'):
    t1 = sim.trajectory(A1[0], A1[1], T=30, dt=DT)
    offs = np.arange(6) * 0.001
    t2 = sim.trajectory(A2[0] + offs, A2[1] + 0 * offs, T=30, dt=DT)
    m1, s1 = settle(t1)
    ms, ss = zip(*[settle(t2[:, :, i]) for i in range(6)])
    np.savez(f'{out}/acts.npz', t1=t1, t2=t2, m1=m1, s1=s1, m2=np.array(ms), s2=np.array(ss), dt=DT)
    print('act1', m1, s1, 'act2', ms, ss)
for name, cx, cy, half in [('B', ZC[0], ZC[1], 0.55), ('C', ZC[0], ZC[1], 0.13)]:
    f = f'{out}/map{name}.npz'
    if not os.path.exists(f):
        idx, t = sim.basin(cx, cy, half, 600)
        np.savez(f, idx=idx, t=t, cx=cx, cy=cy, half=half)
        print('map', name, 'done')

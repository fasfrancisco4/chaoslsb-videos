"""Magnetic pendulum (top view): bob over 3 magnets, spring-like gravity pull to centre,
air damping. Vectorised RK4 so the same code integrates one bob or a whole grid."""
import numpy as np

K = 0.30      # gravity restoring (small-angle)
B = 0.16      # damping
H = 0.30      # height of bob above magnet plane (softening)
R_MAG = 1.0
ANG0 = np.pi / 2
MAGS = np.array([[R_MAG * np.cos(ANG0 + i * 2 * np.pi / 3),
                  R_MAG * np.sin(ANG0 + i * 2 * np.pi / 3)] for i in range(3)])


def acc(x, y, vx, vy):
    ax = -K * x - B * vx
    ay = -K * y - B * vy
    for mx, my in MAGS:
        dx = mx - x
        dy = my - y
        d3 = (dx * dx + dy * dy + H * H) ** 1.5
        ax = ax + dx / d3
        ay = ay + dy / d3
    return ax, ay


def step(s, dt):
    x, y, vx, vy = s
    a1 = acc(x, y, vx, vy)
    k1 = (vx, vy, a1[0], a1[1])
    a2 = acc(x + .5 * dt * k1[0], y + .5 * dt * k1[1], vx + .5 * dt * k1[2], vy + .5 * dt * k1[3])
    k2 = (vx + .5 * dt * k1[2], vy + .5 * dt * k1[3], a2[0], a2[1])
    a3 = acc(x + .5 * dt * k2[0], y + .5 * dt * k2[1], vx + .5 * dt * k2[2], vy + .5 * dt * k2[3])
    k3 = (vx + .5 * dt * k2[2], vy + .5 * dt * k2[3], a3[0], a3[1])
    a4 = acc(x + dt * k3[0], y + dt * k3[1], vx + dt * k3[2], vy + dt * k3[3])
    k4 = (vx + dt * k3[2], vy + dt * k3[3], a4[0], a4[1])
    return tuple(s[i] + dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4))


def trajectory(x0, y0, T=40.0, dt=0.005):
    n = int(T / dt)
    s = (np.array(x0, float), np.array(y0, float), np.zeros_like(np.array(x0, float)), np.zeros_like(np.array(x0, float)))
    out = np.zeros((n + 1, 4) + np.shape(x0))
    out[0] = np.array(s)
    for i in range(n):
        s = step(s, dt)
        out[i + 1] = np.array(s)
    return out  # (steps, 4, ...)


def basin(cx, cy, half, N, T=45.0, dt=0.02, settle_r=0.35):
    """Return (magnet index grid, settle time grid) for N x N starts in a square."""
    xs = np.linspace(cx - half, cx + half, N)
    ys = np.linspace(cy + half, cy - half, N)  # top row = +y
    X, Y = np.meshgrid(xs, ys)
    s = (X.copy(), Y.copy(), np.zeros_like(X), np.zeros_like(X))
    last_out = np.zeros_like(X)
    nsteps = int(T / dt)
    for i in range(nsteps):
        s = step(s, dt)
        if i % 5 == 0:
            d = np.min([(s[0] - mx) ** 2 + (s[1] - my) ** 2 for mx, my in MAGS], axis=0)
            far = d > settle_r ** 2
            last_out[far] = (i + 1) * dt
    d = np.array([(s[0] - mx) ** 2 + (s[1] - my) ** 2 for mx, my in MAGS])
    idx = np.argmin(d, axis=0)
    return idx, last_out


def final_mag(tr):
    x, y = tr[-1, 0], tr[-1, 1]
    return int(np.argmin([(x - mx) ** 2 + (y - my) ** 2 for mx, my in MAGS]))

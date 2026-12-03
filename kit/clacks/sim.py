"""Bloques que chocan (elásticos, sin fricción) contra una pared: con relación de masas 100^n
el número total de choques da los dígitos de pi (3, 31, 314, 3141). Simulación por eventos exacta."""
import numpy as np

WALL = 110.0  # x de la pared (px)


def simulate(ratio, w1, w2, x1, x2, V):
    """Devuelve lista de estados (t, x1, v1, x2, v2) en cada evento y lista de eventos (t, tipo)."""
    m1, m2 = 1.0, float(ratio)
    t = 0.0; v1 = 0.0; v2 = -V
    states = [(t, x1, v1, x2, v2)]; ev = []
    while True:
        dts = []
        if v1 > v2: dts.append(((x2 - (x1 + w1)) / (v1 - v2), 'b'))
        if v1 < 0: dts.append(((x1 - WALL) / (-v1), 'w'))
        if not dts: break
        dt, kind = min(dts)
        dt = max(dt, 0.0)
        t += dt; x1 += v1 * dt; x2 += v2 * dt
        if kind == 'b':
            u1 = ((m1 - m2) * v1 + 2 * m2 * v2) / (m1 + m2)
            u2 = ((m2 - m1) * v2 + 2 * m1 * v1) / (m1 + m2)
            v1, v2 = u1, u2; x1 = min(x1, x2 - w1)
        else:
            v1 = -v1; x1 = WALL
        states.append((t, x1, v1, x2, v2)); ev.append((t, kind))
    return np.array(states), ev


def pos_at(states, t):
    k = np.searchsorted(states[:, 0], t, side='right') - 1
    k = np.clip(k, 0, len(states) - 1)
    s = states[k]; dt = t - s[0]
    return s[1] + s[2] * dt, s[3] + s[4] * dt


if __name__ == '__main__':
    for n, V in enumerate([260, 230, 200, 170]):
        st, ev = simulate(100 ** n, 110, 110 + 70 * n, 330, 640, V)
        ts = [e[0] for e in ev]
        print(100 ** n, len(ev), 'first %.2f last %.2f' % (ts[0], ts[-1]))

"""Braquistócrona: 4 rampas sin rozamiento de A=(0,0) a B=(pi,2) (y hacia abajo, metros, g=9.81).
Integra s'' = g*dy/ds sobre cada curva (polilínea fina) y devuelve posición(t)."""
import numpy as np
G = 9.81
BX, BY = np.pi, 2.0

def curve_straight(n=4000):
    u = np.linspace(0, 1, n); return np.column_stack([BX * u, BY * u])

def curve_cycloid(n=4000):
    th = np.linspace(0, np.pi, n); return np.column_stack([th - np.sin(th), 1 - np.cos(th)])

def curve_circle(n=4000):
    c = (BX**2 + BY**2) / (2 * BX); R = c
    phi = np.linspace(np.pi, np.arctan2(BY, BX - c), n)
    return np.column_stack([c + R * np.cos(phi), R * np.sin(phi)])

def curve_dive(n=4000, rho=0.45):
    a = np.column_stack([np.zeros(800), np.linspace(0, BY - rho, 800)])
    ph = np.linspace(np.pi, np.pi / 2, 600)
    b = np.column_stack([rho + rho * np.cos(ph), BY - rho + rho * np.sin(ph)])
    c = np.column_stack([np.linspace(rho, BX, 1600), np.full(1600, BY)])
    return np.vstack([a, b[1:], c[1:]])

class Track:
    def __init__(self, pts):
        self.p = pts
        d = np.hypot(*np.diff(pts, axis=0).T); self.s = np.concatenate([[0], np.cumsum(d)])
        self.L = self.s[-1]
        self.slope = np.gradient(pts[:, 1], self.s)
        self.run()
    def at_s(self, s):
        return np.interp(s, self.s, self.p[:, 0]), np.interp(s, self.s, self.p[:, 1])
    def run(self, dt=2e-5):
        s, v, t = 1e-9, 0.0, 0.0; ts = [0.0]; ss = [0.0]; vs = [0.0]
        f = lambda s: G * np.interp(s, self.s, self.slope)
        while s < self.L:
            # velocity-Verlet
            a = f(s); s2 = s + v * dt + 0.5 * a * dt * dt; v = v + 0.5 * (a + f(s2)) * dt; s = s2; t += dt
            # corrige la energía (sin deriva): v = sqrt(2 g y)
            y = np.interp(min(s, self.L), self.s, self.p[:, 1]); v = np.sqrt(max(2 * G * y, 0)) if t > 0.01 else v
            if len(ts) % 25 == 0 or s >= self.L: ts.append(t); ss.append(min(s, self.L)); vs.append(v)
            else: ts.append(t); ss.append(min(s, self.L)); vs.append(v)
        self.ts, self.ss, self.vs = np.array(ts)[::10], np.array(ss)[::10], np.array(vs)[::10]
        # tiempo exacto de llegada por interpolación
        self.T = t - (s - self.L) / max(v, 1e-6)
    def pos(self, t):
        s = np.interp(t, self.ts, self.ss) if t < self.T else self.L
        return self.at_s(s)
    def speed(self, t):
        return np.interp(t, self.ts, self.vs) if t < self.T else 0.0

TRACKS = None
def build():
    return [Track(curve_straight()), Track(curve_circle()), Track(curve_dive()), Track(curve_cycloid())]

# tautócrona: cuenco cicloide de radio r, ángulo th en [0, 2pi], fondo en th=pi
def tauto_pos(th0, t, r=1.0):
    w = np.sqrt(G / (4 * r)); u0 = 4 * r * np.cos(th0 / 2)   # longitud de arco desde el fondo (signo: lado izq +)
    u = u0 * np.cos(w * t)
    th = 2 * np.arccos(np.clip(u / (4 * r), -1, 1))
    return r * (th - np.sin(th)), r * (1 - np.cos(th))
TAUTO_T = np.pi * np.sqrt(1.0 / G)

if __name__ == '__main__':
    import time; t0 = time.time()
    for k, tr in zip(['straight', 'circle', 'dive', 'cycloid'], build()):
        print(k, round(tr.T, 4), round(tr.L, 3))
    print('cycloid theory', np.pi * np.sqrt(1 / G), 'tauto', TAUTO_T, time.time() - t0)

# Domino amplification: each domino 1.3x bigger than the last (kinematics + rigid-rod falls)
import numpy as np, math
W, H, FPS = 1280, 720, 30
import os
N, R = int(os.environ.get("DOM_N", 28)), float(os.environ.get("DOM_R", 1.3))
G = float(os.environ.get("DOM_G", 22.0))
h = R ** np.arange(N); th = 0.17 * h; dep = 0.5 * h; gap = 0.5 * h
back = np.zeros(N); piv = np.zeros(N)
x = 0.0
for i in range(N):
    back[i] = x; piv[i] = x + th[i]; x = piv[i] + gap[i]
T_HIT0 = float(os.environ.get("DOM_T0", 8.5))
def fall(hh, th0, w0, stop):
    """integrate rod about pivot from th0 with w0 until angle >= stop; returns time-series"""
    k = 1.5 * G / hh; t, a, w, dt = 0.0, th0, w0, 1e-4; ts, As = [0.0], [a]
    while a < stop:
        w += k * math.sin(a) * dt; a += w * dt; t += dt
        if len(ts) and t - ts[-1] >= 1 / 600: ts.append(t); As.append(a)
    ts.append(t); As.append(min(a, stop)); return np.array(ts), np.array(As), w
start = np.zeros(N); curves = []
t = T_HIT0
for i in range(N):
    start[i] = t
    w0 = 0.55 * math.sqrt(1.5 * G / h[i])
    stop = math.asin(gap[i] / h[i]) if i < N - 1 else math.pi / 2
    ts, As, wend = fall(h[i], 0.0, w0, stop)
    curves.append((ts, As)); t += ts[-1]
T_END = t                     # giant hits the ground
def wvec(phi): return np.array([math.cos(phi), -math.sin(phi)])
def uvec(phi): return np.array([math.sin(phi), math.cos(phi)])
def contact_angle(i, phi_next):
    """angle of domino i whose front-top corner rests on back face of i+1 (angle phi_next)"""
    pn = np.array([piv[i + 1], 0.0]); wn = wvec(phi_next); p0 = np.array([piv[i], 0.0])
    f = lambda a: np.dot(p0 + h[i] * uvec(a) - pn, wn) + th[i + 1]
    if f(math.pi / 2) < 0: return math.pi / 2
    lo, hi = 0.0, math.pi / 2
    for _ in range(40):
        m = 0.5 * (lo + hi)
        if f(m) < 0: lo = m
        else: hi = m
    return 0.5 * (lo + hi)
def angles(T):
    a = np.zeros(N)
    k = int(np.searchsorted(start, T, side='right')) - 1   # free-falling domino
    if k < 0: return a, -1
    ts, As = curves[k]
    a[k] = np.interp(T - start[k], ts, As)
    if k == N - 1 and T >= T_END:   # small settle bounce
        dt = T - T_END; a[k] = math.pi / 2 - 0.035 * abs(math.sin(dt * 14)) * math.exp(-dt * 6)
    for i in range(k - 1, -1, -1): a[i] = contact_angle(i, a[i + 1])
    return a, k

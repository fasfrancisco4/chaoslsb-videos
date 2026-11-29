# Pendulum wave: N ideal pendulums, pendulum k completes N0+k swings in TCYC seconds,
# so they drift into m-group patterns at TCYC/m and line up again at TCYC.
import numpy as np, math
W, H, FPS = 1080, 1920, 30
N = 18
N0 = 20
TCYC = 26.0          # realignment time (s of simulated motion)
T0 = 0.35            # release moment in video time
AMP = 360            # horizontal amplitude in px (top view)
CX = W / 2
Y0, Y1 = 470, 1530   # first / last bob rows
G = 9.81
FREQ = np.array([(N0 + k) / TCYC for k in range(N)])
LEN = G / (2 * math.pi * FREQ) ** 2   # metres, small-angle formula
YS = np.linspace(Y0, Y1, N)

def xs(T):
    t = max(0.0, T - T0)
    t = min(t, TCYC)            # freeze exactly in line at the end
    return CX + AMP * np.cos(2 * math.pi * FREQ * t)

def right_turns():
    """(time, k) when pendulum k reaches its right extreme (ping moments)."""
    ev = []
    for k in range(N):
        n = 0
        while True:
            t = n / FREQ[k]
            if t > TCYC + 1e-6: break
            ev.append((T0 + t, k)); n += 1
    return sorted(ev)

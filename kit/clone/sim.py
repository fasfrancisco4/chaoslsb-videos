# Cada rebote en la pared = 1 bola nueva, hasta llenar el círculo; presión, grietas y estallido.
# uso: python3 sim.py out.pkl [seed]
import pymunk, numpy as np, math, pickle, sys, random
FPS = 30; CX, CY, R = 540.0, 930.0, 430.0; r0 = 13.0; V0 = 560.0
CAP = 680; T_CAP = 15.5; T_INFL = (16.0, 20.0); T_BURST = 20.4; SLOW = (20.25, 21.9, 0.33); T_END = 28.5
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 3; rnd = random.Random(seed)
sp = pymunk.Space(); sp.iterations = 12
NSEG = 120; walls = []
for k in range(NSEG):
    a0 = 2 * math.pi * k / NSEG; a1 = 2 * math.pi * (k + 1) / NSEG
    s = pymunk.Segment(sp.static_body, (CX + (R + 6) * math.cos(a0), CY + (R + 6) * math.sin(a0)),
                       (CX + (R + 6) * math.cos(a1), CY + (R + 6) * math.sin(a1)), 6)
    s.elasticity = 1.0; s.friction = 0.0; walls.append(s)
sp.add(*walls)
balls = []   # (body, shape, gen, cooldown_until, prev_vr)
def add_ball(x, y, vx, vy, T):
    b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r0)); b.position = (x, y); b.velocity = (vx, vy)
    s = pymunk.Circle(b, r0); s.elasticity = 1.0; s.friction = 0.0
    sp.add(b, s); balls.append([b, s, len(balls), T + 0.25, 0.0])
add_ball(CX + 150, CY - 260, 300, -470, 0.0)
def target(T): return min(CAP, 2 * math.exp(math.log(CAP / 2) / T_CAP * T))
frames = []; spawns = []; hits = []; T = 0.0; f = 0; burst = False; rad = r0
while T < T_END:
    spd = SLOW[2] if SLOW[0] <= T < SLOW[1] else 1.0
    dt = spd / FPS
    # inflate
    if T_INFL[0] <= T < T_BURST:
        u = (T - T_INFL[0]) / (T_INFL[1] - T_INFL[0]); nr = r0 * (1 + 0.075 * min(u, 1.0))
        if abs(nr - rad) > 0.02:
            rad = nr
            for bl in balls: bl[1].unsafe_set_radius(rad)
    if not burst and T >= T_BURST:
        burst = True; sp.remove(*walls); sp.gravity = (0, 1500)
        for bl in balls:
            b = bl[0]; dx, dy = b.position.x - CX, b.position.y - CY; d = math.hypot(dx, dy) + 1e-6
            k = 500 + 900 * (d / R) ** 1.5
            b.velocity = (b.velocity.x * 0.4 + dx / d * k, b.velocity.y * 0.4 + dy / d * k - 250)
    for _ in range(4): sp.step(dt / 4)
    T += dt
    nh = 0
    if not burst:
        newb = []
        for bl in balls:
            b = bl[0]; dx, dy = b.position.x - CX, b.position.y - CY; d = math.hypot(dx, dy) + 1e-6
            vr = (b.velocity.x * dx + b.velocity.y * dy) / d
            v = b.velocity.length
            if v > 1: b.velocity = b.velocity * ((0.85 * v + 0.15 * V0) / v) if len(balls) > 200 else b.velocity * (V0 / v)
            if d > R - rad - 24 and bl[4] > 30 and vr < 0:
                nh += 1; ang = math.atan2(dy, dx); hits.append((T, ang))
                if len(balls) + len(newb) < target(T) and T >= bl[3]:
                    newb.append((bl, dx / d, dy / d))
            bl[4] = vr
        for bl, nx, ny in newb:
            b = bl[0]
            for tries in range(16):
                ang = math.atan2(-ny, -nx) + rnd.uniform(-1.2, 1.2); dist = 2.1 * rad + rnd.uniform(0, 6 * tries)
                x = b.position.x + math.cos(ang) * dist; y = b.position.y + math.sin(ang) * dist
                if math.hypot(x - CX, y - CY) > R - rad - 2: continue
                if not sp.point_query((x, y), rad * 1.05, pymunk.ShapeFilter()):
                    va = ang + rnd.uniform(-0.5, 0.5)
                    add_ball(x, y, V0 * math.cos(va), V0 * math.sin(va), T); bl[3] = T + 0.35
                    spawns.append((T, len(balls))); break
    P = np.array([(bl[0].position.x, bl[0].position.y) for bl in balls], np.float32)
    frames.append({'T': T, 'spd': spd, 'P': P, 'rad': rad, 'n': len(balls), 'nh': nh})
    f += 1
    if f % 60 == 0: print(f, round(T, 2), len(balls), flush=True)
pickle.dump({'frames': frames, 'spawns': spawns, 'CX': CX, 'CY': CY, 'R': R, 'T_BURST': T_BURST, 'T_CAP': T_CAP,
             'T_INFL': T_INFL, 'SLOW': SLOW, 'T_END': T_END, 'CAP': CAP, 'hits': hits[-1:]}, open(sys.argv[1], 'wb'))
print('frames', len(frames), 'balls', len(balls))

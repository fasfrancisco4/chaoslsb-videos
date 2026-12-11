# landscape sim for horizontal.py: one round = 1 ball in a container (circle or hexagon), each wall bounce spawns a ball
# until it overflows and pops.  python3 sim_h.py out.pkl
import pymunk, numpy as np, math, pickle, sys, random
FPS = 30
def run_round(shape, CX, CY, R, r0, CAP, T_CAP, T_INFL, T_BURST, SLOW, T_END, seed, V0=430.0):
    rnd = random.Random(seed)
    sp = pymunk.Space(); sp.iterations = 12
    if shape == 'circle':
        NS = 120; verts = [(CX + R * math.cos(2 * math.pi * k / NS), CY + R * math.sin(2 * math.pi * k / NS)) for k in range(NS)]
        normals = None; apo = R
    else:
        V = [(CX + R * math.cos(math.pi / 6 + k * math.pi / 3), CY + R * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
        verts = []
        for k in range(6):
            a, b = V[k], V[(k + 1) % 6]
            for j in range(20): u = j / 20; verts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
        apo = R * math.cos(math.pi / 6)
        normals = np.array([(math.cos(k * math.pi / 3 + math.pi / 3), math.sin(k * math.pi / 3 + math.pi / 3)) for k in range(6)])
    TH = 6; walls = []
    def outp(p):  # push wall outward by TH
        dx, dy = p[0] - CX, p[1] - CY; d = math.hypot(dx, dy); return (p[0] + dx / d * TH, p[1] + dy / d * TH)
    for k in range(len(verts)):
        s = pymunk.Segment(sp.static_body, outp(verts[k]), outp(verts[(k + 1) % len(verts)]), TH); s.elasticity = 1.0; s.friction = 0.0; walls.append(s)
    sp.add(*walls)
    def wall(dx, dy):  # distance to wall, outward normal
        if normals is None:
            d = math.hypot(dx, dy) + 1e-6; return R - d, dx / d, dy / d
        pr = normals[:, 0] * dx + normals[:, 1] * dy; k = int(np.argmax(pr)); return apo - pr[k], normals[k, 0], normals[k, 1]
    balls = []
    def add_ball(x, y, vx, vy, T):
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r0)); b.position = (x, y); b.velocity = (vx, vy)
        s = pymunk.Circle(b, r0); s.elasticity = 1.0; s.friction = 0.0; sp.add(b, s); balls.append([b, s, T + 0.25, 0.0])
    add_ball(CX + 0.3 * R, CY - 0.45 * R, 230, -360, 0.0)
    def target(T): return min(CAP, 2 * math.exp(math.log(CAP / 2) / T_CAP * T))
    frames = []; spawns = []; T = 0.0; burst = False; rad = r0
    while T < T_END:
        spd = SLOW[2] if SLOW[0] <= T < SLOW[1] else 1.0
        dt = spd / FPS
        if T_INFL[0] <= T < T_BURST:
            u = (T - T_INFL[0]) / (T_INFL[1] - T_INFL[0]); nr = r0 * (1 + 0.075 * min(u, 1.0))
            if abs(nr - rad) > 0.02:
                rad = nr
                for bl in balls: bl[1].unsafe_set_radius(rad)
        if not burst and T >= T_BURST:
            burst = True; sp.remove(*walls); sp.gravity = (0, 900)
            for bl in balls:
                b = bl[0]; dx, dy = b.position.x - CX, b.position.y - CY; d = math.hypot(dx, dy) + 1e-6
                k = 300 + 600 * (d / R) ** 1.5
                b.velocity = (b.velocity.x * 0.4 + dx / d * k, b.velocity.y * 0.4 + dy / d * k - 150)
        for _ in range(4): sp.step(dt / 4)
        T += dt; nh = 0
        if not burst:
            newb = []
            for bl in balls:
                b = bl[0]; dx, dy = b.position.x - CX, b.position.y - CY
                dw, nx, ny = wall(dx, dy)
                vr = b.velocity.x * nx + b.velocity.y * ny
                v = b.velocity.length
                if v > 1: b.velocity = b.velocity * ((0.85 * v + 0.15 * V0) / v) if len(balls) > 200 else b.velocity * (V0 / v)
                if dw < rad + 20 and bl[3] > 25 and vr < 0:
                    nh += 1
                    if len(balls) + len(newb) < target(T) and T >= bl[2]: newb.append((bl, nx, ny))
                bl[3] = vr
            for bl, nx, ny in newb:
                b = bl[0]
                for tries in range(16):
                    ang = math.atan2(-ny, -nx) + rnd.uniform(-1.2, 1.2); dist = 2.1 * rad + rnd.uniform(0, 5 * tries)
                    x = b.position.x + math.cos(ang) * dist; y = b.position.y + math.sin(ang) * dist
                    if wall(x - CX, y - CY)[0] < rad + 2: continue
                    if not sp.point_query((x, y), rad * 1.05, pymunk.ShapeFilter()):
                        va = ang + rnd.uniform(-0.5, 0.5); add_ball(x, y, V0 * math.cos(va), V0 * math.sin(va), T); bl[2] = T + 0.35
                        spawns.append((T, len(balls))); break
        P = np.array([(bl[0].position.x, bl[0].position.y) for bl in balls], np.float32)
        frames.append({'T': T, 'spd': spd, 'P': P, 'rad': rad, 'n': len(balls), 'nh': nh})
        if len(frames) % 150 == 0: print(shape, len(frames), round(T, 1), len(balls), flush=True)
    return dict(shape=shape, frames=frames, spawns=spawns, CX=CX, CY=CY, R=R, verts=verts, T_BURST=T_BURST, T_CAP=T_CAP, T_INFL=T_INFL, SLOW=SLOW, T_END=T_END, CAP=CAP)
if __name__ == '__main__':
    r1 = run_round('circle', 850.0, 365.0, 318.0, 10.0, 620, 30.0, (30.5, 35.0), 35.4, (35.25, 37.0, 0.33), 45.0, 3)
    r2 = run_round('hex', 850.0, 365.0, 345.0, 8.5, 820, 28.0, (28.5, 33.0), 33.4, (33.25, 35.0, 0.33), 43.0, 5)
    pickle.dump([r1, r2], open(sys.argv[1], 'wb'))
    print('done', r1['frames'][-1]['n'], r2['frames'][-1]['n'], len(r1['frames']), len(r2['frames']))

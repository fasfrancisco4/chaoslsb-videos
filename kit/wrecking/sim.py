# Wrecking-ball tower: pymunk simulation, records per-frame states + impact events
import pymunk, math, numpy as np, pickle, sys
FPS = 30; W, H = 1080, 1920
GY = 1560                      # ground line on screen (y down); world y up from ground
BW, BH = 64, 40                # block size
COLS, ROWS = 8, 29
TX0 = 600 - COLS * BW / 2      # tower left (world x == screen x)
G = 1400.0
space = pymunk.Space(); space.gravity = (0, -G); space.iterations = 40
space.sleep_time_threshold = 0.4; space.idle_speed_threshold = 4
gnd = pymunk.Segment(space.static_body, (-3000, 0), (5000, 0), 2); gnd.friction = 0.9; gnd.collision_type = 2
space.add(gnd)
for wx in (-30, 1110):
    wl = pymunk.Segment(space.static_body, (wx, 0), (wx, 4000), 30); wl.friction = 0.5; wl.elasticity = 0.2; wl.collision_type = 2; wl.filter = pymunk.ShapeFilter(categories=0b10); space.add(wl)
blocks = []
for r in range(ROWS):
    off = (BW / 2) if r % 2 else 0
    xs = []
    x = TX0 - off
    while x < TX0 + COLS * BW - 1:
        x0 = max(x, TX0); x1 = min(x + BW, TX0 + COLS * BW)
        if x1 - x0 > 5: xs.append((x0, x1))
        x += BW
    for (x0, x1) in xs:
        w = x1 - x0; m = w * BH / (BW * BH)
        b = pymunk.Body(m, pymunk.moment_for_box(m, (w, BH)))
        b.position = ((x0 + x1) / 2, r * BH + BH / 2)
        s = pymunk.Poly.create_box(b, (w - 0.5, BH - 0.3), 0.3); s.friction = 0.75; s.elasticity = 0.05; s.collision_type = 1
        space.add(b, s); blocks.append((b, w, r, b.position.y))
NB = len(blocks)
# swings: (release time, radius, mass, hit height, label)
SW = [dict(t=-1.6, R=50, m=14, hy=25.5 * BH, lab='1 TON', ang=0.95),
      dict(t=4.4, R=80, m=70, hy=16.5 * BH, lab='10 TONS', ang=0.85),
      dict(t=12.4, R=150, m=1500, hy=5.0 * BH, lab='100 TONS', ang=0.80)]
PY = 2700                      # pivot height (world, above screen top)
for s in SW:
    s['L'] = PY - s['hy']; s['px'] = TX0 - s['R'] - 2
    s['body'] = None
events = []                    # (time, kind, magnitude, x)
SIMT = [0.0]
def post(arb, sp, data):
    if arb.is_first_contact:
        imp = arb.total_impulse.length
        if imp > 15:
            a, b = arb.shapes
            events.append((SIMT[0], data, imp, arb.contact_point_set.points[0].point_a.x if arb.contact_point_set.points else 0))
space.on_collision(1, 1, post_solve=post, data='bb')
space.on_collision(1, 2, post_solve=post, data='bg')
space.on_collision(1, 3, post_solve=post, data='ball')
# settle the tower first
for _ in range(600): space.step(1 / 240)
for b, *_ in blocks: b.velocity = (0, 0); b.angular_velocity = 0
def launch(s):
    th = s['ang']; L = s['L']
    b = pymunk.Body(s['m'], pymunk.moment_for_circle(s['m'], 0, s['R']))
    b.position = (s['px'] - L * math.sin(th), PY - L * math.cos(th))
    sh = pymunk.Circle(b, s['R']); sh.friction = 0.4; sh.elasticity = 0.1; sh.collision_type = 3; sh.filter = pymunk.ShapeFilter(categories=0b100, mask=pymunk.ShapeFilter.ALL_MASKS() ^ 0b10)
    j = pymunk.PinJoint(space.static_body, b, (s['px'], PY), (0, 0))
    space.add(b, sh, j); s['body'] = b; s['shape'] = sh; s['joint'] = j
def retract(s):
    space.remove(s['body'], s['shape'], s['joint'])
RETRACT = [4.6, 11.7, None]
def speed(T):                  # slow-mo around the big hit
    hit3 = SW[2].get('hit')
    return 1.0

frames = []; sub = 8
REC0 = float(sys.argv[2]) if len(sys.argv) > 2 else -0.6   # sim time shown at frame 0
SLOW = (float(sys.argv[3]), 1.8) if len(sys.argv) > 3 else (99, 0)
T_END = 25.0; NF = int(T_END * FPS)
def warp(T):
    return 0.33 if SLOW[0] <= T < SLOW[0] + SLOW[1] else 1.0
launched = [False] * 3; retracted = [False] * 3; ret_T = [None] * 3
down = [False] * NB; down_t = [None] * NB
x0s = [b.position.x for b, *_ in blocks]
first_hit = [None] * 3
SIMT[0] = SW[0]['t']
def step_world(dt):
    for i, s in enumerate(SW):
        if not launched[i] and SIMT[0] >= s['t']: launch(s); launched[i] = True
    space.step(dt); SIMT[0] += dt
while SIMT[0] < REC0: step_world(1 / FPS / sub)
nev0 = 0
for f in range(NF):
    T = f / FPS
    for i, s in enumerate(SW):
        if RETRACT[i] and not retracted[i] and SIMT[0] >= RETRACT[i]:
            s['ret_pos'] = tuple(s['body'].position); ret_T[i] = T; retract(s); retracted[i] = True
    dt = warp(T) / FPS / sub
    for _ in range(sub): step_world(dt)
    for e in events[nev0:]:
        if e[1] == 'ball':
            # which ball? the newest launched not retracted
            i = max(j for j in range(3) if launched[j] and not retracted[j])
            if first_hit[i] is None: first_hit[i] = T
    nev0 = len(events)
    st = [(b.position.x, b.position.y, b.angle) for b, *_ in blocks]
    for k, (b, w, r, y0) in enumerate(blocks):
        if not down[k] and (b.position.y < y0 - 1.5 * BH or abs(b.angle) > 0.8 or abs(b.position.x - x0s[k]) > 2.5 * BW):
            down[k] = True; down_t[k] = T
    balls = [(i, s['body'].position.x, s['body'].position.y, s['body'].angle) for i, s in enumerate(SW) if launched[i] and not retracted[i]]
    frames.append(dict(T=T, simt=SIMT[0], blocks=st, balls=balls, ndown=sum(down)))
# per-frame sound events with frame time
simt_arr = np.array([fr['simt'] for fr in frames])
sev = []
for (t, kind, imp, x) in events:
    if t < REC0: continue
    k = int(np.searchsorted(simt_arr, t)); sev.append((min(k, NF - 1) / FPS, kind, imp, x))
nd = [fr['ndown'] for fr in frames]
def nd_at(T): return nd[min(NF - 1, int(T * FPS))]
print('blocks', NB, 'first hits', first_hit, 'ret', ret_T)
for T in range(0, 25, 1): print(T, nd_at(T), end=' | ')
print()
meta = dict(NB=NB, blocks=[(w, r) for b, w, r, y0 in blocks], SW=[{k: v for k, v in s.items() if k not in ('body', 'shape', 'joint')} for s in SW],
            ret_frameT=ret_T, PY=PY, down_t=down_t, events=sev, frames=frames, first_hit=first_hit,
            hits=[(first_hit[i], (6, 14, 30)[i]) for i in range(3) if first_hit[i] is not None])
pickle.dump(meta, open(sys.argv[1], 'wb'))

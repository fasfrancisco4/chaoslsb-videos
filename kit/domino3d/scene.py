"""Dominós hiperrealistas en Blender (bpy). Uso:
  python3 scene.py cfg.json OUT still 30,120,250   -> fotogramas de prueba
  python3 scene.py cfg.json OUT render [ini fin]    -> OUT/f_0001.png ... (reanudable)
Escribe OUT/events.json (tiempos de impacto) para sound.py y overlay.py."""
import bpy, sys, json, math, os, random, time
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(sys.argv[1])); OUT = sys.argv[2]; MODE = sys.argv[3]
os.makedirs(OUT, exist_ok=True)
FPS = C.get('fps', 24); R = C.get('ratio', 1.5); H0 = C['h0_m']; GOAL = C['goal_m']
N = 1
while H0 * R ** (N - 1) < GOAL * (1 - 1e-9): N += 1
rnd = random.Random(C.get('seed', 1))
TH, WD, GAP = 0.17, 0.52, C.get('gap', 0.34)       # grosor, ancho y hueco / altura
h = [H0 * R ** i for i in range(N)]
piv = []; x = 0.0                                    # piv = arista inferior delantera
for i in range(N):
    x += TH * h[i]; piv.append(x); x += GAP * h[i]
H = h[-1]
# ---------- cinemática de la cadena ----------
def follow(i, phi, lo):
    """ángulo máximo de i sin penetrar en i+1 (girada phi)"""
    hi = math.pi / 2; t = TH * h[i + 1]; P = piv[i + 1]
    n = (math.cos(phi), -math.sin(phi)); Rb = (P - t * math.cos(phi), t * math.sin(phi))
    def ok(a):
        cx = piv[i] + h[i] * math.sin(a); cy = h[i] * math.cos(a)
        if (cx - P) * n[0] + cy * n[1] > -t + 1e-9: return False
        return (Rb[0] - piv[i]) * math.cos(a) - Rb[1] * math.sin(a) >= -1e-9 or a < 0.3
    if ok(hi): return hi
    a, b = 0.0, hi
    for _ in range(40):
        m = (a + b) / 2
        if ok(m): a = m
        else: b = m
    return max(a, lo)
thc = [follow(i, 0.0, 0.0) for i in range(N - 1)]
T0 = C.get('t_start', 0.75); D1 = C.get('beat', 0.50)
start = [T0]
for i in range(N - 1): start.append(start[-1] + D1 * (1 + 0.35 * max(0, i - (N - 5)) / 4))
TL = start[-1]; DUR = TL + C.get('tail', 4.2); NF = int(round(DUR * FPS))
SUB = 1
# ---------- simulación final (Bullet): última ficha + objeto ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
def link(o): sc.collection.objects.link(o); return o
def box(name, sx, sy, sz, bev=0.0):
    me = bpy.data.meshes.new(name)
    v = [(a * sx / 2, b * sy / 2, c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f); me.update(); o = link(bpy.data.objects.new(name, me))
    if bev:
        m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = 3
        for p in me.polygons: p.use_smooth = True
        m.harden_normals = True
    return o
PROP = C.get('prop', 'cans'); rows = C.get('rows', 6)
ph = C.get('prop_h', 0.72) * H                        # altura total de la pirámide
ch = ph / rows; cr = ch * (0.36 if PROP != 'blocks' else 0.5)
px0 = piv[-1] + C.get('prop_gap', 0.16) * H
bodies = []                                           # (x,y,z,fila,sx,sy,sz)
if PROP == 'wall':                                    # muro de ladrillos a tresbolillo, de canto a la cadena
    bt = C.get('brick_t', .085) * H; bl = 2.05 * ch; ncol = C.get('cols', 4); gp = .012 * ch
    for r in range(rows):
        off = 0 if r % 2 == 0 else .5
        ks = range(ncol + (1 if off else 0))
        for k in ks:
            y0 = (k - off - (ncol - 1) / 2) * (bl + gp); w_ = bl
            lo_, hi_ = -(ncol / 2) * (bl + gp) + gp / 2, (ncol / 2) * (bl + gp) - gp / 2
            a_, b_ = max(y0 - bl / 2, lo_), min(y0 + bl / 2, hi_)
            if b_ - a_ < .3 * bl: continue
            bodies.append((px0 + bt / 2, (a_ + b_) / 2, (r + .5) * ch, r, bt, b_ - a_ - gp, ch * .985))
else:
    for r in range(rows):
        for k in range(rows - r):
            bodies.append((px0 + cr + (r + 2 * k) * cr * 1.015, 0, (r + .5) * ch, r, 2 * cr, 2 * cr, ch))
ctr_last = lambda a: (piv[-1] + (H / 2) * math.sin(a) - (TH * H / 2) * math.cos(a), (H / 2) * math.cos(a) + (TH * H / 2) * math.sin(a))
G = 9.81
def simulate():
    bpy.ops.rigidbody.world_add(); rw = sc.rigidbody_world
    rw.substeps_per_frame = 40; rw.solver_iterations = 60
    L = NF - int(TL * FPS) + 2; rw.point_cache.frame_start = 1; rw.point_cache.frame_end = L + 5; sc.frame_end = L + 5
    sc.gravity = (0, 0, -G * C.get('gscale', 1.0))
    def rb(o, typ, mass=1, shape='BOX', fr=.6, re=.05):
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.rigidbody.object_add(type=typ); b = o.rigid_body; b.mass = mass; b.collision_shape = shape
        b.friction = fr; b.restitution = re; b.use_margin = True; b.collision_margin = 0.0008 * H
        o.select_set(False); return b
    fl = box('gf', 60 * H, 60 * H, H); fl.location.z = -H / 2; rb(fl, 'PASSIVE', fr=.8)
    d = box('gl', TH * H, WD * H, H); b = rb(d, 'ACTIVE', C.get('mass', 60), fr=.9)
    b.angular_damping = .05
    K = 4; w0 = C.get('w0', 0.62) * math.sqrt(G / H)
    for f in range(1, K + 2):
        a = w0 * (f - 1) / FPS; X, Z = ctr_last(a); d.location = (X, 0, Z); d.rotation_euler = (0, a, 0)
        d.keyframe_insert('location', frame=f); d.keyframe_insert('rotation_euler', frame=f)
    b.kinematic = True; b.keyframe_insert('kinematic', frame=1); b.keyframe_insert('kinematic', frame=K)
    b.kinematic = False; b.keyframe_insert('kinematic', frame=K + 1)
    cs = []
    for (bx, by, bz, r, sx_, sy_, sz_) in bodies:
        if PROP in ('blocks', 'wall'): o = box('c', sx_, sy_, sz_)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=cr, depth=ch, vertices=24); o = bpy.context.object
        o.location = (bx, by, bz)
        bb = rb(o, 'ACTIVE', C.get('prop_mass', .6), 'BOX' if PROP in ('blocks', 'wall') else 'CYLINDER', .5, .15)
        bb.use_deactivation = True; bb.use_start_deactivated = True; bb.angular_damping = .2; bb.linear_damping = .06
        cs.append(o)
    res = []
    for f in range(1, L + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        res.append(([o.evaluated_get(dg).matrix_world.copy() for o in [d] + cs]))
    for o in [fl, d] + cs: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.rigidbody.world_remove()
    return res
sim = simulate()
F0 = int(round(TL * FPS))
def lead(i, T):
    u = (T - start[i]) / (start[i + 1] - start[i]); u = min(max(u, 0), 1)
    return thc[i] * (0.45 * u + 0.55 * u * u)
ang = []; prev = [0.0] * N
def simmat(k, f): return sim[min(max(f - F0, 0), len(sim) - 1)][k]
for f in range(NF + 1):
    T = f / FPS; a = [0.0] * N
    if f >= F0:
        m = simmat(0, f); up = m.to_3x3() @ Vector((0, 0, 1)); a[N - 1] = max(0.0, math.atan2(up.x, up.z))
    for i in range(N - 2, -1, -1):
        if T < start[i]: a[i] = 0.0
        elif T < start[i + 1]: a[i] = lead(i, T)
        else: a[i] = follow(i, min(a[i + 1], math.pi / 2), prev[i])
    ang.append(a); prev = a
json.dump(dict(N=N, h=h, start=start, dur=DUR, fps=FPS, nf=NF, H=H, prop=PROP, nprop=len(bodies),
  last=[a[N - 1] for a in ang], pv=[[(sim[j + 1][k].translation - sim[j][k].translation).length * FPS for k in range(1, len(bodies) + 1)] for j in range(len(sim) - 1)], f0=F0),
  open(f'{OUT}/events.json', 'w'))
print('N', N, 'H', round(H, 3), 'frames', NF, 'dur', round(DUR, 2), flush=True)
if MODE == 'sim':
    for j in range(0, len(sim), 6): print(j, round(math.degrees(ang[min(F0 + j, NF)][N - 1]), 1))
    sys.exit()
# ---------- materiales ----------
def nt(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputMaterial'); b = t.nodes.new('ShaderNodeBsdfPrincipled'); t.links.new(b.outputs[0], o.inputs[0]); return m, t, b
def ramp(t, src, stops):
    r = t.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
    t.links.new(src, r.inputs[0]); return r.outputs[0]
def noise(t, vec, scale, detail=6, rough=.55, dist=0.):
    n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; t.links.new(vec, n.inputs['Vector']); return n.outputs[0]
def mapping(t, src, loc=(0, 0, 0), rot=(0, 0, 0), sc_=(1, 1, 1)):
    m = t.nodes.new('ShaderNodeMapping'); m.inputs['Location'].default_value = loc; m.inputs['Rotation'].default_value = rot; m.inputs['Scale'].default_value = sc_
    t.links.new(src, m.inputs['Vector']); return m.outputs[0]
def math_(t, op, a, b):
    m = t.nodes.new('ShaderNodeMath'); m.operation = op
    for k, v in ((0, a), (1, b)):
        if isinstance(v, (int, float)): m.inputs[k].default_value = v
        else: t.links.new(v, m.inputs[k])
    return m.outputs[0]
def mixc(t, fac, a, b, mode='MIX'):
    m = t.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    for k, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, (int, float)): m.inputs[k].default_value = v
        elif isinstance(v, tuple): m.inputs[k].default_value = (*v, 1)
        else: t.links.new(v, m.inputs[k])
    return m.outputs[2]
def bump(t, b, hgt, strg, dist):
    n = t.nodes.new('ShaderNodeBump'); n.inputs['Strength'].default_value = strg; n.inputs['Distance'].default_value = dist
    t.links.new(hgt, n.inputs['Height']); t.links.new(n.outputs[0], b.inputs['Normal'])
WOODS = dict(pine=((.62, .36, .17), (.80, .55, .31), (.42, .20, .08)), oak=((.36, .21, .10), (.52, .34, .18), (.20, .10, .045)),
             walnut=((.13, .06, .028), (.24, .125, .06), (.05, .022, .01)), white=((.70, .60, .47), (.84, .76, .64), (.50, .38, .25)))
def slab_mat(i, s):
    kind = C.get('material', 'pine'); m, t, b = nt(f'd{i}')
    tc = t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    off = (rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(-20, 20))
    if kind in WOODS:
        c0, c1, c2 = WOODS[kind]
        v = mapping(t, tc, off, (0, 0, 0), (1.3, 1.6, .22))
        warp = noise(t, v, 1.7, 3, .5, .6)                      # campo de anillos: las curvas de nivel son las vetas
        rings = math_(t, 'FRACT', math_(t, 'MULTIPLY', warp, C.get('rings', 22.)), 0)
        g = ramp(t, rings, [(0, c1), (.62, c0), (.93, tuple(.55 * a + .45 * b_ for a, b_ in zip(c0, c2))), (1, c1)])
        fib = noise(t, mapping(t, tc, off, (0, 0, 0), (60, 60, 1.6)), 2.2, 4, .6)
        col = mixc(t, .38, g, ramp(t, fib, [(.3, (.45, .45, .45)), (.7, (1.1, 1.1, 1.1))]), 'MULTIPLY')
        big = noise(t, mapping(t, tc, off), 2.0, 2)
        col = mixc(t, .35, col, ramp(t, big, [(.3, (.68, .62, .58)), (.7, (1.15, 1.12, 1.08))]), 'MULTIPLY')
        # nudos
        vo = t.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.55
        t.links.new(mapping(t, tc, off, (0, 0, 0), (1, 1, .55)), vo.inputs['Vector'])
        kn = ramp(t, vo.outputs['Distance'], [(.035, (1, 1, 1)), (.10, (0, 0, 0))])
        col = mixc(t, kn, col, tuple(q * .8 for q in c2))
        t.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .48
        bump(t, b, fib, .22, .006 * s)
    else:                                                      # marble / concrete / black
        v = mapping(t, tc, off)
        if kind == 'marble':
            n = noise(t, v, 1.6, 10, .6, 1.4); rid = math_(t, 'ABSOLUTE', math_(t, 'SUBTRACT', n, .5), 0)
            col = ramp(t, rid, [(0, (.22, .23, .25)), (.03, (.62, .62, .63)), (.12, (.86, .85, .83))]); rg = .12
        elif kind == 'black':
            n = noise(t, v, 1.6, 10, .6, 1.4); rid = math_(t, 'ABSOLUTE', math_(t, 'SUBTRACT', n, .5), 0)
            col = ramp(t, rid, [(0, (.55, .42, .22)), (.012, (.05, .05, .052)), (.2, (.012, .012, .014))]); rg = .10
        else:
            n = noise(t, v, 3, 14, .62); col = ramp(t, n, [(.3, (.24, .235, .225)), (.7, (.50, .49, .47))]); rg = .8; bump(t, b, n, .35, .02 * s)
        t.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rg
    return m
ink, _, bi = nt('ink'); dark = C.get('material') in ('walnut', 'black')
bi.inputs['Base Color'].default_value = (.85, .82, .75, 1) if dark else (.018, .018, .018, 1); bi.inputs['Roughness'].default_value = .6
font = bpy.data.fonts.load('/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf')
doms = []
for i in range(N):
    s = h[i]; o = box(f'D{i}', TH, WD, 1.0, .011); o.scale = (s, s, s); o.data.materials.append(slab_mat(i, s)); doms.append(o)
    for side in (-1, 1):
        cu = bpy.data.curves.new('n', 'FONT'); cu.body = str(i + 1); cu.font = font; cu.size = C.get("num", .19); cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        to = link(bpy.data.objects.new('n', cu)); to.data.materials.append(ink); to.parent = o
        to.location = (side * (TH / 2 + .0012), 0, .345); to.rotation_euler = (math.pi / 2, 0, side * math.pi / 2)
# suelo
fl = box('floor', 400 * H, 400 * H, H); fl.location.z = -H / 2; m, t, b = nt('floor'); fl.data.materials.append(m)
tc = t.nodes.new('ShaderNodeTexCoord').outputs['Object']; FC = C.get('floor', [[.035, .035, .037], [.20, .198, .195]])
# detalle a tres escalas para que el suelo tenga textura a 5 mm y a 10 m
n1 = math_(t, 'MULTIPLY', math_(t, 'ADD', math_(t, 'ADD', noise(t, tc, 1.6 / H, 5, .62), noise(t, tc, 28 / H, 5, .62)), noise(t, tc, 420 / H, 5, .62)), 1 / 3)
n2 = noise(t, mapping(t, tc, (7, 3, 1)), .5 / H, 8, .62)
col = mixc(t, .5, ramp(t, n1, [(.42, tuple(FC[0])), (.58, tuple(FC[1]))]), ramp(t, n2, [(.35, tuple(FC[0])), (.65, tuple(FC[1]))]))
t.links.new(col, b.inputs['Base Color'])
t.links.new(ramp(t, n1, [(.4, (C.get('floor_rough', .32),) * 3), (.6, (C.get('floor_rough', .32) + .28,) * 3)]), b.inputs['Roughness'])
bump(t, b, n1, .10, .01 * H)
# objeto final
def pmat(name, col, metal, rough):
    m, t, b = nt(name); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal
    tc = t.nodes.new('ShaderNodeTexCoord').outputs['Object']; n = noise(t, tc, 6 / ch, 6, .6)
    t.links.new(ramp(t, n, [(.35, (rough * .7,) * 3), (.7, (min(1, rough * 1.7),) * 3)]), b.inputs['Roughness']); return m
steel = pmat('steel', (.72, .72, .73), 1, .22)
COLS = C.get('prop_colors', [[.75, .035, .03], [.02, .12, .5], [.85, .42, .015], [.02, .25, .09]])
cmats = [pmat(f'c{k}', c, C.get('prop_metal', 0.), C.get('prop_rough', .3)) for k, c in enumerate(COLS)]
def lathe(prof, seg=48):
    me = bpy.data.meshes.new('l'); v = []; f = []; mi = []
    for (r, z, _) in prof:
        for k in range(seg): a = 2 * math.pi * k / seg; v.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(prof) - 1):
        for k in range(seg): f.append((j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k)); mi.append(prof[j][2])
    f.append(tuple(range(seg - 1, -1, -1))); mi.append(0); f.append(tuple((len(prof) - 1) * seg + k for k in range(seg))); mi.append(0)
    me.from_pydata(v, [], f); me.update()
    for p, q in zip(me.polygons, mi): p.material_index = q; p.use_smooth = len(p.vertices) == 4
    me.set_sharp_from_angle(angle=.6); return me
c2 = ch / 2
if PROP == 'cans': prof = [(cr * .9, -c2 * .97, 0), (cr * .98, -c2, 0), (cr, -c2 * .96, 0), (cr * .96, -c2 * .9, 1), (cr * .96, c2 * .9, 0), (cr, c2 * .96, 0), (cr * .98, c2, 0), (cr * .92, c2, 0), (cr * .91, c2 * .94, 0)]
elif PROP == 'barrels':
    prof = [(cr * .97, -c2, 1), (cr, -c2 * .97, 1), (cr * .955, -c2 * .92, 1)]
    for z in (-.33, .33): prof += [(cr * .955, c2 * (z - .06), 1), (cr, c2 * z, 1), (cr * .955, c2 * (z + .06), 1)]
    prof += [(cr * .955, c2 * .92, 1), (cr, c2 * .97, 1), (cr * .97, c2, 1), (cr * .93, c2, 1), (cr * .92, c2 * .95, 1)]
cans = []
for k, bd in enumerate(bodies):
    if PROP == 'blocks': o = box('p', 2 * cr, 2 * cr, ch, .05 * cr); o.data.materials.append(rnd.choice(cmats))
    elif PROP == 'wall': o = box('p', bd[4], bd[5], bd[6], .04 * bd[6]); o.data.materials.append(rnd.choice(cmats))
    else:
        o = link(bpy.data.objects.new('p', lathe(prof))); c = rnd.choice(cmats)
        o.data.materials.append(steel if PROP == 'cans' else c); o.data.materials.append(steel if (PROP == 'cans' and rnd.random() < C.get('plain', .35)) else c)
    cans.append(o)
# bola de acero
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32); ball = bpy.context.object
for p in ball.data.polygons: p.use_smooth = True
br = .30 * h[0]; ball.scale = (br,) * 3; ball.data.materials.append(pmat('chrome', (.8, .8, .82), 1, .06))
# ---------- animación ----------
def key(o, f, *props):
    for p in props: o.keyframe_insert(p, frame=f + 1)
for o in doms + cans: o.rotation_mode = 'QUATERNION'
for f in range(NF + 1):
    for i, o in enumerate(doms):
        if i == N - 1 and f >= F0: M = simmat(0, f); o.location = M.translation; o.rotation_quaternion = M.to_quaternion()
        else:
            if f and f < NF and ang[f][i] == ang[f - 1][i] == ang[f + 1][i]: continue
            a = ang[f][i]; s = h[i]
            o.location = (piv[i] + s / 2 * math.sin(a) - TH * s / 2 * math.cos(a), 0, s / 2 * math.cos(a) + TH * s / 2 * math.sin(a)); o.rotation_quaternion = Matrix.Rotation(a, 3, 'Y').to_quaternion()
        key(o, f, 'location', 'rotation_quaternion')
    if f >= F0 - 1 or f == 0:
        for k, o in enumerate(cans):
            M = simmat(k + 1, f); o.location = M.translation; o.rotation_quaternion = M.to_quaternion(); key(o, f, 'location', 'rotation_quaternion')
    T = f / FPS; hitx = piv[0] - TH * h[0] - br; v = 2.6 * h[0] / T0
    bx = hitx - v * (T0 - T) if T < T0 else hitx + .10 * h[0] * (1 - math.exp(-(T - T0) * 5))
    ball.location = (bx, 0, br); ball.rotation_euler = (0, (bx - hitx) / br, 0); key(ball, f, 'location', 'rotation_euler')
# ---------- cámara (autosimilar: todo escala con la ficha que cae) ----------
cam = bpy.data.cameras.new('cam'); co = link(bpy.data.objects.new('cam', cam)); sc.camera = co
cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.lens = C.get('lens', 32); cam.dof.use_dof = True
A0, A1 = math.radians(C.get('az0', 44)), math.radians(C.get('az1', 126))
ez = lambda u: (lambda q: q * q * q * (q * (6 * q - 15) + 10))(min(max(u, 0), 1))
state = None; w = C.get('dist', 3.9)
def goalcam(T):
    k = 0
    while k < N - 1 and T >= start[k + 1]: k += 1
    if k < N - 1: u = min(max((T - start[k]) / (start[k + 1] - start[k]), 0), 1)
    else: u = 0
    q = k + u; q = min(q, N - 1); i = int(q); fr = q - i; s = H0 * R ** q
    e = ez((T - start[N - 6]) / (start[N - 2] - start[N - 6]))              # giro alrededor de la cadena
    X = piv[i] + (piv[min(i + 1, N - 1)] - piv[i]) * fr
    f_ = ez((T - start[N - 3]) / (TL - start[N - 3]))
    s = min(s * (1 + .25 * e), H * 1.0)
    return dict(ls=math.log(s), X=X + s * ((C.get('offx', .30) * (1 - f_)) + C.get('endx', .42) * f_), az=A0 + (A1 - A0) * e, D=w * (1 + C.get('endd', -.34) * f_), hz=C.get('camh', .42) * (1 - f_) + C.get('camh1', .34) * f_, tz=C.get('look', .95) * (1 - f_) + C.get('look1', .80) * f_)
for f in range(-40, NF + 1):
    g = goalcam(max(f, 0) / FPS)
    if state is None: state = dict(g)
    a = 1 - math.exp(-1 / FPS / .22)
    for q in g: state[q] += (g[q] - state[q]) * a
    if f < 0: continue
    s = math.exp(state['ls']); az = state['az']; X = state['X']
    # al alejarse, X va rezagada en la misma proporción: se corrige con la escala suavizada
    d = Vector((math.cos(az), math.sin(az), 0)); tgt = Vector((X, 0, state['tz'] * s)); pos = Vector((X, 0, state['hz'] * s)) - d * state['D'] * s
    T = f / FPS; la = ang[f][N - 1]
    if la > 1.2:
        ti = next(q for q in range(NF + 1) if ang[q][N - 1] > 1.2) / FPS; k = .030 * s * math.exp(-(T - ti) * 5)
        pos += Vector((k * math.sin(T * 71), k * math.sin(T * 93 + 1), k * math.sin(T * 83 + 2)))
    co.location = pos; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (tgt - pos).to_track_quat('-Z', 'Y'); key(co, f, 'location', 'rotation_quaternion')
    cam.dof.focus_distance = max((Vector((X - .25 * s, 0, .4 * s)) - pos).length, 1e-5); cam.dof.keyframe_insert('focus_distance', frame=f + 1)
    cam.dof.aperture_fstop = cam.lens / 1000 / (2 * C.get('aperture', .055) * s); cam.dof.keyframe_insert('aperture_fstop', frame=f + 1)
cam.clip_start = H0 * .05; cam.clip_end = 500 * H
# ---------- luz ----------
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; t = wd.node_tree; bg = t.nodes['Background'] if 'Background' in t.nodes else t.nodes.new('ShaderNodeBackground')
if 'World Output' not in t.nodes: t.links.new(bg.outputs[0], t.nodes.new('ShaderNodeOutputWorld').inputs[0])
env = t.nodes.new('ShaderNodeTexEnvironment'); hp = C.get('hdri', 'warehouse')
p = f'{HERE}/hdri/{hp}.exr'
if not os.path.exists(p): p = os.path.join(os.path.dirname(bpy.__file__), '5.3/datafiles/studiolights/world', hp.replace('bl_', '') + '.exr')
env.image = bpy.data.images.load(p); env.interpolation = 'Cubic'; print('hdri', hp, tuple(env.image.size), flush=True)
t.links.new(mapping(t, t.nodes.new('ShaderNodeTexCoord').outputs['Generated'], (0, 0, 0), (0, 0, math.radians(C.get('hdri_rot', 0)))), env.inputs[0])
t.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = C.get('light', 1.0)
if C.get('sun'):
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = C['sun']; L.angle = .12; lo = link(bpy.data.objects.new('sun', L)); lo.rotation_euler = [math.radians(q) for q in C.get('sun_rot', [50, 0, -60])]
# ---------- render ----------
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = C.get('samples', 10); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .05
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = C.get('bounces', 4); cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.caustics_reflective = False; cy.sample_clamp_indirect = 4
r.use_persistent_data = True; r.resolution_x, r.resolution_y = C.get('res', [540, 960]); r.resolution_percentage = 100
cy.denoising_quality = C.get('dn', 'FAST'); r.use_motion_blur = C.get('mb', True); r.motion_blur_shutter = .45; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 30
vs = sc.view_settings; vs.view_transform = 'AgX'; vs.exposure = C.get('exposure', .45)
try: vs.look = C.get('look_agx', 'AgX - Medium High Contrast')
except TypeError as e: print(e)
sc.frame_end = NF
def shot(f, path):
    t0 = time.time(); sc.frame_set(f); r.filepath = path; bpy.ops.render.render(write_still=True); return time.time() - t0
if MODE == 'still':
    for f in map(int, sys.argv[4].split(',')): print(f, round(shot(min(f, NF), f'{OUT}/s_{f:04d}.png'), 1), 's', flush=True)
else:
    a, b_ = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, NF); tt = time.time(); done = 0
    fs = range(a, min(b_, NF) + 1)
    for f in sorted(fs, key=lambda f: (0 if (f - 1) % 4 == 0 else 1 if (f - 1) % 4 == 2 else 2, f)):   # primero 1 de cada 4: vista previa temprana
        q = f'{OUT}/f_{f:04d}.png'
        if os.path.exists(q): continue
        shot(f, q); done += 1
        if done % 10 == 0: print(done, 'hechos, de', NF, round((time.time() - tt) / done, 1), 's/frame', flush=True)

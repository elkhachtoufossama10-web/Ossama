# blender -b -P scene.py -- shot frame|a:b[:step] out_dir     (env: RW width, SPP, BLEND=path saves the scene)
# Door seal product film. Metres. Hinge at the origin, closed door runs along +x, bright room at +y, hallway at -y.
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix
W, H, T, GAP, R = .82, 2.05, .042, .022, .026           # door width, height, thickness, floor gap, tube radius
FPS = 24; SHOTS = dict(a=60, b=84, c=78, d=54, e=66, r=200)     # r = shot a with cockroaches, camera locked off                # frames per shot
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

# ---------- materials
class N:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED')
        s.co = s('ShaderNodeTexCoord').outputs['Object']
    def __call__(s, kind, inp={}, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in inp.items(): s.set(n.inputs[k], v)
        return n
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v
    def p(s, **kw):
        for k, v in kw.items(): s.set(s.b.inputs[k.replace('_', ' ')], v)
        return s.m
    def noise(s, scale, detail=4, rough=.55, co=None, dist=0): return s('ShaderNodeTexNoise', {'Vector': co or s.co, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs[0]
    def math(s, op, a, b=0., clamp=False): return s('ShaderNodeMath', {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def rng(s, v, a, b, c=0., d=1.): return s('ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}).outputs[0]
    def mix(s, f, a, b):
        n = s('ShaderNodeMix', data_type='RGBA'); s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return n.outputs[2]
    def bump(s, h, st, d, nor=None):
        n = s('ShaderNodeBump', {'Height': h, 'Strength': st, 'Distance': d}); nor and s.set(n.inputs['Normal'], nor); return n.outputs[0]
def rgb(*c): return (*c, 1)
def paint(name, col, rough, peel=260, amt=.00006, dirt=0):
    n = N(name); big = n.noise(3, 3); c = n.mix(n.rng(big, .3, .7), rgb(*col), rgb(*[x * .955 for x in col]))
    if dirt:
        z = n('ShaderNodeSeparateXYZ', {0: n.co}).outputs[2]; low = n.math('MULTIPLY', n.rng(z, .0, .16, 1, 0), n.rng(n.noise(60, 8, .75, None, .2), .60, .86)); c = n.mix(n.math('MULTIPLY', low, dirt), c, rgb(.23, .19, .14))
    if name == 'door':
        x, y, z = n('ShaderNodeSeparateXYZ', {0: n.co}).outputs[:3]; ay = n.math('ABSOLUTE', y); w = n.math('MULTIPLY', n.math('MULTIPLY', n.math('POWER', n.noise(150, 4, .75), 6), n.rng(n.noise(9, 2), .56, .66)), .040); e = n.math('MULTIPLY', n.math('GREATER_THAN', x, n.math('SUBTRACT', W, w)), n.math('GREATER_THAN', ay, n.math('SUBTRACT', T / 2, w))); lowe = n.math('MULTIPLY', n.math('LESS_THAN', z, n.math('ADD', GAP, w)), n.math('GREATER_THAN', ay, n.math('SUBTRACT', T / 2, w)))
        c = n.mix(n.math('MAXIMUM', e, n.math('MULTIPLY', lowe, .7)), c, rgb(.33, .26, .19))
    return n.p(Base_Color=c, Roughness=n.rng(big, .3, .7, rough - .06, rough + .08), Normal=n.bump(n.noise(peel, 2), .55, amt * 10))
TEX = os.environ.get('TEX', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'))
def tile():
    n = N('tile'); im = [n('ShaderNodeTexImage', image=bpy.data.images.load(os.path.join(TEX, f)), interpolation='Cubic') for f in ('planks.png', 'planks_h.png')]; im[1].image.colorspace_settings.name = 'Non-Color'; uv = n('ShaderNodeTexCoord').outputs['UV']
    for q in im: n.set(q.inputs[0], uv)
    h = im[1].outputs[0]; return n.p(Base_Color=im[0].outputs[0], Roughness=n.math('ADD', n.rng(h, .2, .7, .50, .30), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(6, 3), .5), .18)), Normal=n.bump(h, .8, .0005))
def grout():
    n = N('grout'); return n.p(Base_Color=n.mix(n.noise(30, 4), rgb(.10, .088, .072), rgb(.20, .175, .15)), Roughness=.95)
def leather():
    n = N('leather'); co = n('ShaderNodeVectorMath', {0: n.co, 1: n('ShaderNodeVectorMath', {0: n('ShaderNodeTexNoise', {'Vector': n.co, 'Scale': 300}).outputs[1], 1: (.0016,) * 3}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0]
    vo = n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': 640}, feature='SMOOTH_F1').outputs[0]; grain = n.rng(vo, .12, .62, 1, 0); wr = n.noise(26, 4, .6)
    return n.p(Base_Color=n.mix(grain, rgb(.0030, .0034, .0044), rgb(.0075, .0082, .0098)), Roughness=n.math('ADD', n.rng(grain, 0, 1, .52, .33), n.math('MULTIPLY', n.math('SUBTRACT', wr, .5), .2)), Specular_IOR_Level=.62, Normal=n.bump(grain, .8, .00034, n.bump(wr, .5, .0020)))
def foam():
    n = N('foam'); vo = n('ShaderNodeTexVoronoi', {'Vector': n.co, 'Scale': 1500}); sp = n('ShaderNodeSeparateColor', {0: vo.outputs[1]}).outputs[0]
    return n.p(Base_Color=n.mix(n.math('POWER', sp, 4), rgb(.016, .016, .017), rgb(.15, .15, .147)), Roughness=n.rng(sp, .8, 1, .9, .35), Normal=n.bump(vo.outputs[0], 1., .0012))
def cloth():
    n = N('cloth'); w = n.math('ADD', *[n('ShaderNodeTexWave', {'Vector': n.co, 'Scale': q}, bands_direction=d).outputs[0] for q, d in ((260, 'DIAGONAL'), (420, 'X'))]); return n.p(Base_Color=n.mix(n.rng(w, .6, 1.6), rgb(.008, .008, .009), rgb(.045, .045, .048)), Roughness=.75, Normal=n.bump(w, .9, .0005))
def plain(name, col, rough, metal=0): return N(name).p(Base_Color=rgb(*col), Roughness=rough, Metallic=metal)
M = dict(door=paint('door', (.80, .775, .725), .34, 330, .000022, .45), trim=paint('trim', (.80, .775, .725), .38, dirt=.35), wall=paint('wall', (.66, .61, .53), .75, 170, .00011), ceil=paint('ceil', (.8, .79, .77), .8), tile=tile(), grout=grout(), leather=leather(), foam=foam(), cloth=cloth(), bore=plain('bore', (.004, .004, .0045), .95), dark=plain('dark', (.004, .004, .004), .9), metal=plain('metal', (.62, .60, .57), .28, 1), thread=plain('thread', (.006, .006, .0065), .5), ant=plain('ant', (.022, .008, .004), .3), lint=plain('lint', (.30, .27, .23), .95))

# ---------- geometry
def obj(name, bm, mat, smooth=False, parent=None, bevel=0, seg=3):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in (mat if isinstance(mat, list) else [mat]): me.materials.append(M[m])
    if smooth or bevel: me.shade_smooth()
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = .5; b.harden_normals = True
    o.parent = parent; return o
def box(name, a, b, mat, bevel=0, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); a, b = Vector(a), Vector(b)
    for v in bm.verts: v.co = Vector([a[i] + (v.co[i] + .5) * (b[i] - a[i]) for i in range(3)])
    return obj(name, bm, mat, parent=parent, bevel=bevel)
def lathe(name, prof, mat, x0=0, parent=None, seg=96, loc=(0, 0, 0), wob=0):    # prof: (x, radius)
    bm = bmesh.new(); rings = []
    for x, r in prof: rings.append([bm.verts.new((x, r * math.cos(k * 2 * math.pi / seg), r * math.sin(k * 2 * math.pi / seg) * (1 - wob * .5))) for k in range(seg)])
    for A, B in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    o = obj(name, bm, mat, True, parent); o.location = loc; return o
hinge = bpy.data.objects.new('hinge', None); sc.collection.objects.link(hinge); seal = bpy.data.objects.new('seal', None); sc.collection.objects.link(seal); seal.parent = hinge

def door():
    bm = bmesh.new(); z0, z1 = GAP, GAP + H; pan = [(.115, .205, W - .115, .86), (.115, 1.00, W - .115, 1.93)]
    steps = [(0, 0), (.004, .0035), (.012, .0050), (.020, .0095), (.026, .0105), (.032, .0105), (.060, .0050), (.066, .0040)]   # inset, depth: moulding then raised field
    for sgn in (-1, 1):
        y = lambda d: sgn * (T / 2 - d); xs = [0, pan[0][0], pan[0][2], W]; zs = [z0, pan[0][1], pan[0][3], pan[1][1], pan[1][3], z1]; g = {(i, j): bm.verts.new((x, y(0), z)) for i, x in enumerate(xs) for j, z in enumerate(zs)}
        for i in range(3):
            for j in range(5):
                q = [g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]]
                if i == 1 and j in (1, 3):
                    a = pan[j // 2]; prev = q
                    for ins, d in steps[1:]:
                        cur = [bm.verts.new((x, y(d), z)) for x, z in ((a[0] + ins, a[1] + ins), (a[2] - ins, a[1] + ins), (a[2] - ins, a[3] - ins), (a[0] + ins, a[3] - ins))]
                        for k in range(4): bm.faces.new((prev[k], prev[(k + 1) % 4], cur[(k + 1) % 4], cur[k]))
                        prev = cur
                    bm.faces.new(prev)
                else: bm.faces.new(q)
        if sgn < 0: A = g
        else:
            loop = [(i, 0) for i in range(4)] + [(3, j) for j in range(1, 6)] + [(i, 5) for i in (2, 1, 0)] + [(0, j) for j in (4, 3, 2, 1)]
            for p, q in zip(loop, loop[1:] + loop[:1]): bm.faces.new((A[p], A[q], g[q], g[p]))
    o = obj('door', bm, 'door', parent=hinge, bevel=.0016)
    for s in (-1, 1):                                                       # lever handle
        lathe('rose', [(0, 0), (0, .026), (.007, .026), (.009, .023), (.009, .009), (.045, .009), (.045, 0)], 'metal', parent=hinge, loc=(W - .06, s * T / 2, 1.02)).rotation_euler = (0, 0, s * math.pi / 2)
        lathe('lever', [(0, 0), (.001, .008), (.115, .008), (.118, 0)], 'metal', parent=hinge, loc=(W - .172, s * (T / 2 + .045), 1.02))
door()

L = W - .012                                                              # seal length
def tube(s):
    y = s * (T / 2 + R - .0010); c = (0, y, R); x0, x1 = .006, .006 + L; n = 160; rnd = random.Random(5 + s)
    body = [(x0, R - .0008), (x0 + .0012, R)]
    for q in (.0062, .0067, .0070, .0073, .0078): body.append((x0 + q, R - (.0004 if .0065 < q < .0075 else 0)))
    for i in range(3, n - 2): body.append((x0 + .0012 + (L - .0024) * i / n, R - .0006 * (.5 + .5 * math.sin(i * .37 + s)) * math.sin(i * .11 + 2 * s) ** 2))
    for q in (.0078, .0073, .0070, .0067, .0062): body.append((x1 - q, R - (.0004 if .0065 < q < .0075 else 0)))
    body += [(x1 - .0012, R), (x1, R - .0008)]
    lathe('sleeve', body, 'leather', parent=seal, loc=c)
    for x, d in ((x0, -1), (x1, 1)):
        ri = R - .0022; ho = R * .475
        lathe('rim', [(x - d * .001, R - .0002), (x + d * .0004, R + .0002), (x + d * .0011, R - .0006), (x + d * .0009, R - .0016), (x - d * .0004, ri), (x - d * .0030, ri)], 'leather', parent=seal, loc=c)
        bm = bmesh.new(); seg, nr = 120, 20; rows = []; r_ = random.Random(3)
        for j in range(nr + 1):
            r = ho + (ri - ho) * j / nr; ed = max(0, .35 - j) + max(0, 1 - (nr - j) / 1.5); rows.append([bm.verts.new((x - d * (.0009 + .0011 * ed + r_.uniform(0, .00035)), r * math.cos(k * 2 * math.pi / seg), r * math.sin(k * 2 * math.pi / seg))) for k in range(seg)])
        bore = [[bm.verts.new((x - d * q, ho * .985 * math.cos(k * 2 * math.pi / seg), ho * .985 * math.sin(k * 2 * math.pi / seg))) for k in range(seg)] for q in (.09, .0022)]
        for k in range(seg): bm.faces.new((bore[0][k], bore[0][(k + 1) % seg], bore[1][(k + 1) % seg], bore[1][k])).material_index = 1
        rows.insert(0, [bm.verts.new((x - d * .0021, ho * .99 * math.cos(k * 2 * math.pi / seg), ho * .99 * math.sin(k * 2 * math.pi / seg))) for k in range(seg)])
        for A, B in zip(rows, rows[1:]):
            for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
        obj('foam', bm, ['foam', 'bore'], True, seal).location = c
        bm = bmesh.new()                                                    # stitches of the end hem
        for k in range(74):
            a = k * 2 * math.pi / 74; m = Matrix.Translation((x - d * .0070, (R - .0001) * math.cos(a), (R - .0001) * math.sin(a))) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Diagonal((.00026, .00022, .00085, 1)); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1, matrix=m)
        obj('stitch', bm, 'thread', True, seal).location = c
def bridge():
    bm = bmesh.new(); nx, ny = 220, 16; hw = T / 2 + R; g = {}; r = random.Random(2)
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = .008 + (L - .006 + .0028 * math.sin(j * .9) * (i == nx)) * i / nx; v = j / ny * 2 - 1; g[i, j] = bm.verts.new((x, v * hw * .86, .0016 + .0011 * math.sin(x * 61 + v * 2) * math.sin(x * 23) * (1 - v * v) + .006 * max(0, abs(v) - .75) + .0007 * math.sin(v * 7 + x * 90) + .0016 * max(0, 1 - (L - x) / .02) * (1 + math.sin(v * 5 + 1)) * (1 - v * v)))
    for i in range(nx):
        for j in range(ny): bm.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
    o = obj('bridge', bm, 'cloth', True, seal); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .0014
tube(-1); tube(1); bridge()

# rooms: the wall with the doorway, casing, skirting
WT = .055; X0, X1, Y0, Y1, Z = -1.5, 2.3, -1.75, 3.0, 2.7; f = .004
def floor():                                                               # real planks with a soft edge, laid a third apart, over a grout bed
    PL, PW, JT = 1.2, .235, .0036; bm = bmesh.new(); uvl = bm.loops.layers.uv.new('uv'); r = random.Random(17); y = Y0 - .1; k = 0
    while y < Y1 + .1:
        x = X0 - .1 - PL + (k % 3) * .4 + .13
        while x < X1 + .1:
            i = r.randrange(10); fl = r.random() < .5; dz = r.uniform(-.00025, 0); a = (x + JT / 2, y + JT / 2, x + PL - JT / 2, y + PW - JT / 2); rings = []
            for ins, z in ((0, -.0035), (.0001, -.0012), (.0006, -.0003), (.0016, 0)): rings.append([bm.verts.new((u, v, z + dz)) for u, v in ((a[0] + ins, a[1] + ins), (a[2] - ins, a[1] + ins), (a[2] - ins, a[3] - ins), (a[0] + ins, a[3] - ins))])
            fs = [bm.faces.new((A[q], A[(q + 1) % 4], B[(q + 1) % 4], B[q])) for A, B in zip(rings, rings[1:]) for q in range(4)] + [bm.faces.new(rings[-1])]
            for f_ in fs:
                f_.smooth = False
                for l in f_.loops:
                    u, v = (l.vert.co.x - x) / PL, (l.vert.co.y - y) / PW
                    if fl: u, v = 1 - u, 1 - v
                    l[uvl].uv = (u, (i + min(.997, max(.003, v))) / 10)
            x += PL
        y += PW; k += 1
    me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('floor', me); sc.collection.objects.link(o); me.materials.append(M['tile'])
floor(); box('bed', (X0 - .1, Y0 - .1, -.05), (X1 + .1, Y1 + .1, -.0018), 'grout'); box('ceil', (X0 - .1, Y0 - .1, Z), (X1 + .1, Y1 + .1, Z + .05), 'ceil')
box('wl', (X0, -WT, 0), (-.032, WT, Z), 'wall'); box('wr', (W + .032, -WT, 0), (X1, WT, Z), 'wall'); box('wt', (-.04, -WT, H + GAP + .036), (W + .04, WT, Z), 'wall')
for n_, a, b in (('w1', (X0 - .1, Y0, 0), (X0, Y1, Z)), ('w2', (X1, Y0, 0), (X1 + .1, Y1, Z)), ('w3', (X0, Y0 - .1, 0), (X1, Y0, Z)), ('w4', (X0, Y1, 0), (X1, Y1 + .1, Z))): box(n_, a, b, 'wall')
box('jl', (-.034, -WT - .001, 0), (-f, WT + .001, H + GAP + f), 'trim', .0015); box('jr', (W + f, -WT - .001, 0), (W + .034, WT + .001, H + GAP + f), 'trim', .0015); box('jt', (-.034, -WT - .001, H + GAP + f), (W + .034, WT + .001, H + GAP + .036), 'trim', .0015)
for s in (-1, 1):                                                          # casing: two stepped boards
    for w, t, k in ((.078, .012, 0), (.030, .019, 1)):
        a, b = sorted((s * WT, s * (WT + t))); o_ = .012 + (.048 if k else 0); box('cl', (-o_ - w + (0 if not k else 0), a, 0), (-o_, b, H + .10), 'trim', .003); box('cr', (W + o_, a, 0), (W + o_ + w, b, H + .10), 'trim', .003)
    box('ct', (-.09, min(s * WT, s * (WT + .0121)), H + .034), (W + .09, max(s * WT, s * (WT + .0121)), H + .112), 'trim', .003)
def skirt(a, b, nrm_):                                                     # run from a to b on the floor, sticking out along nrm_
    a, b, n_ = Vector((*a, 0)), Vector((*b, 0)), Vector((*nrm_, 0)); prof = [(0, 0), (.015, 0), (.015, .070), (.013, .074), (.013, .080), (.009, .088), (.008, .096), (.004, .100), (0, .100)]; bm = bmesh.new(); A, B = [[bm.verts.new(p + n_ * d + Vector((0, 0, z))) for d, z in prof] for p in (a, b)]
    for k in range(len(prof) - 1): bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
    obj('skirt', bm, 'trim')
for s in (-1, 1): skirt((X0, s * WT), (-.09, s * WT), (0, s)); skirt((W + .09, s * WT), (X1, s * WT), (0, s))
skirt((X0, Y0), (X0, Y1), (1, 0)); skirt((X1, Y0), (X1, Y1), (-1, 0)); skirt((X0, Y0), (X1, Y0), (0, 1)); skirt((X0, Y1), (X1, Y1), (0, -1))

# dust on the floor by the gap, motes in the light, two ants
rd = random.Random(11)
def scatter(name, n, place, size, mat):
    bm = bmesh.new()
    for _ in range(n): s_ = size(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1, matrix=Matrix.Translation(place()) @ Matrix.Rotation(rd.uniform(0, 6.3), 4, 'Z') @ Matrix.Diagonal((s_ * rd.uniform(.7, 2.2), s_, s_ * .6, 1)))
    return obj(name, bm, mat)
grit = scatter('grit', 900, lambda: Vector((rd.uniform(.0, W), -abs(rd.gauss(0, .09)) + .02, .0002)), lambda: .00016 + .0005 * rd.random() ** 5, 'lint')
motes = scatter('motes', 260, lambda: Vector((rd.uniform(-.1, W + .1), rd.uniform(-.45, .0), rd.uniform(.002, .10))), lambda: rd.uniform(.00007, .00020), 'lint')
fib = bpy.data.curves.new('fibres', 'CURVE'); fib.dimensions = '3D'; fib.bevel_depth = .00007
for _ in range(34):
    p = Vector((rd.uniform(.05, W - .05), -abs(rd.gauss(0, .08)), .0004)); a = rd.uniform(0, 6.3); s_ = fib.splines.new('POLY'); s_.points.add(11)
    for q in s_.points: q.co = (*p, 1); a += rd.gauss(0, .5); p = p + Vector((math.cos(a), math.sin(a), 0)) * .0009
fibo = bpy.data.objects.new('fibres', fib); sc.collection.objects.link(fibo); fib.materials.append(M['lint'])
def ant(i):
    e = bpy.data.objects.new('ant%d' % i, None); sc.collection.objects.link(e); bm = bmesh.new()
    for x, y, z, a, b, c in ((-.0019, 0, .0014, .00125, .00085, .00085), (0, 0, .0013, .0009, .00050, .00055), (-.0008, 0, .0013, .0003, .0003, .0004), (.0014, 0, .00145, .00075, .00068, .0006)): bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((a, b, c, 1)))
    obj('body', bm, 'ant', True, e); legs = []
    cu = bpy.data.curves.new('legs', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .00010; cu.materials.append(M['ant'])
    for k in range(8): cu.splines.new('POLY').points.add(3)
    o = bpy.data.objects.new('legs', cu); sc.collection.objects.link(o); o.parent = e; return e, cu
ants = [ant(i) for i in range(4)]
def pose_ant(A, x, y, head, ph):
    e, cu = A; e.location = (x, y, 0); e.scale = (1.7,) * 3; e.rotation_euler = (0, 0, head)
    for k in range(6):
        side = 1 if k % 2 else -1; row = k // 2 - 1; g = ph + (math.pi if (k // 2 + k) % 2 else 0); sw = .0006 * math.sin(g); up = .0004 * max(0, math.cos(g)); x0 = -.0004 * row
        for q, c in zip(cu.splines[k].points, ((x0, side * .0003, .0011), (x0 - row * .0006 + sw * .5, side * .0013, .0020 + up), (x0 - row * .0012 + sw, side * .0022, .0008 + up), (x0 - row * .0016 + sw, side * .0027, .0001 + up))): q.co = (*c, 1)
    for k in (6, 7):
        side = 1 if k % 2 else -1; w = .0003 * math.sin(ph * .7 + k)
        for q, c in zip(cu.splines[k].points, ((.0019, side * .0003, .0016), (.0026, side * .0010, .0022), (.0033 + w, side * .0013, .0017 + w), (.0040 + w, side * .0015 + w, .0012))): q.co = (*c, 1)

# cockroaches (about 34 mm long, x forward): lofted wings and shield, spined legs that stay planted while the body moves over them
MM = .00115
def shell(name, prof, mat, par, wing=0, n=36):                            # prof: (x, half width, z of the rim, height)
    bm = bmesh.new(); rows = []
    for x, w, z, h in prof:
        r = []
        for i in range(n + 1):
            u = -1 + 2 * i / n; q = max(0, 1 - abs(u) ** 2.3) ** .62; r.append(bm.verts.new((x * MM, u * w * MM, (z + h * q - (wing * .30 * math.exp(-(u * w / .28) ** 2))) * MM)))
        rows.append(r)
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(name, bm, mat, True, par)
def roach_mats():
    n = N('wing'); x, y, z = n('ShaderNodeSeparateXYZ', {0: n.co}).outputs[:3]; ay = n.math('ABSOLUTE', y)
    fan = n.math('ADD', n.math('MULTIPLY', ay, 5200.), n.math('MULTIPLY', x, 900.)); vein = n.math('POWER', n.math('ABSOLUTE', n.math('SINE', fan)), 6); c = n.mix(n.noise(260, 4), rgb(.085, .024, .007), rgb(.17, .058, .017)); c = n.mix(n.math('MULTIPLY', vein, .35), c, rgb(.035, .010, .004))
    M['wing'] = n.p(Base_Color=c, Roughness=.27, Normal=n.bump(vein, .35, .00010), Coat_Weight=.5, Coat_Roughness=.16)
    n = N('shield'); x, y, z = n('ShaderNodeSeparateXYZ', {0: n.co}).outputs[:3]; ex = n.math('DIVIDE', n.math('SUBTRACT', x, .0102), .0035); ey = n.math('DIVIDE', y, .0043); d = n.math('ADD', n.math('ADD', n.math('MULTIPLY', ex, ex), n.math('MULTIPLY', ey, ey)), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(420, 3), .5), .5))
    M['shield'] = n.p(Base_Color=n.mix(n.rng(d, .45, .85), rgb(.045, .013, .005), rgb(.17, .070, .024)), Roughness=.22, Coat_Weight=.6, Coat_Roughness=.12)
    M['roach'] = plain('roach', (.075, .022, .008), .34); M['eye'] = plain('eye', (.004, .003, .003), .12)
roach_mats()
def curve(name, n, k, bev, par, radii):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = bev; cu.bevel_resolution = 3; cu.use_fill_caps = True; cu.materials.append(M['roach'])
    for _ in range(n):
        s_ = cu.splines.new('POLY'); s_.points.add(k - 1); s_.use_smooth = True
        for q, r in zip(s_.points, radii): q.radius = r
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.parent = par; return cu
def roach(i):
    e = bpy.data.objects.new('roach%d' % i, None); sc.collection.objects.link(e)
    lerp = lambda tab, x: next((a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(tab, tab[1:]) if a[0] <= x <= b[0]), tab[-1][1])
    W_ = [(-17, .5), (-16.5, 1.7), (-15, 3.0), (-11, 4.6), (-5, 5.4), (1, 5.3), (6, 4.6), (8.4, 3.9)]; prof = [(x, lerp(W_, x), 2.1 + .02 * (x + 17), 1.5 + 1.0 * math.sin(math.pi * min(1, (x + 17.6) / 30))) for x in [-17 + 25.4 * j / 40 for j in range(41)]]
    shell('wings', prof, 'wing', e, 1); P_ = [(6.4, 3.6), (7.0, 4.6), (8.2, 5.2), (10, 5.1), (12, 4.2), (13.3, 2.8), (14, 1.0)]; shell('shield', [(x, lerp(P_, x), 2.5 - .05 * (x - 6), 2.1 * math.sin(math.pi * min(1, .28 + (14 - x) / 11)) + .15) for x in [6.4 + 7.6 * j / 24 for j in range(25)]], 'shield', e)
    bm = bmesh.new()
    for x, y, z, a, b, c in ((-4, 0, 2.3, 12.2, 4.5, 1.5), (7, 0, 2.2, 5.5, 3.6, 1.5), (13.6, 0, 2.2, 1.7, 1.75, 1.7)): bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1, matrix=Matrix.Translation(Vector((x, y, z)) * MM) @ Matrix.Diagonal((a * MM, b * MM, c * MM, 1)))
    obj('belly', bm, 'roach', True, e); bm = bmesh.new()
    for s_ in (-1, 1): bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1, matrix=Matrix.Translation(Vector((14.3, s_ * 1.25, 2.6)) * MM) @ Matrix.Diagonal((.6 * MM, .6 * MM, .85 * MM, 1)))
    obj('eyes', bm, 'eye', True, e)
    return dict(e=e, legs=curve('legs', 6, 7, .00055, e, (1.15, 1.25, .95, .62, .45, .26, .16)), spines=curve('spines', 60, 2, .000075, e, (1, .25)), feel=curve('feelers', 2, 22, .000135, e, [1.5 - 1.1 * j / 21 for j in range(22)]), cerci=curve('cerci', 2, 4, .00026, e, (1, .9, .6, .2)))
ROACH = []
HIP = ((9.0, 2.0), (4.5, 2.4), (0.5, 2.4)); HOME = ((17.0, 8.5), (4.5, 14.5), (-15.5, 12.5)); KNEE = (6.0, 6.4, 6.8)
def pose_roach(A, path, st, ph):                                          # path: way points (x, y) in metres; st(t) = distance run in mm
    e = A['e']; t, s0 = st; pts = [Vector(p) for p in path]
    def at(s):
        s *= MM; k = 0
        while k < len(pts) - 2 and s > (pts[k + 1] - pts[k]).length: s -= (pts[k + 1] - pts[k]).length; k += 1
        return pts[k] + (pts[k + 1] - pts[k]).normalized() * s
    def frame(s): q = sum((at(s + d) for d in (-9, -4, 0, 4, 9)), Vector((0, 0))) / 5; d = at(s + 15) - at(s - 15); return q, math.atan2(d.y, d.x) + .05 * math.sin(s * .21 + ph)
    p, h = frame(s0); e.location = (p.x, p.y, (.25 + .12 * math.sin(s0 * .6)) * MM); e.rotation_euler = (0, 0, h); inv = Matrix.Rotation(-h, 2); STR = 19.; sp = 0
    def foot(k, side, c): q, a = frame(c); return q + Matrix.Rotation(a, 2) @ (Vector((HOME[k][0], side * HOME[k][1])) * MM)
    for j in range(6):
        k, side = j // 2, 1 if j % 2 else -1; f = s0 / STR + (.5 if (k + j) % 2 else 0) + .07 * k; n = math.floor(f); u = f - n; off = f - s0 / STR; mid = lambda n: (n + .28 - off) * STR
        v = ease((u - .56) / .44); F = foot(k, side, mid(n)).lerp(foot(k, side, mid(n + 1)), v); lift = 3.0 * math.sin(math.pi * v); L = inv @ (F - p) / MM; hx, hy = HIP[k][0], side * HIP[k][1]
        d = Vector((L.x - hx, L.y - hy)); K = Vector((hx + d.x * .40 + (1.2 if k == 0 else -.6), hy + d.y * .46, KNEE[k] - .35 * abs(d.length - 12) * .3 + lift * .4)); an = Vector((hx + d.x * .80, hy + d.y * .80, 1.0 + lift)); H_ = Vector((hx, hy, 2.0)); to = Vector((L.x, L.y, .18 + lift * .8))
        P = [H_, H_.lerp(K, .5) + Vector((0, 0, .35)), K, K.lerp(an, .5) + Vector((0, 0, .15)), an, an.lerp(to, .5) - Vector((0, 0, .25)), to]
        for q, c in zip(A['legs'].splines[j].points, P): q.co = (*(c * MM), 1)
        ax = (an - K).normalized(); sd = ax.cross(Vector((0, 0, 1))).normalized(); r = random.Random(j)
        for m in range(10): b = K.lerp(an, .12 + .085 * m); g = (sd * (1 if m % 2 else -1) * .8 + ax * .75 + Vector((0, 0, r.uniform(-.3, .2)))).normalized() * r.uniform(1.0, 1.5); a_, b_ = A['spines'].splines[sp].points; a_.co = (*(b * MM), 1); b_.co = (*((b + g) * MM), 1); sp += 1
    for m, side in enumerate((-1, 1)):
        q = Vector((14.9, side * .9, 2.9)); a = side * (.40 + .20 * math.sin(t * 5.1 + ph + m * 2) + .08 * math.sin(t * 13 + m)); up = .30 + .16 * math.sin(t * 4.3 + ph * 2 + m * 1.7)
        for i, c in enumerate(A['feel'].splines[m].points):
            c.co = (*(q * MM), 1); a += side * .030 * math.sin(t * 3.7 + i * .16 + m + ph); up -= .030; q = q + Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up))) * 1.65; q.z = max(q.z, .35)
        for c, x in zip(A['cerci'].splines[m].points, ((-13.5, 1.6, 2.2), (-15.5, 2.6, 2.3), (-17.3, 3.4, 2.5), (-18.6, 3.9, 2.7))): c.co = (x[0] * MM, side * x[1] * MM, x[2] * MM, 1)
def run(t, *seg): return sum(d * ease((t - a) / (b - a)) for a, b, d in seg)   # bursts and stops: (start, end, mm)

# ---------- light and camera
def area(name, loc, size, col, spread=180):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'DISK'; l.size = size; l.color = col; l.spread = math.radians(spread); o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; return l
hall = [area('hall%d' % i, (x, -.95, Z - .012), .11, (1, .92, .82), 150) for i, x in enumerate((-.6, 1.5))]
room = [area('room%d' % i, p, .55, (1, .965, .91)) for i, p in enumerate(((.5, 1.7, Z - .02),))]; low = area('lamp', (.9, 2.5, .75), .30, (1, .95, .88)); low.id_data and None
bpy.data.objects['lamp'].rotation_euler = (math.radians(-90), 0, 0)
win = area('win', (1.55, 1.75, 1.45), .9, (.93, .97, 1)); bpy.data.objects['win'].rotation_euler = (math.radians(58), 0, math.radians(125))
fill = area('fill', (.30, -.62, .42), .30, (1, .95, .88)); bpy.data.objects['fill'].rotation_euler = (math.radians(58), 0, math.radians(-14)); fill.energy = 0      # soft hallway light on the cockroaches' backs
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[1].default_value = 0
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = .01; cd.dof.use_dof = True
def ease(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)
def shake(t, seed, k=1):                                                   # hand tremor plus slow drift
    r = random.Random(seed); out = []
    for ax in range(6): out.append(sum(a * math.sin(2 * math.pi * fr * t + r.uniform(0, 6.3)) for fr, a in ((.23, 1.), (.61, .55), (1.3, .28), (2.7, .12), (6.1, .035))) * k)
    return out
def look(pos, tgt, t, seed, k=1, lens=31, focus=None, fst=5.6):
    s = shake(t, seed, k); p = Vector(pos) + Vector(s[:3]) * .0032; q = Vector(tgt); d = (q - p).normalized(); cam.matrix_world = Matrix.Translation(p) @ (d.to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(s[3] * .0042, 3, 'X') @ Matrix.Rotation(s[4] * .0042, 3, 'Y') @ Matrix.Rotation(s[5] * .006, 3, 'Z')).to_4x4(); cd.lens = lens; cd.dof.aperture_fstop = fst; cd.dof.focus_distance = focus or (q - p).length
def pose(shot, fr):
    t = fr / FPS; n = SHOTS[shot]; u = fr / (n - 1); vis = shot == 'a'; night = shot in 'ar'
    for o in (grit, motes, fibo): o.hide_render = not night
    if shot == 'r': motes.hide_render = True
    if shot == 'r' and not ROACH: ROACH.extend(roach(i) for i in range(3))
    for A in ROACH:
        for c in A['e'].children: c.hide_render = shot != 'r' or bool(os.environ.get('EMPTY'))
    for e, _ in ants:
        for c in e.children: c.hide_render = not vis
    seal.location = (0, 0, 0); hide = night
    for c in seal.children: c.hide_render = hide
    for l in hall: l.energy = 7 if shot in 'bde' else 2.6
    room[0].energy = 330 if shot not in 'bde' else 45; low.energy = 45 if shot not in 'bde' else 0; win.energy = 0 if shot not in 'bde' else 95; ang = 0
    fill.energy = 0
    if shot == 'a':
        look((.60 - .04 * u, -.47 + .05 * u, .105 - .012 * u), (.43, .0, .036), t, 3, .8); sc.view_settings.exposure = .75
        motes.location = (.012 * t, -.010 * t, .002 * math.sin(t)); pose_ant(ants[0], .47 - .004 * t, .035 - .042 * t, -math.pi / 2 - .1 + .18 * math.sin(t * 2.1), t * 34); pose_ant(ants[1], .385 + .006 * t, .012 - .040 * t, -math.pi / 2 + .15 * math.sin(t * 1.7 + 1), t * 31); pose_ant(ants[2], .455 + .010 * t, -.045 - .034 * t, -math.pi / 2 + .28 + .15 * math.sin(t * 2.4), t * 29); pose_ant(ants[3], .425 - .012 * t, .070 - .045 * t, -math.pi / 2 - .25 + .15 * math.sin(t * 2 + 2), t * 36)
    if shot == 'r':
        look((.50, -.285, .152), (.445, -.058, .004), 0, 3, 0, 39, fst=8); sc.view_settings.exposure = .75; hall[0].energy = hall[1].energy = 3.4; fill.energy = .13
        pose_roach(ROACH[0], ((.470, .090), (.466, .0), (.440, -.060), (.425, -.10), (.47, -.22), (.48, -.50)), (t, 30 + run(t, (.10, .80, 98), (2.5, 2.8, 12), (4.1, 5.0, 250))), 0.)
        pose_roach(ROACH[1], ((.395, .110), (.400, .0), (.385, -.035), (.40, -.085), (.33, -.13), (.10, -.16)), (t, 40 + run(t, (1.5, 1.75, 14), (2.0, 2.6, 72), (4.9, 5.2, 22), (6.6, 7.5, 200))), 2.)
        pose_roach(ROACH[2], ((.505, .130), (.502, .0), (.490, -.045), (.455, -.10), (.44, -.40)), (t, 30 + run(t, (3.2, 3.6, 42), (5.4, 6.1, 80), (7.1, 7.4, 16))), 4.)
    if shot == 'b':
        ang = 82; s = 1 - ease((fr - 4) / 58); seal.location = (.86 * s, .0012 * math.sin(t * 9) * (s > .001), 0); a = math.radians(ang); loc = lambda x, y, z: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)
        look(loc(1.34 - .05 * u, -.33, .36 - .02 * u), loc(.70, -.01, .115), t, 8, 1.1, 30); sc.view_settings.exposure = -.6
    if shot == 'c':
        ang = 34 * (1 - ease((fr - 8) / 40)); look((.66 - .06 * u, -.70 + .06 * u, .19 - .015 * u), (.41, .0, .075), t, 5, 1); sc.view_settings.exposure = .75
    loc = lambda x, y, z: (x * math.cos(math.radians(ang)) - y * math.sin(math.radians(ang)), x * math.sin(math.radians(ang)) + y * math.cos(math.radians(ang)), z)
    if shot == 'd':                                                        # close pass along the leather to the open end
        ang = 82; v = ease(fr / 50) * .8 + .2 * u; look(loc(.80 + .32 * v, -.27 - .01 * v, .19 - .035 * v), loc(.50 + .30 * v, -.045, .045 - .012 * v), t, 13, .7, 34, fst=4); sc.view_settings.exposure = -.6
    if shot == 'e':                                                        # the door swings and the seal glides with it
        ang = 12 + 62 * ease((fr - 4) / 52); look((1.28 - .04 * u, 1.62 - .05 * u, .34), (.42, .42, .19), t, 21, 1.1, 30); sc.view_settings.exposure = -.6
    hinge.rotation_euler = (0, 0, math.radians(ang))

# ---------- render
def setup(w, spp):
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x = w; r.resolution_y = w * 16 // 9; r.fps = FPS; r.use_persistent_data = True; c = sc.cycles; c.samples = spp; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.sample_clamp_indirect = 4; c.caustics_reflective = False; c.caustics_refractive = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'
if __name__ == '__main__':
    shot, fr, out = sys.argv[sys.argv.index('--') + 1:][:3]; setup(int(os.environ.get('RW', 540)), int(os.environ.get('SPP', 48)))
    if os.environ.get('CROP'): c = [float(x) for x in os.environ['CROP'].split(',')]; r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = c   # detail checks
    if ':' in fr: a = [int(x) for x in fr.split(':')]; fs = range(a[0], min(a[1], SHOTS[shot]), a[2] if len(a) > 2 else 1)
    else: fs = [int(fr)]
    for i in fs:
        p = os.path.join(out, f'{shot}_{i:04d}.png')
        if os.path.exists(p): continue
        pose(shot, i); sc.render.filepath = p + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.png', p)
    if os.environ.get('BLEND'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['BLEND'])

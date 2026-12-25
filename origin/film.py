# blender -b --factory-startup -P film.py -- shot frame|a:b[:step] out_dir     env: RW width, SPP, EXR unused
# "From sand": eight shots that run backwards from a question on a screen to the sand the machine is made of.
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix, noise as mn
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex')
SHOTS = dict(a=94, b=60, c=60, d=60, e=60, f=60, g=60, h=84); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rd = random.Random(5); nr = np.random.default_rng(5)

class N:                                                                    # small node helper
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED'); s.co = s('ShaderNodeTexCoord').outputs['Object']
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
    def vm(s, op, a, b=(0, 0, 0)): n = s('ShaderNodeVectorMath', {0: a, 1: b}, operation=op); return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else n.outputs[0]
    def rng(s, v, a, b, c=0., d=1.): return s('ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}).outputs[0]
    def xyz(s, v): return s('ShaderNodeSeparateXYZ', {0: v}).outputs[:3]
    def mix(s, f, a, b):
        n = s('ShaderNodeMix', data_type='RGBA'); s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return n.outputs[2]
    def bump(s, h, st, d, nor=None):
        n = s('ShaderNodeBump', {'Height': h, 'Strength': st, 'Distance': d}); nor and s.set(n.inputs['Normal'], nor); return n.outputs[0]
    def img(s, path, co, non=False, ext='REPEAT'):
        n = s('ShaderNodeTexImage', {'Vector': co}, image=bpy.data.images.load(path, check_existing=True), extension=ext); n.image.colorspace_settings.name = 'Non-Color' if non else 'sRGB'; return n
def rgb(*c): return (*c, 1)
def plain(name, col, rough=.5, metal=0, **k): return N(name).p(Base_Color=rgb(*col), Roughness=rough, Metallic=metal, **k)
def glow(name, col, e): return N(name).p(Base_Color=rgb(0, 0, 0), Emission_Color=rgb(*col), Emission_Strength=e)
def link(o, par=None): sc.collection.objects.link(o); o.parent = par; return o
def obj(name, bm, mat, smooth=False, par=None, bevel=0, seg=3):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(name, me), par)
    for m in (mat if isinstance(mat, list) else [mat]): me.materials.append(m)
    if smooth or bevel: me.shade_smooth()
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = .5; b.harden_normals = True
    return o
def cube(bm, a, b, mi=0):
    v = [bm.verts.new((x, y, z)) for z in (a[2], b[2]) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([v[i] for i in f]).material_index = mi
def box(name, a, b, mat, bevel=0, par=None): bm = bmesh.new(); cube(bm, a, b); return obj(name, bm, mat, False, par, bevel)
def lathe(name, prof, mat, n=128, par=None):
    bm = bmesh.new(); R = [[bm.verts.new((r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n), z)) for i in range(n)] for r, z in prof]
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(name, bm, mat, True, par)
def area(loc, tgt, size, col, e, sy=None, spread=180):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.color = col; l.energy = e; l.spread = math.radians(spread)
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = link(bpy.data.objects.new('l', l)); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def sun(d, ang, col, e): l = bpy.data.lights.new('s', 'SUN'); l.angle = math.radians(ang); l.color = col; l.energy = e; o = link(bpy.data.objects.new('s', l)); o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); return o
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[1].default_value = 0
cd = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', cd)); sc.camera = cam; cd.sensor_width = 36; cd.dof.use_dof = True; cd.clip_start = 1e-4; cd.clip_end = 5000
def look(p, q, lens, foc=None, f=2.8, roll=0):
    p, q = Vector(p), Vector(q); d = q - p; cam.matrix_world = Matrix.Translation(p) @ (d.to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_4x4(); cd.lens = lens; cd.dof.focus_distance = foc or d.length; cd.dof.aperture_fstop = f
sm = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, x)))
L = lambda a, b, u: tuple(x + (y - x) * u for x, y in zip(a, b))
def sky(grad, stars=0, rot=0):                                             # grad: (elevation, colour) stops
    t = wd.node_tree; co = t.nodes.new('ShaderNodeTexCoord').outputs['Generated']; s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(co, s.inputs[0]); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -.05; mr.inputs[2].default_value = 1; t.links.new(s.outputs[2], mr.inputs[0]); r = t.nodes.new('ShaderNodeValToRGB').color_ramp
    ramp = r.id_data.nodes[-1]; t.links.new(mr.outputs[0], ramp.inputs[0]); r = ramp.color_ramp; r.interpolation = 'B_SPLINE'
    while len(r.elements) < len(grad): r.elements.new(.5)
    for e, (z, c) in zip(r.elements, grad): e.position = (z + .05) / 1.05; e.color = rgb(*c)
    out = ramp.outputs[0]
    if stars:
        a = np.load(f'{TEX}/sky.npy')[::-1]; im = bpy.data.images.new('sky', a.shape[1], a.shape[0], float_buffer=True); im.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2], np.float32)]).astype(np.float32).ravel()); im.update()
        mp = t.nodes.new('ShaderNodeMapping'); mp.inputs[2].default_value = (0, 0, rot); t.links.new(co, mp.inputs[0]); e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = im; t.links.new(mp.outputs[0], e.inputs[0]); m = t.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'ADD'; m.inputs[0].default_value = stars; t.links.new(out, m.inputs[6]); fd = t.nodes.new('ShaderNodeMapRange'); fd.inputs[1].default_value = .03; fd.inputs[2].default_value = .30; t.links.new(s.outputs[2], fd.inputs[0]); sc_ = t.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; t.links.new(e.outputs[0], sc_.inputs[0]); t.links.new(fd.outputs[0], sc_.inputs['Scale']); t.links.new(sc_.outputs[0], m.inputs[7]); out = m.outputs[2]
    t.links.new(out, bg.inputs[0]); bg.inputs[1].default_value = 1
def grid(name, X, Y, Z, mat):
    h, w = X.shape; me = bpy.data.meshes.new(name); i = np.arange(h * w).reshape(h, w); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); me.vertices.add(h * w); me.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); me.materials.append(mat); return link(bpy.data.objects.new(name, me))
def fbm(X, Y, f, seed, oct=5, gain=.5):                                      # value noise on arrays
    out = 0; a = 1
    for o in range(oct):
        g = np.random.default_rng(seed + o).random((256, 256)); x, y = X * f, Y * f; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10); G = lambda p, q: g[p % 256, q % 256]
        out = out + a * ((G(i, j) * (1 - u) + G(i + 1, j) * u) * (1 - v) + (G(i, j + 1) * (1 - u) + G(i + 1, j + 1) * u) * v - .5); a *= gain; f *= 2.03
    return out
def inst(name, me, M, par=None): o = link(bpy.data.objects.new(name, me), par); o.matrix_world = M; return o

# ---------------------------------------------------------------- chip package shared by c and h (metres, ~55 mm wide)
def package():
    e = link(bpy.data.objects.new('chip', None)); n = N('pcb'); cells = n('ShaderNodeTexVoronoi', {'Vector': n.co, 'Scale': 420}, distance='CHEBYCHEV').outputs[0]; x, y, z = n.xyz(n.co); tr = n.math('GREATER_THAN', n.math('SINE', n.math('MULTIPLY', n.math('ADD', x, n.math('MULTIPLY', n.math('ABSOLUTE', y), .6)), 9000.)), .1); h = n.math('MULTIPLY', tr, n.math('GREATER_THAN', n.noise(90, 1), .5))
    pcb = n.p(Base_Color=n.mix(h, rgb(.006, .022, .015), rgb(.010, .040, .026)), Roughness=.34, Normal=n.bump(h, .4, .00003), Coat_Weight=.4, Coat_Roughness=.2)
    n = N('die'); x, y, z = n.xyz(n.co); uv = n('ShaderNodeCombineXYZ', {0: n.math('ADD', n.math('MULTIPLY', x, 1 / .026), .5), 1: n.math('ADD', n.math('MULTIPLY', y, 1 / .026), .5)}).outputs[0]; t = n.img(f'{TEX}/die.png', uv, True).outputs[0]; inc = n('ShaderNodeNewGeometry').outputs['Incoming']; hue = n.math('FRACT', n.math('ADD', n.math('ADD', n.math('MULTIPLY', n.vm('DOT_PRODUCT', inc, (1, .3, 0)), 1.7), n.math('MULTIPLY', t, .55)), .56))
    cl = n('ShaderNodeCombineColor', {0: hue, 1: .55, 2: .62}, mode='HSV').outputs[0]; die = n.p(Base_Color=n.mix(n.rng(t, .1, .9, .25, .85), rgb(.16, .17, .20), cl), Metallic=1., Roughness=n.rng(t, 0, 1, .30, .13), Normal=n.bump(t, .25, .000012))
    gold = plain('gold', (1., .66, .26), .22, 1); tin = plain('tin', (.75, .74, .72), .28, 1); cap = plain('cap', (.20, .125, .07), .45); capd = plain('capd', (.02, .02, .022), .35); epo = plain('epoxy', (.006, .006, .007), .4); steel = plain('steel', (.62, .62, .63), .3, 1); S = .0275
    box('sub', (-S, -S, 0), (S, S, .0014), pcb, .00012, e); box('int', (-.0182, -.0165, .0014), (.0182, .0165, .0018), epo, .00008, e); box('die', (-.0128, -.0128, .0018), (.0128, .0128, .00245), die, .00003, e)
    for sx in (-1, 1):
        for k in range(3): cx, cy = sx * .0156, (k - 1) * .0098; box('hbm', (cx - .0021, cy - .0043, .0018), (cx + .0021, cy + .0043, .00245), epo, .00004, e)
    bm = bmesh.new(); W_ = .0008; used = []
    def capa(x, y, rot, s=1):
        l, w, h = (.0010 * s, .0005 * s, .0005 * s); l, w = (w, l) if rot else (l, w); dk = rd.random() < .18
        cube(bm, (x - l / 2, y - w / 2, .0014), (x + l / 2, y + w / 2, .0014 + h), 1 if dk else 0)
        for q in (-1, 1):
            if rot: cube(bm, (x - l / 2 - 2e-5, y + q * w * .39 - w * .13, .00139), (x + l / 2 + 2e-5, y + q * w * .39 + w * .13, .0014 + h + 2e-5), 2)
            else: cube(bm, (x + q * l * .39 - l * .13, y - w / 2 - 2e-5, .00139), (x + q * l * .39 + l * .13, y + w / 2 + 2e-5, .0014 + h + 2e-5), 2)
    for sd in (-1, 1):
        for row in range(3):
            for k in range(-15, 16):
                if rd.random() < .9: capa(k * .00125, sd * (.0186 + row * .0016), 1, 1.0 if row else 1.25)
                if rd.random() < .75: capa(sd * (.0205 + row * .0019), k * .00115, 0, 1.0)
    obj('caps', bm, [cap, capd, tin], par=e); bm = bmesh.new()
    for sd in (-1, 1):
        for k in range(-40, 41):
            for r_ in range(2): bmesh.ops.create_circle(bm, cap_ends=True, segments=14, radius=.00022, matrix=Matrix.Translation((k * .00064, sd * (.0252 + r_ * .0009), .001406)))
    obj('pads', bm, gold, par=e); bm = bmesh.new(); q = S - .0021
    return e
def sandmat(name, scale=1., wet=0):
    n = N(name); g = n('ShaderNodeTexVoronoi', {'Vector': n.co, 'Scale': 1500 * scale}); c = n('ShaderNodeSeparateColor', {0: g.outputs[1]}).outputs; col = n.mix(c[0], rgb(.42, .235, .105), rgb(.62, .40, .21)); col = n.mix(n.math('GREATER_THAN', c[1], .93), col, rgb(.12, .07, .045)); col = n.mix(n.math('GREATER_THAN', c[2], .9), col, rgb(.80, .70, .56))
    return n.p(Base_Color=col, Roughness=n.rng(c[1], 0, 1, .95, .45), Normal=n.bump(g.outputs[0], 1, -.0006 / scale))
def grains(n_, size, kinds, seed):
    out = []; r = random.Random(seed)
    for k in range(n_):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); o = Vector((r.uniform(0, 99),) * 3); S_ = Vector((r.uniform(.8, 1.25), r.uniform(.75, 1.05), r.uniform(.65, .95))); cuts = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(), r.uniform(.62, .92)) for _ in range(9)]
        for v in bm.verts:
            p = v.co.copy()
            for d, h in cuts:
                e = p.dot(d) - h
                if e > 0: p -= d * e * .86
            p += p.normalized() * (.07 * mn.noise(p * 1.7 + o) + .022 * mn.noise(p * 6 + o) + .007 * mn.noise(p * 19 + o)); v.co = Vector((p.x * S_.x, p.y * S_.y, p.z * S_.z)) * size
        me = bpy.data.meshes.new('grain%d' % k); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(kinds[k % len(kinds)]); out.append(me)
    return out

# ---------------------------------------------------------------- shots
def build_a():                                                             # a question on a laptop, at night
    n = N('wood'); x, y, z = n.xyz(n.co); g = n.noise(3, 9, .7, n('ShaderNodeCombineXYZ', {0: n.math('MULTIPLY', x, .7), 1: n.math('MULTIPLY', y, 16.), 2: z}).outputs[0], .6); wood = n.p(Base_Color=n.mix(n.rng(g, .3, .7), rgb(.050, .024, .012), rgb(.15, .078, .036)), Roughness=n.rng(g, .3, .7, .42, .30), Normal=n.bump(g, .3, .0006), Coat_Weight=.2)
    box('desk', (-1.2, -.6, -.04), (1.2, .55, 0), wood, .004); alu = plain('alu', (.42, .425, .44), .34, 1); blk = plain('blk', (.004, .004, .005), .16); key = plain('key', (.010, .010, .012), .55)
    box('base', (-.165, -.115, .002), (.165, .115, .015), alu, .004); box('well', (-.142, -.028, .0149), (.142, .088, .01515), blk); bm = bmesh.new()
    for r in range(5):
        for k in range(13): cx, cy = -.129 + k * .0215, .074 - r * .0205; cube(bm, (cx - .0093, cy - .0085, .0152), (cx + .0093, cy + .0085, .0166))
    cube(bm, (-.06, -.0245, .0152), (.045, -.0165, .0166)); obj('keys', bm, key, bevel=.0012); box('pad', (-.052, -.103, .01501), (.052, -.036, .01513), plain('pad', (.36, .365, .38), .3, 1), .0002)
    lid = link(bpy.data.objects.new('lid', None)); lid.location = (0, .117, .014); lid.rotation_euler = (math.radians(-17), 0, 0); box('lidb', (-.165, 0, 0), (.165, .005, .215), alu, .002, lid); box('bez', (-.162, -.0006, .003), (.162, .0002, .212), blk, 0, lid)
    n = N('screen'); x, y, z = n.xyz(n.co); uv = n('ShaderNodeCombineXYZ', {0: n.math('DIVIDE', n.math('ADD', x, .155), .31), 1: n.math('DIVIDE', n.math('SUBTRACT', z, .010), .194)}).outputs[0]; im = n.img(f'{TEX}/screen_0_1.png', uv); scr = n.p(Base_Color=rgb(0, 0, 0), Roughness=.12, Emission_Color=im.outputs[0], Emission_Strength=2.2); box('scr', (-.155, -.0010, .010), (.155, -.0005, .204), scr, 0, lid); W['im'] = im
    box('wall', (-3, 2.4, -1), (3, 2.45, 2), plain('wall', (.05, .05, .06), .8)); bm = bmesh.new(); mats = [glow('b%d' % i, c, e) for i, (c, e) in enumerate((((1, .55, .22), 14), ((1, .75, .45), 11), ((.45, .65, 1), 9), ((1, .30, .15), 8)))]   # city lights, far out of focus
    for _ in range(80): p = Vector((rd.uniform(-1.7, 1.7), 2.3, rd.gauss(.34, .20))); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rd.uniform(.004, .010), matrix=Matrix.Translation(p)); [setattr(f, 'material_index', i) for i in (rd.randrange(4),) for f in bm.faces[-20:]] if bm.faces.ensure_lookup_table() is None else 0
    obj('city', bm, mats); cer = plain('ceramic', (.35, .33, .30), .25); lathe('mug', [(0, .001), (.036, .001), (.039, .006), (.040, .092), (.0385, .094), (.037, .092), (.036, .02), (0, .018)], cer, 96).location = (.31, .06, 0); lathe('tea', [(0, .078), (.037, .078)], plain('tea', (.10, .03, .008), .05)).location = (.31, .06, 0)
    area((-1.1, -.2, .9), (0, 0, 0), .5, (1, .62, .34), 5.5); area((.9, .9, 1.1), (0, .1, 0), .7, (.42, .58, 1), 5)
def pose_a(f, u):
    t = f / 24 if f < 48 else 2 + (f - 48) * 5 / 24; u = t / 11.4          # typing plays at full speed; after it, one frame in five (cut.py fills in)
    n = min(12, max(0, (f - 8) // 3)); W['im'].image = bpy.data.images.load(f'{TEX}/screen_{n}_{1 if n < 12 else int(f // 12 % 2 == 0)}.png', check_existing=True); look(L((-.17, -.42, .235), (-.10, -.31, .205), sm(u) * .5 + u * .5), (0, .10, .112), 40, None, 2.2); sc.view_settings.exposure = .3
def build_b():                                                             # data centre aisle
    fl = N('floor'); x, y, z = fl.xyz(fl.co); ln = fl.math('MAXIMUM', *[fl.math('GREATER_THAN', fl.math('ABSOLUTE', fl.math('SUBTRACT', fl.math('FRACT', fl.math('DIVIDE', q, .6)), .5)), .494) for q in (x, y)]); floor = fl.p(Base_Color=fl.mix(ln, rgb(.16, .165, .175), rgb(.02, .02, .02)), Roughness=fl.rng(fl.noise(5, 5), .3, .7, .10, .24), Coat_Weight=.3)
    box('floor', (-4, -4, -.05), (4, 40, 0), floor); box('ceil', (-4, -4, 2.9), (4, 40, 2.95), plain('ceil', (.04, .042, .048), .8)); blk = plain('rack', (.012, .0125, .014), .38, .3); n = N('mesh'); d = n('ShaderNodeTexVoronoi', {'Vector': n.co, 'Scale': 190}, feature='F1', distance='CHEBYCHEV').outputs[0]; x, y, z = n.xyz(n.co); hx = n.math('MULTIPLY', n.math('GREATER_THAN', n.math('SINE', n.math('MULTIPLY', y, 900.)), -.2), n.math('GREATER_THAN', n.math('SINE', n.math('MULTIPLY', z, 900.)), -.2)); mesh = n.p(Base_Color=n.mix(hx, rgb(.09, .092, .10), rgb(.003, .003, .003)), Roughness=.35, Metallic=.6)
    sil = plain('sil', (.40, .41, .43), .3, 1); leds = [glow('l%d' % i, c, 30) for i, c in enumerate(((.55, .78, 1), (.12, .36, 1), (.20, 1, .45)))]; W['leds'] = leds; bm = bmesh.new(); cube(bm, (0, -.298, .02), (1.0, .298, 2.2), 0)
    cab = [plain('cab%d' % i, c, .45) for i, c in enumerate(((.02, .10, .42), (.42, .22, .02), (.02, .02, .022)))]
    for k in range(21):                                                    # one rack, front on -x
        z0 = .10 + k * .099; cube(bm, (-.012, -.262, z0), (.02, .262, z0 + .088), 1); cube(bm, (-.028, -.285, z0 + .012), (-.004, -.268, z0 + .076), 2); cube(bm, (-.028, .268, z0 + .012), (-.004, .285, z0 + .076), 2); cube(bm, (-.0135, -.262, z0 + .040), (-.012, .262, z0 + .048), 2)
        for j in range(8):
            if rd.random() < .42: yy = -.245 + .013 * j; cube(bm, (-.0145, yy, z0 + .071), (-.0125, yy + .0035, z0 + .0745), 3 + rd.choices((0, 1, 2), (4, 6, 1))[0])
    M_ = [blk, mesh, sil] + leds; me = obj('r0', bm, M_); me.hide_render = True; me = me.data
    for i in range(34):
        for s_ in (-1, 1): inst('r', me, Matrix.Translation((s_ * .72, .3 + i * .605, 0)) @ Matrix.Rotation(0 if s_ > 0 else math.pi, 4, 'Z'))
    for i in range(12): box('strip', (-.10, .2 + i * 1.8, 2.80), (.10, 1.5 + i * 1.8, 2.82), glow('strip%d' % i, (.80, .90, 1), 17)); 
    for s_ in (-1, 1): box('tray', (s_ * .46 - .14, -4, 2.42), (s_ * .46 + .14, 40, 2.45), blk)
    for s_ in (-1, 1):
        for k in range(9): bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=12, radius1=.009, radius2=.009, depth=44, matrix=Matrix.Translation((s_ * .46 - .10 + k * .025, 18, 2.462)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); obj('cable', bm, cab[k % 3], True)
def pose_b(f, u):
    for i, m in enumerate(W['leds']): next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 20 + 11 * math.sin(f * (.5 + .23 * i) + i)
    look((.10 - .10 * u, -.9 + 1.5 * u, 1.22), (0 - .05 * u, 8, 1.13), 26, 3.2, 2.0); sc.view_settings.exposure = -.25
def build_c():
    package(); box('board', (-.3, -.3, -.004), (.3, .3, -.0002), plain('mb', (.004, .012, .009), .35)); area((-.10, .12, .10), (0, 0, 0), .10, (1, .93, .84), .10, .05); area((.12, .02, .06), (0, 0, 0), .05, (.45, .65, 1), .05); W['k'] = area((0, .16, .05), (0, 0, .002), .16, (1, 1, 1), .07, .02)
def pose_c(f, u): W['k'].location.x = -.10 + .20 * u; look(L((-.040, -.062, .030), (-.004, -.056, .034), u), L((-.007, -.006, .002), (.004, -.002, .002), u), 46, None, 22); sc.view_settings.exposure = -.2
def build_d():                                                             # 300 mm wafer
    n = N('wafer'); x, y, z = n.xyz(n.co); P = 1 / .0215; fx, fy = [n.math('FRACT', n.math('ADD', n.math('MULTIPLY', q, P), .5)) for q in (x, y)]; e = n.math('MAXIMUM', *[n.math('ABSOLUTE', n.math('SUBTRACT', q, .5)) for q in (fx, fy)]); rr = n.vm('LENGTH', n.co); live = n.math('MULTIPLY', n.math('LESS_THAN', e, .478), n.math('LESS_THAN', rr, .1465)); t = n.img(f'{TEX}/die.png', n('ShaderNodeCombineXYZ', {0: fx, 1: fy}).outputs[0], True).outputs[0]
    ge = n('ShaderNodeNewGeometry'); s_ = n.vm('DOT_PRODUCT', ge.outputs['Incoming'], (1, 0, 0)); tx = n('ShaderNodeVectorTransform', {0: ge.outputs['Incoming']}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').outputs[0]; ix, iy, iz = n.xyz(tx); ph = n.math('ADD', n.math('ADD', n.math('MULTIPLY', ix, 2.6), n.math('MULTIPLY', x, 5.)), n.math('ADD', n.math('MULTIPLY', n.math('ABSOLUTE', iy), 1.9), n.math('MULTIPLY', t, .22)))
    c = n('ShaderNodeCombineColor', {0: n.math('FRACT', ph), 1: .74, 2: .80}, mode='HSV').outputs[0]; wa = n.p(Base_Color=n.mix(n.math('MULTIPLY', live, n.rng(t, .1, .9, .55, .95)), rgb(.30, .31, .34), c), Metallic=1., Roughness=n.rng(live, 0, 1, .06, .22), Normal=n.bump(t, .12, .00002))
    bm = bmesh.new(); vs = []
    for i in range(400): a = i * math.tau / 400; r = .15 - .0016 * max(0, 1 - (math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2)) / .011) ** 2); vs.append((r * math.cos(a), r * math.sin(a)))
    lo, hi = [[bm.verts.new((x_, y_, z_)) for x_, y_ in vs] for z_ in (-.0008, 0)]; bm.faces.new(hi); bm.faces.new(lo[::-1]); [bm.faces.new((lo[i], lo[(i + 1) % 400], hi[(i + 1) % 400], hi[i])) for i in range(400)]; W['w'] = obj('wafer', bm, wa)
    dk = plain('arm', (.05, .052, .056), .28, .8); W['ch'] = lathe('chuck', [(0, -.001), (.10, -.001), (.104, -.004), (.104, -.02), (.05, -.03), (.045, -.12)], dk); box('bk', (-2, 1.2, -1), (2, 1.25, 2), plain('bk', (.012, .014, .02), .7)); box('tbl', (-2, -1, -.13), (2, 1.2, -.12), plain('tb', (.03, .032, .038), .22, .5))
    area((-.45, .55, .55), (0, 0, 0), .55, (1, .96, .9), 1.7, .18); area((.55, .35, .35), (0, 0, 0), .30, (.6, .75, 1), 3.2, .10); area((0, -.4, .9), (0, 0, 0), .8, (1, .72, .35), 2.2)
def pose_d(f, u): W['w'].rotation_euler = W['ch'].rotation_euler = (0, 0, .35 + 1.0 * u); look(L((-.06, -.30, .125), (.05, -.255, .150), u), L((-.01, .0, .0), (.02, .015, 0), u), 38, .27, 5.6); sc.view_settings.exposure = -.15
def build_e():                                                             # crystal pulled from molten silicon
    n = N('melt'); rr = n.vm('LENGTH', n.co); w = n.noise(22, 3, .5, None, .6); melt = n.p(Base_Color=rgb(.75, .74, .72), Metallic=1., Roughness=.05, Emission_Color=n.mix(n.rng(rr, .105, .20), rgb(1, .40, .10), rgb(1, .27, .045)), Emission_Strength=n.math('MULTIPLY', n.rng(n.math('ADD', rr, n.math('MULTIPLY', w, .05)), .10, .24, 2.6, 1.3), 1.)); lathe('melt', [(0, 0), (.06, 0), (.103, 0), (.12, 0), (.18, 0), (.236, 0)], melt)
    n = N('ingot'); x, y, z = n.xyz(n.co); hot = n.math('POWER', n.rng(z, 0, .13, 1, 0), 2.2); h = n.math('SINE', n.math('ADD', n.math('MULTIPLY', z, 1500.), n.math('MULTIPLY', n.noise(9, 2), 5.))); ing = n.p(Base_Color=rgb(.46, .47, .50), Metallic=1., Roughness=.20, Normal=n.bump(n.math('MULTIPLY', h, n.noise(30, 3)), .10, .00016), Emission_Color=n.mix(hot, rgb(1, .10, .012), rgb(1, .36, .08)), Emission_Strength=n.math('MULTIPLY', hot, 1.15))
    pr = [(0, .0)] + [(.100 + .006 * math.exp(-z / .004) + .00010 * math.sin(z * 260) + .0007 * math.sin(z * 43), z) for z in np.linspace(.0006, .30, 160)] + [(.100 * math.cos(t) + .006 * math.sin(t), .30 + .10 * math.sin(t)) for t in np.linspace(0, 1.50, 30)] + [(.006, .42), (.005, .9)]; W['i'] = lathe('ingot', pr, ing, 180); W['i'].location.z = -.004
    n = N('ring'); ring = n.p(Base_Color=rgb(0, 0, 0), Emission_Color=rgb(1, .60, .26), Emission_Strength=9.); lathe('men', [(.1062, .0025), (.1085, .0007), (.1125, .0002)], ring)
    n = N('quartz'); q = n.p(Base_Color=rgb(.8, .62, .5), Roughness=.35, Emission_Color=rgb(1, .22, .035), Emission_Strength=n.rng(n.xyz(n.co)[2], -.05, .10, 1.5, .25)); lathe('cruc', [(.236, -.06), (.237, .0), (.238, .085), (.241, .090), (.248, .088), (.249, -.06)], q, 160); gr = plain('graph', (.035, .033, .032), .55, .2); lathe('sus', [(.250, -.06), (.250, .075), (.262, .078), (.275, .075), (.275, -.2)], gr); lathe('shield', [(.62, -.3), (.62, .9)], plain('shell', (.10, .095, .09), .42, .8)); lathe('flr', [(0, -.2), (.62, -.2)], gr)
    n = N('heat'); lathe('heat', [(.33, -.2), (.33, .02), (.345, .025), (.35, -.2)], n.p(Base_Color=rgb(.02, .02, .02), Emission_Color=rgb(1, .25, .04), Emission_Strength=2.4)); area((-.35, -.3, .75), (0, 0, .2), .25, (.75, .85, 1), 3.2); area((.38, .1, .6), (0, 0, .2), .12, (1, .8, .6), 2.0, .4)
def pose_e(f, u): W['i'].rotation_euler = (0, 0, .9 * u); look(L((-.10, -.50, .235), (.06, -.47, .270), u), L((0, 0, .075), (0, 0, .095), u), 31, .40, 4); sc.view_settings.exposure = -.55
def build_f():                                                             # quartz sand, macro (unit = 1 mm here)
    def q(name, col, rough, tr): n = N(name); v = n.noise(1.5, 5, .7); return n.p(Base_Color=n.mix(n.rng(v, .35, .7), rgb(*col), rgb(*[c * .72 for c in col])), Roughness=n.rng(n.noise(9, 3), .3, .7, rough - .06, rough + .12), Transmission_Weight=tr * .45, IOR=1.46, Subsurface_Weight=.85, Subsurface_Radius=(1., .62, .34), Subsurface_Scale=.55, Normal=n.bump(n.noise(16, 5, .7), .45, .03), Coat_Weight=.25, Coat_Roughness=.12)
    K = [q('q1', (1., .86, .66), .14, .92), q('q2', (1., .70, .40), .20, .85), q('q3', (.95, .52, .22), .30, .55), q('q4', (1, .92, .80), .10, .96), q('q5', (.80, .46, .22), .42, .25), q('q6', (1., .78, .52), .26, .7), q('q7', (.30, .16, .09), .4, .05)]
    G_ = grains(21, 1., K, 7); r = random.Random(2); HT = lambda x, y: .55 * math.sin(x * .33 + 1) + .5 * math.sin(y * .28 + x * .12) + .05 * y; placed = {}
    def cell(p): return (int(p[0] // 1.3), int(p[1] // 1.3), int(p[2] // 1.3))
    for lay in range(4):
        for i in range(58):
            for j in range(84):
                s_ = r.uniform(.30, .52) * (1.4 if r.random() < .04 else 1); x = -17 + i * .60 + r.uniform(-.3, .3); y = -8 + j * .60 + r.uniform(-.3, .3); z = HT(x, y) - .62 * lay + r.uniform(-.16, .20); inst('g', G_[r.randrange(21) if r.random() > .02 else 6], Matrix.Translation((x, y, z)) @ Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1))).to_4x4() @ Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((s_, s_, s_, 1)))
    X, Y = np.meshgrid(np.linspace(-20, 20, 60), np.linspace(-10, 40, 60)); grid('under', X, Y, np.vectorize(HT)(X, Y) - 2.4, plain('und', (.40, .22, .10), .9)); sky([(-.05, (.45, .22, .10)), (.02, (1.5, .85, .45)), (.12, (1.1, .80, .60)), (.35, (.42, .44, .55)), (1, (.20, .26, .42))]); sun((.75, -.62, -.42), 1.2, (1, .70, .40), 9.)
def pose_f(f, u): look(L((-3.4, -11.6, 6.0), (1.6, -11.0, 5.7), u), L((-1.2, 2.6, .1), (1.2, 2.8, .1), u), 46, None, .19); cd.clip_start = .1; sc.view_settings.exposure = -.25
def dune(X, Y):                                                              # long windward slopes, sharp but clean crests
    wx = X + 60 * fbm(X, Y, .0045, 40, 2); wy = Y + 75 * fbm(X, Y, .0035, 50, 2); t = (wy + wx * .45) / 170; f = t - np.floor(t); up = f / .74; dn = (1 - f) / .26; k = .05; h = -k * np.logaddexp(-up / k, -dn / k); h = np.clip(h, 0, 1); h = h * h * (1.7 - .7 * h); return 46 * h * np.clip(.75 + 1.1 * fbm(X, Y, .0045, 60, 2), .2, 1.4) + 9 * fbm(X, Y, .008, 70, 2)
def build_g():                                                             # dunes under the stars
    th, d = np.meshgrid(np.radians(np.linspace(-52, 52, 1500)), np.geomspace(3, 3200, 1500)); X, Y = d * np.sin(th), d * np.cos(th) - 12; gx, gy = np.meshgrid(np.linspace(-500, 500, 220), np.linspace(-500, 500, 220)); gz = dune(gx, gy); k = np.unravel_index(gz.argmax(), gz.shape); ox, oy = gx[k], gy[k]; Z = dune(X + ox, Y + oy); W['z'] = float(gz[k]); n = N('dsand'); co = n.co; x, y, z = n.xyz(co); rp = n.math('SINE', n.math('ADD', n.math('MULTIPLY', n.math('ADD', y, n.math('MULTIPLY', x, .28)), 24.), n.math('MULTIPLY', n.noise(.35, 3), 26.))); fine = n.noise(60, 3); m = n.p(Base_Color=n.mix(n.noise(.05, 4), rgb(.40, .235, .125), rgb(.52, .32, .18)), Roughness=.9, Normal=n.bump(rp, .9, .045, n.bump(fine, .3, .01)))
    out = next(q for q in n.t.nodes if q.type == 'OUTPUT_MATERIAL'); em = n('ShaderNodeEmission', {0: rgb(.19, .095, .070), 1: 1.}); ms = n('ShaderNodeMixShader', {0: n.math('SUBTRACT', 1., n.math('EXPONENT', n.math('DIVIDE', n('ShaderNodeCameraData').outputs[1], -1500.))), 1: n.b.outputs[0], 2: em.outputs[0]}); n.set(out.inputs[0], ms.outputs[0])      # dusty air
    grid('dunes', X, Y, Z, m); sky([(-.05, (.32, .15, .07)), (.0, (.26, .115, .060)), (.075, (.070, .045, .060)), (.20, (.010, .014, .032)), (1, (.0025, .0045, .012))], 1., 2.2); sun((.90, -.42, -.150), 1.0, (1, .55, .30), 1.15); sun((.4, .6, -.6), 5, (.5, .65, 1), .05)
def pose_g(f, u): z = W['z'] + 9; look((-5 + 9 * u, -2 + 6 * u, z + 2 * u), (10 + 3 * u, 120, z + 1 + 2 * u), 26, 60, 8); sc.view_settings.exposure = 1.05
def build_h():                                                             # the chip, lying in the sand (metres)
    e = package(); e.location = (0, 0, .0010); e.rotation_euler = (math.radians(13), math.radians(-9), math.radians(24)); R = e.rotation_euler.to_matrix(); a = np.linspace(-.16, .16, 900); b = np.concatenate([np.linspace(-.13, .16, 900), np.geomspace(.1605, 3, 160)]); X, Y = np.meshgrid(a, b); X = X * (1 + np.clip(Y - .16, 0, 9) * 9)
    Hh = lambda X, Y: .0034 * np.sin((Y + .28 * X + .010 * fbm(X, Y, 22, 3, 3)) * 190) * np.clip(.6 + fbm(X, Y, 9, 9, 2), .2, 1.2) + .012 * fbm(X, Y, 7, 20, 3) + .0007 * fbm(X, Y, 300, 31, 3); Z = Hh(X, Y); c, s_ = math.cos(-math.radians(24)), math.sin(-math.radians(24)); xr, yr = X * c - Y * s_, X * s_ + Y * c; d = np.maximum(np.abs(xr), np.abs(yr)) - .0275; pl = .001 + (R @ Vector((0, 0, 1))).x / -(R @ Vector((0, 0, 1))).z * X + (R @ Vector((0, 0, 1))).y / -(R @ Vector((0, 0, 1))).z * Y
    near = np.exp(-(np.clip(d, 0, 1) / .010) ** 2); Z = Z * (1 - near) + near * (np.clip(pl, -.006, .004) + .0012 + .5 * Z); bury = np.clip((yr - .010 - .010 * fbm(X, Y, 60, 77, 3)) / .012, 0, 1); Z = np.where(d < -.0004, np.minimum(Z, pl - .0025) * (1 - bury) + bury * (pl + .0036 + .0022 * fbm(X, Y, 90, 5, 3)), Z)
    grid('sand', X, Y, Z, sandmat('sand', 2.2)); q = lambda n_, c, ro, t: plain(n_, c, ro, 0, Transmission_Weight=t); G_ = grains(8, 1, [q('h1', (.95, .85, .68), .2, .7), q('h2', (.72, .46, .24), .5, .1), q('h3', (.60, .36, .18), .6, 0.), q('h4', (.9, .72, .48), .3, .4)], 3); r = random.Random(8); up = R @ Vector((0, 0, 1))
    for i in range(900): px, py = r.uniform(-.0265, .0265), .026 - abs(r.gauss(0, .013)); s1 = r.uniform(.00016, .00036); on = .00245 if abs(px) < .0128 and abs(py) < .0128 else .0018 if abs(px) < .0182 and abs(py) < .0165 else .0014; p = e.location + R @ Vector((px, py, on + s1 * .6)); inst('s', G_[r.randrange(8)], Matrix.Translation(p) @ Matrix.Rotation(r.uniform(0, 6), 4, (r.random(), r.random(), 1)) @ Matrix.Diagonal((s1, s1, s1, 1)))
    ix = r.sample(range(X.size), 9000); fx, fy, fz = X.ravel(), Y.ravel(), Z.ravel()
    for i in ix:
        if fy[i] < .16: s1 = r.uniform(.00018, .00042); inst('s', G_[r.randrange(8)], Matrix.Translation((fx[i], fy[i], fz[i] + s1 * .4)) @ Matrix.Rotation(r.uniform(0, 6), 4, (r.random(), r.random(), 1)) @ Matrix.Diagonal((s1, s1, s1, 1)))
    sky([(-.05, (.55, .28, .13)), (.02, (1.0, .50, .22)), (.12, (.60, .38, .30)), (.35, (.30, .36, .55)), (1, (.16, .24, .48))]); sun((.62, -1, -.36), .9, (1, .64, .34), 5.5)
def pose_h(f, u): v = sm(u) * .6 + u * .4; look(L((-.040, -.080, .046), (-.075, -.150, .092), v), L((0, .0, .002), (0, .012, .004), v), 42, None, 5.6); sc.view_settings.exposure = -.35
W = {}

def setup(w, spp):
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x = w; r.resolution_y = w * 9 // 16; r.fps = 24; r.use_persistent_data = True; c = sc.cycles; c.samples = spp; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.sample_clamp_indirect = 5; c.caustics_reflective = c.caustics_refractive = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'
if __name__ == '__main__':
    shot, fr, out = sys.argv[sys.argv.index('--') + 1:][:3]; setup(int(os.environ.get('RW', 640)), int(os.environ.get('SPP', 24))); n = SHOTS[shot]
    a = [int(x) for x in fr.split(':')]; fs = range(a[0], min(a[1], n), a[2] if len(a) > 2 else 1) if len(a) > 1 else a; globals()['build_' + shot]()
    for i in fs:
        p = os.path.join(out, f'{shot}_{i:04d}.png')
        if os.path.exists(p): continue
        globals()['pose_' + shot](i, i / (n - 1)); sc.render.filepath = p + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.png', p)

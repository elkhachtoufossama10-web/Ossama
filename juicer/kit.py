# The portable juicer (measured from the supplier photos: 255 mm tall, 78 mm wide), fruit, glass and studio. Metres; front of the bottle faces -Y.
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../origin')
from film import *; from film import W
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = HERE + '/tex'; mm = .001; pi = math.pi
WHITE, GREEN, PURPLE = (.80, .79, .77), (.150, .165, .125), (.115, .100, .185); GREY = (.27, .285, .29)
def verts(name, P, F, mat, par=None, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], F); me.update(); smooth and me.shade_smooth()
    for m in (mat if isinstance(mat, list) else [mat]): me.materials.append(m)
    if uv is not None: l = me.uv_layers.new(); ix = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', ix); l.data.foreach_set('uv', np.asarray(uv, np.float32)[ix].ravel())
    return link(bpy.data.objects.new(name, me), par)
def rings(R, closed=True, cap=False):                                         # quads between successive loops of equal length
    n = len(R[0]); F = []
    for k in range(len(R) - 1):
        for i in range(n if closed else n - 1): j = (i + 1) % n; F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    if cap: F.append(tuple(range(n))[::-1])
    return np.concatenate(R), F
def recalc(o): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return o
def mod(o, kind, **k):
    m = o.modifiers.new(kind, kind); [setattr(m, a, b) for a, b in k.items()]; return o
def shellmat(name, col): n = N(name); return n.p(Base_Color=rgb(*col), Roughness=n.rng(n.noise(60, 3), .3, .7, .26, .32), Subsurface_Weight=.12, Subsurface_Radius=(1, .9, .8), Subsurface_Scale=.0015, Coat_Weight=.25, Coat_Roughness=.12, Normal=n.bump(n.noise(900, 2), .04, .0002))
def chrome(): return plain('chrome', (.80, .80, .81), .09, 1)
def clear(name, tint=(.97, .985, .98), film=None, lvl=None):                   # thin clear wall: reflection by Fresnel over plain transparency; film = colour of the juice left on it
    n = N(name); t = n.t; out = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL'); g = n('ShaderNodeBsdfGlossy', {'Roughness': .035}); tr = n('ShaderNodeBsdfTransparent', {0: rgb(*tint)}); body = tr.outputs[0]
    if film:
        x, y, z = n.xyz(n.co); a = n.noise(55, 6, .68, n('ShaderNodeCombineXYZ', {0: x, 1: y, 2: n.math('MULTIPLY', z, .35)}).outputs[0]); k = n.math('MULTIPLY', n.rng(a, .42, .66), .62); fd = n('ShaderNodeMapRange', {'Value': z, 'From Min': lvl, 'From Max': lvl + .055, 'To Min': 1.25, 'To Max': .12}); W['film'] = fd; d = n('ShaderNodeBsdfTranslucent', {0: rgb(*film)}); d2 = n('ShaderNodeBsdfDiffuse', {0: rgb(*film)}); dd = n('ShaderNodeMixShader', {0: .5, 1: d.outputs[0], 2: d2.outputs[0]}); m2 = n('ShaderNodeMixShader', {0: n.math('MULTIPLY', k, fd.outputs[0], True), 1: tr.outputs[0], 2: dd.outputs[0]}); body = m2.outputs[0]
    f = n('ShaderNodeFresnel', {'IOR': n.rng(n('ShaderNodeNewGeometry').outputs['Backfacing'], 0, 1, 1.50, 1 / 1.50)}); m = n('ShaderNodeMixShader', {0: n.math('MULTIPLY', f.outputs[0], 1.5, True), 1: body, 2: g.outputs[0]}); t.links.new(m.outputs[0], out.inputs[0]); return n.m
def Rb(z): return (38.5 - 1.7 * np.clip((z - 74) / 147, 0, 1)) * mm              # body radius, z in mm
def bottle(col=WHITE, digits='P2', lid=True, body=True, film=None, lvl=.15, loc=(0, 0, 0), rz=0, op=0., strap=0., loose=False, tag=''):
    r = link(bpy.data.objects.new('bottle' + tag, None)); r.location = loc; r.rotation_euler = (0, 0, rz); up = link(bpy.data.objects.new('up' + tag, None), r); sh = shellmat('shell' + tag, col); ch = chrome(); dark = plain('gap', (.02, .02, .02), .7); gc = GREY if col is WHITE else tuple(c * .62 for c in col); gr = shellmat('grey' + tag, gc)
    # ---- motor base
    lathe('foot', [(0, .0008), (.0365, .0008), (.0385, .0012), (.0390, .0020), (.0390, .0126), (.0387, .0131), (.034, .0131)], ch, 192, r); lathe('base', [(.034, .0131), (.0383, .0131), (.0386, .0135), (.0385, .0674), (.0382, .0678), (.0350, .0678)] + ([(.0346, .0670), (.0342, .060), (0, .060)] if loose else []), sh, 192, r); loose or lathe('gap', [(.0372, .0673), (.0372, .0750)], dark, 128, r)
    for i in range(4): a = pi / 4 + i * pi / 2; o = lathe('pad', [(0, -.0008), (.004, -.0008), (.0045, 0), (.0045, .001)], gr, 32, r); o.location = (.027 * math.cos(a), .027 * math.sin(a), 0)
    if not loose: lathe('band', [(.0360, .0681), (.0386, .0681), (.0389, .0684), (.0389, .0738), (.0386, .0741), (.0360, .0741)], ch, 192, up)
    # ---- control panel, wrapped on the cylinder
    def rr(hw, hh, rad, m=24):                                                 # rounded rectangle, sides a little bowed
        P = []
        for cx, cy, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
            for i in range(m): a = (a0 + i / m) * pi / 2; P.append((cx * (hw - rad) + rad * math.cos(a), cy * (hh - rad) + rad * math.sin(a)))
            nx, ny = [(-1, 1), (-1, -1), (1, -1), (1, 1)][a0]; q0 = (cx * (hw - rad) + rad * math.cos((a0 + 1) * pi / 2), cy * (hh - rad) + rad * math.sin((a0 + 1) * pi / 2)); q1 = (nx * (hw - rad) + rad * math.cos((a0 + 1) * pi / 2), ny * (hh - rad) + rad * math.sin((a0 + 1) * pi / 2)); P += [L(q0, q1, i / m) for i in range(m)]
        return np.array(P) * mm
    zc = .0405; wrap = lambda P, h: np.stack([(.0385 + h) * np.sin(P[:, 0] / .0385), -(.0385 + h) * np.cos(P[:, 0] / .0385), P[:, 1] + zc], -1); O = rr(17.4, 19.4, 7.2); G = [O * k for k in np.linspace(.02, 1, 14)]; P, F = rings([wrap(q, .0011) for q in G]); UV = np.concatenate(G) / np.array([.035, .039]) + .5
    n = N('panel' + tag); im = n.img(f'{TEX}/p_{digits.replace(" ", "_")}.png', n('ShaderNodeTexCoord').outputs['UV']); recalc_free = verts('panel', P, F, n.p(Base_Color=rgb(.004, .004, .005), Roughness=.07, Coat_Weight=1., Coat_Roughness=.02, Emission_Color=im.outputs[0], Emission_Strength=3.0), r, UV); r['im'] = im.name; W['im' + tag] = im
    P, F = rings([wrap(rr(17.4 + a, 19.4 + a, 7.2 + a), h) for a, h in ((-.15, .0009), (0, .0014), (.25, .0017), (.7, .0018), (1.1, .0016), (1.35, .0011), (1.4, -.0005))]); recalc(verts('frame', P, F, ch, r))
    if loose: blades(r, .060)
    if not body: return r, up
    # ---- body shell with the capsule window front and back
    zm, hh, hw = 142., 56.5, 27.4; n_ = 240; t = np.arange(n_) / n_; per = 2 * pi * hw + 4 * (hh - hw); s = t * per; S_ = []
    for q in s:                                                                # start at the right side middle, anticlockwise
        a = hh - hw
        if q < a: S_.append((hw, q))
        elif q < a + pi * hw: b = (q - a) / hw; S_.append((hw * math.cos(b), a + hw * math.sin(b)))
        elif q < 3 * a + pi * hw: S_.append((-hw, a - (q - a - pi * hw)))
        elif q < 3 * a + 2 * pi * hw: b = (q - 3 * a - pi * hw) / hw; S_.append((-hw * math.cos(b), -a - hw * math.sin(b)))
        else: S_.append((hw, -a + q - 3 * a - 2 * pi * hw))
    S_ = np.array(S_); th = np.arcsin(S_[:, 0] / 38.); A = np.stack([th, S_[:, 1]], -1); z0, z1 = 74.4 - zm, 220.8 - zm; B = []
    for a, z in A:
        dx, dz = a / (pi / 2), z / (z1 if z > 0 else -z0); k = max(abs(dx), abs(dz)); B.append((a / k, z / k))
    B = np.array(B)
    for cx, cz in ((pi / 2, z1), (-pi / 2, z1), (-pi / 2, z0), (pi / 2, z0)): i = np.argmin((B[:, 0] - cx) ** 2 * 900 + (B[:, 1] - cz) ** 2); B[i] = (cx, cz)
    d = np.roll(A, -1, 0) - np.roll(A, 1, 0); nn = np.stack([d[:, 1] / 38, -d[:, 0] * 38], -1); q = np.stack([d[:, 1], -d[:, 0] * 38], -1); q /= np.linalg.norm(q, axis=1)[:, None]; off = lambda k: A + np.stack([q[:, 0] / 38, q[:, 1]], -1) * k
    def cyl(Q, dep, fl=1): z = Q[:, 1] + zm; R_ = Rb(z) - dep; return np.stack([R_ * np.sin(Q[:, 0]) * fl, -R_ * np.cos(Q[:, 0]) * fl, z * mm], -1)
    lip = [(0, 2.6), (0, 1.3), (.12, .75), (.4, .36), (.8, .13), (1.3, .02), (1.9, 0)]; base = off(1.9)
    allR = lambda fl: [cyl(off(k), h * mm, fl) for k, h in lip] + [cyl(base * (1 - u) + B * u, 0, fl) for u in np.linspace(0, 1, 9)[1:]]
    P1, F1 = rings(allR(1)); P2, F2 = rings(allR(-1)); recalc(verts('body', np.concatenate([P1, P2]), F1 + [tuple(i + len(P1) for i in f) for f in F2], sh, up)); lathe('rimb', [(.036, .0744), (Rb(74.4), .0744)], sh, 192, up); lathe('rimt', [(Rb(220.8), .2208), (.0355, .2212)], sh, 192, up)
    ln = plain('liner', tuple(.55 * c + .28 for c in col), .5, Emission_Color=rgb(1, .97, .92), Emission_Strength=.42); lathe('inner', [(.0361, .0752), (.0357, .0850)], ln, 160, up); lathe('inner', [(.0357, .199), (.0354, .2205)], ln, 160, up)
    for sx in (0, pi): P, F = rings([np.array([(.0358 * math.sin(a + sx), -.0358 * math.cos(a + sx), z) for a in np.linspace(.86, pi - .86, 40)]) for z in np.linspace(.085, .199, 12)], False); verts('inner', P, F, ln, up)
    cup = lathe('cup', [(.0352, .0755), (.0350, .2235)], clear('cup' + tag, film=film, lvl=lvl), 192, up); cup.visible_shadow = True; W['cup' + tag] = cup
    if not lid:
        lathe('neck', [(.0350, .2212), (.0347, .2300), (.0343, .2306), (.0336, .2300), (.0336, .2212)], clear('neck' + tag), 160, up)
        for k in (.2235, .2262): lathe('thr', [(.0350, k - .0006), (.0356, k), (.0350, k + .0006)], clear('thr' + tag), 160, up)
        return r, up
    lidparts(up, sh, gr, op, strap); return r, up
def ztop(x): return 250.6 - 4.4 * (x / 38) - 1.1 * (x / 38) ** 2                 # sloping top, mm
def lidparts(par, sh, gr, op=0., strap=0.):
    n = 256; a = np.arange(n) * math.tau / n; c, s = np.cos(a), np.sin(a); Rl = 36.9; bul = 4.4 * np.clip(c, 0, 1) ** 3 + 1.6 * np.clip(-c, 0, 1) ** 4; R = []
    e = lambda t: np.interp(t, [0, .35, .5, .65, .8, 1], [0, .04, .22, .62, .93, 1]); zt = ztop((Rl + bul) * c)
    def ring(r_, z_): return np.stack([r_ * c * mm, r_ * s * mm, np.broadcast_to(z_, (n,)) * mm], -1)
    R += [ring(35.5, 221.6), ring(Rl - .35, 221.6), ring(Rl, 222.0)] + [ring(Rl + bul * e(t), 222.2 + (zt - 1.8 - 222.2) * t) for t in np.linspace(.03, 1, 16)] + [ring(Rl + bul - 1.8 * (1 - math.cos(b)), zt - 1.8 + 1.8 * math.sin(b)) for b in np.linspace(.25, pi / 2, 6)]
    for k in np.linspace(.94, .02, 12): r_ = (Rl + bul - 1.8) * k; R.append(ring(r_, ztop(r_ * c)))
    P, F = rings(R); lid = verts('lid', P, F, sh, par); recalc(lid); W['lid'] = lid
    lathe('seam', [(.0362, .2206), (.0362, .2220)], plain('seam', (.05, .05, .05), .8), 128, par)
    # flip cap: a strip lying on the top that folds down over the spout; hinged at x = 13 mm
    hg = link(bpy.data.objects.new('hinge', None), par); hg.location = (.013, 0, ztop(13) * mm); hg.rotation_euler = (0, op, 0); w = np.linspace(-1, 1, 25); rows = []
    for t in np.linspace(0, 1, 16): hwid = 14.6 - 1.0 * t; y = w * hwid; xe = -np.sqrt((Rl + 1.6 - 1.4) ** 2 - y ** 2); x = 13 + (xe - 13) * t; rows.append(np.stack([x, y, ztop(x) + 1.1], -1))
    for b in np.linspace(.3, pi / 2, 5): y = w * 13.6; xe = -np.sqrt((Rl + .2) ** 2 - y ** 2); rows.append(np.stack([xe - 2.6 * math.sin(b), y, ztop(xe) + 1.1 - 2.6 * (1 - math.cos(b))], -1))
    for t in np.linspace(.12, 1, 9): y = w * (13.6 - 4.2 * t ** 2); xe = -np.sqrt((Rl + .2) ** 2 - y ** 2); rows.append(np.stack([xe - 2.6 + 1.5 * t ** 2, y, ztop(xe) - 1.5 - 14 * t], -1))
    P, F = rings(rows, False); P = P - np.array([13, 0, ztop(13)]); f = verts('flap', P * mm, F, gr, hg); mod(f, 'SOLIDIFY', thickness=.0016, offset=0); mod(f, 'BEVEL', width=.0006, segments=3); W['hinge'] = hg
    box('mount', (.0165, -.0125, ztop(24) * mm - .0040), (.0305, .0125, ztop(24) * mm + .0006), gr, .0012, par).rotation_euler = (0, 0, 0)
    # silicone strap: a flat band in a long loop
    C = [(36.5, 236), (40.5, 236.5), (45, 232), (48.5, 222), (51.5, 205), (53.6, 185), (54.4, 172), (53.6, 166.8), (50.6, 165), (47.6, 166.8), (47.0, 172), (46.2, 188), (44.6, 206), (42.6, 220), (40.0, 229), (36.5, 231.5)]; C = np.array(C, float); C[:, 0] += strap * np.clip((236 - C[:, 1]) / 70, 0, 1); u = np.linspace(0, len(C) - 1, 150); from_ = lambda k: np.convolve(np.pad(np.interp(u, range(len(C)), C[:, k]), 6, 'edge'), np.ones(13) / 13, 'valid'); X, Z = from_(0), from_(1); T = np.stack([np.gradient(X), np.gradient(Z)], -1); T /= np.linalg.norm(T, axis=1)[:, None]; Nn = np.stack([-T[:, 1], T[:, 0]], -1); prof = [(-1.6, -3.8), (-1.15, -4.6), (0, -5), (1.15, -4.6), (1.6, -3.8), (1.6, 3.8), (1.15, 4.6), (0, 5), (-1.15, 4.6), (-1.6, 3.8)]
    P, F = rings([np.stack([np.array([X[i] + Nn[i, 0] * p, q, Z[i] + Nn[i, 1] * p]) for p, q in prof]) for i in range(len(X))]); recalc(verts('strap', P * mm, F, gr, par))
def blades(par, z):                                                            # hub and the crossed steel blades
    hub = shellmat('hub', (.30, .31, .32)); lathe('dish', [(.0342, z + .001), (.030, z + .0004), (.0285, z + .0012), (.024, z + .002), (.0235, z + .009), (.0225, z + .0105), (.0150, z + .0112), (.0145, z + .018), (.0138, z + .0192), (.0068, z + .0196), (.0066, z + .0235), (0, z + .0238)], hub, 160, par); h = link(bpy.data.objects.new('spin', None), par); h.location = (0, 0, z + .0245); W['spin'] = h; st = N('steel'); x, y, _ = st.xyz(st.co); st = st.p(Base_Color=rgb(.62, .62, .63), Metallic=1, Roughness=st.rng(st.noise(1200, 2, .5, st('ShaderNodeCombineXYZ', {0: st.math('MULTIPLY', x, .06), 1: y}).outputs[0]), .3, .7, .16, .30)); lathe('nut', [(0, .0046), (.0026, .0046), (.0032, .004), (.0032, -.002)], st, 48, h)
    for k, (a, ln, up, bend, sk) in enumerate(((0, 24, 8, 34, 9), (180, 24, 8, 34, 9), (90, 21, -4, -20, 6), (270, 21, -4, -20, 6), (45, 15, 4, 58, 3), (225, 15, 4, 58, 3), (135, 14, 2, -44, 3), (315, 14, 2, -44, 3))):
        rows = []
        for t in np.linspace(0, 1, 18):
            r_ = 2 + (ln - 2) * t; wd_ = 4.6 * (1 - t ** 2.6) + .15; cy = sk * t ** 2; b = math.radians(bend) * sm((t - .18) / .25); xx = r_ if t < .2 else 2 + (ln - 2) * .2 + (ln - 2) * (t - .2) * math.cos(b); zz = 0 if t < .2 else (ln - 2) * (t - .2) * math.sin(b); rows.append(np.array([(xx, cy - wd_ * .5, zz), (xx, cy + wd_ * .15, zz + .0), (xx, cy + wd_ * .5, zz + .10 * wd_)]))
        P, F = rings(rows, False); o = verts('blade', P * mm, F, st, h); o.rotation_euler = (0, 0, math.radians(a)); o.location.z = (k // 2) * .00075; mod(o, 'SOLIDIFY', thickness=.0007, offset=0); mod(o, 'BEVEL', width=.00015, segments=2)
# ---------------------------------------------------------------- fruit (meshes; use inst() to place)
FR = {}
def mesh_of(o): me = o.data; bpy.data.objects.remove(o); return me
def join(parts):                                                               # [(P, F, material index)] to one mesh's data
    V, F, M = [], [], []; b = 0
    for P, f, m in parts: V.append(np.asarray(P)); F += [tuple(i + b for i in q) for q in f]; M += [m] * len(f); b += len(P)
    return np.concatenate(V), F, M
def berrymats():
    n = N('straw'); x, y, z = n.xyz(n.co); sh = n.rng(z, .010, .0165); v = n.noise(220, 4, .6); red = n.mix(n.rng(v, .3, .7), rgb(.52, .010, .008), rgb(.72, .030, .014)); m0 = n.p(Base_Color=n.mix(n.math('MULTIPLY', sh, .75), red, rgb(.80, .42, .22)), Roughness=n.rng(v, .3, .7, .20, .34), Subsurface_Weight=.35, Subsurface_Radius=(1, .22, .12), Subsurface_Scale=.003, Coat_Weight=.55, Coat_Roughness=.12, Normal=n.bump(n.noise(900, 3), .15, .0002)); seed = plain('seed', (.62, .36, .08), .42); n = N('calyx'); leaf = n.p(Base_Color=n.mix(n.noise(300), rgb(.035, .13, .012), rgb(.12, .30, .035)), Roughness=.5, Subsurface_Weight=.2, Subsurface_Scale=.001, Normal=n.bump(n.noise(700), .4, .0003))
    n = N('scut'); x, y, z = n.xyz(n.co); q = n('ShaderNodeCombineXYZ', {0: n.math('MULTIPLY', x, 1.15), 1: 0., 2: n.math('MULTIPLY', n.math('ADD', z, .001), .80)}).outputs[0]; r_ = n.math('ADD', n.vm('LENGTH', q), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(260, 4), .5), .0035)); ang = n.math('ARCTAN2', x, z); ray = n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', ang, 34)), .10); c = n.mix(n.rng(r_, .0015, .0085), rgb(.86, .55, .42), rgb(.80, .16, .075)); c = n.mix(n.rng(r_, .0085, .0125), c, rgb(.62, .02, .012)); c = n.mix(n.math('MULTIPLY', n.math('MULTIPLY', n.rng(ray, -.02, .10), n.rng(r_, .002, .006)), .45), c, rgb(.85, .42, .28)); cut = n.p(Base_Color=c, Roughness=.16, Subsurface_Weight=.5, Subsurface_Radius=(1, .35, .2), Subsurface_Scale=.004, Coat_Weight=.6, Normal=n.bump(n.noise(500, 4), .25, .0004)); return [m0, seed, leaf, cut]
def strawberry(seed=1, half=False, top=True):
    key = ('s', seed, half, top)
    if key in FR: return FR[key]
    FR.get('sm') or FR.update(sm=berrymats()); r = random.Random(seed); nu, nv = 144, 110; H = r.uniform(17, 20); Rr = r.uniform(12.5, 14.5); ph = r.uniform(0, 99); prof = lambda t: Rr * (np.sin(np.clip(t, 0, 1) ** .72 * pi) ** .80) * (.70 + .42 * t)   # t: 0 tip, 1 crown
    t = (1 - np.cos(np.linspace(0, pi, nv))) / 2; a = np.arange(nu) * math.tau / nu; T, A = np.meshgrid(t, a, indexing='ij'); lob = 1 + .05 * np.sin(2 * A + ph) + .035 * np.sin(3 * A + 2 * ph); Rd = prof(T) * lob; Z = (T - .55) * 2 * H - 2.2 * np.exp(-((1 - T) / .05) ** 2); X, Y = Rd * np.cos(A), Rd * np.sin(A)
    ns = 190; k = np.arange(ns) + .5; ts = np.clip(.035 + .90 * (k / ns) ** .92, 0, .95); as_ = k * 2.39996 + ph; rs = prof(ts) * (1 + .05 * np.sin(2 * as_ + ph) + .035 * np.sin(3 * as_ + 2 * ph)); S_ = np.stack([rs * np.cos(as_), rs * np.sin(as_), (ts - .55) * 2 * H], -1); P = np.stack([X, Y, Z], -1).reshape(-1, 3); nr_ = P / np.stack([np.full(len(P), Rr), np.full(len(P), Rr), np.full(len(P), H * 1.3)], -1) ** 1; nr_ /= np.linalg.norm(nr_, axis=1)[:, None] + 1e-9
    dd = np.full(len(P), 9.); 
    for q in S_: dd = np.minimum(dd, ((P - q) ** 2).sum(-1) ** .5)
    P = P - nr_ * (.75 * np.exp(-(dd / .85) ** 2))[:, None] + nr_ * (.22 * np.exp(-((dd - 1.9) / .8) ** 2))[:, None]; F = rings([P.reshape(nv, nu, 3)[i] for i in range(nv)])[1]; parts = [(P, F, 0)]
    ic = bmesh.new(); bmesh.ops.create_icosphere(ic, subdivisions=2, radius=1); IP = np.array([v.co[:] for v in ic.verts]); IF = [tuple(v.index for v in f.verts) for f in ic.faces]; ic.free()
    for q in S_:
        nn = q / np.array([Rr, Rr, H * 1.3]); nn /= np.linalg.norm(nn); up = np.array([0, 0, 1.]) - nn * nn[2]; up /= np.linalg.norm(up) + 1e-9; sd = np.cross(up, nn)
        if half and q[1] > -.6: continue
        parts.append((q - nn * .42 + IP[:, :1] * sd * .42 + IP[:, 1:2] * up * .78 + IP[:, 2:] * nn * .34, IF, 1))
    if half:
        P0 = parts[0][0]; ff = P0[:, 1] > 0; P0[ff, 1] = 0; P0[ff] += 0; mats = [3 if all(ff[i] for i in f) else 0 for f in F]; 
    if top:
        zt = (1 - .55) * 2 * H - 1.6
        for i in range(11):
            b = i * math.tau / 11 + r.uniform(-.2, .2); ln = r.uniform(9, 13); cu = r.uniform(.2, 1.3); rows = []
            if half and math.sin(b) > .1: continue
            for u in np.linspace(0, 1, 9): wd_ = 2.5 * math.sin(pi * min(1, u * .86 + .12)) ** .8; rr_ = 1 + ln * u; zz = zt + 1.4 + cu * 3 * u - 5.5 * u * u + (cu * 4 * u ** 3); c, s = math.cos(b), math.sin(b); rows.append(np.array([(rr_ * c - q * wd_ * s, rr_ * s + q * wd_ * c, zz + .7 * abs(q)) for q in (-1, -.5, 0, .5, 1)]))
            p, f = rings(rows, False); parts.append((p, f, 2))
        a8 = np.arange(8) * math.tau / 8; p, f = rings([np.stack([(1.1 + .1 * k) * np.cos(a8) + .5 * k * k * .3, (1.1 + .1 * k) * np.sin(a8), np.full(8, zt + 1 + k * 2.2)], -1) for k in range(4)], True, False); f.append(tuple(range(24, 32))); parts.append((p, f, 2))
    P, F2, M = join(parts); me = bpy.data.meshes.new('strawberry'); me.from_pydata([tuple(p) for p in P * mm], [], F2)
    if half: M[:len(mats)] = mats
    for m in FR['sm']: me.materials.append(m)
    me.polygons.foreach_set('material_index', M); me.update(); me.shade_smooth()
    if half: me.polygons.foreach_set('use_smooth', [m != 3 for m in M])
    FR[key] = me; return me
def mango(seed=1):                                                             # a hand-cut cube of ripe mango
    if ('m', seed) in FR: return FR['m', seed]
    if 'mm' not in FR: n = N('mango'); v = n.noise(160, 5, .6); n2 = n.noise(420, 4, .6, n('ShaderNodeMapping', {'Vector': n.co, 'Scale': (1, 1, .15)}).outputs[0]); FR['mm'] = n.p(Base_Color=n.mix(n.rng(v, .3, .7), rgb(.86, .30, .012), rgb(.95, .46, .030)), Roughness=n.rng(v, .3, .7, .14, .30), Subsurface_Weight=.6, Subsurface_Radius=(1, .45, .10), Subsurface_Scale=.004, Coat_Weight=.7, Coat_Roughness=.08, Normal=n.bump(n2, .5, .0005))
    r = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=23, use_grid_fill=True); S_ = Vector((r.uniform(7.5, 10), r.uniform(7, 9.5), r.uniform(6.5, 9))); o = Vector((seed * 7.3, 1, 2)); sk = [r.uniform(-.12, .12) for _ in range(4)]
    for v in bm.verts:
        p = v.co; q = Vector([math.copysign(min(abs(c), 1), c) for c in p]); g = (abs(q.x) ** 9 + abs(q.y) ** 9 + abs(q.z) ** 9) ** (1 / 9); q = q / g; q = Vector((q.x + sk[0] * q.z + sk[1] * q.y, q.y + sk[2] * q.z, q.z + sk[3] * q.x)); q *= 1 + .045 * mn.noise(q * 1.6 + o) + .016 * mn.noise(q * 5 + o); v.co = Vector((q.x * S_.x, q.y * S_.y, q.z * S_.z)) * mm
    me = bpy.data.meshes.new('mango'); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(FR['mm']); FR['m', seed] = me; return me
def blueberry(seed=1):
    if ('b', seed) in FR: return FR['b', seed]
    if 'bm' not in FR: n = N('blue'); v = n.noise(130, 6, .65); FR['bm'] = n.p(Base_Color=n.mix(n.rng(v, .35, .68), rgb(.010, .012, .035), rgb(.085, .110, .220)), Roughness=n.rng(v, .35, .68, .28, .62), Coat_Weight=.15, Normal=n.bump(n.noise(800), .15, .0002))
    r = random.Random(seed); R_ = r.uniform(6.6, 8.2); n_, m_ = 72, 56; P = []
    for i in range(m_):
        ph = pi * i / (m_ - 1)
        for j in range(n_):
            a = j * math.tau / n_; q = R_ * math.sin(ph); z = -R_ * .90 * math.cos(ph); k = q / R_
            if z > 0: st = .5 + .5 * math.cos(5 * a + seed); z += 1.0 * math.exp(-((k - .34 - .05 * st) / .07) ** 2) * (.45 + .55 * st) - 1.5 * math.exp(-(k / .26) ** 4)
            P.append((q * math.cos(a), q * math.sin(a), z))
    P = np.array(P); F = rings([P[i * n_:(i + 1) * n_] for i in range(m_)])[1]; FR['b', seed] = mesh_of(recalc(verts('blueberry', P * mm, F, FR['bm']))); return FR['b', seed]
def orange(R_=.034):
    if ('o', R_) in FR: return FR['o', R_]
    n = N('orange'); po = n('ShaderNodeTexVoronoi', {'Vector': n.co, 'Scale': 520.}).outputs[0]; v = n.noise(30, 4); m = n.p(Base_Color=n.mix(n.rng(v, .3, .7), rgb(.86, .20, .008), rgb(.92, .29, .015)), Roughness=.36, Subsurface_Weight=.15, Subsurface_Radius=(1, .4, .1), Subsurface_Scale=.004, Coat_Weight=.3, Coat_Roughness=.2, Normal=n.bump(n.rng(po, 0, .45), .55, .0006, n.bump(n.noise(60), .2, .001))); st = plain('ostem', (.10, .16, .03), .7); a = np.linspace(0, pi, 90); pr = [(R_ * math.sin(x), R_ * .95 * -math.cos(x) - .0022 * math.exp(-((pi - x) / .16) ** 2)) for x in a]; me = mesh_of(lathe('orange', pr, m, 128)); FR['o', R_] = me; return me
def leaf(mat, ln=.05, wd_=.026, curl=.25):
    rows = [[(wd_ / 2 * w * math.sin(pi * min(1, t * .93 + .04)) ** .75, ln * t, -curl * ln * t * t + .10 * wd_ * abs(w) + .0008 * math.sin(t * 34 + abs(w) * 5)) for w in np.linspace(-1, 1, 13)] for t in np.linspace(0, 1, 28)]; P, F = rings([np.array(r_) for r_ in rows], False); return verts('leaf', P, F, mat)
# ---------------------------------------------------------------- set
def studio(wall=(.115, .42, .45), table=(.86, .62, .26), key=4.2, fill=.42, sd=(-.62, .72, -.80), wy=.42):
    n = N('wall'); m = n.p(Base_Color=n.mix(n.noise(5, 5), rgb(*[c * .93 for c in wall]), rgb(*[c * 1.05 for c in wall])), Roughness=.85, Normal=n.bump(n.noise(240, 4), .12, .001)); box('wall', (-3, wy, -.5), (3, wy + .02, 3), m); n = N('table'); box('table', (-3, -2, -.03), (3, wy + .01, 0), n.p(Base_Color=n.mix(n.noise(6, 4), rgb(*[c * .96 for c in table]), rgb(*table)), Roughness=.62, Normal=n.bump(n.noise(420, 3), .08, .0006)))
    sun(sd, 1.6, (1, .93, .82), key); bg.inputs[0].default_value = rgb(.80, .93, 1); bg.inputs[1].default_value = fill; area((-.75, -.75, .75), (0, 0, .12), .55, (1, .98, .95), 7, .9)
def cards(x=.55, y=-.25, h=.7):                                                # black and white boards that only reflections see: they draw the bright and dark bands in the chrome
    for sx, c, w_, yy in ((-1, 0, .22, y), (1, 0, .30, y - .15), (.45, 0, .10, -1.1), (-.32, 0, .07, -1.15)): o = box('card', (sx * x - w_ / 2, yy - .005, 0), (sx * x + w_ / 2, yy + .005, h), plain('blackcard', (.004,) * 3, 1)); o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    a = area((.36, -.95, .22), (0, 0, .15), .05, (1, 1, 1), 1.6, .6)
def tray(w=.30, d=.20, loc=(0, 0, 0), rz=0):
    n = N('marble'); w1 = n.noise(9, 9, .62, None, 1.6); vein = n.rng(n.math('ABSOLUTE', n.math('SUBTRACT', w1, .5)), 0, .055, 1, 0); c = n.mix(n.noise(5, 5), rgb(.70, .71, .71), rgb(.83, .83, .82)); mb = n.p(Base_Color=n.mix(n.math('MULTIPLY', vein, .55), c, rgb(.42, .44, .46)), Roughness=.13, Coat_Weight=.5); gold = plain('gold', (.86, .57, .22), .18, 1); e = link(bpy.data.objects.new('tray', None)); e.location = loc; e.rotation_euler = (0, 0, rz)
    def slab(name, z0, z1, g, m): 
        hw, hd, rad = w / 2 + g, d / 2 + g, .018; P = [(sx * (hw - rad) + rad * math.cos(a), sy * (hd - rad) + rad * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)) for a in np.linspace(a0, a0 + pi / 2, 14)]; bm = bmesh.new(); lo = [bm.verts.new((*p, z0)) for p in P]; hi = [bm.verts.new((*p, z1)) for p in P]; k = len(P); bm.faces.new(hi); bm.faces.new(lo[::-1]); [bm.faces.new((lo[i], lo[(i + 1) % k], hi[(i + 1) % k], hi[i])) for i in range(k)]; return obj(name, bm, m, False, e, .0008)
    slab('gold', .0006, .0078, .0008, gold); slab('stone', .001, .0088, -.0006, mb); return e
def juicemat(name, c1, c2=None, sss=.55):
    n = N(name); c2 = c2 or tuple(x * .82 for x in c1); v = n.noise(260, 5, .7); return n.p(Base_Color=n.mix(n.rng(v, .4, .7), rgb(*c1), rgb(*c2)), Roughness=.17, Subsurface_Weight=sss, Subsurface_Radius=(1, .45, .22), Subsurface_Scale=.006, Coat_Weight=.5, Coat_Roughness=.06, Normal=n.bump(n.noise(320, 4), .07, .0006))
def tumbler(loc, H=.105, R0=.037, R1=.031, level=.0, jm=None, name='gl'):        # wide-bottomed glass with a gold lip
    e = link(bpy.data.objects.new(name, None)); e.location = loc; g = clear(name, (.955, .975, .97)); prof = [(0, .0010), (R0 - .008, .0010), (R0 - .002, .004), (R0, .012), (R1 + (R0 - R1) * .45, .06), (R1, H), (R1 - .0008, H + .0006), (R1 - .0018, H)]; lathe('go', prof, g, 160, e); lathe('gi', [(0, .0075), (R0 - .010, .0075), (R0 - .0035, .0115), (R0 - .0024, .017), (R1 + (R0 - R1) * .45 - .0018, .06), (R1 - .0018, H)], g, 160, e); lathe('lip', [(R1 + .0001, H - .0010), (R1 - .0004, H + .0008), (R1 - .0019, H - .0002)], plain('lipg', (.86, .57, .22), .2, 1), 160, e); return e
def gr(z, H=.105, R0=.037, R1=.031): return np.interp(z, [.0075, .0115, .017, .06, H], [R0 - .010, R0 - .0035, R0 - .0024, R1 + (R0 - R1) * .45 - .0018, R1 - .0018]) - .0002
def scatter(kinds, seed=2):                                                    # [(kind, x, y, scale)] resting on the table
    r = random.Random(seed)
    for k, x, y, s in kinds:
        z0 = 0.; M = Matrix.Rotation(r.uniform(0, 6.28), 4, 'Z')
        if k == 'straw': me = strawberry(r.randrange(3)); M = M @ Matrix.Rotation(pi / 2 + .12, 4, 'X'); 
        elif k == 'half': me = strawberry(r.randrange(2), True); M = Matrix.Rotation(r.uniform(-.5, .5), 4, 'Z') @ Matrix.Rotation(-1.15, 4, 'X') @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Rotation(r.choice((-1, 1)) * 1.35, 4, 'Y')
        elif k == 'blue': me = blueberry(r.randrange(3)); M = M @ Matrix.Rotation(r.uniform(-1.2, 1.2), 4, 'X')
        elif k == 'orange': me = orange(); M = M @ Matrix.Rotation(r.uniform(-.5, .9), 4, 'X')
        else: me = mango(r.randrange(4)); M = M @ Matrix.Rotation(r.uniform(-.1, .1), 4, 'X')
        M = M @ Matrix.Scale(s, 4); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); zz = (co.reshape(-1, 3) @ np.array(M.to_3x3()).T)[:, 2].min(); inst(k, me, Matrix.Translation((x, y, z0 - zz)) @ M)

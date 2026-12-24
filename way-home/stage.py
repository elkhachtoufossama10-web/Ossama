"""Blender (Cycles) stage: materials, fox actors, terrain, trees, sky, render-to-EXR."""
import bpy, numpy as np, os, fox, time
def reset(W=1280, H=720, spp=20):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 1; c.transparent_max_bounces = 6; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
    r.resolution_x = W; r.resolution_y = H; r.use_persistent_data = True; sc.cycles_curves.shape = 'RIBBONS'; sc.view_settings.view_transform = 'Raw'; r.film_transparent = False
    i = r.image_settings
    if hasattr(i, 'media_type'): i.media_type = 'MULTI_LAYER_IMAGE'
    i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'ZIP'; vl = bpy.context.view_layer; vl.use_pass_z = True; vl.use_pass_mist = True; return sc
def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; build(nt, nt.nodes, nt.nodes['Principled BSDF'], lambda a, b: nt.links.new(a, b)); return m
def mesh(name, v, f, m=None, smooth=True, attrs={}):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * k)
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.full(len(f), smooth))
    for n, a in attrs.items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1: me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', a)
        else: me.attributes.new(n, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[a, np.ones(len(a))].astype(np.float32).ravel())
    if m: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def set_co(o, v): o.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); o.data.update()

def attr(nt, n): a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = n; return a
def m_skin(nt, N, p, L): L(attr(nt, 'col').outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .8
def m_hair(nt, N, p, L):
    h = N.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'COLOR'; L(attr(nt, 'col').outputs['Color'], h.inputs['Color']); h.inputs['Roughness'].default_value = .42; h.inputs['Radial Roughness'].default_value = .62; h.inputs['Random Roughness'].default_value = .2
    d = N.new('ShaderNodeBsdfDiffuse'); L(attr(nt, 'col').outputs['Color'], d.inputs['Color']); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .38; L(h.outputs[0], mx.inputs[1]); L(d.outputs[0], mx.inputs[2]); L(mx.outputs[0], N['Material Output'].inputs[0])
def m_plain(c, r, coat=0, e=None):
    def b(nt, N, p, L): p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = .03
    return b
class Fox:
    def __init__(s, hairs=170000, seed=0, tint=(1, 1, 1), thick=1.0):
        fn = f'/tmp/claude-0/s/086959425754/scratchpad/fox_{hairs}_{seed}.npz'
        if not os.path.exists(fn): np.savez(fn, **fox.build(hairs, seed=seed))
        s.g = g = dict(np.load(fn)); s.K = int(g['K']); t = np.array(tint); s.root = np.eye(4)
        s.body = mesh('fox', g['v'], g['f'], mat('skin', m_skin), attrs={'col': g['vc'] * t * .55}); n = len(g['P'])
        cu = bpy.data.hair_curves.new('fur'); cu.add_curves([s.K] * n); s.cu = cu; cu.attributes['position'].data.foreach_set('vector', g['P'].astype(np.float32).ravel()) if 'position' in cu.attributes else cu.position_data.foreach_set('vector', g['P'].astype(np.float32).ravel())
        taper = np.array([1, .95, .8, .5, .1]); th = thick * np.clip(.0011 + g['L'] * .0085, .0011, .0022) * (170000 / hairs) ** .5
        ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', (th[:, None] * taper).astype(np.float32).ravel())
        cu.attributes.new('col', 'FLOAT_COLOR', 'CURVE').data.foreach_set('color', np.c_[g['hc'] * t, np.ones(n)].astype(np.float32).ravel()); cu.materials.append(mat('fur', m_hair)); s.fur = bpy.data.objects.new('fur', cu); bpy.context.scene.collection.objects.link(s.fur)
        s.eyes = []; s.parts = []
        for sd in (1, -1): s.parts += [(s.ball(.0290, 'eye', s.m_eye(sd)), np.array([1.078, .0800 * sd, 1.505]), 'hed')]
        s.parts.append((s.ball(.034, 'nose', mat('nose', m_plain((.012, .010, .010), .28, .4)), (.85, 1.0, .72)), np.array([1.35, 0, 1.418]), 'hed'))
        # whiskers
        r = np.random.default_rng(4); w = []
        for sd in (1, -1):
            for i in range(9): a = np.array([1.25 + r.uniform(-.04, .04), sd * .045, 1.395 + r.uniform(-.015, .015)]); d = np.array([-.25 + r.uniform(-.3, .3), sd, r.uniform(-.35, .15)]); d /= np.linalg.norm(d); w.append([a + d * .2 * q * r.uniform(.8, 1.1) + np.array([-.05, 0, -.04]) * q * q for q in np.linspace(0, 1, s.K)])
        s.wh = np.array(w); cw = bpy.data.hair_curves.new('wh'); cw.add_curves([s.K] * len(w)); s.cw = cw; (cw.attributes.get('radius') or cw.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.tile(np.array([.0006, .0005, .0004, .0003, .0001], np.float32), len(w))); cw.materials.append(mat('wh', m_plain((.7, .66, .6), .4))); bpy.context.scene.collection.objects.link(bpy.data.objects.new('wh', cw))
        s.blink = 0; s.lids = [(s.ball(.0308, 'lid', mat('lid', m_plain((.05, .02, .01), .6))), sd) for sd in (1, -1)]
    def ball(s, r, n, m, sc=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=r); o = bpy.context.object; o.name = n; o.data.materials.append(m); o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); o['s'] = sc; return o
    def m_eye(s, sd):
        def b(nt, N, p, L):
            # amber iris with a vertical slit, driven by object space direction
            tc = N.new('ShaderNodeTexCoord'); vm = N.new('ShaderNodeVectorMath'); vm.operation = 'NORMALIZE'; L(tc.outputs['Object'], vm.inputs[0]); fwd = np.array([.80, .60 * sd, .02]); fwd /= np.linalg.norm(fwd); up = np.array([0, 0, 1.]); rt = np.cross(up, fwd); rt /= np.linalg.norm(rt); up = np.cross(fwd, rt)
            def dot(v): q = N.new('ShaderNodeVectorMath'); q.operation = 'DOT_PRODUCT'; L(vm.outputs[0], q.inputs[0]); q.inputs[1].default_value = v; return q.outputs['Value']
            def math(op, a, b=0.): q = N.new('ShaderNodeMath'); q.operation = op; [L(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return q.outputs[0]
            X, Y = dot(rt), dot(up); rad = math('SQRT', math('ADD', math('MULTIPLY', X, X), math('MULTIPLY', Y, Y))); sl = math('SQRT', math('ADD', math('MULTIPLY', math('MULTIPLY', X, X), 2.4), math('MULTIPLY', math('MULTIPLY', Y, Y), .9)))
            cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .0; e[0].color = (.36, .19, .025, 1); e[1].position = .74; e[1].color = (.004, .003, .003, 1); q = e.new(.45); q.color = (.24, .11, .012, 1); q = e.new(.66); q.color = (.10, .025, .004, 1); L(rad, cr.inputs[0])
            pu = N.new('ShaderNodeValToRGB'); e = pu.color_ramp.elements; e[0].position = .40; e[0].color = (0, 0, 0, 1); e[1].position = .45; e[1].color = (1, 1, 1, 1); L(sl, pu.inputs[0]); mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L(cr.outputs[0], mu.inputs[6]); L(pu.outputs[0], mu.inputs[7]); L(mu.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .5; p.inputs['Specular IOR Level'].default_value = 0; p.inputs['Coat Weight'].default_value = .45; p.inputs['Coat Roughness'].default_value = .01
        return mat('eye', b)
    def pose(s, X, root, wind=None):
        g = s.g; R, T = root[:3, :3], root[:3, 3]; to = lambda q: q @ R.T + T; set_co(s.body, to(fox.skin(X, g['v'], g['vw']))); P = fox.skin(X, g['P'], g['hw'])
        P = to(P)
        if wind is not None: k = (np.linspace(0, 1, s.K) ** 1.6)[None, :, None] * g['L'][:, None, None]; P = P + wind(P) * k
        s.cu.position_data.foreach_set('vector', P.astype(np.float32).ravel()); s.cu.update_tag(); H = root @ X['hed']
        s.cw.position_data.foreach_set('vector', (s.wh @ H[:3, :3].T + H[:3, 3]).astype(np.float32).ravel()); s.cw.update_tag(); import mathutils as mu
        for o, p, b in s.parts: M = np.eye(4); M[:3, :3] = np.diag(o['s']); M[:3, 3] = p; o.matrix_world = mu.Matrix((H @ M).tolist())
        for o, sd in s.lids: M = np.eye(4); M[:3, 3] = np.array([1.078, .0800 * sd, 1.505]) + (1 - s.blink) * np.array([-.012, -.016 * sd, .013]); o.matrix_world = mu.Matrix((H @ M).tolist())
def camera(sc, eye, tgt, lens=50, f=None, focus=None, roll=0):
    import mathutils as mu; o = sc.camera
    if not o: c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); sc.camera = o
    d = mu.Vector(tgt) - mu.Vector(eye); o.location = eye; o.rotation_euler = (d.to_track_quat('-Z', 'Y') @ mu.Quaternion((0, 0, 1), roll)).to_euler(); c = o.data; c.lens = lens; c.clip_end = 20000; c.dof.use_dof = f is not None
    if f: c.dof.aperture_fstop = f; c.dof.focus_distance = focus or d.length
    return o
def world(sc, img, strength=1.):
    """Equirect float sky painted in numpy (H,W,3)."""
    h, w, _ = img.shape; I = bpy.data.images.get('sky') or bpy.data.images.new('sky', w, h, float_buffer=True, is_data=True); I.pixels.foreach_set(np.concatenate([img, np.ones((h, w, 1))], 2).astype(np.float32).ravel()); I.update()
    if not sc.world: wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True; wo.mist_settings.start = 0; wo.mist_settings.depth = 6000; wo.mist_settings.falloff = 'LINEAR'; nt = wo.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = I; nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0])
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = strength; sc.world.update_tag()
def sun(sc, d, col, e, ang=.02):
    import mathutils as mu; L = bpy.data.lights.new('sun', 'SUN'); L.color = col; L.energy = e; L.angle = ang; o = bpy.data.objects.new('sun', L); sc.collection.objects.link(o); o.rotation_euler = mu.Vector(d).to_track_quat('Z', 'Y').to_euler(); return o
def render(sc, fn): sc.render.filepath = fn; t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t

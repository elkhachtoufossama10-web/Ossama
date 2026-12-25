# blender -b --factory-startup -P mid.py -- plan.json frames shot[,shot] : for every in-between moment, one-sample passes that say where each pixel sits in the key before and the key after. warp.py turns them into pictures.
import sys, os, json, time, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import *; import shots, film, OpenImageIO as oiio
plan, src, want = sys.argv[sys.argv.index('--') + 1:][:3]; plan = json.load(open(plan)); tmp = src + '/raw'; os.makedirs(tmp, exist_ok=True); os.makedirs(src + '/mid', exist_ok=True); film.setup(int(os.environ.get('RW', 720)), 1); r = sc.render; r.resolution_y = r.resolution_x * 16 // 9; c = sc.cycles; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 0; c.transparent_max_bounces = 48; c.pixel_filter_type = 'BOX'; c.filter_width = .01; r.use_motion_blur = False; vl = sc.view_layers[0]; vl.use_pass_vector = vl.use_pass_position = vl.use_pass_object_index = True; im_ = r.image_settings; im_.media_type = 'MULTI_LAYER_IMAGE'; im_.file_format = 'OPEN_EXR_MULTILAYER'; im_.color_depth = '32'; im_.exr_codec = 'NONE'
base = {k: set(getattr(bpy.data, k)) for k in ('objects', 'meshes', 'materials', 'curves', 'lights', 'metaballs')}
def shoot():
    p = f'{tmp}/x{os.getpid()}.exr'; r.filepath = p; bpy.ops.render.render(write_still=True); im = oiio.ImageInput.open(p); q = 0; G = {}
    while im.seek_subimage(q, 0):
        sp = im.spec(); nm = sp.getattribute('name') or ''; full = [f'{nm}.{b}' for b in sp.channelnames]; a = None
        for key, chs in (('Vector', 'XYZW'), ('Position', 'XYZ'), ('Index', 'X')):
            ix = [i for h in chs for i, m in enumerate(full) if key in m and m.upper().endswith('.' + h)]
            if len(ix) == len(chs): a = im.read_image(q, 0, 0, sp.nchannels, oiio.FLOAT) if a is None else a; G[key] = a[..., ix]
        q += 1
    im.close(); assert len(G) == 3, (G.keys(), full); return np.dstack([G['Vector'], G['Position'], G['Index']]).astype(np.float32)
for s in want.split(','):
    ks = sorted(int(p[-8:-4]) for p in glob.glob(f'{src}/{s}_????.png')); W_ = sorted({min(k, ks[-1] * 100) for k in plan[s]}); W_ = [k for k in W_ if not (k % 100 == 0 and k // 100 in ks) and not os.path.exists(f'{src}/mid/{s}_{k:06d}.jpg')]
    if not W_: continue
    for k, v in base.items(): [getattr(bpy.data, k).remove(o) for o in list(getattr(bpy.data, k)) if o not in v]
    FR.clear(); MV.clear(); cam.animation_data_clear(); cd.animation_data_clear(); t = wd.node_tree; [t.nodes.remove(q) for q in list(t.nodes) if q.type not in ('BACKGROUND', 'OUTPUT_WORLD')]; f_pose = getattr(shots, 'b_' + s)(); cd.dof.use_dof = False; cam.rotation_mode = 'QUATERNION'; n = int(SD[s] * 24); t0 = time.time(); mv = [cam] + MV
    for o in MV: o.rotation_mode = 'QUATERNION'
    top = {}
    for i, o in enumerate(MV): [top.setdefault(q, i + 2) for q in [o, *o.children_recursive]]
    for o in sc.objects: o.pass_index = top.get(o, 1)
    for o in sc.objects:                                                       # things that change shape or spin: matched by index alone
        if s in ('pour', 'blend', 'blade') and (o.name.split('.')[0] in ('js', 'jg', 'jb', 'juice', 'blade', 'nut', 'f', 'mango', 'half', 'straw', 'blue')) : o.pass_index = 900
        if s == 'pour' and (W.get('hinge') and o.name.split('.')[0] in ('body', 'lid', 'flap', 'strap', 'foot', 'base', 'band', 'mount', 'mouth', 'seam', 'cup', 'neck', 'inner', 'rimb', 'rimt', 'panel', 'frame', 'gap', 'pad')): o.pass_index = 901
    piv = bpy.data.objects.get('piv') if s == 'pour' else None; mv += [piv] if piv else []
    if piv: piv.rotation_mode = 'XYZ'
    def key(k, at):
        f_pose(k / 24, k / (n - 1)); [(o.keyframe_insert('location', frame=at), o.keyframe_insert('rotation_euler' if o is piv else 'rotation_quaternion', frame=at)) for o in mv]
    def fresh(): [o.animation_data_clear() for o in mv]
    for k in ks:
        fresh(); f_pose(k / 24, k / (n - 1)); bpy.context.view_layer.update(); p = f'{tmp}/{s}_key{k:04d}.npy'
        if not os.path.exists(p): np.save(p + '.t.npy', shoot()[..., 4:].astype(np.float32)); os.replace(p + '.t.npy', p)
    for kk in W_:
        k = kk / 100; j = int(np.searchsorted(ks, k, 'right')) - 1; fresh(); key(ks[j], 1); key(ks[j + 1], 3); key(k, 2); sc.frame_set(2); a = shoot()
        while len(glob.glob(f'{tmp}/{s}_mid*.npy')) > 40: time.sleep(.2)
        p = f'{tmp}/{s}_mid{kk:06d}_{ks[j]:04d}_{ks[j + 1]:04d}.npy'; np.save(p + '.t.npy', a); os.replace(p + '.t.npy', p)
    fresh(); print('MID', s, len(W_), round(time.time() - t0, 1), flush=True)
open(f'{tmp}/done_{want.replace(",", "_")[:60]}', 'w').close()

# blender -b --factory-startup --python-exit-code 1 -P vec.py -- shot k0,k1,.. out_dir : exact pixel motion between the listed frames (prev x,y / next x,y), from geometry and camera.
import sys, os, bpy, numpy as np, OpenImageIO as oiio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film; from film import sc, cam, W, SHOTS
shot, fr, out = sys.argv[sys.argv.index('--') + 1:][:3]; w = int(os.environ.get('RW', 1280)); film.setup(w, 1); ks = [int(x) for x in fr.split(',')]; os.makedirs(out, exist_ok=True)
getattr(film, 'build_' + shot)(); mv = [cam] + [W[k] for k in {'d': ('w', 'ch'), 'e': ('i',)}.get(shot, ())]; cam.rotation_mode = 'QUATERNION'
for j, k in enumerate(ks):
    getattr(film, 'pose_' + shot)(k, k / (SHOTS[shot] - 1))
    for o in mv: o.keyframe_insert('location', frame=j + 1); o.keyframe_insert('rotation_quaternion' if o is cam else 'rotation_euler', frame=j + 1)
    cam.data.keyframe_insert('lens', frame=j + 1)
cam.data.dof.use_dof = False; r = sc.render; c = sc.cycles; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 0; c.pixel_filter_type = 'BOX'; c.filter_width = .01; r.use_motion_blur = False; sc.view_layers[0].use_pass_vector = True
r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'
def read(p):                                                               # the Vector pass, wherever the file keeps it
    im = oiio.ImageInput.open(p); s = 0; seen = []
    while im.seek_subimage(s, 0):
        sp = im.spec(); nm = [sp.getattribute('name') or ''] * sp.nchannels; full = [f'{a}.{b}' for a, b in zip(nm, sp.channelnames)]; seen += full
        ix = [i for q in 'XYZW' for i, n in enumerate(full) if 'Vector' in n and n.upper().endswith('.' + q)]
        if len(ix) == 4: return im.read_image(s, 0, 0, sp.nchannels, oiio.FLOAT)[..., ix]
        s += 1
    raise SystemExit(f'no Vector pass in {seen}')
for j, k in enumerate(ks):
    p = f'{out}/{shot}_{k:04d}.npy'
    if os.path.exists(p): continue
    sc.frame_set(j + 1); r.filepath = p + '.exr'; bpy.ops.render.render(write_still=True); a = read(p + '.exr'); np.save(p, a.astype(np.float16)); os.remove(p + '.exr'); print('vec', shot, k, np.abs(a).max((0, 1)))

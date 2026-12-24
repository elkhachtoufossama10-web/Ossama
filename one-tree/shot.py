"""python shot.py out_dir frame|a:b[:step] ... ; env RW width, SPP, FAST=1 lighter tree for tests, RAW=1 redo post from saved EXR"""
import sys, os, numpy as np, time
RW, SPP = int(os.environ.get('RW', 960)), int(os.environ.get('SPP', 16)); FAST = 'FAST' in os.environ; out = sys.argv[1]; fr = []
for a in sys.argv[2:]: q = a.split(':'); fr += range(int(q[0]), int(q[1]), int(q[2]) if len(q) > 2 else 1) if len(q) > 1 else [int(a)]
import bpy, scene as Sc, develop as P; from PIL import Image
def exr(fn):
    import OpenEXR
    with OpenEXR.File(fn, separate_channels=True) as h:
        c = {k: np.array(v.pixels, np.float32) for p in h.parts for k, v in p.channels.items()}; g = lambda e: next(v for k, v in c.items() if k.endswith(e)); return np.stack([g('Combined.' + q) for q in 'RGB'], -1), next(v for k, v in c.items() if 'Depth' in k or k.endswith('.Z'))
t0 = time.time(); s = Sc.Shot(RW, RW * 9 // 16, SPP, 150000 if FAST else 620000, 60000 if FAST else 300000); print('built', round(time.time() - t0), 'hero', s.hero, 'leaves', s.nleaf, flush=True); M = P.shade(np.concatenate([L['b'] + .05 * L['f'][:, 0] for L in s.sets]))
for f in fr:
    fn = f'{out}/f_{f:04d}.png'
    if os.path.exists(fn) and 'KEEP' in os.environ: continue
    t1 = time.time(); e = f'{out}/x_{f:04d}.exr'; r = 0
    if not ('RAW' in os.environ and os.path.exists(e)): r = s.render(f, e[:-4] + '.part.exr'); os.replace(e[:-4] + '.part.exr', e)
    s.sc.frame_set(f); img, z = exr(e); W = int(os.environ.get('OW', 1920)); eye = np.array(s.cam.matrix_world.translation); R = np.array(s.cam.matrix_world.to_3x3()); im = P.finish(img.astype(np.float32), z, (eye, R), f / 24, M, f, (s.cam.data.dof.focus_distance, s.cam.data.dof.aperture_fstop), W=W, H=W * 9 // 16, ex=float(os.environ.get('EX', .92))); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(fn + '.tmp', 'png'); os.replace(fn + '.tmp', fn)
    if 'RAW' not in os.environ: os.remove(e)
    print('frame', f, 'render', round(r, 1), 'total', round(time.time() - t1, 1), flush=True)

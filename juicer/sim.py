# blender -b --factory-startup -P sim.py : real rigid-body drop of cut fruit into the bottle; writes tex/drop.npz (kind, variant, matrices per frame). Slow motion x2.
from sys import path; import os; path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
K = 50.; bpy.ops.rigidbody.world_add(); rw = sc.rigidbody_world; rw.substeps_per_frame = 30; rw.solver_iterations = 40; sc.frame_end = 150; rw.point_cache.frame_end = 150; sc.gravity = (0, 0, -9.81 * K / 4.)
def rb(o, kind, shape, **k):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); o.rigid_body.collision_shape = shape; [setattr(o.rigid_body, a, b) for a, b in k.items()]; o.select_set(False)
m = plain('x', (1, 1, 1)); Rn = .0346 * K
for i in range(28):
    a = i * math.tau / 28; o = box('w', (-.25, 0, -1), (.25, .8, 42), m); o.location = (Rn * math.sin(a), Rn * math.cos(a), .078 * K); o.rotation_euler = (0, 0, -a); rb(o, 'PASSIVE', 'CONVEX_HULL', friction=.25, restitution=.05, use_margin=True, collision_margin=.0)
o = lathe('floor', [(0, .080 * K), (.04 * K, .080 * K), (.04 * K, .03 * K), (0, .03 * K)], m, 32); rb(o, 'PASSIVE', 'CONVEX_HULL', friction=.4); o = lathe('cone', [(0, .100 * K), (.007 * K, .099 * K), (.023 * K, .081 * K), (.023 * K, .06 * K), (0, .06 * K)], m, 32); rb(o, 'PASSIVE', 'CONVEX_HULL', friction=.4)
r = random.Random(11); L_ = ['mango'] * 13 + ['mix'] * 4 + ['straw'] * 12 + ['blue'] * 9; out = []; t = -22.
for i, k in enumerate(L_):
    k = r.choice(('mango', 'half', 'blue')) if k == 'mix' else ('half' if k == 'straw' and i % 3 else k); v = r.randrange(4) if k == 'mango' else r.randrange(3); me = dict(mango=lambda: mango(v), straw=lambda: strawberry(v, False, v == 1), half=lambda: strawberry(v, True, False), blue=lambda: blueberry(v))[k](); o = link(bpy.data.objects.new(k, me)); s = {'mango': 1.14, 'straw': 1.06, 'half': 1.08, 'blue': 1.08}[k]
    o.scale = (K * s,) * 3; a = r.uniform(0, 6.28); d = r.uniform(0, .012); o.location = (d * math.cos(a) * K, d * math.sin(a) * K, (.31 + .100 * i) * K); o.rotation_euler = [r.uniform(0, 6.28) for _ in range(3)]; rb(o, 'ACTIVE', 'CONVEX_HULL', friction=.35, restitution=.08, mass=1., use_margin=True, collision_margin=.01, linear_damping=.88, angular_damping=.2)
    out.append((k, v, s, o))
M = np.zeros((150, len(out), 4, 4), np.float32); dg = bpy.context.evaluated_depsgraph_get()
for f in range(150):
    sc.frame_set(f + 1)
    for j, (k, v, s, o) in enumerate(out): A = o.evaluated_get(dg).matrix_world.copy(); q = np.array(A.to_3x3().normalized()) * s; M[f, j, :3, :3] = q; M[f, j, :3, 3] = np.array(A.translation) / K; M[f, j, 3, 3] = 1
np.savez(TEX + '/drop.npz', kind=[o[0] for o in out], var=[o[1] for o in out], M=M); Z_ = M[-1, :, 2, 3]; print('SIM', 'first', (M[:, :, 2, 3] < .3).argmax(0).tolist(), 'z', Z_.min(), Z_.max(), 'out', int((np.hypot(M[-1, :, 0, 3], M[-1, :, 1, 3]) > .036).sum()), 'maxr', np.hypot(M[-1, :, 0, 3], M[-1, :, 1, 3]).max(), 'move', np.abs(M[-1] - M[-10])[..., 3].max())

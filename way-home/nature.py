"""Procedural world: noise, terrain with live footprints, mountains, snow-laden pines, painted skies."""
import numpy as np, stage as S, fox
ss = fox.ss
def vn(x, y, seed=0):
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64); u = x - xi; v = y - yi; u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10)
    def h(a, b): n = (a * 374761393 + b * 668265263 + seed * 974711) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v
def fbm(x, y, o=5, seed=0): s = 0; a = .5; c, d = .8, .6; 
def fbm(x, y, o=5, seed=0):
    s = 0; a = .5
    for i in range(o): s = s + a * vn(x, y, seed + i); x, y = 2.03 * (.8 * x - .6 * y) + 3.1, 2.03 * (.6 * x + .8 * y) + 7.7; a *= .5
    return s
def ridged(x, y, o=8, seed=0):
    s = 0; a = .5; w = 1
    for i in range(o): n = 1 - np.abs(2 * vn(x, y, seed + i) - 1); n = n * n * w; s = s + a * n; w = np.clip(n * 1.7, 0, 1); x, y = 2.07 * (.8 * x - .6 * y) + 3.1, 2.07 * (.6 * x + .8 * y) + 7.7; a *= .48
    return s
def gridmesh(xs, ys): 
    X, Y = np.meshgrid(xs, ys, indexing='ij'); n, m = X.shape; i = np.arange(n * m).reshape(n, m); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return X, Y, f
# ---------- materials
def nz(N, L, scale, detail=4, rough=.55, co=None): t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = rough; L(co, t.inputs['Vector']) if co else None; return t.outputs[0]
def m_snow(sc=1.):
    def b(nt, N, p, L):
        g = N.new('ShaderNodeNewGeometry').outputs['Position']; p.inputs['Base Color'].default_value = (.84, .885, .95, 1); p.inputs['Roughness'].default_value = .5; p.inputs['Specular IOR Level'].default_value = .35
        p.inputs['Subsurface Weight'].default_value = .35; p.inputs['Subsurface Radius'].default_value = (.35, .6, 1.); p.inputs['Subsurface Scale'].default_value = .12
        b1 = N.new('ShaderNodeBump'); b1.inputs['Strength'].default_value = .45; b1.inputs['Distance'].default_value = .035 * sc; L(nz(N, L, 9 / sc, 5, .6, g), b1.inputs['Height']); b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = .5; b2.inputs['Distance'].default_value = .008 * sc; L(nz(N, L, 70 / sc, 2, .5, g), b2.inputs['Height']); L(b1.outputs[0], b2.inputs['Normal']); L(b2.outputs[0], p.inputs['Normal'])
    return b
def m_mount(nt, N, p, L):
    g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], s.inputs[0]); n = nz(N, L, .06, 8, .65, g.outputs['Position']); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L(n, a.inputs[0]); a.inputs[1].default_value = .55; L(s.outputs['Z'], a.inputs[2])
    r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .84; r.color_ramp.elements[0].color = (.045, .045, .055, 1); r.color_ramp.elements[1].position = .93; r.color_ramp.elements[1].color = (.82, .87, .94, 1); L(a.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .75
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .8; b.inputs['Distance'].default_value = 5; L(n, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
def m_ice(nt, N, p, L):
    g = N.new('ShaderNodeNewGeometry').outputs['Position']; n = nz(N, L, .22, 7, .62, g); r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .50; r.color_ramp.elements[0].color = (0, 0, 0, 1); r.color_ramp.elements[1].position = .62; r.color_ramp.elements[1].color = (1, 1, 1, 1); L(n, r.inputs[0])
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.inputs[6].default_value = (.012, .03, .045, 1); m.inputs[7].default_value = (.8, .86, .93, 1); L(r.outputs[0], m.inputs[0]); L(m.outputs[2], p.inputs['Base Color']); q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; L(r.outputs[0], q.inputs[0]); q.inputs[1].default_value = .5; q.inputs[2].default_value = .07; L(q.outputs[0], p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = .8
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .12; b.inputs['Distance'].default_value = .05; L(nz(N, L, 1.2, 4, .5, g), b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
# ---------- trail
def landings(p0, p1, x0, yoff=0.):
    """Closed-form footfalls of the trot: [(phase, x, y, side)]"""
    out = []
    for k, ph in fox.PH.items():
        r = fox.J[f'{k[0]}3{k[1]}']
        for n in range(int(np.floor(p0)) - 1, int(np.ceil(p1)) + 2):
            s = n - ph
            if p0 <= s <= p1: out.append((s, x0 + fox.STRIDE * s + r[0] + .5 * fox.STRIDE * fox.DUTY + .04, r[1] + yoff))
    return sorted(out)
class Trail:
    def __init__(s, H, x0, x1, m, w=2.6, dx=.036):
        X, Y, f = gridmesh(np.arange(x0, x1, dx), np.linspace(-w, w, int(2 * w / dx))); s.X, s.Y = X, Y; s.Z = H(X, Y) + .004 + (.035 * (fbm(X * 1.7, Y * 1.7, 4, 40) - .5) + .012 * (fbm(X * 7, Y * 7, 3, 50) - .5)) * ss(w, w * .7, np.abs(Y)) - .012 * ss(w * .7, w, np.abs(Y)); s.o = S.mesh('trail', np.stack([X, Y, s.Z], -1).reshape(-1, 3), f, m); s.done = None
    def update(s, L, phase, depth=.17, bodyx=None):
        done = [l for l in L if l[0] <= phase]; q = tuple(l[0] for l in done) + (round(phase * 12),)
        if q == s.done: return
        s.done = q; Z = s.Z.copy(); xs = s.X[:, 0]; ys = s.Y[0]; r = np.random.default_rng(9)
        for (ph, x, y) in done:
            i0, i1 = np.searchsorted(xs, [x - .7, x + .55]); j0, j1 = np.searchsorted(ys, [y - .4, y + .4])
            if i1 - i0 < 2: continue
            dx = s.X[i0:i1, j0:j1] - x; dy = s.Y[i0:i1, j0:j1] - y; k = ss(0, .10, phase - ph); w = .015 * np.sin(dx * 40 + ph * 9) ; a = np.hypot(dx / (.125 + w), (dy + w) / (.078 + w)); hole = ss(1.45, .72, a); rim = np.exp(-((a - 1.65) / .38) ** 2) * (.7 + .6 * np.sin(np.arctan2(dy, dx) * 5 + ph * 7)); drag = np.exp(-(dy / .05) ** 2) * ss(.0, -.1, dx) * ss(-.62, -.2, dx)
            Z[i0:i1, j0:j1] += k * (-depth * hole + .022 * rim - .045 * drag * (1 - hole))
        S.set_co(s.o, np.stack([s.X, s.Y, Z], -1).reshape(-1, 3))
# ---------- ground and mountains
def ground(H, m, ext=(-60, 90, -45, 120), step=.28, cut=None):
    def ax(a, b, c=0): 
        t = np.linspace(-1, 1, int((b - a) / step / 1.6)); q = np.sign(t) * (np.abs(t) * .35 + .65 * np.abs(t) ** 2.4); return np.where(q < 0, -q * (a - c) + c, q * (b - c) + c)
    X, Y, f = gridmesh(ax(ext[0], ext[1], cut[2] if cut else 0), ax(ext[2], ext[3])); Z = H(X, Y)
    if cut: Z = Z - .7 * ss(1.55, 1.1, np.abs(Y)) * ss(cut[0] + .1, cut[0] + .7, X) * ss(cut[1] - .1, cut[1] - .7, X)
    return S.mesh('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), f, m)
def mountains(m, seed=3, base=-12, amp=420, r0=170, r1=1900, az=(20, 160), scale=430., n=(1100, 560), low=.42):
    a = np.radians(np.linspace(az[0], az[1], n[0])); r = r0 * (r1 / r0) ** np.linspace(0, 1, n[1]); A, R = np.meshgrid(a, r, indexing='ij'); X = R * np.cos(A); Y = R * np.sin(A); wx = 60 * fbm(X / 300, Y / 300, 3, 8); h = ridged((X + wx) / scale, (Y + wx) / scale, 9, seed); big = fbm(X / 900 + 5, Y / 900, 3, seed + 20)
    Z = base + amp * np.clip(h - low * .55, 0, None) ** 1.25 * ss(r0 * .9, r0 * 4.2, R) * (.45 + 1.3 * big) * 1.5; i = np.arange(n[0] * n[1]).reshape(n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); return S.mesh('mount', np.stack([X, Y, Z], -1).reshape(-1, 3), f, m)
# ---------- pines
def pine(seed, H=20., load=1.):
    r = np.random.default_rng(seed); V, F, C = [], [], []; off = 0
    def add(v, f, c): nonlocal off; V.append(v); F.append(f + off); C.append(np.broadcast_to(c, (len(v), 3))); off += len(v)
    a = np.linspace(0, 2 * np.pi, 9)[:-1]; z = np.linspace(-1, H * .98, 14); lean = r.normal(0, .012, 2); q = np.stack([np.outer(.026 * H * (1 - z / H * .97), np.cos(a)) + np.outer(z * lean[0], a * 0 + 1), np.outer(.026 * H * (1 - z / H * .97), np.sin(a)) + np.outer(z * lean[1], a * 0 + 1), np.repeat(z[:, None], 8, 1)], -1); i = np.arange(14 * 8).reshape(14, 8); f = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); add(q.reshape(-1, 3), np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]], np.array([.05, .032, .022]))
    nb = 150; az = r.uniform(0, 6.283)
    for b in range(nb):
        t = (b + r.uniform(0, 1)) / nb; zb = H * (.07 + .91 * t ** .88); az += 2.4 + r.normal(0, .25); L = (.235 * H * (1 - t) ** .78 + .25) * r.uniform(.72, 1.12); d = np.array([np.cos(az), np.sin(az)]); sd = np.array([-d[1], d[0]]); up = lerp = .35 * (t ** 2) - .10; dr = .42 * (1 - t * .7) * load
        sp = lambda u: np.stack([d[0] * L * u + zb * lean[0], d[1] * L * u + zb * lean[1], zb + L * (up * u - dr * u ** 1.7 + .10 * u ** 5)], -1)
        # twigs with needles
        m = int(9 + L * 3.0); u = np.repeat(np.linspace(.12, 1, m), 2); s = np.tile([1, -1], m); P = sp(u); tl = L * .34 * (1 - u * .62) * r.uniform(.7, 1.15, 2 * m) + .12; T = np.stack([d[0] * .75 + sd[0] * s * .8, d[1] * .75 + sd[1] * s * .8, -.30 - r.uniform(0, .25, 2 * m)], -1); T /= np.linalg.norm(T, axis=1)[:, None]
        k = 17; w = np.linspace(.03, 1, k); R = (P[:, None] + T[:, None] * (tl[:, None] * w)[..., None]).reshape(-1, 3); Tn = np.repeat(T, k, 0); n = len(R); nl = (.15 + .012 * H) * r.uniform(.6, 1.1, n); dirn = Tn * .75 + r.normal(0, .52, (n, 3)) + [0, 0, -.12]; dirn /= np.linalg.norm(dirn, axis=1)[:, None]; wd = np.cross(dirn, r.normal(size=(n, 3))); wd /= np.linalg.norm(wd, axis=1)[:, None] + 1e-6
        v = np.stack([R - wd * .017, R + wd * .017, R + dirn * nl[:, None]], 1).reshape(-1, 3); g = np.array([.022, .050, .030]) * r.uniform(.6, 1.5, (n, 1)); fr = r.random((n, 1)) < .20 * load; g = np.where(fr, [.7, .76, .84], g); add(v, np.arange(3 * n).reshape(-1, 3), np.repeat(g, 3, 0))
        # snow pillow lying on the limb
        if r.random() < .93:
            nu, nv = 26, 13; uu, vv = np.meshgrid(np.linspace(.10, 1.03, nu), np.linspace(-1, 1, nv), indexing='ij'); c = sp(uu.ravel()).reshape(nu, nv, 3); wid = L * .165 * np.sin(np.clip(uu, 0, 1) ** .7 * 2.75 + .22) * (1 + 1.5 * (vn(uu * 9 + b, np.sign(vv) * 3 + b, seed) - .5)); hgt = (.10 + .055 * L) * load * np.sqrt(np.clip(1 - vv ** 2, 0, 1)) * np.sin(np.clip(uu, 0, 1) * 2.8 + .25) * (.35 + 1.3 * vn(uu * 9 + b * 3, vv * 2.2 + b, seed + 3) + .3 * vn(uu * 30, vv * 6 + b, seed + 4))
            c = c + np.concatenate([sd * (wid * vv)[..., None], (hgt - .02 - .30 * wid * vv ** 2)[..., None]], -1); i = np.arange(nu * nv).reshape(nu, nv); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); add(c.reshape(-1, 3), np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]], np.array([.86, .90, .96]))
    return np.concatenate(V), np.concatenate(F), np.concatenate(C)
def m_tree(nt, N, p, L): L(S.attr(nt, 'col').outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .65
def forest(H, pts, seed=0, nvar=4, load=1.):
    """pts: (x,y,scale). Linked duplicates of a few hand-grown variants."""
    import bpy; r = np.random.default_rng(seed); m = S.mat('tree', m_tree); base = []
    for i in range(nvar): v, f, c = pine(seed + i, 20, load); o = S.mesh(f'pine{i}', v, f, m, True, {'col': c}); base.append(o)
    for j, (x, y, s) in enumerate(pts):
        o = base[j] if j < nvar else base[r.integers(nvar)].copy()
        if j >= nvar: bpy.context.scene.collection.objects.link(o)
        o.location = (x, y, float(H(np.array([x]), np.array([y]))[0]) - .3); o.scale = (s * r.uniform(.9, 1.15),) * 2 + (s,); o.rotation_euler = (r.normal(0, .02), r.normal(0, .02), r.uniform(0, 6.28))
def scatter(n, box, keep, seed=0, smin_=.5, smax_=1.25):
    r = np.random.default_rng(seed); out = []
    for _ in range(n * 40):
        x = r.uniform(box[0], box[1]); y = r.uniform(box[2], box[3])
        if keep(x, y, r) and all((x - a) ** 2 + (y - b) ** 2 > (2.6 * (c + .4)) ** 2 for a, b, c in out[-400:]): out.append((x, y, r.uniform(smin_, smax_)))
        if len(out) >= n: break
    return out
# ---------- skies (equirect, Blender convention)
def dirs(w=2048):
    h = w // 2; a = ((np.arange(w) + .5) / w - .5) * 2 * np.pi; e = ((np.arange(h) + .5) / h - .5) * np.pi; E, A = np.meshgrid(e, a, indexing='ij'); return -np.cos(A) * np.cos(E), -np.sin(A) * np.cos(E), np.sin(E)
def sky_sun(sd, zen, hor, warm, glow=1., cloud=.5, ccol=(1, .55, .35), cshade=(.35, .33, .45), seed=5, w=2048, dens=1.):
    x, y, z = dirs(w); sd = np.array(sd) / np.linalg.norm(sd); k = np.clip(x * sd[0] + y * sd[1] + z * sd[2], -1, 1); u = np.clip(z, 0, 1)[..., None]; hx = np.clip((x * sd[0] + y * sd[1]) / (np.hypot(x, y) * np.hypot(sd[0], sd[1]) + 1e-6) * .5 + .5, 0, 1)[..., None]
    zen, hor, warm = map(np.array, (zen, hor, warm)); c = zen * (1 - (1 - u) ** 5) + (hor * (1 - hx ** 2.5) + warm * hx ** 2.5) * (1 - u) ** 5; c = c + warm * glow * (np.exp((k - 1) * 14) * .55 + np.exp((k - 1) * 120) * 1.6)[..., None]
    if cloud > 0:
        q = 1 / (np.abs(z) + .07); X, Y = x * q, y * q; d = fbm(X * .55 + 3, Y * 1.0, 7, seed); d2 = fbm(X * .55 + 3 + sd[0] * .12, Y * 1.0 + sd[1] * .12, 5, seed); a = ss(.62 - .22 * cloud, .82 - .16 * cloud, d) * ss(.0, .09, z) * dens; lit = np.clip(.5 + (d - d2) * 5, 0, 1) * (.35 + .65 * np.clip(k * .5 + .5, 0, 1) ** 2); cc = np.array(cshade) * (1 - lit[..., None]) + np.array(ccol) * (lit * (1 + 1.6 * np.exp((k - 1) * 6)))[..., None]; c = c * (1 - a[..., None]) + cc * a[..., None]
    return np.where(z[..., None] < 0, c * .0 + (hor * (1 - hx ** 2.5) + warm * hx ** 2.5) * .8, c)
_N = {}
def sky_aurora(t, w=1536, gain=1.):
    if w not in _N:
        x, y, z = dirs(w); r = np.random.default_rng(2); st = np.zeros(x.shape); n = 5200; yy = r.integers(w // 4, w // 2, n); xx = r.integers(0, w, n); st[yy, xx] = r.pareto(2.0, n) * .30 + .06; st = st * 0; base = np.array([.006, .014, .036]) * (1 - np.clip(z, 0, 1))[..., None] ** 2 + np.array([.0022, .0045, .013]); mw = np.exp(-((x * .5 + z * .75 - y * .15) / .16) ** 2) * fbm(x * 5 + 3, z * 5 + y * 4, 6, 3) ** 2 * 1.0; _N[w] = (x, y, z, st, base + mw[..., None] * np.array([.030, .032, .048]))
    x, y, z, st, base = _N[w]; h = w // 2; sl = slice(h // 2 + 2, int(h * .93)); X, Y, Z = x[sl], y[sl], z[sl]; ok = (Y > .05); acc = np.zeros((*X.shape, 3)); q = 1 / np.maximum(Z, .03); L = 20
    for i in range(L):
        hh = i / (L - 1); alt = 1 + .85 * hh; px = X * q * alt; py = Y * q * alt; wa = 1.0 * (fbm(px * .35 + t * .035, py * .2 + 3, 3, 11) - .45); s = 0
        for b, (yc, am) in enumerate(((2.0, 1.), (3.7, .8), (5.9, .55))): g = py - yc - 1.9 * wa - .45 * np.sin(px * .7 + b * 2 + t * .10); s = s + am * np.exp(-(g / .16) ** 2) * (.25 + 1.1 * vn(px * 9 + 1.6 * wa + b * 9 + t * .5, py * 0 + b, 21) ** 1.6 * 1.3) * (.35 + .9 * vn(px * .8 - t * .12 + b * 5, py * 0 + 4, 22))
        col = np.array([.03, 1., .30]) * 1.5 * np.exp(-hh * 3.6) * ss(0, .06, hh + .03) + np.array([.42, .06, .62]) * .26 * np.exp(-((hh - .55) / .30) ** 2); acc += (s * ok * ss(.03, .13, Z))[..., None] * col / L
    c = base + st[..., None] * np.array([.9, .95, 1.1]); c[sl] = c[sl] * 1 + acc * 1.5 * gain; c[: h // 2] = np.array([.006, .014, .026]); return c

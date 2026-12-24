"""One old oak, grown by code: space colonisation for the limbs, a pipe model for their girth, and ~100k leaves that each get their own outline, curl, colour and flutter."""
import numpy as np
from scipy.spatial import cKDTree
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
class Noise:                                                   # smooth vector noise field from random waves
    def __init__(s, seed, f, n=14): r = np.random.default_rng(seed); s.k = nrm(r.standard_normal((n, 3))) * f * r.uniform(.5, 1.6, (n, 1)); s.p = r.uniform(0, 6.28, n); s.d = r.standard_normal((n, 3)) / n ** .5
    def __call__(s, P): return np.sin(P @ s.k.T + s.p) @ s.d
def grow(seed=7, step=.17):
    r = np.random.default_rng(seed); n = 60000; Q = r.uniform(-1, 1, (n, 3)); lump = Noise(seed + 1, 1.15); C = np.array([.3, .2, 7.6]); R = np.where(Q[:, 2:] > 0, [[8.0, 7.0, 5.9]], [[8.0, 7.0, 4.3]]); P = C + Q * R
    d = np.linalg.norm(Q, axis=1) + .20 * lump(P)[:, 0]; th = np.arctan2(P[:, 1], P[:, 0]); keep = (d < .93) & (r.random(n) < .10 + .9 * np.clip((d - .30) / .5, 0, 1)) & (lump(P * 1.5 + 9)[:, 1] > -.70) & (P[:, 2] > 3.1 + .9 * np.sin(th * 2 + 1) + .5 * np.sin(th * 5))
    A = P[keep][:7000]; pts = [np.array([0., 0., -.4])]; par = [-1]
    for i in range(18): z = .19 * (i + 1); pts.append(np.array([.16 * np.sin(z * .9) + .03 * z, .07 * np.sin(z * 1.4), z - .4 + .0])); par.append(len(pts) - 2)
    # a few heavy hand-placed limbs give the low, spreading habit of an old tree
    top = len(pts) - 1
    for a, el, l, b in ((2.85, .50, 3.4, 14), (-.30, .46, 4.3, 16), (-1.75, .62, 2.6, 17), (1.25, .7, 2.8, 15), (.35, 1.05, 3.0, 18), (2.3, 1.0, 3.6, 18)):
        p = pts[b].copy(); q = b; D = np.array([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)]); wob = np.zeros(3)
        for k in range(int(l / step)): wob = wob * .80 + r.standard_normal(3) * .10; D = nrm(D + wob * .55 + np.array([0, 0, .012])); p = p + D * step; pts.append(p.copy()); par.append(q); q = len(pts) - 1
    pts = list(pts); alive = np.ones(len(A), bool)
    for it in range(170):
        B = np.array(pts); Al = A[alive]
        if len(Al) < 20: break
        di, ix = cKDTree(B[8:]).query(Al, distance_upper_bound=2.6); ok = np.isfinite(di); ix = ix[ok] + 8
        if not ok.any(): break
        v = nrm(Al[ok] - B[ix]); S = np.zeros_like(B); np.add.at(S, ix, v); u = np.unique(ix); pd = nrm(B[u] - B[np.array(par)[u]]); D = nrm(nrm(S[u]) + .45 * pd + r.standard_normal((len(u), 3)) * .22 + np.array([0, 0, .03]))
        N_ = B[u] + D * step; dd, _ = cKDTree(B).query(N_); g = dd > step * .45
        for p, q in zip(N_[g], u[g]): pts.append(p); par.append(int(q))
        dk, _ = cKDTree(np.array(pts)).query(A[alive], distance_upper_bound=.50); al = np.where(alive)[0]; alive[al[np.isfinite(dk)]] = False
        if not g.any(): break
    P = np.array(pts); par = np.array(par); n = len(P); w = np.zeros(n); kids = np.bincount(par[1:], minlength=n); w[kids == 0] = 1.
    for i in range(n - 1, 0, -1): w[par[i]] += w[i]
    ln = np.zeros(n); [ln.__setitem__(i, ln[par[i]] + 1) for i in range(1, n)]; rad = .0055 * w ** (np.log(.56 / .0055) / np.log(w[6])); rad *= 1 + .12 * np.clip((40 - ln) / 40, 0, 1); return P, par, rad
def chains(P, par, rad):
    n = len(P); ch = [[] for _ in range(n)]; [ch[par[i]].append(i) for i in range(1, n)]; out = []; st = [(0, [0])]
    while st:
        i, c = st.pop()
        while ch[i]:
            k = sorted(ch[i], key=lambda q: -rad[q]); [st.append((j, [i, j])) for j in k[1:]]; i = k[0]; c.append(i)
        out.append(np.array(c))
    return out
def smooth(p, r, sub):                                         # Catmull-Rom
    n = len(p); t = np.linspace(0, n - 1, (n - 1) * sub + 1); i = np.minimum(t.astype(int), n - 2); f = (t - i)[:, None]; g = lambda a: a[np.clip(i + a_, 0, n - 1)] if False else a
    q = np.c_[p, r]; a, b, c, d = (q[np.clip(i + k, 0, n - 1)] for k in (-1, 0, 1, 2)); o = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3); return o[:, :3], np.maximum(o[:, 3], .0012)
def tube(p, r, k, V, F, U, off, bark=None):
    T = nrm(np.gradient(p, axis=0)); ref = np.array([1., .13, .2]) if abs(T[0, 0]) < .8 else np.array([0, 1., .1]); N = [nrm(np.cross(T[0], ref))]
    for i in range(1, len(p)): v = N[-1] - T[i] * (N[-1] @ T[i]); N.append(v / np.linalg.norm(v))
    N = np.array(N); B = np.cross(T, N); a = np.linspace(0, 2 * np.pi, k, endpoint=False); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; R = np.repeat(r[:, None], k, 1)
    if bark is not None: R = bark(p, r, a, s)
    ring = p[:, None] + (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]) * R[..., None]; m = len(p); V.append(ring.reshape(-1, 3)); U.append(np.c_[np.tile(a, m), np.repeat(s, k), np.repeat(r, k)])
    i = np.arange(m - 1)[:, None] * k + np.arange(k)[None]; j = np.arange(m - 1)[:, None] * k + (np.arange(k)[None] + 1) % k; F.append((np.stack([i, j, j + k, i + k], -1).reshape(-1, 4) + off)); return off + m * k
def wood(P, par, rad):
    V, F, U = [], [], []; off = 0; r_ = np.random.default_rng(3); n1, n2, n3 = Noise(31, 2.2), Noise(32, 7), Noise(33, 22)
    def bark(p, r, a, s):
        c = np.cos(a)[None] * r[:, None]; q = np.stack([c, np.sin(a)[None] * r[:, None], np.repeat((s * .30)[:, None], len(a), 1)], -1); sh = q.shape[:2]; q = q.reshape(-1, 3); big = n1(q)[:, 0].reshape(sh); mid = n2(q)[:, 0].reshape(sh); fine = n3(q)[:, 0].reshape(sh)
        fur = 1 - np.abs(np.sin(a[None] * np.maximum(np.round(r[:, None] * 34), 4) + mid * 2.4 + 1.5 * np.sin(s[:, None] * 6 + a[None] * 3))) ** .6; z = p[:, 2:]
        root = np.clip((1.55 - z) / 1.7, 0, 1) ** 2.2 * (np.clip(np.cos(a[None] * 5 + 1.1 * np.sin(a[None] * 2)), -.3, 1) * 1.1 + .6); burl = .13 * np.exp(-((z - 1.9) / .35) ** 2) * np.exp(-((a[None] - 4.4) / .5) ** 2) + .10 * np.exp(-((z - 1.2) / .22) ** 2) * np.exp(-((a[None] - 5.4) / .35) ** 2)
        return r[:, None] * (1 + .13 * big + .05 * mid + root) + burl * (r[:, None] > .3) - np.minimum(r[:, None] * .11, .034) * fur + .010 * fine * np.minimum(1, r[:, None] / .2)
    for c in chains(P, par, rad):
        r = rad[c].copy()
        if len(c) > 1 and c[0] != 0: r[0] = min(rad[c[0]], r[1] * 1.45)       # collar at the fork
        R = r[1 if len(r) > 1 else 0]; k, sub = (120, 9) if R > .3 else (44, 5) if R > .09 else (14, 3) if R > .03 else (6, 2); p, q = smooth(P[c], r, sub); p = p + (Noise(34, 9)(p) * .10 * q[:, None] if R < .3 else 0); off = tube(p, q, k, V, F, U, off, bark if R > .03 else None)
    return np.concatenate(V), np.concatenate(F), np.concatenate(U)
def outline(u, L):                                             # half width of an oak leaf, lobed; L = (lobes, phase, depth, fat)
    lob, ph, dep, fat = L; env = np.sin(np.pi * np.clip(u, 0, 1) ** 1.35) ** .72 * (.42 + .62 * u); w = np.abs(np.sin(np.pi * (lob * u ** 1.05 + ph))) ** .75; return fat * env * (1 - dep + dep * w) + .012 * (u < .06)
def leaves(base, tip, up, size, S, C, seed=0):
    """N leaves as (N, S*C, 3) local blades; returns blade, frame, uv, faces. S stations along, C across (odd)."""
    r = np.random.default_rng(seed); N = len(base); u = np.linspace(0, 1, S)[None, :, None]; c = np.linspace(-1, 1, C)[None, None]; J = lambda a, b: r.uniform(a, b, (N, 1, 1)); lob = J(3.2, 4.8); ph = J(0, 1); dep = J(.28, .52); fat = J(.36, .54)
    wl = outline(u, (lob, ph, dep, fat)); wr = outline(u, (lob + J(-.3, .3), ph + J(-.24, .24), dep, fat)); y = np.where(c < 0, wl, wr) * c; k = np.abs(y)
    x = u - .10 * dep * 0 + .22 * np.abs(c) * (u * (1 - u)) * 1.1; bend = J(-.55, .12); fold = J(.05, .55); z = bend * u ** 2 * .6 + fold * k + J(.0, .10) * np.sin(u * 9 + c * 2.2 + J(0, 6)) * np.abs(c) + J(-.25, .25) * u * y; bump = .010 * np.cos(np.pi * 2 * (7.5 * (u - .55 * k))) * np.minimum(1, k * 12); z = z + (bump if S > 12 else 0)
    blade = np.stack([x + 0 * y, y, z + 0 * y], -1) * size[:, None, None, None]; X = nrm(tip); Y = nrm(np.cross(up, X)); Z = np.cross(X, Y); fr = np.stack([X, Y, Z], 1)
    i = np.arange((S - 1))[:, None] * C + np.arange(C - 1)[None]; f = np.stack([i, i + 1, i + C + 1, i + C], -1).reshape(-1, 4); f = (f[None] + (np.arange(N) * S * C)[:, None, None]).reshape(-1, 4); uv = np.stack([np.broadcast_to(u, (N, S, C)), y], -1).reshape(-1, 2); return blade.reshape(N, S * C, 3), fr, uv, f
def place(P, par, rad, n=105000, seed=11):
    """Twigs and where every leaf sits."""
    r = np.random.default_rng(seed); id_ = np.where((rad < .016) & (np.arange(len(P)) > 40))[0]; cl = Noise(seed + 3, 1.7)(P[id_])[:, 0] + .6 * Noise(seed + 4, .75)(P[id_])[:, 1]; pr = np.exp(.55 * cl); tw = r.choice(id_, n // 7, p=pr / pr.sum()); o = P[tw] + (P[par[tw]] - P[tw]) * r.random((len(tw), 1)); d0 = nrm(P[tw] - P[par[tw]]); cen = np.array([0, 0, 6.2]); out = nrm(o - cen)
    d = nrm(d0 * .35 + out * .45 + nrm(r.standard_normal((len(tw), 3))) * .95 + np.array([0, 0, -.02])); L = r.uniform(.12, .46, len(tw)); bend = nrm(r.standard_normal((len(tw), 3))) * .25 + np.array([0, 0, -.18]); K = 5; s = np.linspace(0, 1, K); T = o[:, None] + (d[:, None] * s[None, :, None] + bend[:, None] * (s ** 2)[None, :, None]) * L[:, None, None]
    m = r.integers(5, 10, len(tw)); q = np.repeat(np.arange(len(tw)), m); f = np.clip(1 - r.random(len(q)) ** 1.6 * .85, 0, 1); f[np.r_[0, np.cumsum(m)[:-1]]] = 1.; ax = nrm(d + 2 * bend * f.mean()); a = r.uniform(0, 6.28, len(q)); e1 = nrm(np.cross(ax, [.1, .2, 1.])); e2 = np.cross(ax, e1); rd = e1[q] * np.cos(a)[:, None] + e2[q] * np.sin(a)[:, None]
    base = o[q] + (d[q] * f[:, None] + bend[q] * (f ** 2)[:, None]) * L[q][:, None]; tip = nrm(ax[q] * (.55 + .5 * f[:, None]) + rd * .85 + np.array([0, 0, -.22]) + r.standard_normal((len(q), 3)) * .2); up = nrm(np.array([0, 0, .9]) + out[q] * .45 + r.standard_normal((len(q), 3)) * .42 + rd * -.2); size = r.uniform(.072, .128, len(q)) * (.8 + .3 * f)
    return T, base, tip, up, size
if __name__ == '__main__':
    import time; t = time.time(); P, par, rad = grow(); print(len(P), rad.max(), P.min(0), P.max(0), (rad < .016).sum(), time.time() - t); V, F, U = wood(P, par, rad); print(V.shape, time.time() - t)

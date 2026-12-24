"""The fox: sculpted as a distance field, skinned to a code-driven skeleton, covered in simulated-by-rule fur.
Rest pose faces +x, z up, y left. Shoulder height is about 1 unit (0.4 m)."""
import numpy as np
from skimage.measure import marching_cubes
V = lambda *a: np.array(a, float)
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
def cap(p, a, b, r1, r2):
    d = b - a; h = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - h[..., None] * d, axis=-1) - (r1 + (r2 - r1) * h)
def ell(p, c, r):
    q = p - c; k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / np.square(r), axis=-1) + 1e-9; return k0 * (k0 - 1) / k1
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))

# --- skeleton (rest joints)
J = dict(pel=V(-.56, 0, 1.0), spi=V(-.1, 0, 1.04), che=V(.34, 0, 1.02), nek=V(.55, 0, 1.13), hed=V(.90, 0, 1.45), nos=V(1.36, 0, 1.40))
for s, n in ((1, 'L'), (-1, 'R')):
    J.update({f'f0{n}': V(.38, .115 * s, .92), f'f1{n}': V(.27, .125 * s, .62), f'f2{n}': V(.36, .12 * s, .27), f'f3{n}': V(.40, .12 * s, .05), f'f4{n}': V(.50, .12 * s, .035),
              f'h0{n}': V(-.54, .11 * s, .94), f'h1{n}': V(-.38, .14 * s, .62), f'h2{n}': V(-.70, .13 * s, .33), f'h3{n}': V(-.62, .13 * s, .05), f'h4{n}': V(-.52, .13 * s, .035),
              f'e0{n}': V(.885, .085 * s, 1.56), f'e1{n}': V(.86, .15 * s, 1.86)})
TAIL = [V(-.76, 0, 1.04), V(-1.02, 0, .98), V(-1.30, 0, .84), V(-1.58, 0, .72), V(-1.84, 0, .68), V(-2.06, 0, .70)]
BONES = [('pel', 'pel', 'spi', .19), ('spi', 'spi', 'che', .19), ('che', 'che', 'nek', .20), ('nek', 'nek', 'hed', .14), ('hed', 'hed', 'nos', .13)]
for n in 'LR': BONES += [(f'f0{n}', f'f0{n}', f'f1{n}', .08), (f'f1{n}', f'f1{n}', f'f2{n}', .045), (f'f2{n}', f'f2{n}', f'f3{n}', .04), (f'f3{n}', f'f3{n}', f'f4{n}', .045), (f'h0{n}', f'h0{n}', f'h1{n}', .13), (f'h1{n}', f'h1{n}', f'h2{n}', .06), (f'h2{n}', f'h2{n}', f'h3{n}', .035), (f'h3{n}', f'h3{n}', f'h4{n}', .045), (f'e{n}', f'e0{n}', f'e1{n}', .05)]
SEG = {b[0]: (J[b[1]], J[b[2]], b[3]) for b in BONES}
for i in range(5): SEG[f't{i}'] = (TAIL[i], TAIL[i + 1], .08)
BN = list(SEG); BI = {b: i for i, b in enumerate(BN)}

def rot_eye(m):
    q = m - V(1.085, .108, 1.505); a = .55; b = .30; x = q[..., 0] * np.cos(a) - q[..., 1] * np.sin(a); y = q[..., 0] * np.sin(a) + q[..., 1] * np.cos(a); z = q[..., 2]; return np.stack([x * np.cos(b) + z * np.sin(b), y, -x * np.sin(b) + z * np.cos(b)], -1)
def sdf(p):
    m = p * V(1, 1, 1); m[..., 1] = np.abs(p[..., 1]); J_ = J
    d = ell(p, V(.33, 0, .98), V(.33, .185, .275)); d = smin(d, ell(p, V(-.08, 0, 1.03), V(.42, .165, .205)), .16); d = smin(d, ell(p, V(-.55, 0, 1.01), V(.27, .175, .225)), .14)
    d = smin(d, cap(p, V(.50, 0, 1.10), V(.86, 0, 1.42), .205, .145), .14)
    # head: broad skull, wedge muzzle, cheeks, brow
    h = ell(p, V(.945, 0, 1.485), V(.165, .142, .128)); h = smin(h, cap(p, V(1.02, 0, 1.45), V(1.315, 0, 1.408), .092, .044), .07)
    h = smin(h, ell(m, V(.955, .085, 1.42), V(.10, .075, .085)), .06); h = smin(h, cap(p, V(1.0, 0, 1.40), V(1.27, 0, 1.372), .06, .026), .04)
    h = smin(h, ell(m, V(1.035, .062, 1.548), V(.060, .040, .022)), .03)
    h = np.maximum(h, -ell(rot_eye(m), V(0, 0, 0), V(.031, .05, .0185)))   # eye socket
    d = smin(d, h, .07)
    # ears: thin triangular cups
    a, b = J['e0L'], J['e1L']; ax = (b - a) / np.linalg.norm(b - a); q = m - a; t = q @ ax; u = np.clip(t / .30, 0, 1); w = .108 * (1 - u) ** .66 * (1 + .12 * np.sin(u * 3.1)) + .003
    side = np.cross(ax, V(.86, .5, 0)); side /= np.linalg.norm(side); nrm = np.cross(side, ax); s_ = q @ side; n_ = q @ nrm
    cup = n_ * 1. + 4.0 * s_ ** 2 * 1.3; e = np.maximum(np.maximum(np.abs(s_) - w, np.abs(cup) - .013), np.maximum(t - .30, -t - .03)); d = smin(d, e, .025)
    for f, R in (('f', (.105, .062, .043, .040)), ('h', (.165, .088, .042, .038))):
        g = cap(m, J[f + '0L'], J[f + '1L'], R[0], R[1]); g = smin(g, cap(m, J[f + '1L'], J[f + '2L'], R[1], R[2]), .04); g = smin(g, cap(m, J[f + '2L'], J[f + '3L'], R[2], R[3]), .03)
        g = smin(g, ell(m, (J[f + '3L'] + J[f + '4L']) / 2 + V(.0, 0, .008), V(.085, .05, .042)), .03)
        for o in (-.028, 0, .028): g = smin(g, ell(m, J[f + '4L'] + V(.012 - abs(o) * .5, o, -.004), V(.032, .017, .024)), .012)
        d = smin(d, g, .07 if f == 'f' else .09)
    for i, (r1, r2) in enumerate([(.06, .075), (.075, .095), (.095, .10), (.10, .075), (.075, .025)]): d = smin(d, cap(p, TAIL[i], TAIL[i + 1], r1, r2), .05)
    return d

def weights(p):
    W = np.zeros((len(p), len(BN)))
    for i, b in enumerate(BN):
        a, c, r = SEG[b]; d = cap(p, a, c, r, r); w = np.exp(-np.maximum(d + .02, 0) / .032)
        if b[0] in 'fh' and b[-1] in 'LR' and b != 'hed': s = 1 if b[-1] == 'L' else -1; w = w * ss(-.01, .05, p[:, 1] * s) * ss(1.08, .82, p[:, 2])
        if b[0] == 'e': w = np.exp(-np.maximum(d, 0) / .02) * ss(1.54, 1.62, p[:, 2]) * (p[:, 1] * (1 if b[-1] == 'L' else -1) > 0) * 8
        if b[0] == 't': w = w * ss(-.70, -.80, p[:, 0])
        if b == 'pel': w = w * ss(-1.0, -.8, p[:, 0])
        if b == 'hed': w = w * ss(.80, .93, p[:, 0] * .8 + (p[:, 2] - 1.4) * .5 + .16) * 2
        W[:, i] = w
    W[W.sum(1) < 1e-9, 0] = 1; return W / W.sum(1, keepdims=True)

def color(p, n):
    """Red winter coat: russet back, white bib and cheeks, black stockings and ear backs, white tail tip."""
    x, y, z = p.T; rs = np.random.default_rng(1); org = np.tile(V(.62, .185, .035), (len(p), 1)); dk = V(.30, .075, .018); wh = V(.86, .80, .72); bl = V(.012, .010, .010)
    mix = lambda c, k, t: c * (1 - t[:, None]) + k * t[:, None]; j = rs.normal(0, .02, len(p))
    c = mix(org, dk, .45 * ss(1.15, 1.26, z + j) * ss(.6, .3, x) * ss(-.9, -.6, x)); c = mix(c, V(.42, .22, .11), .22 * ss(.02, .2, np.abs(y)) * ss(.0, -.6, x) * ss(-.9, -.6, x) * ss(1.2, 1.0, z))
    c = mix(c, wh, ss(.90, .82, z + j) * ss(.10, .04, np.abs(y) + j) * ss(-.7, -.4, x) * ss(.6, .3, x))
    bib = ss(.0, .06, (x - .47) * .75 - (z - 1.02) * .50 + .02 + j - np.abs(y) * .55) * ss(.75, .85, z); hd = x + (z - 1.45) * .3 > .86
    c = np.where(hd[:, None], c, mix(c, wh, bib))
    ln = 1.437 - .19 * np.clip(x - 1.0, 0, 1) + .012 * np.sin(x * 20); ck = ss(.0, .022, ln - z + j * .4) ; c = np.where(hd[:, None], mix(c, wh, ck), c)
    c = np.where((hd & (x > 1.27) & (z < 1.405))[:, None], wh, c); tear = ss(.016, .004, np.abs((z - 1.455) - (1.09 - x) * -.0 + (x - 1.10) * .33)) * ss(1.09, 1.12, x) * ss(1.24, 1.18, x) * ss(.02, .05, np.abs(y)); c = mix(c, V(.07, .03, .015), .8 * tear * hd); rim = ss(.048, .034, np.linalg.norm(np.stack([x - 1.088, (np.abs(y) - .10) * .8, (z - 1.505) * 1.35], 1), axis=1)); c = mix(c, V(.012, .008, .006), rim); lip = ss(.007, .003, np.abs(z - 1.372 - .10 * np.clip(1.12 - x, 0, .1))) * ss(1.06, 1.10, x); c = mix(c, V(.02, .012, .01), .85 * lip)
    leg = ss(.60, .44, z + j * 1.5) * (x > -.95) * (x < .7); c = mix(c, bl, leg)
    ear = ss(1.62, 1.68, z + j * .6); front = ss(.0, .35, n[:, 0] * .86 + np.sign(y) * n[:, 1] * .5); c = mix(c, bl, ear * (1 - front)); c = mix(c, V(.60, .50, .42), ear * front)
    c = mix(c, wh, ss(-1.70, -1.80, x + j * 2.5)); c = mix(c, dk * .6, .5 * ss(-1.35, -1.6, x + j * 3) * ss(-1.75, -1.65, x)); return np.clip(c * (1 + rs.normal(0, .10, len(p)))[:, None], .004, .95)

def build(hairs=90000, res=.0165, seed=0):
    lo, hi = V(-2.2, -.36, -.03), V(1.45, .36, 1.95); g = [np.arange(a, b, res) for a, b in zip(lo, hi)]; X = np.stack(np.meshgrid(*g, indexing='ij'), -1)
    D = np.concatenate([sdf(c) for c in np.array_split(X, 24)]); v, f, n, _ = marching_cubes(D, 0, spacing=(res,) * 3); v = v + lo; f = f[:, ::-1]
    e = .006; G = np.stack([sdf(v + V(*(e * (i == k) for i in range(3)))) - sdf(v - V(*(e * (i == k) for i in range(3)))) for k in range(3)], -1); n = G / np.linalg.norm(G, axis=1, keepdims=True)
    r = np.random.default_rng(seed); T = v[f]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); c = T.mean(1); ar = ar * (1 + 2.2 * (c[:, 0] > .82) + .8 * (c[:, 0] < -.8))
    fi = r.choice(len(f), hairs, p=ar / ar.sum()); b = r.dirichlet((1, 1, 1), hairs); root = (T[fi] * b[..., None]).sum(1); rn = (n[f[fi]] * b[..., None]).sum(1); rn /= np.linalg.norm(rn, axis=1)[:, None]
    x, y, z = root.T; k = np.abs(y)
    # hair length by region
    L = np.full(hairs, .115); L = np.where(x > .1, .115 + .075 * ss(.2, .6, x) * ss(1.45, .95, z), L); legf = ss(.75, .45, z) * (x > -.95); L = L * (1 - legf) + .030 * legf
    tl = ss(-.75, -1.0, x); L = L * (1 - tl) + tl * (.17 + .07 * np.sin(np.clip((-x - .8) / 1.2, 0, 1) * 3.1)); head = ss(.80, .95, x + (z - 1.45) * .4); hl = .062 - .045 * ss(1.0, 1.14, x); hl = np.where((x < 1.0) & (z < 1.47) & (k > .05), .105, hl); L = L * (1 - head) + hl * head
    ear = ss(1.60, 1.66, z); L = L * (1 - ear) + .026 * ear; L = np.where((ear > .5) & (rn[:, 0] > .3), .05, L); L = np.where(np.linalg.norm(np.stack([x - 1.09, (k - .10) * .8, (z - 1.506) * 1.25], 1), axis=1) < .040, .004, L); L = np.where(np.linalg.norm(root - V(1.36, 0, 1.40), axis=1) < .05, .002, L)
    L *= r.uniform(.65, 1.15, hairs)
    # flow direction
    fl = np.tile(V(-1, 0, -.28), (hairs, 1)); fl += legf[:, None] * V(.9, 0, -1.6); fl += tl[:, None] * V(-.2, 0, .15); hh = (head * (1 - ear))[:, None]; fl = fl * (1 - hh) + hh * np.stack([-np.ones(hairs), np.sign(y) * .35, -.25 - 1.0 * (z < 1.46)], 1); fl = fl * (1 - ear[:, None]) + ear[:, None] * np.stack([-.1 * np.ones(hairs), np.sign(y) * .25, np.ones(hairs)], 1)
    fl += (ss(.35, .6, x) * ss(1.3, 1.0, z) * (1 - head) * (1 - legf))[:, None] * V(.75, 0, -1.0)
    cl = np.floor(root / .035); ck = np.sin(cl @ V(12.9, 78.2, 37.7) + np.arange(3)[:, None] * 5.1) * 43758.5; ck = (ck - np.floor(ck)).T * 2 - 1
    fl += .28 * ck + r.normal(0, .16, (hairs, 3)); tan = fl - (fl * rn).sum(1)[:, None] * rn; tan /= np.linalg.norm(tan, axis=1)[:, None] + 1e-9
    lift = np.where(tl > .5, .62, .42) + .15 * r.random(hairs); lift = np.where(head > .5, .30, lift); lift = np.where(legf > .5, .25, lift)
    K = 5; s = np.linspace(0, 1, K); P = np.zeros((hairs, K, 3)); P[:, 0] = root - rn * .004; d0 = rn * (lift + .35)[:, None] + tan * .7; d1 = rn * (lift * .3)[:, None] + tan
    for i in range(1, K): d = d0 * (1 - s[i]) + d1 * s[i] + V(0, 0, -.10) * s[i]; d /= np.linalg.norm(d, axis=1)[:, None]; P[:, i] = P[:, i - 1] + d * (L / (K - 1))[:, None]
    return dict(v=v, f=f, vc=color(v, n), vw=weights(v), P=P, hc=color(root, rn), hw=weights(root), L=L, K=K)

# --- animation -----------------------------------------------------------
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])      # +a pitches the nose down
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def align(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c + 1e-9)
def ik(a, t, l1, l2, bend):
    d = t - a; D = min(np.linalg.norm(d), (l1 + l2) * .999); u = d / np.linalg.norm(d); x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = np.sqrt(max(l1 * l1 - x * x, 0)); q = np.cross(u, V(0, 1, 0)); q /= np.linalg.norm(q); return a + u * x + q * h * bend, a + u * D
nl = np.linalg.norm
STRIDE, DUTY = 1.55, .56
PH = {'fL': 0.0, 'hR': .05, 'fR': .5, 'hL': .55}   # trot: diagonal pairs
def gait(phase, amt=1.0, crouch=0.0, head=(0, 0, 0), ears=(0, 0), tail=(0, 0), breathe=0., sit=0., sink=0., lift=.24, stride=STRIDE, neck=0.):
    """Return {bone: 4x4} in fox space. phase in strides; amt 0 = standing, 1 = trotting."""
    w = 2 * np.pi * phase; bob = amt * .035 * np.cos(2 * w + .6) - crouch * .22 + breathe * .006; pit = amt * .035 * np.sin(2 * w + .2) - sit * .62
    piv = V(-.5, 0, 1.0); off = V(0, 0, bob - sit * .50); Rb = Ry(pit); sway = Rz(.045 * amt * np.sin(w))
    X = {}; body = lambda p, R: R @ (p - piv) + piv + off
    Rp = Rb @ sway; Rc = Ry(-amt * .04 * np.sin(2 * w + 1.4) + crouch * .10) @ Rb @ sway.T
    def M(R, a, b): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = b - R @ a; return m
    X['pel'] = M(Rp, piv, piv + off); sp = body(J['spi'], Rp); X['spi'] = M(.5 * (Rp + Rc), J['spi'], sp); U_, _, Vt = np.linalg.svd(X['spi'][:3, :3]); X['spi'] = M(U_ @ Vt, J['spi'], sp)
    ap = lambda m, p: m[:3, :3] @ p + m[:3, 3]; che = ap(X['spi'], J['che']); X['che'] = M(Rc, J['che'], che)
    Rn = Rz(head[0] * .45) @ Ry(neck + crouch * .55 + amt * .03 * np.sin(2 * w + 2.4)) @ Rc; nk = ap(X['che'], J['nek']); X['nek'] = M(Rn, J['nek'], nk)
    hd = ap(X['nek'], J['hed']); Rh = Rz(head[0]) @ Ry(head[1] + amt * .03 * np.sin(2 * w + 3.2)) @ Rx(head[2]); X['hed'] = M(Rh, J['hed'], hd)
    for n, s in (('L', 1), ('R', -1)): b = ap(X['hed'], J['e0' + n]); X['e' + n] = M(Rh @ Rz(ears[0] * s) @ Ry(ears[1]), J['e0' + n], b)
    foot = {}
    for f in 'fh':
        for n, s in (('L', 1), ('R', -1)):
            k = f + n; ph = (phase + PH[k]) % 1.0; R3 = J[f'{f}3{n}']; base = X['che'] if f == 'f' else X['pel']; hip = ap(base, J[f'{f}0{n}'])
            if ph < DUTY: u = ph / DUTY; fx = .5 - u; fz = 0; roll = .55 * ss(.72, 1, u)
            else: u = (ph - DUTY) / (1 - DUTY); e = u * u * (3 - 2 * u); fx = -.5 + e; fz = np.sin(np.pi * u) ** 1.1; roll = .55 * (1 - u) ** 2 + 1.0 * np.sin(np.pi * u) * (1 - u * .6)
            t = R3 + V(fx * stride * DUTY * amt - (.05 if f == 'h' else 0) * amt, 0, fz * lift * amt - sink * (1 - .0 * fz)); roll *= amt
            if sit and f == 'h': t = t + V(.16, .03 * s, 0) * sit
            if sit and f == 'f': t = t + V(-.13, 0, 0) * sit
            t = t + V({'fL': .07, 'fR': -.06, 'hL': -.12, 'hR': .08}[k] * (1 - amt), 0, 0)
            pa = J[f'{f}2{n}'] - R3; Rf = Ry(roll * (.9 if f == 'f' else .8)); wr = t + Rf @ pa; l1 = nl(J[f'{f}1{n}'] - J[f'{f}0{n}']); l2 = nl(J[f'{f}2{n}'] - J[f'{f}1{n}'])
            kn, wr2 = ik(hip, wr, l1, l2, 1 if f == 'f' else -1); t = t + (wr2 - wr)
            for i, (a, b) in enumerate(((hip, kn), (kn, wr2), (wr2, t))): r0 = J[f'{f}{i}{n}']; r1 = J[f'{f}{i + 1}{n}']; X[f'{f}{i}{n}'] = M(align(r1 - r0, b - a), r0, a)
            X[f'{f}3{n}'] = M(Ry(roll * .9), R3, t); foot[k] = (t, ph < DUTY)
    p = ap(X['pel'], TAIL[0]); R = Rp
    for i in range(5): R = R @ Rz(.10 * amt * np.sin(w - i * .7) + tail[0] * .22) @ Ry(.05 * amt * np.sin(2 * w - i * .8) + tail[1] * (.12 + .05 * i) + sit * (.16 if i else .2)); X[f't{i}'] = M(R, TAIL[i], p); p = ap(X[f't{i}'], TAIL[i + 1])
    return X, foot
def skin(X, P, W):
    M = np.stack([X[b] for b in BN]); A = np.tensordot(W, M, (1, 0)); s = P.shape
    if P.ndim == 2: return np.einsum('nij,nj->ni', A[:, :3, :3], P) + A[:, :3, 3]
    return np.einsum('nij,nkj->nki', A[:, :3, :3], P) + A[:, None, :3, 3]

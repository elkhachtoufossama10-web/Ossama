"""Finishing in numpy: light shafts marched through the tree's shadow, bloom, lens falloff, film response, grain."""
import numpy as np, math
from numba import njit, prange
from scipy.ndimage import gaussian_filter, zoom
import valley as Vl
S = Vl.SUN; U = np.array([S[1], -S[0], 0]) / math.hypot(S[0], S[1]); Wv = np.cross(S, U); CELL, NG = .055, 420
def shade(P):                                                  # how many leaves stand between a point and the sun
    q = P - np.array([0, 0, 6.]); i = ((q @ U) / CELL + NG / 2).astype(int); j = ((q @ Wv) / CELL + NG / 2).astype(int); k = (i >= 0) & (j >= 0) & (i < NG) & (j < NG); m = np.zeros((NG, NG), np.float32); np.add.at(m, (j[k], i[k]), 1.); return gaussian_filter(m, .7)
@njit(fastmath=True, parallel=True)
def shafts(eye, R, tanx, W, H, Z, M, N, S, U, V, t, sig):
    out = np.zeros((H, W, 2), np.float32); n = 90; gg = .74
    for r in prange(W * H):
        j = r // W; i = r % W; a = (2 * (i + .5) / W - 1) * tanx; b = (1 - 2 * (j + .5) / H) * tanx * H / W; l = math.sqrt(1 + a * a + b * b); d0 = (R[0, 0] * a + R[0, 1] * b - R[0, 2]) / l; d1 = (R[1, 0] * a + R[1, 1] * b - R[1, 2]) / l; d2 = (R[2, 0] * a + R[2, 1] * b - R[2, 2]) / l
        zm = min(Z[j, i] * l, 135.); mu = d0 * S[0] + d1 * S[1] + d2 * S[2]; ph = .28 * (1 - gg * gg) / (1 + gg * gg - 2 * gg * mu) ** 1.5 + .25; T = 1.; L = 0.; st = zm / n; o = ((i * 0.754877666 + j * 0.569840296) % 1.)
        for k in range(n):
            s = (k + o) * st; x = eye[0] + d0 * s; y = eye[1] + d1 * s; z = eye[2] + d2 * s
            nz = Vl.tri(N, (x + 1.1 * t) / 9., (y - .5 * t) / 9., z / 4. + .03 * t) + .5 * Vl.tri(N, (x + 1.3 * t) / 3.6 + 5, y / 3.6, z / 1.8); gz = -.12 * x * (x > 0) - .09 * max(-y, 0.); rho = sig * (max(0., .55 + .55 * nz) * math.exp(-max(z - gz, 0.) / 7.) * 1.3 + .25)
            c = 0.; w = x * S[0] + y * S[1]
            if x * x + y * y < 14000: u_ = (x * U[0] + y * U[1]) / .055 + 210; v_ = (x * V[0] + y * V[1] + (z - 6) * V[2]) / .055 + 210; c = Vl.bil(M, u_, v_) if (0 < u_ < 418 and 0 < v_ < 418) else 0.
            lit = math.exp(-.55 * c * max(0., min(1., (6 - w) / 9.))); tr = math.exp(-rho * st); L += T * (1 - tr) * lit * ph; T *= tr
        out[j, i, 0] = L; out[j, i, 1] = T
    return out
def film(x):                                                   # soft shoulder, slightly lifted toe
    x = np.maximum(x, 0); a = x * (2.9 * x + .025) / (x * (2.94 * x + .52) + .20); return np.clip(a, 0, 1)
def bokeh(img, z, lens):                                       # what is already far out of focus carries no detail, only sampling noise: smooth it inside its own blur disc
    from scipy.ndimage import median_filter
    foc, fs = lens; h, w = z.shape; coc = median_filter((.085 / fs) * np.abs(z - foc) / np.maximum(z, .02) * .085 / max(foc - .085, .02) / .036 * w, 7)
    for s in (2.5, 6, 13, 28):
        k = (coc > s * 4).astype(np.float32)
        if k.mean() < .002: continue
        d = gaussian_filter(k, s) + 1e-4; m = np.clip(coc / (s * 7) - 1, 0, 1) * k; m = gaussian_filter(m, s) / d * np.clip(coc / (s * 4) - 1, 0, 1); b = np.stack([gaussian_filter(np.minimum(img[..., c], 30) * k, s) / d for c in range(3)], -1); img = img * (1 - m[..., None]) + b * m[..., None]
    return img
def finish(img, z, cam, t, M, f, lens, ex=.92, W=1920, H=1080, sig=.0010, tree=True):
    h, w = z.shape; eye, R = cam; z = np.minimum(np.nan_to_num(z, nan=1e4, posinf=1e4), 1e4); img = bokeh(img, z, lens); z = np.minimum(z, 1e4); q = 4; zs = np.minimum.reduce([z[a:h // q * q:q, b:w // q * q:q] for a in (0, 2) for b in (0, 2)]) if False else z[2:h // q * q:q, 2:w // q * q:q]
    Vl.draw(np.array([0.]), np.array([-60.])) if not Vl._c else 0; s = shafts(np.array(eye, float), np.array(R, float), 18 / 85, w // q, h // q, zs.astype(np.float64), M.astype(np.float32), Vl._c['N'], S, U, Wv, t, sig); s = np.stack([gaussian_filter(s[..., k], 1.2) for k in (0, 1)], -1)
    foc, fs = lens; k = (.085 / fs * np.abs(zs - foc) / np.maximum(zs, .02) * .085 / max(foc - .085, .02) / .036 * w > 40).astype(np.float32)[:s.shape[0], :s.shape[1]]
    if k.mean() > .02: k = (gaussian_filter(k, 1.5) > .5).astype(np.float32); g = gaussian_filter(k, 9) + 1e-4; s = s * (1 - k[..., None]) + k[..., None] * np.stack([gaussian_filter(s[..., c] * k, 9) / g for c in (0, 1)], -1)
    s = np.stack([zoom(s[..., k], (h / s.shape[0], w / s.shape[1]), order=1) for k in (0, 1)], -1)
    img = img * s[..., 1:] + s[..., :1] * Vl.SUNC * .50 + (1 - s[..., 1:]) * Vl.AMB * .7
    if (h, w) != (H, W): img = np.stack([zoom(img[..., k], (H / h, W / w), order=3) for k in range(3)], -1)
    img = np.clip(img, 0, 60); k = W / 1920; hot = np.clip(img, 0, 14); bl = sum(np.stack([gaussian_filter(hot[..., c], g * k) for c in range(3)], -1) * a for g, a in ((3, .035), (14, .030), (60, .035))); img = img * .90 + bl
    yy, xx = np.mgrid[0:H, 0:W]; r2 = ((xx / W - .5) ** 2 + ((yy / H - .5) * H / W) ** 2) / .33; img = img * (1 - .30 * r2)[..., None]
    c = film(img * ex * np.array([1.045, 1., .885])); l = c @ [.2126, .7152, .0722]; c = l[..., None] + (c - l[..., None]) * 1.06; sh = (1 - np.clip(l * 2.2, 0, 1))[..., None]; c = c + sh * np.array([-.002, .001, .005]) + .003; c = np.clip(c, 0, 1) ** (1 / 2.2)
    g = np.random.default_rng(1000 + f); a = gaussian_filter(g.standard_normal((H, W)), .62 * k); a /= a.std(); b = gaussian_filter(g.standard_normal((H, W, 3)), (.7 * k, .7 * k, 0)); b /= b.std(); l = c.mean(-1, keepdims=True); return np.clip(c + (a[..., None] * .8 + b * .35) * .0095 * (.45 + 1.1 * np.sqrt(np.clip(l * (1 - l), 0, 1))), 0, 1)

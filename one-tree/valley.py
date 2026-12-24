"""The misty valley: a numba ray-marcher over an eroded height field, conifer canopy, and a drifting volume of fog.
Everything further than ~60 m from the tree is drawn here and handed to Cycles as the world (light, bokeh, refraction)."""
import numpy as np, math
from numba import njit, prange
SUN_AZ, SUN_EL = math.radians(-60), math.radians(10.)          # azimuth measured from +y towards +x
SUN = np.array([math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)])
SUNC = np.array([1.0, .66, .36]) * 5.9; SKY_LO = np.array([.74, .64, .56]); SKY_HI = np.array([.17, .31, .58]); AMB = np.array([.145, .240, .355])
L, G = 26000., 2048; X0, Y0 = -13000., -3000.                  # height grid
def vnoise(n, f, rng):                                         # tileable value noise, cubic zoom through the spectrum
    a = rng.standard_normal((n, n)); F = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(F, F)); return a, k
def terrain(seed=5):
    r = np.random.default_rng(seed); x = X0 + (np.arange(G) + .5) * L / G; y = Y0 + (np.arange(G) + .5) * L / G; X, Y = np.meshgrid(x, y)
    def octv(cells):
        n = cells + 3; g = r.uniform(-1, 1, (n, n)); from scipy.ndimage import map_coordinates; u = np.linspace(1, cells + 1, G); return map_coordinates(g, np.meshgrid(u, u, indexing='ij'), order=3)
    warp = octv(14) * 700, octv(14) * 700; h = 0; amp = 1.; w = 1.
    from scipy.ndimage import map_coordinates
    for c in (7, 14, 29, 61, 127, 260):                        # ridged multifractal, warped
        n = octv(c); n = map_coordinates(n, [np.arange(G)[:, None] + warp[0] * G / L * .8, np.arange(G)[None, :] + warp[1] * G / L * .8], order=1, mode='reflect'); rd = 1 - np.abs(n) * 1.55; rd = np.clip(rd, 0, 1) ** 2; h = h + amp * rd * w; w = np.clip(rd * 1.6, 0, 1); amp *= .47
    D = np.hypot(X, Y); s = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
    peak = 190 + 300 * s(700, 5200, D) + 640 * s(5000, 14000, D); H = -300 + h * peak * .74
    val = np.exp(-((X + 250 - .22 * Y) / (420 + .10 * np.abs(Y))) ** 2); H = H - val * (H + 300) * .72   # the valley axis runs away from us
    for cx, cy, sx, sy, top in ((-210, 820, 230, 120, -118), (330, 1450, 300, 170, -112), (-520, 2300, 420, 260, -78), (150, 3300, 600, 300, -70)): e = np.exp(-(((X - cx) / sx) ** 2 + ((Y - cy + .25 * (X - cx)) / sy) ** 2)); H = np.maximum(H, H * (1 - e) + (top + 34 * octv(120)) * e)
    return H.astype(np.float32)
def shadow(H):                                                 # height below which a column is in terrain shadow
    from scipy.ndimage import shift
    cell = L / G; S = H.copy(); st = 1.
    for i in range(9):
        d = 2 ** i; S = np.maximum(S, shift(S, (-SUN[1] / math.hypot(*SUN[:2]) * d, -SUN[0] / math.hypot(*SUN[:2]) * d), order=1, mode='nearest') - d * cell * math.tan(SUN_EL))
    return S.astype(np.float32)
def noise3(n=96, seed=2):
    from scipy.ndimage import gaussian_filter
    a = np.random.default_rng(seed).standard_normal((n, n, n)); a = gaussian_filter(a, 1.1, mode='wrap'); a = (a - a.mean()) / a.std(); return a.astype(np.float32)
@njit(fastmath=True, inline='always')
def bil(A, x, y):
    n = A.shape[0]; x = min(max(x, 0.), n - 1.001); y = min(max(y, 0.), n - 1.001); i = int(x); j = int(y); fx = x - i; fy = y - j; return (A[j, i] * (1 - fx) + A[j, i + 1] * fx) * (1 - fy) + (A[j + 1, i] * (1 - fx) + A[j + 1, i + 1] * fx) * fy
@njit(fastmath=True, inline='always')
def tri(N, x, y, z):
    n = N.shape[0]; i = math.floor(x); j = math.floor(y); k = math.floor(z); fx = x - i; fy = y - j; fz = z - k; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz); i %= n; j %= n; k %= n; a = (i + 1) % n; b = (j + 1) % n; c = (k + 1) % n
    return ((N[i, j, k] * (1 - fx) + N[a, j, k] * fx) * (1 - fy) + (N[i, b, k] * (1 - fx) + N[a, b, k] * fx) * fy) * (1 - fz) + ((N[i, j, c] * (1 - fx) + N[a, j, c] * fx) * (1 - fy) + (N[i, b, c] * (1 - fx) + N[a, b, c] * fx) * fy) * fz
@njit(fastmath=True, inline='always')
def h2(i, j, k): n = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return n - math.floor(n)
@njit(fastmath=True)
def canopy(x, y, N):                                           # one conifer or round crown per cell: height above ground, tone
    c = 11.; i0 = math.floor(x / c); j0 = math.floor(y / c); best = 0.; tone = .5
    dens = tri(N, x / 260., y / 260., 3.3) + .6 * tri(N, x / 90., y / 90., 9.3)
    for di in range(-1, 2):
        for dj in range(-1, 2):
            i = i0 + di; j = j0 + dj; r = h2(i, j, 1.)
            if r * 2.6 - 1.45 > dens: continue
            px = (i + .15 + .7 * h2(i, j, 2.)) * c; py = (j + .15 + .7 * h2(i, j, 3.)) * c; H = 10 + 17 * h2(i, j, 4.) ** 1.3; R = H * (.17 + .08 * h2(i, j, 5.)); d = math.hypot(x - px, y - py) / R
            if h2(i, j, 6.) < .74: a = math.atan2(y - py, x - px); q = H * (1 - d * (1 + .22 * math.sin(a * 5 + H * 9) + .12 * math.sin(a * 11 + H)))
            else: q = H * .8 * math.sqrt(max(0., 1 - (d / 1.7) ** 2)) * (1 + .13 * tri(N, x * .9, y * .9, H))
            if q > best: best = q; tone = h2(i, j, 7.)
    return best, tone
@njit(fastmath=True)
def dens(x, y, z, N, t, lo):
    if z > 420: return 9e-6 * math.exp(-z / 1500.)
    wx = x + 3.2 * t; wy = y - 1.4 * t; a = tri(N, wx / 420., wy / 420., 1.7 + t * .004) ; b = tri(N, wx / 150., wy / 150., z / 90. + t * .012)
    top = -186 + 58 * a + 40 * b + .012 * min(y, 7000.); d = (top - z) / 60.; e = 1 / (1 + math.exp(-d * 2.6)); rho = .0030 * e
    if lo == 0 and e > .02 and e < .985: n = tri(N, wx / 52., wy / 52., z / 34. + t * .03) + .55 * tri(N, wx / 21. + 9, wy / 21., z / 15. + t * .05) + .3 * tri(N, wx / 9., wy / 9. + 5, z / 7.); rho *= max(0.03, 1 + 1.05 * n)
    wisp = tri(N, wx / 210. + 40, wy / 330., z / 60.) + .5 * tri(N, wx / 70., wy / 90., z / 28.); rho += .00085 * max(0., wisp - .35) * math.exp(-max(z + 110, 0.) / 70.)
    return rho + 6.0e-5 * math.exp(-max(z + 100, 0.) / 260.) + 9e-6 * math.exp(-max(z, 0.) / 1500.)
@njit(fastmath=True)
def sky(dx, dy, dz, S, SC, LO, HI, N, out):
    mu = dx * S[0] + dy * S[1] + dz * S[2]; e = max(dz, 0.); k = math.exp(-e * 6.5); gl = math.exp(-(1 - mu) * 7.) * 1.05 + math.exp(-(1 - mu) * 60.) * 2.4
    c = 0.
    if dz > .012: u = dx / (dz + .10) * 1.7; v = dy / (dz + .10) * 1.7; n = tri(N, u * .55, v * 2.1, .3) + .5 * tri(N, u * 1.3 + 7, v * 5., 5.3) + .27 * tri(N, u * 3.1, v * 11., 2.3); c = max(0., min(1., (n - .25) * .55)) * min(1., (dz - .012) * 14)
    for q in range(3): b = HI[q] * (1 - k) + LO[q] * k * (.62 + .38 * mu); w = SC[q] / SC[0]; out[q] = b + gl * w * (.35 + .65 * k); out[q] = out[q] * (1 - .55 * c) + c * .55 * (LO[q] * .75 + 1.1 * gl * w + .25 * w)
@njit(fastmath=True, parallel=True)
def march(az, el, H, SH, N, S, SC, LO, HI, AM, t, org, q0):
    W = az.shape[0]; Hh = el.shape[0]; out = np.zeros((Hh, W, 3), np.float32); cell = 26000. / H.shape[0]
    for r in prange(Hh * W):
        j = r // W; i = r % W; ce = math.cos(el[j]); dx = math.sin(az[i]) * ce; dy = math.cos(az[i]) * ce; dz = math.sin(el[j]); s3 = np.zeros(3); T = 1.; c0 = 0.; c1 = 0.; c2 = 0.; mu = dx * S[0] + dy * S[1] + dz * S[2]
        g = .72; ph = .30 * (1 - g * g) / (1 + g * g - 2 * g * mu) ** 1.5 * .5 + .24; d = 45. * (1 + .02 * h2(i, j, 8.)); hit = False; kh = 0.; tone = 0.; pd = d
        while d < 23000. and T > .004:
            x = org[0] + dx * d; y = org[1] + dy * d; z = org[2] + dz * d; st = max(5., d * .0105) * q0; gx = (x + 13000.) / cell; gy = (y + 3000.) / cell; hg = bil(H, gx, gy)
            if z > 1300 and dz > 0: break
            if z < hg + 30 and d > 160:
                if d < 9000: kh, tone = canopy(x, y, N); fade = max(0., min(1., (420 - hg) / 200.)); kh *= fade
                else: kh = 0.
                if z < hg + kh:
                    a = pd; b = d                              # refine the crossing
                    for _ in range(7):
                        m = .5 * (a + b); x = org[0] + dx * m; y = org[1] + dy * m; z = org[2] + dz * m; hg = bil(H, (x + 13000.) / cell, (y + 3000.) / cell)
                        if d < 9000: kh, tone = canopy(x, y, N); kh *= max(0., min(1., (420 - hg) / 200.))
                        if z < hg + kh: b = m
                        else: a = m
                    hit = True
                elif z < hg + 30: st = min(st, max(2.2, d * .0022) * q0)
            rho = dens(x, y, z, N, t, 0); tau = rho * st; tr = math.exp(-tau)
            if tau > 1e-6:
                od = 0.; ls = 14.
                for _ in range(5): od += dens(x + S[0] * ls, y + S[1] * ls, z + S[2] * ls, N, t, 1) * ls * 1.0; ls *= 2.0
                sh = bil(SH, gx, gy); lit = max(0., min(1., (z - sh) / 45. + .5)); sun = lit * (.74 * math.exp(-od * .80) + .26 * math.exp(-od * .12)) * ph; up = max(.30, min(1., .45 + (z + 190) / 190.)); w = T * (1 - tr)
                c0 += w * (SC[0] * sun * .55 + AM[0] * up); c1 += w * (SC[1] * sun * .55 + AM[1] * up); c2 += w * (SC[2] * sun * .55 + AM[2] * up); T *= tr
            if hit: break
            pd = d; d += st
        if hit:
            e = 1.6 if kh > .5 else 14.
            def_h = lambda a, b: 0.
            if kh > .5: kx = canopy(x + e, y, N)[0] - canopy(x - e, y, N)[0]; ky = canopy(x, y + e, N)[0] - canopy(x, y - e, N)[0]
            else: kx = 0.; ky = 0.
            nx = -(bil(H, (x + e + 13000.) / cell, (y + 3000.) / cell) - bil(H, (x - e + 13000.) / cell, (y + 3000.) / cell) + kx); ny = -(bil(H, (x + 13000.) / cell, (y + e + 3000.) / cell) - bil(H, (x + 13000.) / cell, (y - e + 3000.) / cell) + ky); nz = 2 * e; l = math.sqrt(nx * nx + ny * ny + nz * nz); nd = (nx * S[0] + ny * S[1] + nz * S[2]) / l
            sh = bil(SH, (x + 13000.) / cell, (y + 3000.) / cell); lit = max(0., min(1., (z - sh) / 30. + .6)) * max(0., nd * .85 + .10)
            m = tri(N, x / 17., y / 17., 6.) * .5 + tri(N, x / 6., y / 6., 2.) * .3
            if kh > .5: v = (.6 + .8 * tone) * (.45 + .55 * min(1., kh / 14.)); a0 = .030 * v; a1 = .042 * v; a2 = .018 * v
            else: g_ = max(0., min(1., .5 + m)); rk = max(0., min(1., (.86 - nz / l) * 6)); a0 = (.075 + .03 * g_) * (1 - rk) + .10 * rk; a1 = (.080 + .02 * g_) * (1 - rk) + .088 * rk; a2 = (.040 + .015 * g_) * (1 - rk) + .076 * rk
            c0 += T * a0 * (SC[0] * lit + AM[0] * (.5 + .5 * nz / l)); c1 += T * a1 * (SC[1] * lit + AM[1] * (.5 + .5 * nz / l)); c2 += T * a2 * (SC[2] * lit + AM[2] * (.5 + .5 * nz / l))
        elif T > .004: sky(dx, dy, dz, S, SC, LO, HI, N, s3); c0 += T * s3[0]; c1 += T * s3[1]; c2 += T * s3[2]
        out[j, i, 0] = c0; out[j, i, 1] = c1; out[j, i, 2] = c2
    return out
_c = {}
def draw(az, el, t=0., org=(0., -45., 8.), q=1.):
    if not _c: _c['H'] = terrain(); _c['S'] = shadow(_c['H']); _c['N'] = noise3()
    return march(np.radians(az), np.radians(el), _c['H'], _c['S'], _c['N'], SUN, SUNC, SKY_LO, SKY_HI, AMB, float(t), np.array(org), float(q))
PAZ, PEL = (-22., 22.), (-17., 13.)                            # the sharp patch behind the tree
def patch(t=0., ppd=60, q=1.): w, h = int((PAZ[1] - PAZ[0]) * ppd), int((PEL[1] - PEL[0]) * ppd); return draw(PAZ[0] + (np.arange(w) + .5) / ppd, PEL[0] + (np.arange(h) + .5) / ppd, t, q=q)
def dome(t=0., h=400): return draw((np.arange(2 * h) + .5) / (2 * h) * 360 - 180, (np.arange(h) + .5) / h * 180 - 90, t, q=2.)
def view(c, ex=1.): c = np.clip(c * ex, 0, None); return np.clip((c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14), 0, 1) ** (1 / 2.2)
if __name__ == '__main__':
    import time, sys; from PIL import Image; t = time.time(); draw(np.array([0.]), np.array([0.])); print('jit', time.time() - t); t = time.time(); p = patch(0, int(sys.argv[2]) if len(sys.argv) > 2 else 14); print(p.shape, time.time() - t, p.mean((0, 1)), np.percentile(p, [1, 50, 99])); Image.fromarray((view(p[::-1], .75) * 255).astype(np.uint8)).save(sys.argv[1])

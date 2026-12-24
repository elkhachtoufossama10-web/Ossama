"""2D finishing at 1920 wide: aerial haze, 3D-tracked snowfall, breath, paw spray, glow, grade, grain, titles."""
import numpy as np
from scipy.ndimage import gaussian_filter as G, zoom, minimum_filter as minf, maximum_filter as maxf
from PIL import Image, ImageDraw, ImageFont
import look, nature as N
ss = N.ss; FW, FH = 1920, 804
class Cam:
    def __init__(s, eye, tgt, lens): s.e = np.array(eye, float); d = np.array(tgt, float) - s.e; s.f = d / np.linalg.norm(d); r = np.cross(s.f, [0, 0, 1.]); s.r = r / np.linalg.norm(r); s.u = np.cross(s.r, s.f); s.k = lens / 36 * FW
    def proj(s, P): q = np.asarray(P) - s.e; z = q @ s.f; zz = np.maximum(z, 1e-3); return FW / 2 + q @ s.r / zz * s.k, FH / 2 - q @ s.u / zz * s.k, z
    def rays(s): X, Y = np.meshgrid((np.arange(FW) + .5 - FW / 2) / s.k, (FH / 2 - np.arange(FH) - .5) / s.k); d = s.f + X[..., None] * s.r + Y[..., None] * s.u; return d / np.linalg.norm(d, axis=-1, keepdims=True)
def splat(img, zb, x, y, z, rad, vx, vy, a, col):
    """Additive soft streaks with depth test."""
    H, W = zb.shape; o = np.argsort(-z)
    for i in o:
        r = rad[i]; hx = abs(vx[i]) / 2 + r * 1.2 + 1; hy = abs(vy[i]) / 2 + r * 1.2 + 1; x0, x1, y0, y1 = int(max(0, x[i] - hx)), int(min(W, x[i] + hx + 1)), int(max(0, y[i] - hy)), int(min(H, y[i] + hy + 1))
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.ogrid[y0:y1, x0:x1]; dx = xx - x[i]; dy = yy - y[i]; L2 = vx[i] ** 2 + vy[i] ** 2 + 1e-6; t = np.clip((dx * vx[i] + dy * vy[i]) / L2, -.5, .5); d = np.hypot(dx - t * vx[i], dy - t * vy[i]); k = np.clip((r - d) / max(r * .95, .8) , 0, 1) * a[i] * (zb[y0:y1, x0:x1] > z[i]); img[y0:y1, x0:x1] += k[..., None] * col
def snowfall(img, zb, cam, pcam, t, dt, n, wind, box=26., size=.011, col=(1, 1, 1), seed=0, amp=.35, near=1.7, shutter=.4):
    r = np.random.default_rng(seed); p0 = r.random((n, 3)) * box; s = r.uniform(.6, 1.5, n); ph = r.uniform(0, 6.28, (n, 3)); w = np.array(wind, float)
    def pos(tt): return p0 + w * tt * (.75 + .35 * s)[:, None] + amp * np.sin(ph + tt * np.array([1.3, 1.1, .7]) * s[:, None]) * .5
    q = pos(t); c = cam.e + cam.f * box * .42; k = np.floor((q - c) / box + .5) * box; a = q - k; b = pos(t - dt * shutter) - k; x, y, z = cam.proj(a); bx, by, bz = pcam.proj(b); m = (z > near) & (bz > .2) & (x > -60) & (x < FW + 60) & (y > -60) & (y < FH + 60); x, y, z, bx, by = (v[m] for v in (x, y, z, bx, by)); rad = size * s[m] / z * cam.k * .8; blur = np.abs(1 / z - 1 / 7.) * 9.; R = np.maximum(np.hypot(rad, blur), .75); vx, vy = x - bx, y - by; L = np.hypot(vx, vy)
    al = np.clip(rad ** 2 / R ** 2, .0, 1) * R / (R + L * .30) * ss(near, near + 1.6, z) * ss(box * .92, box * .5, z); al = np.minimum(al * 1.25, .95); splat(img, zb, (x + bx) / 2, (y + by) / 2, z, R, vx, vy, al, np.array(col))
def spray(img, zb, cam, lands, phase, rate, col, n=70, vx0=1.0):
    P, A, S_ = [], [], []
    for (ph, x, y, z0) in lands:
        age = (phase - ph - .52) / rate   # thrown as the paw leaves the snow
        if 0 < age < .75: r = np.random.default_rng(int(ph * 1000) % 99991); v = np.stack([r.normal(vx0 * .3, .55, n), r.normal(0, .42, n), r.uniform(.5, 2.0, n)], 1); q = np.array([x, y, z0]) + r.normal(0, .05, (n, 3)) + v * age + np.array([0, 0, -2.6]) * age * age; k = q[:, 2] > z0 - .1; P.append(q[k]); A.append(np.full(k.sum(), 1 - age / .75)); S_.append(r.uniform(.002, .009, n)[k])
    if P: P = np.concatenate(P); x, y, z = cam.proj(P); R = np.maximum(np.concatenate(S_) / z * cam.k, .8); splat(img, zb, x, y, z, R, 0 * x, 0 * x, np.concatenate(A) * .75, np.array(col))
def breath(img, zb, cam, nose, fwd, t, col, period=1.5, k=1.):
    for i in range(3):
        age = t % period + i * period - .1
        if age < 0 or age > 2.4: continue
        birth = t - age; g = 1 - np.exp(-age * 1.8); P = nose(birth) + fwd(birth) * (.08 + .55 * g) + np.array([.05, 0, .16]) * age; x, y, z = cam.proj(P); R = (.05 + .24 * g) / z * cam.k; w = int(R * 2)
        x0, x1, y0, y1 = int(max(0, x - w)), int(min(FW, x + w)), int(max(0, y - w)), int(min(FH, y + w))
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; X, Y = (xx - x) / R, (yy - y) / R; nz = N.fbm(X * 1.6 + birth * 7, Y * 1.6 + age * .7, 5, 3); d = np.exp(-(X * X + Y * Y) * 1.5) * ss(.28, .75, nz) * ss(0, .15, age) * np.exp(-age * 1.35) * .85 * k; img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - d[..., None] * .5) + d[..., None] * np.array(col)
def stars(img, cov, d, t):
    r = np.random.default_rng(12); n = 5200; v = r.normal(size=(n, 3)); v[:, 2] = np.abs(v[:, 2]); v /= np.linalg.norm(v, axis=1)[:, None]; m = np.minimum(r.pareto(1.6, n) * .035 + .02, .6); f, rt, u = d[FH // 2, FW // 2], d[FH // 2, -1] - d[FH // 2, 0], d[0, FW // 2] - d[-1, FW // 2]; rt /= np.linalg.norm(rt); u = np.cross(rt, f); k = FW / 2 / (np.linalg.norm(np.cross(d[FH // 2, -1], f)) / (d[FH // 2, -1] @ f)); z = v @ f; ok = z > .1; x = FW / 2 + v @ rt / np.where(ok, z, 1) * k; y = FH / 2 - v @ u / np.where(ok, z, 1) * k; ok &= (x > 2) & (x < FW - 3) & (y > 2) & (y < FH - 3); L = np.zeros((FH, FW)); tw = 1 + .3 * np.sin(t * r.uniform(2, 7, n) + r.uniform(0, 6, n))
    xi, yi = x[ok].astype(int), y[ok].astype(int); fx, fy = x[ok] - xi, y[ok] - yi; a = (m * tw)[ok]
    for dx in (0, 1):
        for dy in (0, 1): np.add.at(L, (yi + dy, xi + dx), a * np.abs(1 - dx - fx) * np.abs(1 - dy - fy))
    img += (G(L, .6) * 2.2 * cov)[..., None] * np.array([.85, .93, 1.1])
def up(a, o=3): h, w = a.shape[:2]; return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((FW, FH), Image.LANCZOS)) for i in range(a.shape[2])], -1) if a.ndim == 3 else np.asarray(Image.fromarray(a).resize((FW, FH), Image.NEAREST))
def text(im, s, xy, size, a, font, anchor='mm', track=0):
    if a <= 0: return im
    f = ImageFont.truetype(font, size); L = Image.new('L', im.size, 0); d = ImageDraw.Draw(L)
    if track: 
        W = sum(d.textlength(c, f) + track for c in s) - track; x = xy[0] - W / 2
        for c in s: d.text((x, xy[1]), c, 255, f, anchor='lm'); x += d.textlength(c, f) + track
    else: d.text(xy, s, 255, f, anchor=anchor)
    m = np.asarray(L, np.float32) / 255 * a; g = np.asarray(im, np.float32); sh = G(m, 14) * .55; g = g * (1 - sh[..., None]); g = g * (1 - m[..., None]) + 250 * m[..., None]; return Image.fromarray(g.clip(0, 255).astype('u1'))
def finish(img, frame, ex=1., bloom=.10, sat=1.08, lift=(0, 0, 0), vig=.42, grain=.010, split=((.97, 1., 1.05), (1.03, 1., .96))):
    b = np.minimum(img, 12); lo = b[::4, ::4]; g = sum(np.stack([G(lo[..., c], s) for c in range(3)], -1) * w for s, w in ((3, .5), (12, .3), (45, .2))); g = np.stack([zoom(g[..., c], 4, order=1)[:FH, :FW] for c in range(3)], -1); x = img * (1 - bloom) + g * bloom * 1.4
    Y, X = np.mgrid[-1:1:FH * 1j, -1:1:FW * 1j]; x = x * (1 - vig * ((X * .8) ** 2 + (Y * .55) ** 2) ** 1.1)[..., None]; x = look.tone(x, ex); l = (x @ [.3, .59, .11])[..., None]; x = l + (x - l) * sat; x = x * (np.array(split[0]) * (1 - l) + np.array(split[1]) * l) + np.array(lift) * (1 - l); r = np.random.default_rng(frame); n = G(r.normal(0, 1, (FH, FW)), .6) * 1.6; x = x + (n * grain)[..., None] * (1 - .6 * l); return np.clip(x, 0, 1)

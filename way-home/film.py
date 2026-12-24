"""The Way Home: seven shots. python film.py <shot> [frames|--still t] ; frames are resumable."""
import sys, os, numpy as np, time, bpy, stage as S, fox, nature as N, post as P, look
from PIL import Image
ss, FPS, OUT = fox.ss, 24, os.environ.get('OUT', '/tmp/claude-0/s/086959425754/scratchpad/wh'); os.makedirs(OUT, exist_ok=True); lerp = lambda a, b, t: a + (b - a) * t
W, HH = int(os.environ.get('RW', 1280)), int(os.environ.get('RW', 1280)) * 67 // 160
def root(x, y, H, yaw=0, sink=.13, pitch=None):
    h = lambda a: float(H(np.array([a]), np.array([y]))[0]); c = np.cos(yaw); z0 = (h(x + .35 * c) + h(x - .55 * c)) / 2; pt = -np.arctan2(h(x + .35 * c) - h(x - .55 * c), .9); M = np.eye(4); M[:3, :3] = fox.Rz(yaw) @ fox.Ry(pt); M[:3, 3] = [x, y, z0 - sink]; return M
def hills(a=1.2, b=.25, seed=0): return lambda x, y: a * (N.fbm(x * .055 + 3, y * .055, 3, seed) - .45) * 2 + b * (N.fbm(x * .3, y * .3, 2, seed + 5) - .37)
sway = lambda t, k: np.array([N.fbm(np.array([t * .35 + k]), np.array([i * 9.1]), 3, 77)[0] - .44 for i in range(3)])
class Base:
    dur = 5; spp = 8; hairs = 170000; ex = 1.; ap = None; haze = (0, (1, 1, 1), (1, 1, 1)); sd = (0, 1, .1); rate = 1.85; x0 = 0; fin = {}; flakes = None; sink = .13
    def snow(s): return S.mat('snow', N.m_snow())
    def phase(s, t): return s.rate * t
    def xpos(s, t): return s.x0 + fox.STRIDE * s.phase(t)
    def lands(s, H, a=-6): L = N.landings(a, s.phase(s.dur) + 1, s.x0); return L, [(p, x, y, float(H(np.array([x]), np.array([y]))[0])) for p, x, y in L]
    def pre(s, t): pass
    def post(s, img, z, cam, pc, t): pass
    def words(s, im, t): return im
class A(Base):   # dusk valley
    dur = 5; hairs = 60000; spp = 8; x0 = -8.; rate = 1.55; sd = (-.40, 1, .135); ex = 1.0; haze = (.0007, (.34, .36, .56), (1.2, .56, .34)); flakes = dict(n=2600, wind=(-.5, 0, -.8), col=(1.1, .8, .65), size=.010)
    def build(s, sc):
        h0 = hills(1.4, .3, 1); s.H = H = lambda x, y: h0(x, y) * ss(-30, 0, np.abs(y) * 0 + 1) - .8 * ss(10, 60, y) * 2 ; m = s.snow(); N.ground(H, m, (-90, 90, -30, 190), .30, (-19, 13, -1)); s.tr = N.Trail(H, -19, 13, m); N.mountains(S.mat('mt', N.m_mount), 3, -20, 150, 260, 2300, (20, 160), 520.)
        pts = N.scatter(230, (-80, 80, 14, 150), lambda x, y, r: abs(x + 2 + .40 * y) > 11 + y * .12, 3, .55, 1.15) + [(-13.5, 5.5, .62), (-17, 9, .9), (12.5, 7.5, .8), (15.5, 11, 1.05), (9.8, 13, .5)]; N.forest(H, pts, 1)
        S.world(sc, N.sky_sun(s.sd, (.10, .17, .38), (.42, .36, .50), (1.35, .55, .26), 1.3, .62), 1.); S.sun(sc, s.sd, (1, .52, .27), 3.6, .02); s.f = S.Fox(s.hairs); s.L, s.L3 = s.lands(H, -9)
    def frame(s, t):
        X, _ = fox.gait(s.phase(t), 1, head=(.05, .05, 0), tail=(0, .1)); s.f.pose(X, root(s.xpos(t), 0, s.H, 0, s.sink)); s.tr.update(s.L, s.phase(t)); return (-1.5 + t * .10, -10.5 + t * .22, 2.7 - t * .05) + sway(t, 1) * .15, (-1.9 + t * .12, 10, .75), 28
    def post(s, img, z, cam, pc, t): P.spray(img, z, cam, s.L3, s.phase(t), s.rate, (1.2, .75, .5))
    def words(s, im, t): a = ss(1.0, 2.1, t) * (1 - ss(4.2, 4.9, t)); return P.text(im, 'THE WAY HOME', (960, 250), 74, a, '/usr/share/fonts/opentype/inter/InterDisplay-Light.otf', track=26)
class B(Base):   # trotting through golden forest
    dur = 4.5; spp = 8; x0 = -7; rate = 1.85; sd = (.90, -.12, .30); ex = .98; ap = 2.4; edge = 9; haze = (.0042, (.46, .47, .60), (1.5, .9, .55)); flakes = dict(n=3000, wind=(-.6, .1, -.7), col=(1.5, 1.1, .8), size=.010)
    def build(s, sc):
        s.H = H = hills(.7, .22, 4); m = s.snow(); N.ground(H, m, (-45, 60, -14, 90), .26, (-18, 17, 0)); s.tr = N.Trail(H, -18, 17, m)
        pts = N.scatter(150, (-42, 60, 9, 80), lambda x, y, r: True, 8, .45, 1.2); N.forest(H, pts, 5)
        S.world(sc, N.sky_sun(s.sd, (.16, .26, .50), (.62, .56, .62), (1.6, .92, .50), 1.2, .35), .95); S.sun(sc, s.sd, (1, .66, .38), 6.5, .012); s.f = S.Fox(s.hairs); s.L, s.L3 = s.lands(H, -6)
    def frame(s, t):
        p = s.phase(t); X, _ = fox.gait(p, 1, head=(-.10 * ss(2, 3, t) * (1 - ss(4, 5, t)), .04 + .10 * np.sin(t * 1.3), 0), ears=(.12 * np.sin(t * 2.1), 0), tail=(0, .05)); x = s.xpos(t); s.f.pose(X, root(x, 0, s.H, 0, s.sink), lambda q: np.array([-.35, 0, 0]) + .12 * np.sin(q[..., :1] * 9 + t * 11)); s.tr.update(s.L, p); s.focus = 5.0
        return (x + .9 - t * .10, -5.0, 1.05 + float(s.H(np.array([x]), np.array([-5.]))[0]) * .5) + sway(t, 3) * .14, (x + .15, 0, .80 + float(s.H(np.array([x]), np.array([0.]))[0]) * .8), 37
    def post(s, img, z, cam, pc, t): P.spray(img, z, cam, s.L3, s.phase(t), s.rate, (1.7, 1.2, .8), 34)
def noseat(o, root_, X): M = root_ @ X['hed']; return M[:3, :3] @ np.array([1.40, 0, 1.38]) + M[:3, 3]
class C(Base):   # close-up, last light
    dur = 4.5; hairs = 170000; spp = 9; sd = (-.30, .92, .30); ex = 1.0; ap = 2.0; haze = (.0035, (.20, .22, .38), (1.3, .70, .40)); flakes = dict(n=2600, wind=(.15, .1, -.45), col=(1.3, 1., .85), size=.009)
    def pose(s, t): look_ = ss(1.5, 2.7, t); b = .5 + .5 * np.sin(t * 4.2); return fox.gait(.03, 0, head=(-.22 + .30 * look_, .10 - .26 * look_, .06 * look_), ears=(.35 * ss(.7, .85, t) * (1 - ss(1.1, 1.4, t)) + .02 * np.sin(t * 3), -.05), breathe=b, neck=-.08 * look_)[0]
    def build(s, sc):
        s.H = H = hills(.5, .1, 9); m = s.snow(); N.ground(H, m, (-40, 50, -40, 60), .5); N.forest(H, N.scatter(90, (-60, 10, -40, 60), lambda x, y, r: np.hypot(x, y) > 17 and x < -2 and not 78 < np.degrees(np.arctan2(y, x)) < 134, 6, .5, 1.1), 9); S.world(sc, N.sky_sun(s.sd, (.14, .20, .42), (.46, .40, .54), (1.5, .72, .36), 1.3, .4), .60); S.sun(sc, s.sd, (1, .56, .28), 13., .03); S.sun(sc, (.55, -.80, .65), (1., .80, .68), 1.3, .4); s.f = S.Fox(s.hairs); s.R = root(0, 0, H, 0, .1)
    def frame(s, t):
        X = s.pose(t); bl = max(np.exp(-((t - 1.35) / .055) ** 2), np.exp(-((t - 3.7) / .06) ** 2)); s.f.blink = .42 + .58 * bl; s.f.pose(X, s.R, lambda q: .10 * np.sin(q[..., :1] * 7 + q[..., 2:] * 5 + t * 3.0) + np.array([-.08, 0, 0])); s.focus = 2.05
        return (3.0 - t * .05, -1.42, 1.40) + sway(t, 5) * .035, (1.00, -.02, 1.47 + .05 * ss(1.6, 3, t)), 60
    def post(s, img, z, cam, pc, t): P.breath(img, z, cam, lambda q: noseat(0, s.R, s.pose(q)), lambda q: (s.R @ s.pose(q)['hed'])[:3, 0], t + .6, (1.1, .82, .66), 1.5)
class D(Base):   # aurora over the frozen lake
    dur = 5; hairs = 90000; spp = 9; ex = 2.5; haze = (.0009, (.012, .035, .050), (.012, .06, .05)); flakes = dict(n=1300, wind=(.1, 0, -.35), col=(.22, .32, .36), size=.008)
    def build(s, sc):
        s.H = H = lambda x, y: hills(.6, .15, 12)(x, y) * .6 + 1.15 * ss(6.5, .5, y) - .55 + .0 * x; m = s.snow(); N.ground(H, m, (-60, 60, -20, 14), .20); g = 900; S.mesh('ice', [[-g, 2, 0], [g, 2, 0], [g, 260, 0], [-g, 260, 0]], [[0, 1, 2, 3]], S.mat('ice', N.m_ice)); N.mountains(S.mat('mt', N.m_mount), 11, -8, 150, 280, 2200, (15, 165), 560.); pts = [(x, y, z) for x, y, z in N.scatter(170, (-170, 170, 205, 250), lambda x, y, r: True, 4, .45, .95)] + [(-10, 1.5, .8), (-13.5, 3.5, 1.05), (11.5, 2.5, .95), (15, .5, .7), (-17, .5, .8)]; N.forest(lambda x, y: np.where(y > 100, 0, H(x, y)), pts, 11)
        S.world(sc, N.sky_aurora(0), 1.3); S.sun(sc, (-.3, .8, .75), (.40, 1., .62), .65, .4); s.f = S.Fox(s.hairs); s.R = root(-.2, 0, H, 1.05, .08); s.sc = sc
    def frame(s, t):
        S.world(s.sc, N.sky_aurora(t * 2.2, gain=1.25), 1.3); X, _ = fox.gait(.02, 0, head=(.30 * np.sin(t * .5) - .1, -.20, 0), ears=(.04 * np.sin(t * 2), 0), tail=(.5 * np.sin(t * 1.0), .15), breathe=np.sin(t * 4)); s.f.pose(X, s.R, lambda q: .10 * np.sin(q[..., :1] * 7 + t * 3)); h = float(s.H(np.array([0.]), np.array([-7.]))[0]); return (.9 - t * .10, -7.0 + t * .10, h + .62) + sway(t, 7) * .05, (.35, 6, h + 3.05), 24
class E(Base):   # storm
    dur = 4.5; x0 = -8; rate = 1.25; hairs = 90000; spp = 8; ex = 1.25; ap = 4; sd = (0, 1, .4); haze = (.041, (.17, .23, .33), (.22, .29, .40)); flakes = dict(n=11000, wind=(-3.5, 8.5, -1.6), col=(.62, .70, .80), size=.013, amp=1.2, box=20.); sink = .30
    def build(s, sc):
        s.H = H = hills(.9, .3, 15); m = s.snow(); N.ground(H, m, (-45, 40, -30, 40), .26, (-17, 6, -4)); s.tr = N.Trail(H, -17, 6, m); N.forest(H, N.scatter(60, (-50, 0, -30, 30), lambda x, y, r: abs(y) > 5.5, 5, .5, 1.1), 13, load=1.2); x, y, z = N.dirs(512); u = np.clip(z, -.1, 1)[..., None]; S.world(sc, np.array([.17, .23, .33]) * (1 + .8 * u), 1.); S.sun(sc, (-.5, .75, .5), (.72, .86, 1.), 1.5, .5); S.sun(sc, (.8, -.6, .5), (1, .86, .74), .55, .6); s.f = S.Fox(s.hairs, tint=(.95, .97, 1.0)); s.L, s.L3 = s.lands(H, -5)
    def frame(s, t):
        p = s.phase(t); g = N.fbm(np.array([t * 1.3]), np.array([0.]), 3, 5)[0]; X, _ = fox.gait(p, .92, crouch=.42, head=(-.12, .20 + .1 * g, .05), ears=(-.5, .45), tail=(1.1, .1), lift=.30); x = s.xpos(t); s.f.pose(X, root(x, 0, s.H, 0, s.sink), lambda q: np.array([-.40, .80, -.1]) * (.55 + .7 * g) + .28 * np.sin(q[..., :1] * 11 + q[..., 2:] * 6 - t * 27)); s.tr.update(s.L, p, .30); s.focus = 5.4; h = float(s.H(np.array([x]), np.array([0.]))[0])
        return (x + 5.6 - t * .16, -2.3, h + .95) + sway(t * 2.4, 9) * .22, (x + .2, .15, h + .72), 50
    def post(s, img, z, cam, pc, t):
        P.spray(img, z, cam, s.L3, s.phase(t), s.rate, (.7, .78, .88), 40)
        Y, X = np.mgrid[0:P.FH, 0:P.FW]; n = N.fbm(X * .0022 + t * 2.3, Y * .0050 - t * .5, 5, 4); n2 = N.fbm(X * .0045 + t * 4.1, Y * .011 - t * .9, 4, 14); k = (.55 * ss(.40, .75, n) + .30 * ss(.45, .8, n2))[..., None]; img[:] = img * (1 - k * .26) + np.array([.34, .42, .54]) * k * .26
class F(Base):   # sunrise ridge, reunion
    dur = 6.5; spp = 8; hairs = 120000; ex = .92; ap = 5.6; sd = (.10, 1, .125); haze = (.00042, (.46, .42, .64), (1.6, .78, .42)); flakes = dict(n=900, wind=(-.5, 0, -.35), col=(1.8, 1.2, .7), size=.008); T1 = 4.3; END = 1.5; gap = 2.86
    def phase(s, t): r = 1.5; T = s.T1; q = r * min(t, T - 1.4); u = np.clip((t - (T - 1.4)) / 1.4, 0, 1); q += r * 1.4 * (u - u ** 3 + u ** 4 / 2); return q
    def build(s, sc):
        s.x0 = -.6 - fox.STRIDE * s.phase(s.dur); s.H = H = lambda x, y: .28 * (N.fbm(x * .25, y * .25 + 7, 3, 3) - .45) - .020 * np.abs(y - .3) ** 2.1 - .9 * ss(1.5, 9, np.abs(y)); m = s.snow(); N.ground(H, m, (-60, 60, -26, 26), .22, (-14, 9, 0)); s.tr = N.Trail(H, -14, 9, m); N.mountains(S.mat('mt', N.m_mount), 21, -230, 300, 300, 2900, (5, 175), 1000., low=.10)
        cx, cy, f = N.gridmesh(np.linspace(-1500, 1500, 420), np.linspace(60, 2300, 420)); cz = -92 + 34 * N.fbm(cx / 95, cy / 95, 6, 31) + 26 * N.fbm(cx / 330, cy / 330, 3, 35); S.mesh('cloud', np.stack([cx, cy, cz], -1).reshape(-1, 3), f, S.mat('cloud', lambda nt, n, p, L: (setattr(p.inputs['Base Color'], 'default_value', (.92, .90, .93, 1)), setattr(p.inputs['Roughness'], 'default_value', 1), setattr(p.inputs['Specular IOR Level'], 'default_value', 0))))
        S.world(sc, N.sky_sun(s.sd, (.14, .24, .52), (.62, .46, .60), (1.9, .85, .42), 1.5, .45, (1.5, .8, .5), (.55, .42, .58), 9), 1.); S.sun(sc, s.sd, (1, .58, .30), 5.5, .012); S.sun(sc, (-.3, -1, .7), (.72, .78, 1), 1.0, 1.2); s.f = S.Fox(s.hairs); s.g = S.Fox(s.hairs // 2, 1, (.93, .90, .92)); s.L, s.L3 = s.lands(H, -4); s.x2 = -.6 + s.gap
    def frame(s, t):
        T = s.T1; p = s.phase(t); a = 1 - ss(T - .7, T + .1, t); n = ss(T + .2, T + 1.6, t); x = s.xpos(t) + n * .10; br = np.sin(t * 4); w = lambda q: np.array([-.22, .05, 0]) + .10 * np.sin(q[..., :1] * 8 + t * 6)
        X, _ = fox.gait(p, a, head=(0, .10 + .02 * br - .04 * n, .10 * n), ears=(-.12 * n, .10 * n), tail=(.7 * np.sin(t * 5) * n, .12 + .25 * n), breathe=br); s.f.blink = .85 * ss(T + 1.4, T + 1.9, t); s.f.pose(X, root(x, 0, s.H, 0, s.sink), w)
        Y, _ = fox.gait(.03, 0, head=(.10 * np.sin(t * .7) * (1 - n), .02 + .08 * n, -.10 * n), ears=(.05 * np.sin(t * 2) - .1 * n, .08 * n), tail=(.8 * np.sin(t * 4.4 + 1) * ss(T - 2.2, T - 1, t), .2), breathe=np.sin(t * 3.7 + 1)); s.g.blink = .85 * ss(T + 1.6, T + 2.1, t); s.g.pose(Y, root(s.x2 + .02 - n * .10, 0, s.H, np.pi, .10), w)
        s.tr.update(s.L, p); s.focus = 7.4 - .06 * t; k = ss(0, 6.5, t); return (.15 + .55 * k, -7.6 + 1.3 * k, 1.05) + sway(t, 11) * .06, (.05 + .78 * k, 0, 1.28 - .02 * k), 26 + 4 * k
    def post(s, img, z, cam, pc, t):
        P.spray(img, z, cam, s.L3, s.phase(t), s.rate, (1.9, 1.2, .7))
class GG(F):     # pull away
    dur = 6; hairs = 60000; flakes = dict(n=1200, wind=(-.5, 0, -.35), col=(1.6, 1.1, .7), size=.010)
    def phase(s, t): return F.phase(s, 6.5)
    def frame(s, t):
        F.frame(s, 6.5 + t); u = t / 6; e = u * u * (3 - 2 * u); q = .15 * u + .85 * e; return (.8 - 3.0 * q, -9 - 26 * q, 1.7 + 4.6 * q) + sway(t, 13) * .08, (.8 + 1.5 * q, 0, 1.6 + 3.9 * q), 30
    def post(s, img, z, cam, pc, t): pass
    def words(s, im, t): return P.text(im, 'Every frame of this film was written as code.', (960, 738), 32, ss(2.2, 3.2, t) * (1 - ss(4.9, 5.5, t)), '/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf')
SHOTS = dict(A=A, B=B, C=C, D=D, E=E, F=F, G=GG); ORDER = 'ABCDEFG'
def camkey(c): return c[0], c[1], c[2]
n_night = lambda i: i == 3
def comp(s, fn, t, cam, pc, idx):
    rgb, z, mi = look.load(fn); img = P.up(np.nan_to_num(np.minimum(rgb, 60)).astype(np.float32)); zr = z; z = P.up(z.astype(np.float32)); img = np.maximum(img, 0); d = cam.rays(); sd = np.array(s.sd) / np.linalg.norm(s.sd); k = np.clip(d @ sd, 0, 1); den, c0, c1 = s.haze; hc = np.array(c0) + (np.array(c1) - np.array(c0)) * (k ** 5)[..., None]; big = lambda a: np.clip(np.asarray(Image.fromarray(a.astype(np.float32)).resize((P.FW, P.FH), Image.BICUBIC)), 0, 1); z6 = np.minimum(np.nan_to_num(zr, posinf=6000), 6000); w = getattr(s, 'edge', 5); zf, zb = P.minf(z6, w), P.maxf(z6, w); al = np.where(zb - zf > .02 * zf, np.clip((mi * 6000 - zf) / np.maximum(zb - zf, 1e-3), 0, 1), 0); fog = lambda q: np.where(q > 5900, 0 if den < .04 else .97, 1 - np.exp(-den * np.minimum(q, 2700)))
    f = big(fog(zf) * (1 - al) + fog(zb) * al); cov = big((zf > 5900) * (1 - al) + (zb > 5900) * al); zg = zf * (1 - al) + zb * al; img = img * (1 - f[..., None]) + hc * f[..., None]
    if den < .05 and s.ex < 2: img += (np.array(c1) * .10)[None, None] * ((np.exp((k - 1) * 9) + 1.2 * np.exp((k - 1) * 90)) * (.22 + .78 * big(1 - np.exp(-np.minimum(zg, 2700) / 60))))[..., None]
    if n_night(idx): P.stars(img, cov, d, t)
    s.post(img, z, cam, pc, t)
    if s.flakes: P.snowfall(img, z, cam, pc, t + 40, 1 / FPS, seed=idx, **s.flakes)
    x = P.finish(img, int(t * FPS) + 997 * idx, s.ex, **s.fin); fd = 1.
    if idx == 0: fd = ss(0, 1.2, t)
    if idx == 6: fd = 1 - ss(s.dur - .9, s.dur - .05, t)
    im = Image.fromarray((x * fd * 255).astype('u1')); return s.words(im, t)
def main():
    n = sys.argv[1]; s = SHOTS[n](); idx = ORDER.index(n); t0 = time.time(); sc = S.reset(W, HH, int(os.environ.get('SPP', s.spp))); s.build(sc); print('build', round(time.time() - t0, 1), flush=True); N_ = int(round(s.dur * FPS))
    if '--still' in sys.argv: todo = [int(float(q) * FPS) for q in sys.argv[sys.argv.index('--still') + 1].split(',')]; tag = 'still'
    else: a, b = (int(q) for q in (sys.argv[2].split(':') if len(sys.argv) > 2 else (0, N_))); todo = range(a, min(b, N_)); tag = 'fr'
    for i in todo:
        out = f'{OUT}/{tag}_{n}_{i:04d}.png'
        if tag == 'fr' and os.path.exists(out): continue
        t = i / FPS; t1 = time.time(); e0, g0, l0 = s.frame(max(t - 1 / FPS, 0)) if False else (None,) * 3; e, g, l = s.frame(t); S.camera(sc, e, g, l, s.ap, getattr(s, 'focus', None)); cam = P.Cam(e, g, l); vel = getattr(s, '_e', None); pc = P.Cam(vel[0], vel[1], vel[2]) if vel and tag == 'fr' else cam; s._e = (e, g, l); fn = f'{OUT}/{tag}_{n}.exr'; dt = S.render(sc, fn); im = comp(s, fn, t, cam, pc, idx); im.save(out + '.tmp', 'PNG'); os.replace(out + '.tmp', out); print(n, i, round(dt, 1), round(time.time() - t1, 1), flush=True)
main()

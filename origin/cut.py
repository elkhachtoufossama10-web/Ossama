# python cut.py frames voice_dir voice out.mp4 : slows each shot to its line with exact motion from vec.py (optical flow for a, e), film finish, synthesised score and room sound.
import numpy as np, sys, os, subprocess, cv2, soundfile as sf
from multiprocessing import Pool
from scipy.signal import butter, sosfilt, resample_poly
src, vd, vo, out = sys.argv[1:5]; FPS, SR = 24, 48000; cv2.setNumThreads(1); rng = np.random.default_rng(2)
N = dict(a=94, b=60, c=60, d=60, e=60, f=60, g=60, h=84); LEAD = dict(a=2.1, h=.5); TAIL = dict(a=.45, h=3.4); XF = 12; W, H = 1920, 1080
def voice(s): x, r = sf.read(f'{vd}/en_{vo}_{s}.wav'); return resample_poly(x, SR, r)
V = {s: voice(s) for s in N}; D = {s: int(np.ceil((LEAD.get(s, .45) + len(V[s]) / SR + TAIL.get(s, .55)) * FPS)) for s in N}
def path(s):                                                               # source frame for each output frame
    n = D[s]
    if s != 'a': return np.linspace(0, N[s] - 2, n)
    t = np.arange(n) / FPS; return np.minimum(np.where(t < 2, t * 24, 48 + (t - 2) * 24 / 5), N['a'] - 2)
KEY = {s: sorted(int(f[2:6]) for f in os.listdir(src) if f.startswith(s + '_') and len(f) == 10) for s in N}; assert all(k and k[0] == 0 and k[-1] >= N[s] - 2 for s, k in KEY.items())
CLIP, t0 = {}, 0
for s in N: CLIP[s] = t0; t0 += D[s]
tot = t0; K = {s: path(s) for s in N}
def load(s, k): return cv2.imread(f'{src}/{s}_{int(k):04d}.png')
def warp(A, B, f, b, u):                                                   # in-between frame from the motion both ways; where they disagree (something was hidden) trust the side that saw it
    h, w = f.shape[:2]; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); R = lambda I, x, y, m=cv2.INTER_LINEAR: cv2.remap(I, x.astype(np.float32), y.astype(np.float32), m, borderMode=cv2.BORDER_REPLICATE)
    def solve(F, u):
        q = F * 0
        for _ in range(6): q = R(F, X - u * q[..., 0], Y - u * q[..., 1])
        return q, X - u * q[..., 0], Y - u * q[..., 1]
    inn = lambda x, y: (x > -.5) & (x < w - .5) & (y > -.5) & (y < h - .5); fa, xa, ya = solve(f, u); fb, xb, yb = solve(b, 1 - u); ea = np.abs(fa + R(b, xa + fa[..., 0], ya + fa[..., 1])).max(-1); eb = np.abs(fb + R(f, xb + fb[..., 0], yb + fb[..., 1])).max(-1)
    wa = ((1 - u) * (np.exp(-ea) * inn(xa, ya) + 1e-3))[..., None]; wb = (u * (np.exp(-eb) * inn(xb, yb) + 1e-3))[..., None]; L4 = cv2.INTER_LANCZOS4; return (R(A, xa, ya, L4).astype(np.float32) * wa + R(B, xb, yb, L4).astype(np.float32) * wb) / (wa + wb)
def src_frame(s, i):
    ks = KEY[s]; k = min(K[s][min(max(i, 0), D[s] - 1)], ks[-1]); j = np.searchsorted(ks, k, 'right') - 1; k0 = ks[j]; A = load(s, k0)
    if k - k0 < .02 or j + 1 == len(ks): return A.astype(np.float32)
    k1 = ks[j + 1]; u = float(k - k0) / (k1 - k0); B = load(s, k1); v = f'{src}/vec/{s}_%04d.npy'
    if os.path.exists(v % k0): f, b = np.load(v % k0)[..., 2:].astype(np.float32) * np.float32((-1, 1)), np.load(v % k1)[..., :2].astype(np.float32) * np.float32((1, -1))
    else: g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (A, B)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f, b = d.calc(g[0], g[1], None), d.calc(g[1], g[0], None)
    return warp(A, B, f, b, u)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .20 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)[..., None] ** 1.3 / 2 ** .3
def one(i):
    s = max((q for q in N if CLIP[q] <= i), key=lambda q: CLIP[q]); j = i - CLIP[s]; a = src_frame(s, j); nx = 'abcdefgh'.find(s) + 1
    if nx < 8 and D[s] - j <= XF: u = 1 - (D[s] - j) / (XF + 1); u = u * u * (3 - 2 * u); a = a * (1 - u) + load('abcdefgh'[nx], 0).astype(np.float32) * u    # dissolve on to the next shot's first frame
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4) / 255; r = np.random.default_rng(i); b = cv2.GaussianBlur(np.clip(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA) - .72, 0, 1), (0, 0), 13); a = a + cv2.resize(b, (W, H)) * .75
    l = a.mean(-1, keepdims=True); a = a + np.clip(a - cv2.GaussianBlur(a, (0, 0), 1.5), -.06, .06) * .6; a = a * vig; g = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), .8)[..., None]; a = a + g * .030 * (1.1 - np.clip(l, 0, 1)); f = min(1, i / 18) * min(1, (tot - 1 - i) / 40); return (np.clip(a * max(0, f), 0, 1) * 255 + r.random((H, W, 1)) * .99).astype(np.uint8).tobytes()
def band(n, lo, hi): return sosfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), rng.standard_normal(n))
def score():
    n = tot * SR // FPS; t = np.arange(n) / SR; y = np.zeros((n, 2)); q = np.zeros(n); P = dict(a=(45, 52, 57, 60), b=(41, 53, 57, 60), c=(43, 50, 55, 59), d=(45, 52, 59, 60), e=(41, 48, 57, 64), f=(48, 55, 60, 64), g=(43, 55, 59, 62), h=(41, 53, 60, 64)); st = [CLIP[s] / FPS for s in N] + [tot / FPS]
    for j, s in enumerate(N):                                              # slow string-like chords that breathe with the shots
        a, b = st[j] - .8, st[j + 1] + 1.6; e = np.clip((t - a) / 2.4, 0, 1) * np.clip((b - t) / 2.4, 0, 1); e = e * e * (3 - 2 * e); i0, i1 = max(0, int(a * SR)), min(n, int(b * SR)); tt = t[i0:i1]
        for m, note in enumerate(P[s]):
            for c in (0, 1):
                f0 = 440 * 2 ** ((note - 69) / 12)
                for dt in (-.0022, .0015, .0031): ph = 2 * np.pi * f0 * (1 + dt * (1 if c else -1)) * tt + rng.uniform(0, 6.3) + .15 * np.sin(2 * np.pi * (.17 + .05 * m) * tt); y[i0:i1, c] += e[i0:i1] * (np.sin(ph) + .34 * np.sin(2 * ph) + .13 * np.sin(3 * ph) + .05 * np.sin(4 * ph)) * (.034 if m else .055)
        nn = P[s][-1] + 12                                                 # one soft piano-like note as each shot opens
        i0 = int((st[j] + .15) * SR); tt = np.arange(min(n - i0, 5 * SR)) / SR; f0 = 440 * 2 ** ((nn - 69) / 12); y[i0:i0 + len(tt)] += ((sum(np.sin(2 * np.pi * f0 * h * tt) * np.exp(-tt * (1.1 + .8 * h)) / h ** 1.7 for h in range(1, 6))) * .055 * np.clip(tt * 200, 0, 1))[:, None]
    seg = lambda s: slice(CLIP[s] * SR // FPS, (CLIP[s] + D[s]) * SR // FPS); 
    def bed(s, x): k = seg(s); m = k.stop - k.start; e = np.clip(np.minimum(np.arange(m), m - np.arange(m)) / (.5 * SR), 0, 1); q[k] += x(m) * e
    bed('b', lambda m: band(m, 80, 420) * .055 + band(m, 900, 3200) * .010 + .006 * np.sin(2 * np.pi * 118 * np.arange(m) / SR)); bed('e', lambda m: band(m, 40, 160) * .10 + band(m, 300, 900) * .008)
    for s in 'fgh': bed(s, lambda m: band(m, 200, 900) * .028 * (1 + .6 * np.sin(2 * np.pi * .13 * np.arange(m) / SR)))
    for k in range(12): i0 = int((8 + 3 * k) / FPS * SR); m = int(.05 * SR); tt = np.arange(m) / SR; q[i0:i0 + m] += (band(m, 1500, 6000) * np.exp(-tt * 160) * .30 + np.sin(2 * np.pi * 190 * tt) * np.exp(-tt * 110) * .06) * rng.uniform(.7, 1)
    y += q[:, None]; w = y.copy()
    for g, d in ((.34, .061), (.28, .097), (.24, .151), (.19, .227), (.14, .331), (.10, .457)):
        for c in (0, 1): k = int((d + .007 * c) * SR); w[k:, c] += g * y[:-k, 1 - c]
    sp = np.zeros(n)
    for s in N: i0 = int((CLIP[s] / FPS + LEAD.get(s, .45)) * SR); x = V[s]; x = x * min(.9 / np.abs(x).max(), .11 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))); sp[i0:i0 + len(x)] += x[:n - i0]
    r = sp.copy(); [r.__setitem__(slice(int(d * SR), None), r[int(d * SR):] + g * sp[:-int(d * SR)]) for g, d in ((.06, .023), (.05, .041), (.035, .067))]
    on = np.interp(np.arange(n), np.arange(0, n, 480), np.convolve(np.abs(sp[::480]) > .004, np.ones(41) / 41, 'same')); m = r[:, None] + w * (1 - .50 * np.clip(on * 1.6, 0, 1))[:, None] * .85; f = np.clip((n - np.arange(n)) / (2.2 * SR), 0, 1)[:, None]; m = m * f; return m * .89 / np.abs(m).max()
if __name__ == '__main__':
    print('shots', {s: round(D[s] / FPS, 1) for s in N}, 'total %.1f s' % (tot / FPS), flush=True); wav = out + '.wav'; sf.write(wav, score(), SR)
    if os.environ.get('TEST'):
        for i in map(int, os.environ['TEST'].split(',')): cv2.imwrite(f'{out}.{i:04d}.png', np.frombuffer(one(i), np.uint8).reshape(H, W, 3))
        sys.exit()
    P = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-maxrate', '16M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', str(SR), '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for b in p.imap(one, range(tot), 4): P.stdin.write(b)
    P.stdin.close(); assert P.wait() == 0; os.remove(wav); print('done', tot)

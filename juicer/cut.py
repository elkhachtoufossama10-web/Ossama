# FONT=Tajawal-Bold.ttf python cut.py frames voice_dir out_dir [ad ...] : joins shots to the voice, fills in-between frames from exact motion, grades, captions, music, effects. 1080x1920 master + 1080x1350 feed crop.
import numpy as np, sys, os, subprocess, cv2, glob, json
from multiprocessing import Pool
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt, resample_poly
cv2.setNumThreads(1); src, vd, out = sys.argv[1:4]; FPS, SR = 24, 48000; W, H = 1080, 1920; HERE = os.path.dirname(os.path.abspath(__file__)); F_ = os.environ['FONT']
SD = dict(hero=3.4, drop=3.0, macro=4.6, blade=3.0, blend=4.0, pour=3.4, wash=3.2, mess=3.2, cups=3.4, own=3.6, desk=2.2, gym=2.2, sand=2.6, usb=3.0, endw=6., endp=6., endg=6.); DYN = {'drop', 'macro', 'blade', 'blend', 'pour', 'cups'}
CO, DK, WH, YE = (232, 84, 48), (18, 20, 24), (255, 255, 255), (255, 214, 64)
# ad: tempo, root, shots (name, voice lines, caption lines [(text, fg, bg)], lead, tail, start second inside the shot)
ADS = dict(
 ad1_problem=(108, 57, [('mess', ['a1'], [('كل هالمواعين…', WH, DK), ('عشان كوب عصير؟', WH, CO)], .12, .30, 0), ('hero', ['a2'], [('بدون أسلاك', WH, CO)], .15, .25, 0), ('drop', ['a3'], [('حط فواكهك', WH, DK)], .10, .35, .55), ('blend', ['a4'], [('واضغط الزر', WH, DK)], .10, .45, 0), ('pour', ['a5'], [('صب واشرب', WH, DK)], .12, .30, 0), ('wash', ['a6'], [('تفكها وتغسلها بسهولة', WH, DK)], .12, .30, 0), ('endp', ['a7'], 'offer', .15, 1.5, 0)]),
 ad2_demo=(118, 60, [('macro', ['b1', 'b2'], [('شف وش بيصير!', WH, CO)], .25, .55, .25), ('blade', ['b3'], [('شفرات ستانلس · 3 سرعات', WH, DK)], .15, .35, 0), ('blend', ['b4'], [('في أقل من دقيقة', WH, CO)], .15, .20, 0), ('pour', ['b5'], [('كوب كامل · 450 مل', WH, DK)], .12, .55, 0), ('endw', ['b6'], 'offer', .15, 1.7, 0)]),
 ad3_money=(100, 55, [('cups', ['c1'], [('كم تدفع على العصير', WH, DK), ('كل شهر؟', WH, CO)], .15, .40, 0), ('own', ['c2'], [('سوّه بنفسك', WH, CO)], .15, .30, 0), ('desk', ['c3'], [('في الدوام', WH, DK)], .15, .55, 0), ('gym', ['c4'], [('بعد النادي', WH, DK)], .15, .55, 0), ('sand', ['c5'], [('وحتى في الكشتة', WH, DK)], .15, .50, 0), ('usb', ['c6'], [('تشحنها بسلك USB', WH, DK)], .15, .30, 0), ('endg', ['c7'], 'offer', .15, 1.5, 0)]))
OFFER = [('الخلاطة المحمولة', 78, WH, None), ('199 ريال', 178, WH, CO), ('الدفع عند الاستلام', 74, DK, YE)]
def wav(k):
    p = json.load(open(f'{vd}/pick.json')).get(k, k + '_1'); x = np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', f'{vd}/{p}.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, '<f4').copy(); e = np.convolve(np.abs(x), np.ones(960) / 960, 'same') > .012; i = np.flatnonzero(e); x = x[max(0, i[0] - 1200):i[-1] + 2400]; return x * min(.92 / np.abs(x).max(), .115 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)))
def build(ad):
    bpm, root, cuts = ADS[ad]; T = []; f0 = 0; V = []
    for s, vs, cap, lead, tail, st in cuts:
        t = lead
        for v in vs: x = wav(v); V.append((f0 / FPS + t, x)); t += len(x) / SR + .16
        n = int(np.ceil((t - .16 + tail) * FPS)); T.append((s, f0, n, cap, st)); f0 += n
    return T, V, f0
# ---------------------------------------------------------------- picture
KEYS = lru_cache(None)(lambda s: sorted(int(p[-8:-4]) for p in glob.glob(f'{src}/{s}_????.png')))
load = lru_cache(6)(lambda s, k: cv2.imread(f'{src}/{s}_{k:04d}.png').astype(np.float32)); vec = lru_cache(6)(lambda s, k: np.load(f'{src}/{s}_{k:04d}.npy').astype(np.float32))
def splat(Fs, u, h, w):                                                       # motion seen from the in-between moment: faster (nearer) things win
    B = np.zeros((h, w, 2), np.float32); m = np.zeros((h, w), bool); Y, X = np.mgrid[0:h, 0:w]
    for f, s in Fs:
        sp = np.abs(f).sum(-1).ravel(); o = np.argsort(sp, kind='stable'); f2 = f.reshape(-1, 2)[o]; x = np.rint(X.ravel()[o] + f2[:, 0] * s).astype(int); y = np.rint(Y.ravel()[o] + f2[:, 1] * s).astype(int); k = (x >= 0) & (x < w) & (y >= 0) & (y < h); q = np.zeros((h, w, 2), np.float32); mm = np.zeros((h, w), bool); q[y[k], x[k]] = f2[k]; mm[y[k], x[k]] = True; g = mm & ~m; B[g] = q[g] * (1 if Fs[0][0] is f else -1); m |= mm
    if not m.all(): k = np.ones((7, 7), np.float32); a = cv2.filter2D(m.astype(np.float32), -1, k); B = np.where(m[..., None], B, cv2.filter2D(B * m[..., None], -1, k) / np.maximum(a, 1)[..., None])
    return np.dstack([cv2.medianBlur(B[..., i], 5) for i in (0, 1)])
def frame(s, k):
    ks = KEYS(s); k = min(max(k, 0), ks[-1]); j = int(np.searchsorted(ks, k, 'right')) - 1; k0 = ks[j]
    if j + 1 == len(ks) or k - k0 < .03: return load(s, k0)
    k1 = ks[j + 1]; u = (k - k0) / (k1 - k0); A, B = load(s, k0), load(s, k1); h, w = A.shape[:2]; f = vec(s, k0)[..., 2:] * np.float32((-1, 1)); b = vec(s, k1)[..., :2] * np.float32((1, -1)); M = splat([(f, u), (b, 1 - u)], u, h, w); X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); R = lambda I, x, y, m=cv2.INTER_LINEAR: cv2.remap(I, x, y, m, borderMode=cv2.BORDER_REPLICATE)
    xa, ya, xb, yb = X - u * M[..., 0], Y - u * M[..., 1], X + (1 - u) * M[..., 0], Y + (1 - u) * M[..., 1]; ea = np.abs(R(f, xa, ya) - M).max(-1); eb = np.abs(R(b, xb, yb) + M).max(-1); ok = lambda x, y: (x > -1) & (x < w) & (y > -1) & (y < h); wa = ((1 - u) * (np.exp(-ea / 1.5) * ok(xa, ya) + 1e-3))[..., None]; wb = (u * (np.exp(-eb / 1.5) * ok(xb, yb) + 1e-3))[..., None]
    return (R(A, xa, ya, cv2.INTER_CUBIC) * wa + R(B, xb, yb, cv2.INTER_CUBIC) * wb) / (wa + wb)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VIG = (1 - .13 * (((xx - W / 2) / W * 1.5) ** 2 + ((yy - H * .47) / H * 1.7) ** 2))[..., None]
def grade(a, i):
    a = np.clip(a / 255, 0, 1); a = a + (a - cv2.GaussianBlur(a, (0, 0), 1.3)) * .55; l = (a @ np.float32((.114, .587, .299)))[..., None]; a = l + (a - l) * 1.30; a = np.clip(a, 0, 1); a = a + .16 * (a * a * (3 - 2 * a) - a) * 1.6 - .012; a = a * np.float32((.985, 1., 1.012)) * VIG; r = np.random.default_rng(i); g = cv2.resize(r.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); return np.clip(a + g[..., None] * .008, 0, 1)
@lru_cache(64)
def pill(txt, size, fg, bg):
    f = ImageFont.truetype(F_, size * 2); d = ImageDraw.Draw(Image.new('L', (9, 9))); x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=f, anchor='ls', direction='rtl', language='ar'); asc = int(size * 2 * .74); px, py = int(size * .62), int(size * .44); w, h = x1 - x0 + 2 * px, asc + int(size * .30) + 2 * py; P = 60; im = Image.new('RGBA', (w + 2 * P, h + 2 * P)); 
    if bg: sh = Image.new('RGBA', im.size); ImageDraw.Draw(sh).rounded_rectangle((P, P + 12, P + w, P + h + 12), int(size * .62), fill=(0, 0, 0, 95)); a = np.asarray(sh).copy(); a[..., 3] = cv2.GaussianBlur(a[..., 3], (0, 0), 14); im = Image.fromarray(a); ImageDraw.Draw(im).rounded_rectangle((P, P, P + w, P + h), int(size * .62), fill=(*bg, 255))
    else: sh = Image.new('RGBA', im.size); ImageDraw.Draw(sh).text((P + px - x0, P + py + asc), txt, font=f, fill=(0, 0, 0, 255), anchor='ls', direction='rtl', language='ar'); a = np.asarray(sh).copy(); a[..., :3] = (10, 30, 34); a[..., 3] = np.clip(cv2.GaussianBlur(a[..., 3], (0, 0), 12) * .9, 0, 255); im = Image.fromarray(a)
    ImageDraw.Draw(im).text((P + px - x0, P + py + asc), txt, font=f, fill=(*fg, 255), anchor='ls', direction='rtl', language='ar'); a = np.asarray(im).astype(np.float32) / 255; a[..., :3] = a[..., 2::-1]; a[..., :3] *= a[..., 3:]; return a, w / 2, h / 2
def put(I, txt, size, fg, bg, cy, age, maxw=950):
    if age < 0: return
    a, w, h = pill(txt, size, fg, bg); z = .5 * min(1, maxw / w) * (1 + .12 * np.exp(-age / 1.6) * np.cos(age * 1.1) - .55 * np.exp(-age * 1.5)); M = np.float32([[z, 0, W / 2 - a.shape[1] * z / 2], [0, z, cy - a.shape[0] * z / 2]]); c = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), .6), M, (W, H), flags=cv2.INTER_LINEAR); I *= 1 - c[..., 3:]; I += c[..., :3]
def one(q):
    ad, i, cap = q; T, tot = PLAN[ad]; s, f0, n, caps, st = next(t for t in T if t[1] <= i < t[1] + t[2]); j = i - f0; m = SD[s] * FPS
    if s in DYN: k0 = st * 24; k = k0 + j * min(1, (m - 1 - k0) / max(1, n - 1))
    else: k = (m - 1) * j / max(1, n - 1)
    a = frame(s, k); h, w = a.shape[:2]; z = W / w * (1 + (.045 * np.exp(-j / 3.) if f0 else 0)); a = cv2.warpAffine(a, np.float32([[z, 0, W / 2 - w * z / 2], [0, z, H / 2 - h * z / 2]]), (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE); a = grade(a, i); a = np.ascontiguousarray(a, np.float32)
    if f0 and j < 2: a += (.16, .06)[j]
    if cap:
        if caps == 'offer':
            for (t, sz, fg, bg), cy, dl in zip(OFFER, (345, 500, 672), (3, 10, 20)): put(a, t, sz, fg, bg, cy, j - dl)
        else:
            for q_, (t, fg, bg) in enumerate(caps): put(a, t, 88, fg, bg, 350 + 146 * q_, j - (-9 if not f0 and not q_ else 3 + 20 * q_))
    return (np.clip(a, 0, 1) * 255 + np.random.default_rng(i).random((H, W, 1)) * .9).astype(np.uint8).tobytes()
# ---------------------------------------------------------------- sound
def band(r, n, lo, hi): return sosfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), r.standard_normal(n))
def sound(ad, T, V, tot):
    r = np.random.default_rng(3); bpm, root, _ = ADS[ad]; n = tot * SR // FPS; mu = np.zeros((n, 2)); fx = np.zeros(n); beat = 60 / bpm; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def add(y, at, x, g=1.):
        i = int(at * SR)
        if 0 <= i < n: x = x[:n - i]; y[i:i + len(x)] += (x * g)[:, None] if y.ndim == 2 else x * g
    def pluck(m, d=.9): t = np.arange(int(d * SR)) / SR; return sum(np.sin(2 * np.pi * hz(m) * h * t + .3 * h) * np.exp(-t * (4 + 3.2 * h)) / h ** 1.35 for h in range(1, 7)) * np.clip(t * 400, 0, 1)
    def pad(ms, d): t = np.arange(int(d * SR)) / SR; e = np.clip(t / .12, 0, 1) * np.clip((d - t) / .2, 0, 1); return sum(np.sin(2 * np.pi * hz(m) * t * (1 + q)) + .3 * np.sin(4 * np.pi * hz(m) * t) for m in ms for q in (-.002, .002)) * e
    t = np.arange(int(.32 * SR)) / SR; kick = np.sin(2 * np.pi * (48 * t + 5.2 * (1 - np.exp(-t * 32)))) * np.exp(-t * 11); hat = band(r, 2600, 7000, 16000) * np.exp(-np.arange(2600) / 420); clap = band(r, 7000, 900, 5200) * np.exp(-np.arange(7000) / 1300); shk = band(r, 2400, 5000, 12000) * np.hanning(2400)
    CH = [(0, 4, 7, 11), (9, 12, 16, 19), (5, 9, 12, 16), (7, 11, 14, 17)]; nb = int(tot / FPS / beat) + 2; pat = [0, 2, 1, 3, 2, 1, 3, 2]
    for b in range(nb):
        c = [root + q for q in CH[b // 4 % 4]]; at = b * beat; add(mu, at, kick, .42 if b % 2 == 0 else .0); add(mu, at, clap, .055 if b % 2 else 0)
        for e in (0, .5): add(mu, at + e * beat + (.012 if e else 0), hat, .035 if e else .018); add(mu, at + (e + .25) * beat, shk, .012)
        for e in range(2): p = pluck(c[pat[(b * 2 + e) % 8]] + 12); add(mu, at + e * beat / 2, p, .060)
        t2 = np.arange(int(beat * .9 * SR)) / SR; add(mu, at, np.tanh(1.6 * np.sin(2 * np.pi * hz(c[0] - 24) * t2)) * np.exp(-t2 * 3) * np.clip(t2 * 200, 0, 1), .11)
        if b % 4 == 0: add(mu, at, pad(c, 4 * beat), .010)
    k = int(.013 * SR); mu[k:, 1] = mu[k:, 1] * .8 + mu[:-k, 0] * .25; D = np.load(HERE + '/tex/drop.npz'); Z = D['M'][:, :, 2, 3]
    for s, f0, m_, cap, st in T:
        a = f0 / FPS; d = m_ / FPS; t = np.arange(int(d * SR)) / SR; ne = len(t); fade = np.clip(t / .03, 0, 1) * np.clip((d - t) / .06, 0, 1)
        if f0: x = band(r, int(.30 * SR), 500, 5000) * np.hanning(int(.30 * SR)); add(fx, a - .17, x, .10)
        if s in ('drop', 'macro'):
            sc_, of = (30, 6) if s == 'drop' else (24, 14)
            for j in range(Z.shape[1]):
                v = -np.diff(Z[:, j]); hit = next((q for q in range(4, 148) if Z[q, j] < .24 and v[q] < .35 * v[max(0, q - 3):q].max() and v[max(0, q - 3):q].max() > .010), None)
                if hit is None: continue
                at = (hit - of) / sc_ - st
                if 0 <= at < d: q = np.arange(int(.13 * SR)) / SR; f1 = r.uniform(150, 260); add(fx, a + at, np.sin(2 * np.pi * f1 * q * (1 + .5 * np.exp(-q * 50))) * np.exp(-q * 42) + .25 * band(r, len(q), 500, 2600) * np.exp(-q * 90), .30)
        if s in ('blade', 'blend'):
            t0 = .7 if s == 'blade' else .10; q = np.clip((t - t0) / .45, 0, 1); f1 = 90 + 205 * q ** .6; ph = 2 * np.pi * np.cumsum(f1) / SR; mot = (np.sin(ph) + .6 * np.sin(2 * ph + .5) + .45 * np.sin(3 * ph) + .3 * np.sin(5 * ph) + .2 * np.sin(8 * ph)) * (1 + .12 * np.sin(2 * np.pi * 23 * t)); add(fx, a, (mot * .050 + band(r, ne, 350, 4200) * .085 + (band(r, ne, 120, 700) * .10 if s == 'blend' else 0)) * q ** .5 * (t > t0) * fade, 1.)
            if s == 'blend': q = np.arange(int(.07 * SR)) / SR; add(fx, a + .02, np.sin(2 * np.pi * 2100 * q) * np.hanning(len(q)), .10)
        if s == 'pour': g = np.interp(t, np.arange(0, d + .1, .035), .5 + .5 * r.random(len(np.arange(0, d + .1, .035)))); add(fx, a, (band(r, ne, 380, 1100) * .15 * g + band(r, ne, 1500, 6000) * .022) * fade + .0 * t, 1.); [add(fx, a + q0, (lambda q: np.sin(2 * np.pi * (330 + 300 * q0 / d) * q * (1 + 3 * q)) * np.exp(-q * 45))(np.arange(int(.09 * SR)) / SR), .055) for q0 in np.arange(.1, d - .1, .085) + r.random(len(np.arange(.1, d - .1, .085))) * .05]
        if s == 'cups':
            for j in range(10): q = np.arange(int(.12 * SR)) / SR; add(fx, a + .10 + .23 * j + .26, np.sin(2 * np.pi * 210 * q) * np.exp(-q * 60) + .5 * band(r, len(q), 1200, 5000) * np.exp(-q * 120), .20)
        if s == 'mess': [add(fx, a + q0, (lambda q: sum(np.sin(2 * np.pi * f_ * q) * np.exp(-q * d_) for f_, d_ in ((2350, 22), (3710, 30), (5230, 40))))(np.arange(int(.25 * SR)) / SR), g_) for q0, g_ in ((.0, .045), (.09, .03))]
        if s == 'wash': [add(fx, a + q0, (lambda q: np.sin(2 * np.pi * (900 * q + 2600 * q * q)) * np.exp(-q * 40))(np.arange(int(.10 * SR)) / SR), .07) for q0 in (.15, .7, 1.05, 1.9, 2.4) if q0 < d]
        if s == 'desk': [add(fx, a + q0, band(r, 900, 1500, 7000) * np.exp(-np.arange(900) / 130), .06) for q0 in np.cumsum(r.uniform(.07, .17, 12)) if q0 < d]
        if s == 'sand': add(fx, a, band(r, ne, 200, 900) * .06 * fade)
        if s == 'usb': add(fx, a + .05, band(r, 1400, 1200, 6000) * np.exp(-np.arange(1400) / 160), .22)
        if cap == 'offer': [add(fx, a + q0, (lambda q: sum(np.sin(2 * np.pi * hz(m) * q) * np.exp(-q * 6) for m in ms))(np.arange(int(.7 * SR)) / SR), g_) for q0, ms, g_ in ((10 / 24, (root + 24, root + 31), .055), (20 / 24, (root + 28, root + 36), .045))]
        elif cap: q = np.arange(int(.05 * SR)) / SR; add(fx, a + 3 / 24, np.sin(2 * np.pi * (500 + 5000 * q) * q) * np.exp(-q * 70), .07)
    sp = np.zeros(n); [add(sp, t_, x) for t_, x in V]; on = np.convolve((np.abs(sp[::480]) > .006).astype(float), np.ones(33) / 33, 'same'); duck = 1 - .52 * np.clip(np.interp(np.arange(n), np.arange(0, n, 480), on) * 1.8, 0, 1)
    y = mu * duck[:, None] * .80 + (fx * (.55 + .45 * duck))[:, None] * .75 + sp[:, None] * 1.25; e = np.clip((n - np.arange(n)) / (.5 * SR), 0, 1); y *= e[:, None]; return np.tanh(y * 1.05) * .92
def enc(p, w, h, vf, wv): return subprocess.Popen(['ffmpeg', '-nostdin' if 0 else '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wv, '-vf', vf + 'scale=out_color_matrix=bt709', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '17', '-maxrate', '14M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', p], stdin=subprocess.PIPE)
want = sys.argv[4:] or list(ADS); B_ = {a: build(a) for a in want}; PLAN = {a: (B_[a][0], B_[a][2]) for a in want}
if __name__ == '__main__':
    import wave; os.makedirs(out, exist_ok=True)
    for ad in want:
        T, V, tot = B_[ad]; print(ad, '%.1f s' % (tot / FPS), [(s, round(n / FPS, 2)) for s, _, n, _, _ in T], flush=True)
        if os.environ.get('PLAN'): continue
        if os.environ.get('TEST'):
            for q in os.environ['TEST'].split(','): i = min(tot - 1, int(float(q) * tot)); Image.fromarray(np.frombuffer(one((ad, i, True)), np.uint8).reshape(H, W, 3)[..., ::-1]).save(f'{out}/{ad}_{i:04d}.png')
            continue
        wv = f'{out}/{ad}.wav'; y = sound(ad, T, V, tot)
        with wave.open(wv, 'wb') as h: h.setnchannels(2); h.setsampwidth(2); h.setframerate(SR); h.writeframes((y * 32767).astype('<i2').tobytes())
        P = [enc(f'{out}/{ad}_9x16.mp4', W, H, '', wv), enc(f'{out}/{ad}_4x5.mp4', W, 1350, 'crop=1080:1350:0:250,', wv)]
        with Pool(4) as p:
            for b in p.imap(one, [(ad, i, True) for i in range(tot)], 4): [q.stdin.write(b) for q in P]
        for q in P: q.stdin.close(); assert q.wait() == 0
        os.remove(wv)

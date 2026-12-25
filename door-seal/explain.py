# python explain.py raw_frames voice_dir out.mp4 1|2 : the two voice-led explainers (no captions). Each shot is slowed to the length of its
# spoken line with optical flow, then given the phone finish, so the noise stays at full speed.
import numpy as np, sys, os, subprocess, wave, cv2
from multiprocessing import Pool
from PIL import Image
from scipy.signal import butter, sosfilt
from post import grade
cv2.setNumThreads(1); raw, vdir, out, which = sys.argv[1:5]; FPS, SR = 24, 48000; rng = np.random.default_rng(4)
# voice line, shot, first, last frame, zoom, zoom centre (x, y), tail seconds
CUTS = {'1': [('p1', 'r', 0, 0, 1, .5, .5, .12), ('p2', 'r', 0, 0, 1.28, .20, .40, .35), ('p3', 'b', 0, 83, 1, .5, .5, .25), ('p5', 'd', 0, 53, 1, .5, .5, .30), ('p4', 'c', 0, 77, 1, .5, .5, .35), ('p6', 'e', 0, 65, 1, .5, .5, .50)],
        '2': [('q1', 'd', 0, 53, 1, .5, .5, .25), ('q2', 'r', 0, 0, 1, .5, .5, .35), ('q3', 'b', 0, 83, 1, .5, .5, .25), ('q4', 'c', 0, 77, 1, .5, .5, .30), ('q5', 'e', 0, 65, 1, .5, .5, .50)]}[which]
RO = os.environ.get('ROACH', raw)                                          # frames of shot r (roaches.sh): full-speed, joined on to the empty scene
def rd(p):
    with wave.open(p) as h: return np.frombuffer(h.readframes(h.getnframes()), '<i2') / 32768
def load(s, k): return cv2.imread(f'{raw}/{s}_{k:04d}.png')
def roach(k):
    B = cv2.imread(f'{RO}/empty/r_0000.png').astype(np.float32); C = cv2.imread(f'{RO}/r_{min(k, 199):04d}.png').astype(np.float32); h, y0 = len(C), len(B) - round(len(B) * .66); m = np.minimum(1, np.arange(h) / 40)
    if y0 + h < len(B) - 4: m = np.minimum(m, np.arange(h)[::-1] / 40)
    m = m[:, None, None]; B[y0:y0 + h] = B[y0:y0 + h] * (1 - m) + C * m; return B.clip(0, 255).astype(np.uint8)
def between(A, B, u):
    if u < .02: return A
    g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (A, B)]; D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f, b = D.calc(g[0], g[1], None), D.calc(g[1], g[0], None)
    h, w = g[0].shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); W = lambda I, q: cv2.remap(I, X + q[..., 0], Y + q[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(W(A, -u * f), 1 - u, W(B, -(1 - u) * b), u, 0)
def one(j):
    i, s, k, z, cx, cy = j; k0 = int(k); u = k - k0; A = roach(k0) if s == 'r' else load(s, k0); I = between(A, load(s, k0 + 1), u) if u >= .02 and s != 'r' else A; h, w = I.shape[:2]
    im = Image.fromarray(I[..., ::-1])
    if s == 'r':                                                           # hand-held drift, and a slow push in
        t = k / FPS; w4 = lambda p: sum(a * np.sin(6.283 * f * t + p * f * 9) for f, a in ((.23, 1), (.61, .5), (1.3, .25), (2.7, .1))); z *= 1.035 + .005 * t; j_ = .10 if z < 1.2 else .035; cx += j_ * w4(1.); cy += j_ * w4(2.3)
    if z > 1: x, y = cx * w * (1 - 1 / z), cy * h * (1 - 1 / z); im = im.resize((1080, 1920), Image.LANCZOS, box=(x, y, x + w / z, y + h / z))
    return grade(im, s, k, i * 7 + 3).tobytes()
ease = lambda x: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(np.clip(x, 0, 1))
def band(n, lo, hi): return sosfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), rng.standard_normal(n))
def thump(y, at, f0, dec, g):
    i = int(at * SR)
    if 0 <= i < len(y): n = len(y) - i; t = np.arange(n) / SR; y[i:] += g * (np.sin(2 * np.pi * f0 * t * (1 - .25 * np.exp(-t * 60))) * np.exp(-t * dec) + .35 * band(n, 700, 3500) * np.exp(-t * dec * 5))
def path(s, a, b, n):                                                     # source frame for each output frame
    if s != 'e': return np.linspace(a, b, n)
    m = n - 35; n1 = m // 2; n2 = m - n1                                  # the door swings through too fast for optical flow: frames 14-48 play as rendered, the slowing eases in and out round them
    return np.concatenate([14 * (np.arange(n1) / n1) ** (n1 / 14), np.arange(14., 49), 48 + 17 * (1 - (1 - np.arange(1, n2 + 1) / n2) ** (n2 / 17))])
r0 = 0; jobs, room, talk = [], [], []
for v, s, a, b, z, cx, cy, tail in CUTS:
    x = rd(f'{vdir}/{v}.wav'); n = int(np.ceil((len(x) / SR + .12 + tail) * FPS)); k = path(s, a, b, n) if s != 'r' else np.arange(n) + r0; r0 += n * (s == 'r'); m = n * SR // FPS; q = np.zeros(m); q[int(.12 * SR):int(.12 * SR) + len(x)] = (x * min(.95 / np.abs(x).max(), .14 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))))[:m - int(.12 * SR)]
    talk.append(q); y = np.zeros(m); kk = np.interp(np.arange(m) / m * n, np.arange(n), k); T = lambda f: np.interp(f, k, np.arange(n)) / FPS
    t0, d = dict(a=(0, 0), b=(4, 58), c=(8, 40), d=(0, 0), e=(4, 52), r=(0, 0))[s]
    if d: g = np.abs(np.gradient(ease((kk - t0) / d))); g /= g.max(); y += (band(m, 500, 5200) * .06 + band(m, 90, 320) * .08 if s == 'b' else band(m, 400, 3000) * .035 + band(m, 60, 200) * .08) * g
    if s == 'r':                                                           # dry little feet on wood while they run
        tt = kk / FPS
        for p, q_ in ((.1, .8), (2.0, 2.6), (3.2, 3.6), (4.1, 5.0), (5.4, 6.1), (6.6, 7.5)): y += band(m, 2200, 7000) * .030 * np.clip(np.minimum(tt - p, q_ - tt) * 12, 0, 1) * (.25 + (.5 + .5 * np.sin(6.283 * 27 * tt)) ** 4)
    if s == 'b': thump(y, T(61), 105, 30, .16)
    if s == 'c': thump(y, T(47), 78, 16, .5); thump(y, T(47) + .06, 900, 70, .09); thump(y, T(47) + .09, 1300, 90, .05)
    room.append(y); jobs += [(len(jobs) + i, s, float(f), z, cx, cy) for i, f in enumerate(k)]; print(v, s, 'slowed x%.2f' % (n / (b - a + 1) if b else 1), '%.2f s' % (n / FPS))
y, q = np.concatenate(room), np.concatenate(talk); n = len(y); y += band(n, 50, 400) * .010 + band(n, 400, 6000) * .0026; w = y.copy(); r = q.copy()
for g, t in ((.30, .011), (.22, .019), (.16, .031), (.10, .053), (.07, .083)): t = int(t * SR); w[t:] += g * y[:-t]; r[t:] += g * .22 * q[:-t]   # small room, on the voice too
on = np.convolve(np.abs(q) > .01, np.ones(9600) / 9600, 'same') if n < 1 else np.clip(np.interp(np.arange(n), np.arange(0, n, 480), np.convolve(np.abs(q[::480]) > .005, np.ones(21) / 21, 'same')) * 2, 0, 1)
mix = r * .8 + w * .9 * (1 - .45 * on); mix *= .89 / np.abs(mix).max(); f = SR // 50; mix[:f] *= np.linspace(0, 1, f); mix[-f * 6:] *= np.linspace(1, 0, f * 6); wav = out + '.wav'
with wave.open(wav, 'wb') as h: h.setnchannels(1); h.setsampwidth(2); h.setframerate(SR); h.writeframes((mix * 32767).astype('<i2').tobytes())
if os.environ.get('TEST'):                                                # a few frames only
    for i in map(int, os.environ['TEST'].split(',')): Image.frombytes('RGB', (1080, 1920), one(jobs[i])).save(f'{out}.{i:04d}.png')
    sys.exit()
if os.environ.get('ONLY'): jobs = [j for j in jobs if j[1] in os.environ['ONLY']]     # re-render one shot's picture (sound stays whole)
P = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-maxrate', '20M', '-bufsize', '30M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', str(SR), '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
with Pool(2) as p:
    for b in p.imap(one, jobs, 4): P.stdin.write(b)
P.stdin.close(); assert P.wait() == 0; os.environ.get('ONLY') or os.remove(wav); print('done', len(jobs), 'frames')

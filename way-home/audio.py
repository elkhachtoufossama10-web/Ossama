"""Score and sound design for The Way Home, synthesised with numpy. python audio.py out.wav"""
import numpy as np, wave, sys
SR = 48000; DUR = dict(A=5, B=4.5, C=4.5, D=5, E=4.5, F=6.5, G=6); T0 = {}; q = 0
for k, v in DUR.items(): T0[k] = q; q += v
D = q; N = int(SR * D); T = np.arange(N) / SR; r = np.random.default_rng(4); dry = np.zeros((N, 2)); wet = np.zeros((N, 2))
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1)); mid = lambda n: 440 * 2 ** ((n - 69) / 12)
def put(bus, t, x, g=1., pan=0.):
    i = int(t * SR)
    if i < 0: x = x[-i:]; i = 0
    x = x[:max(0, N - i)]; a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; bus[i:i + len(x), 0] += x * g * np.cos(a); bus[i:i + len(x), 1] += x * g * np.sin(a)
def band(x, lo, hi, k=8): f = np.fft.rfftfreq(len(x), 1 / SR); f[0] = 1e-3; return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (lo / f) ** k) / np.sqrt(1 + (f / hi) ** k), len(x))
def curve(k): k = np.array(k, float); return np.interp(T, k[:, 0], k[:, 1])
B, C, DD, E, F, G = (T0[k] for k in 'BCDEFG'); MEET = F + 4.3
# wind: airy bed, whistling resonances in the storm
gust = np.interp(T, np.arange(0, D + 1, .45), np.convolve(r.random(int(D / .45) + 4), [.25, .5, .25], 'same')[:len(np.arange(0, D + 1, .45))])
for ch in (0, 1):
    n = r.standard_normal(N)
    for lo, hi, env in [(180, 900, [(0, .5), (B, .28), (C, .16), (DD, .2), (E - .5, .35), (E + .3, 1.9), (F - .5, 2.1), (F + .5, .4), (G, .3), (D, .4)]), (900, 5200, [(0, .10), (C, .04), (E - .4, .06), (E + .3, .75), (F - .5, .85), (F + .4, .08), (D, .07)]), (30, 120, [(0, .2), (E - .5, .2), (E + .4, 1.3), (F - .5, 1.3), (F + .3, .1), (D, .1)])]: x = band(n, lo, hi); dry[:, ch] += x / x.std() * curve(env) * (.45 + 1.1 * np.roll(gust, ch * 9000)) * .045
wh = r.standard_normal(N); 
for f0, p in ((610, -.5), (905, .4), (1330, .1)):   # howl: narrow noise bands that glide with the gusts
    lfo = np.cumsum(f0 * (.86 + .32 * gust)) / SR; am = band(r.standard_normal(N), 1, 9); am = am / am.std(); put(wet, 0, np.sin(2 * np.pi * lfo + 1.2 * am) * curve([(0, 0), (E - .1, 0), (E + .6, 1), (F - .6, 1), (F + .2, 0), (D, 0)]) * gust ** 2, .030, p)
# paws in snow: compressed crunch = cluster of tiny grains, timed from the same gait as the picture
PH = dict(fL=0., hR=.03, fR=.5, hL=.53)
def crunch(d=.13, br=1.):
    n = int(d * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for _ in range(26): i = int(r.beta(1.3, 2.6) * n * .8); m = int(r.uniform(.002, .009) * SR); g = r.standard_normal(m) * np.hanning(m); x[i:i + m] += g[:n - i] * r.uniform(.3, 1)
    lo = band(r.standard_normal(n), 60, 260); return band(x, 700, 6500 * br, 4) * np.exp(-t * 13) + .28 * lo / lo.std() * np.exp(-t * 45) * ss(0, .004, t)
def fphase(t): q = 1.5 * min(t, 2.9); u = np.clip((t - 2.9) / 1.4, 0, 1); return q + 1.5 * 1.4 * (u - u ** 3 + u ** 4 / 2)
for sh, ph, g in (('A', lambda t: 1.55 * t, .20), ('B', lambda t: 1.85 * t, .42), ('E', lambda t: 1.25 * t, .30), ('F', fphase, .30)):
    tt = np.arange(0, DUR[sh], .002); p = np.array([ph(t) for t in tt])
    for k, o in PH.items():
        for n in range(0, 14):
            i = np.searchsorted(p, n + o)
            if 0 < i < len(tt): pan = {'A': -.4 + .16 * tt[i], 'B': .1, 'E': .15, 'F': -.8 + .18 * tt[i]}[sh]; put(dry, T0[sh] + tt[i], crunch(.2 if sh == 'E' else .13, .6 if sh == 'E' else 1), g * r.uniform(.7, 1.1), pan); put(wet, T0[sh] + tt[i], crunch(), g * .12, pan)
def breath(d, g, t, lo=700, hi=3400): n = int(d * SR); q = np.arange(n) / SR; x = band(r.standard_normal(n), lo, hi, 4); put(dry, t, x / x.std() * np.sin(np.pi * np.clip(q / d, 0, 1)) ** 1.6 * np.exp(-q * 1.5), g, .15)
for i in range(3): breath(.75, .040, C + .85 + i * 1.5); breath(.45, .016, C + .25 + i * 1.5, 1500, 5200)
# strings: detuned bowed voices with slow swells
def strv(m, d, att=1.2, rel=1.6, br=1.):
    n = int((d + rel) * SR); t = np.arange(n) / SR; x = np.zeros(n); vib = .0028 * np.sin(2 * np.pi * r.uniform(4.6, 5.4) * t + r.uniform(0, 6)) * ss(.4, 1.5, t); p = np.cumsum(mid(m + r.normal(0, .045)) * (1 + vib)) / SR
    for h in range(1, 15):
        if mid(m) * h < 9000: x += np.sin(2 * np.pi * h * p + r.uniform(0, 6)) / h ** 1.15 * np.exp(-mid(m) * h / (2600 * br)) * (1 + .3 * (h in (3, 4)))
    return x * ss(0, att, t) * (1 - ss(d, d + rel, t))
CH = [(0, 5, [38, 50, 57, 62, 65], .55), (5, 4.5, [34, 46, 53, 58, 62, 65], .75), (9.5, 4.5, [31, 43, 50, 58, 62], .55), (14, 2.6, [38, 45, 57, 62, 64, 69], .8), (16.6, 2.4, [36, 48, 55, 60, 64, 67], .85), (19, 2.3, [38, 45, 50, 53, 56], .9), (21.3, 2.2, [37, 44, 49, 52, 58], 1.0), (23.5, 2.2, [34, 46, 53, 58, 62], .55), (25.7, 2.1, [36, 48, 55, 60, 64], .75), (27.8, 2.2, [38, 50, 57, 62, 66, 69, 74], 1.25), (30, 2.0, [43, 50, 59, 62, 67, 74], 1.1), (32, 1.7, [45, 52, 57, 61, 64, 69, 76], 1.0), (33.7, 2.3, [38, 50, 57, 62, 66, 69, 74, 78], .95)]
for t0, d, notes, g in CH:
    for i, m in enumerate(notes):
        for k in range(3): put(wet, t0 - .15, strv(m, d, .9, 1.8, .6 + .5 * g), .017 * g * (1.35 if m < 45 else 1), (i / len(notes) - .4) * 1.2 + (k - 1) * .25)
        put(dry, t0 - .15, strv(m, d, .9, 1.4, .6 + .5 * g), .010 * g, (i / len(notes) - .4))
# felt piano: the melody
def key(m, d=3.2, v=1.):
    t = np.arange(int(d * SR)) / SR; x = np.zeros(len(t)); f = mid(m)
    for h in range(1, 9): x += np.sin(2 * np.pi * f * h * np.sqrt(1 + .0004 * h * h) * t) * np.exp(-t * (1.0 + .55 * h) * (f / 330) ** .4) / h ** (1.5 + .5 * (1 - v))
    k = band(r.standard_normal(len(t)), 120, 700); return (x + k / k.std() * .10 * np.exp(-t * 60)) * ss(0, .004, t) * (1 - ss(d - .4, d, t))
MEL = [(1.0, 69, .7), (1.75, 74, .8), (2.5, 77, .9), (3.4, 76, .7), (4.15, 72, .6), (5.0, 74, .9), (5.6, 70, .6), (6.2, 77, .8), (6.95, 81, .9), (7.7, 79, .7), (8.5, 77, .6), (10.2, 74, .5), (11.6, 70, .5), (13.0, 69, .45), (14.0, 81, .8), (14.75, 88, .7), (15.5, 86, .6), (16.6, 79, .7), (17.4, 84, .7), (18.2, 88, .55), (24.2, 74, .5), (25.0, 77, .6), (25.8, 76, .7), (26.6, 79, .7), (27.8, 78, 1.), (27.8, 86, .8), (28.6, 81, .8), (29.3, 74, .7), (30.0, 83, .9), (30.7, 79, .7), (31.3, 74, .7), (32.0, 81, .8), (32.7, 76, .7), (33.7, 74, .9), (34.3, 78, .6), (34.9, 81, .5)]
for t, m, v in MEL: put(wet, t, key(m, 3.2, v), .13 * v, (m - 76) / 24); put(dry, t, key(m, 3.2, v), .085 * v, (m - 76) / 24); put(wet, t, key(m - 12, 3.2, v), .04 * v, -.2)
for i, (t0, d, notes, g) in enumerate(CH):   # rolling left hand once home is in sight
    if t0 >= 23 or i == 1:
        for j in range(int(d / .27)): put(wet, t0 + j * .27, key(notes[[1, 2, 3, 4, 3, 2][j % 6]], 1.8, .5), .050 * g, -.35)
# aurora shimmer
for i in range(46): t = DD + r.uniform(-.2, 4.7); f = mid(r.choice([86, 88, 93, 96, 98, 100])); q = np.arange(int(1.8 * SR)) / SR; put(wet, t, np.sin(2 * np.pi * f * q + 1.1 * np.sin(2 * np.pi * f * 2.01 * q) * np.exp(-q * 4)) * np.exp(-q * 2.6) * ss(0, .03, q), .010, r.uniform(-1, 1))
# low drums carry the storm; one deep breath of silence; the sun lands on the meeting
def drum(f=52, d=1.6): t = np.arange(int(d * SR)) / SR; k = band(r.standard_normal(len(t)), 80, 900); return np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f * (1 + 1.6 * np.exp(-t * 28))) / SR) * np.exp(-t * 3.4)) + k / k.std() * .12 * np.exp(-t * 30)
for i, t in enumerate(np.arange(E, F - .5, .5)): put(wet, t, drum(48 if i % 2 else 56), .12 + .022 * i, -.2 if i % 2 else .2); put(dry, t, drum(48 if i % 2 else 56), .16 + .03 * i)
for t, g in ((DD, .28), (MEET, .42), (G, .2)): put(dry, t, drum(40, 3.2), g); put(wet, t, drum(40, 3.2), g * .5)
n = int(1.5 * SR); q = np.arange(n) / SR
for t in (DD - 1.5, MEET - 1.5): x = band(r.standard_normal(n), 2500, 9000, 4); put(wet, t, x / x.std() * (q / 1.5) ** 3, .035)
# hall
n = int(3.6 * SR); q = np.arange(n) / SR; L = 2 ** int(np.ceil(np.log2(N + n))); out = dry.copy()
for ch in (0, 1): ir = band(r.standard_normal(n), 150, 5200, 3) * np.exp(-q * 1.75) * ss(0, .02, q); ir /= np.sqrt((ir ** 2).sum()); out[:, ch] += np.fft.irfft(np.fft.rfft(wet[:, ch], L) * np.fft.rfft(ir, L), L)[:N] * .8 + wet[:, ch] * .45
out *= (ss(0, .8, T) * (1 - ss(D - 1.3, D - .02, T)))[:, None]; out /= np.abs(out).max(); out = np.tanh(out * 2.2) / np.tanh(2.2) * .84
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes()); w.close(); print('dur', D, 'rms/s', np.round([20 * np.log10(out[int(i * SR):int((i + 1) * SR)].std() + 1e-9) for i in range(int(D))], 0))

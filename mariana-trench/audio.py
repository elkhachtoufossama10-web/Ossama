"""Synthesises the whole soundtrack (score + sound design) with numpy. 48 kHz stereo WAV."""
import numpy as np, wave, sys
SR, D = 48000, 132.0
N = int(SR * D); T = np.arange(N) / SR; rg = np.random.default_rng(5)
dry = np.zeros((N, 2)); wet = np.zeros((N, 2))
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
mid = lambda n: 440 * 2 ** ((n - 69) / 12)

def put(bus, t, x, g=1.0, pan=0.0):
    i = int(t * SR); x = x[: max(0, N - i)]
    a = (pan + 1) * np.pi / 4; bus[i:i + len(x), 0] += x * g * np.cos(a); bus[i:i + len(x), 1] += x * g * np.sin(a)
def band(x, lo, hi, soft=.25):
    """FFT band-pass with soft log-frequency skirts."""
    n = len(x); f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1e-3
    return np.fft.irfft(np.fft.rfft(x) / (1 + (lo / f) ** (2 / soft)) ** .5 / (1 + (f / hi) ** (2 / soft)) ** .5, n)
def curve(k): k = np.array(k, float); return np.interp(T, k[:, 0], k[:, 1])

# --- water bed: bright near the surface, a dark pressure roar at the bottom
for ch in (0, 1):
    for lo, hi, env in [(500, 5000, [(0, .35), (3, .16), (12, .10), (25, .045), (40, .0), (132, 0)]), (90, 600, [(0, .3), (24, .35), (40, .22), (90, .16), (120, .12), (132, 0)]), (24, 85, [(0, .05), (25, .14), (55, .3), (68, .16), (90, .28), (108, .5), (119, .2), (131, 0)])]:
        x = band(rg.standard_normal(N), lo, hi); x /= x.std(); lfo = 1 + .35 * np.sin(2 * np.pi * T * .11 + ch * 1.3 + lo) ; dry[:, ch] += x * curve(env) * lfo * .055

# --- pads: slow chords that sink in register, detuned saws with few partials
CH = [(0, 12.5, [50, 57, 62, 66, 69, 76]), (11.5, 14.5, [43, 55, 62, 66, 71, 74]), (24.5, 9.5, [47, 54, 59, 62, 69, 73]), (33, 8.5, [40, 52, 59, 62, 67, 71]), (40, 9, [38, 45, 53, 57, 60]), (48, 8, [34, 46, 53, 57, 62]), (55, 7, [36, 43, 51, 55, 60]), (61, 7, [31, 43, 50, 55, 58]), (67, 11, [41, 48, 53, 57, 64, 67]), (77, 7.5, [38, 45, 50, 53, 57]), (84, 7, [34, 46, 53, 58, 62]), (90, 7, [31, 38, 46, 50, 57]), (96, 7.5, [36, 43, 50, 55, 58]), (102.5, 9.5, [26, 38, 45, 50, 52]), (111, 9, [31, 43, 50, 55, 59, 66]), (119, 6.5, [38, 45, 54, 57, 62, 69]), (124.5, 7.4, [38, 50, 57, 62, 66, 69, 74, 78])]
for t0, d, notes in CH:
    n = int((d + 3) * SR); t = np.arange(n) / SR; e = ss(0, 2.6, t) * (1 - ss(d - .2, d + 3, t)); br = np.interp(t0, [0, 40, 110, 119, 130], [1, .5, .32, .5, 1])
    for k, m in enumerate(notes):
        for dt in (-.06, .07):
            f = mid(m + dt); x = np.zeros(n)
            for h in range(1, 9):
                if f * h < 7000: x += np.sin(2 * np.pi * f * h * t + rg.uniform(0, 6.28)) / h ** (1.25 + .9 * (1 - br)) * (1 + .3 * np.sin(2 * np.pi * (.07 + .03 * h) * t + k)) * np.exp(-max(0, f * h - 1500 * br) / 1600)
            put(wet, t0, x * e, .034 / (1 + .25 * (m > 60)), (k / (len(notes) - 1) - .5) * 1.1 * np.sign(dt))
# --- glass notes: bioluminescence and light
def bell(f, d=3.5, fm=3.01, idx=1.6):
    t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t + idx * np.exp(-t * 3) * np.sin(2 * np.pi * f * fm * t)) * np.exp(-t * 1.7) * ss(0, .006, t)
MEL = [(2.0, 81), (3.1, 78), (4.2, 74), (5.3, 76), (6.9, 69), (8.1, 73), (12.4, 78), (13.8, 74), (15.2, 71), (17.2, 76), (18.6, 74), (20.8, 69), (22.4, 66), (26, 74), (27.1, 78), (28.6, 73), (30, 69), (31.4, 71), (68, 72), (69.6, 76), (71.2, 79), (73, 77), (74.8, 72), (112.2, 74), (113.6, 78), (115.2, 74), (116.8, 71), (120.2, 69), (121.2, 74), (122.2, 78), (123.2, 81), (124.8, 78), (125.9, 86), (127.6, 81)]
for t, m in MEL: put(wet, t, bell(mid(m)), .075, rg.uniform(-.6, .6)); put(wet, t + .42, bell(mid(m)), .025, rg.uniform(-.9, .9))
r = np.random.default_rng(3)
for i in range(46): t = r.uniform(41, 53.5); put(wet, t, bell(mid(r.choice([81, 84, 86, 89, 93, 96])), 1.6, 2.0, .6), .012, r.uniform(-1, 1))
# --- zone hits: sub drop + soft air
def boom(d=5, f0=88, f1=30):
    t = np.arange(int(d * SR)) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 5)) / SR; return np.tanh(1.7 * np.sin(ph) * np.exp(-t * 1.0)) * ss(0, .012, t)
for t, g in [(1.8, .4), (12.2, .3), (25.2, .5), (33.2, .4), (41.2, .55), (48.2, .5), (57, .55), (68.4, .4), (78, .4), (85.8, .55), (92, .6), (107.7, .95), (119.4, .35), (125.6, .5)]: put(dry, t, boom(), g * .5); put(wet, t, boom(3, 120, 44), g * .22)
def rise(d, lo, hi):
    n = int(d * SR); x = band(rg.standard_normal(n), lo, hi); t = np.arange(n) / SR; return x / x.std() * (t / d) ** 2.6 * (1 - ss(d - .12, d, t))
for t, d, g in [(23, 2.2, .07), (38.8, 2.4, .05), (54.9, 2.1, .06), (89.6, 2.4, .06), (102.4, 5.2, .07)]: put(wet, t, rise(d, 150, 1800), g, -.4); put(wet, t, rise(d, 150, 1800), g, .4)
# --- bubbles (a rising chirp per bubble), densest as the sub enters
for i in range(420):
    t = 1.3 + r.exponential(2.6) if i < 300 else r.uniform(12, 25)
    if t > 25: continue
    f = r.uniform(350, 1900); d = r.uniform(.03, .09); q = np.arange(int(d * SR)) / SR; put(dry, t, np.sin(2 * np.pi * (f * q + f * r.uniform(1, 4) * q * q)) * np.exp(-q * 45) * ss(0, .003, q), r.uniform(.01, .05), r.uniform(-.8, .8))
sp = band(rg.standard_normal(int(2.6 * SR)), 180, 3800); q = np.arange(len(sp)) / SR; put(dry, .9, sp / sp.std() * ss(0, .25, q) * np.exp(-q * 1.9), .16)
# --- sperm whale: click trains, then a slow low call
for t0, n, g in [(32.2, 9, .16), (35.0, 14, .30), (38.0, 11, .20)]:
    for i in range(n):
        q = np.arange(int(.03 * SR)) / SR; c = (np.sin(2 * np.pi * 5200 * q) + .8 * np.sin(2 * np.pi * 2300 * q)) * np.exp(-q * 420); t = t0 + i * .24 * (1 - .022 * i); put(dry, t, c, g * .5, .3); put(wet, t, c, g * 1.2, .3); put(dry, t + .006, c, g * .25, .3)
def call(f, d):
    t = np.arange(int(d * SR)) / SR; ff = f * (1 + .18 * np.sin(np.pi * t / d) + .012 * np.sin(2 * np.pi * 4.7 * t)); p = 2 * np.pi * np.cumsum(ff) / SR; return (np.sin(p) + .45 * np.sin(2 * p) + .2 * np.sin(3 * p)) * np.sin(np.pi * t / d) ** 1.5
put(wet, 33.6, call(105, 3.4), .13, -.4); put(wet, 37, call(82, 3.2), .11, .2)
# --- vents: a throaty turbulent roar
i0, i1 = int(54.6 * SR), int(68.4 * SR); t = T[i0:i1]
for ch in (0, 1):
    x = band(rg.standard_normal(i1 - i0), 45, 420); x /= x.std(); m = band(rg.standard_normal(i1 - i0), .01, 9, .5); m = 1 + .5 * m / m.std(); dry[i0:i1, ch] += np.tanh(x * m) * .12 * ss(54.8, 57.5, t) * (1 - ss(66, 68.3, t))
# --- tectonic creaks under the diagram
for t in [79.2, 80.6, 82.1, 83.4, 86.0]:
    q = np.arange(int(1.6 * SR)) / SR; f = r.uniform(38, 60); put(wet, t, np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f * (1 - .25 * q)) / SR) * (1 + .7 * np.sin(2 * np.pi * 17 * q))) * np.exp(-q * 2.4) * ss(0, .05, q), .13, r.uniform(-.5, .5))
# --- sonar pings on the way into the trench, and a heartbeat pulse before touchdown
for t in [91.2, 95.2, 99.2, 103.2]: q = np.arange(int(1.4 * SR)) / SR; put(wet, t, np.sin(2 * np.pi * 1174.7 * q) * np.exp(-q * 4.2) * ss(0, .004, q), .085, 0)
for i in range(14):
    t = 92 + i * 1.1
    for o, g in [(0, .30), (.26, .19)]: q = np.arange(int(.35 * SR)) / SR; put(dry, t + o, np.sin(2 * np.pi * 46 * q + 3 * np.exp(-q * 40)) * np.exp(-q * 13), g * (.55 + .035 * i))
# touchdown: sediment hiss
x = band(rg.standard_normal(int(4 * SR)), 250, 2200); q = np.arange(len(x)) / SR; put(wet, 107.6, x / x.std() * ss(0, .2, q) * np.exp(-q * 1.3), .06)

# --- reverb: decaying noise impulse, darker over time
L = int(5.5 * SR); q = np.arange(L) / SR; out = np.zeros((N, 2)); M = 1 << int(np.ceil(np.log2(N + L)))
for ch in (0, 1):
    n = rg.standard_normal(L); ir = band(n, 120, 5200) * np.exp(-q * 2.6) + band(n, 60, 1100) * np.exp(-q * 1.05) * .55; ir *= ss(0, .03, q); ir /= np.sqrt((ir ** 2).sum())
    out[:, ch] = dry[:, ch] + wet[:, ch] * .55 + np.fft.irfft(np.fft.rfft(wet[:, ch], M) * np.fft.rfft(ir, M), M)[:N] * .75
out *= (ss(0, 1.2, T) * (1 - ss(D - 2.6, D - .1, T)))[:, None]
for ch in (0, 1): out[:, ch] = band(out[:, ch], 22, 16000)
out /= np.percentile(np.abs(out), 99.9); out = np.tanh(out * .62) * .9
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'build/score.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes())

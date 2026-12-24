# FONT=Tajawal-Bold.ttf python ads.py finished_frames out_dir : cuts the two ads, each with captions and clean, with synthesised room sound.
import numpy as np, sys, os, subprocess, wave
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt
src, out = sys.argv[1:3]; FPS, SR = 24, 48000; os.makedirs(out, exist_ok=True); font = ImageFont.truetype(os.environ['FONT'], 74)
# shot, first, last (exclusive), [(from, to, caption)] with times in frames of the cut
ADS = dict(
  ad1_gap=[('a', 0, 60, [(3, 30, 'شايف الفتحة\nاللي تحت الباب؟'), (30, 60, 'منها يدخل\nالغبار والحشرات')]), ('b', 0, 84, [(6, 44, 'ركّبها تحت الباب'), (44, 84, 'بدون لصق\nوبدون مسامير')]), ('c', 0, 78, [(4, 42, 'سكّر الباب…'), (50, 78, 'وتسكّرت الفتحة')])],
  ad2_noglue=[('b', 6, 74, [(0, 34, 'ثانيتين\nوتركب'), (34, 68, 'بدون لصق\nوبدون مسامير')]), ('d', 0, 54, [(4, 54, 'فوم من جوّا\nوجلد صناعي من برّا')]), ('e', 0, 66, [(4, 62, 'تتحرك مع الباب')]), ('c', 34, 78, [(16, 44, 'اطلبها الحين')])])
ease = lambda x: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(np.clip(x, 0, 1)); rng = np.random.default_rng(4)
def band(n, lo, hi): return sosfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), rng.standard_normal(n))
def env(f): return np.interp(np.arange(SR // FPS * len(f)) / (SR / FPS), np.arange(len(f)), f)
def thump(n, at, f0, dec, g):
    y = np.zeros(n); i = int(at * SR / FPS)
    if 0 <= i < n: t = np.arange(n - i) / SR; y[i:] = g * (np.sin(2 * np.pi * f0 * t * (1 - .25 * np.exp(-t * 60))) * np.exp(-t * dec) + .35 * band(n - i, 700, 3500) * np.exp(-t * dec * 5))
    return y
def sound(shot, a, b):
    k = np.arange(a, b); n = (b - a) * SR // FPS; vel = lambda t0, d: np.abs(ease((k + .5 - t0) / d) - ease((k - .5 - t0) / d)) * d / 1.9; y = np.zeros(n)
    if shot == 'b': v = env(vel(4, 58)); y += band(n, 500, 5200) * v * .075 * (1 + .5 * env(rng.random(b - a))) + band(n, 90, 320) * v * .10 + thump(n, 61 - a, 105, 30, .16)
    if shot in 'ce': v = env(vel(*((8, 40) if shot == 'c' else (4, 52)))); y += band(n, 400, 3000) * v * .040 + band(n, 60, 200) * v * .09
    if shot == 'c': y += thump(n, 47 - a, 78, 16, .55) + thump(n, 48.4 - a, 900, 70, .10) + thump(n, 49.2 - a, 1300, 90, .06)
    return y
def caption(txt):
    im = Image.new('RGBA', (1080, 1920)); d = ImageDraw.Draw(im); y = 330
    for ln in txt.split('\n'):
        x0, y0, x1, y1 = d.textbbox((540, y), ln, font=font, anchor='mt', direction='rtl', language='ar'); cy = y + 50; d.rounded_rectangle((x0 - 34, y - 26, x1 + 34, y + 96), 24, fill=(12, 12, 12, 225)); d.text((540, y + 35), ln, font=font, fill=(255, 255, 255, 255), anchor='mm', direction='rtl', language='ar'); y += 128
    return im
def enc(path, wav): return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '24M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
for name, cuts in ADS.items():
    y = np.concatenate([sound(s, a, b) for s, a, b, _ in cuts]); n = len(y); t = np.arange(n) / SR; y += band(n, 50, 400) * .006 + band(n, 400, 6000) * .0016 + .0012 * np.sin(2 * np.pi * 100 * t)
    d = int(.031 * SR); w = y.copy()                                      # small-room reflections
    for g, q in ((.30, .011), (.22, .019), (.16, .031), (.10, .053), (.07, .083)): q = int(q * SR); w[q:] += g * y[:-q]
    y = w / max(1e-6, np.abs(w).max()) * .55; f = SR // 50; y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); wav = os.path.join(out, name + '.wav')
    with wave.open(wav, 'wb') as h: h.setnchannels(1); h.setsampwidth(2); h.setframerate(SR); h.writeframes((y * 32767).astype('<i2').tobytes())
    A, B = enc(f'{out}/{name}.mp4', wav), enc(f'{out}/{name}_clean.mp4', wav)
    for s, a, b, caps in cuts:
        caps = [(p, q, caption(c)) for p, q, c in caps]
        for k in range(a, b):
            f = k
            while not os.path.exists(f'{src}/{s}_{f:04d}.png'): f -= 1; assert f >= 0
            assert f == k or os.environ.get('DRAFT'), (s, k); im = Image.open(f'{src}/{s}_{f:04d}.png').convert('RGB'); B.stdin.write(im.tobytes())
            for p, q, c in caps:
                if p <= k - a < q: im.paste(c, (0, 0), c)
            A.stdin.write(im.tobytes())
    for P in (A, B): P.stdin.close(); assert P.wait() == 0
    os.remove(wav)

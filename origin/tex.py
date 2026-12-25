# python tex.py font.ttf out_dir : textures. Laptop screen while the question is typed, star sky, chip surface, wafer dies.
import numpy as np, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter as G
font, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); r = np.random.default_rng(3)
F = lambda s: ImageFont.truetype(font, s)
def screen(n, caret):
    im = Image.new('RGB', (1600, 1000), (13, 14, 17)); d = ImageDraw.Draw(im); q = 'Who are you?'[:n]; f = F(96)
    d.rounded_rectangle((170, 380, 1430, 600), 46, fill=(27, 28, 33), outline=(70, 72, 82), width=3); w = d.textlength(q, font=f) if q else 0
    if q: d.text((230, 490), q, font=f, fill=(240, 240, 236), anchor='lm')
    if caret: d.rectangle((230 + w + 12, 436, 230 + w + 18, 544), fill=(240, 240, 236))
    return im
for n in range(13):
    for c in (0, 1): screen(n, c).save(f'{out}/screen_{n}_{c}.png')
# star sky, 4096x2048 equirectangular, with a faint Milky Way
W, H = 4096, 2048; y, x = np.mgrid[0:H, 0:W]; lon = x / W * 2 * np.pi; lat = np.pi / 2 - y / H * np.pi; P = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)
nrm = np.array([.62, -.30, .72]); nrm /= np.linalg.norm(nrm); b = P @ nrm; cl = sum(G(r.standard_normal((H, W)), s, mode='wrap') * s * a for s, a in ((90, 1), (40, .8), (16, .6), (6, .4))); cl = cl / cl.std()
band = np.exp(-(b / .17) ** 2) * np.clip(.55 + .30 * cl, 0, 2) * (1 - .75 * np.exp(-((b + .02 + .015 * cl) / .035) ** 2)); sky = np.zeros((H, W, 3), np.float32) + band[..., None] * np.array([.105, .094, .100])
dens = r.random((H, W)) < (.0060 + .030 * band) * np.cos(lat); mag = r.pareto(1.8, (H, W)) * .055; st = np.where(dens, np.clip(mag, .03, 2.6), 0); t = r.random((H, W, 1)); col = np.where(t < .5, [1., .86, .70], [.76, .87, 1.])
sky += G(st, .48)[..., None] * 2.4 * col; np.save(f'{out}/sky.npy', sky.astype(np.float32))
# die surface: blocks of regular fine structure, like a real processor floor plan
N = 2048; a = np.full((N, N), .5); L = np.zeros((N, N)); 
def split(x0, y0, x1, y1, k):
    w, h = x1 - x0, y1 - y0
    if k == 0 or min(w, h) < 60:
        base = r.uniform(.25, .8); a[y0:y1, x0:x1] = base; p, q = r.integers(3, 14, 2); yy, xx = np.mgrid[y0:y1, x0:x1]; m = r.random(); s = ((xx // p) % 2) if m < .35 else ((yy // q) % 2) if m < .6 else ((xx // p + yy // q) % 2); a[y0:y1, x0:x1] += .16 * s - .08 + .05 * r.random((h, w)); a[y0:y0 + 3, x0:x1] = a[y0:y1, x0:x0 + 3] = .08; return
    c = r.uniform(.3, .7)
    if w > h: m = int(x0 + w * c); split(x0, y0, m, y1, k - 1); split(m, y0, x1, y1, k - 1)
    else: m = int(y0 + h * c); split(x0, y0, x1, m, k - 1); split(x0, m, x1, y1, k - 1)
half = N // 2; split(0, 0, N, half, 6); a[half:] = a[:half][::-1]; Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f'{out}/die.png')

# python planks.py out_dir : wood-look porcelain planks, painted with numpy (colour, height). 10 planks stacked in one image.
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates
out = sys.argv[1]; NP, W, H = 10, 4096, 800; rows, hts = [], []       # one plank is 1.2 m x .235 m, ~.3 mm a pixel
def ns(r, sx, sy, w=W, h=H):
    k = max(1, int(min(sx, sy) / 3)); n = G(r.standard_normal((h // k + 2, w // k + 2)), (sy / k, sx / k), mode='wrap'); n = (n - n.mean()) / n.std()
    if k == 1: return n[:h, :w]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / k; return map_coordinates(n, [yy, xx], order=1, mode='nearest')
for i in range(NP):
    r = np.random.default_rng(40 + i); y = (np.arange(H)[:, None] / H - .5); x = np.arange(W)[None] / W
    c = r.uniform(-.7, .7); wob = .10 * ns(r, 420, 90) + .035 * ns(r, 110, 26) + .008 * ns(r, 30, 7)
    d = np.sqrt((y - c + .22 * np.sin(6.28 * (x * r.uniform(.4, .9) + r.random()))) ** 2 + .012) + wob                   # distance from a wandering pith: straight grain at the sides, arches in the middle
    ph = d * r.uniform(20, 30); ring = (ph % 1); ring = np.where(ring < .82, ring / .82, (1 - ring) / .18) ** 1.8
    pore = np.clip(ns(r, 26, .8) - .75, 0, 2.5) * (.35 + .65 * ring); streak = ns(r, 160, 3); broad = ns(r, 700, 60); fine = ns(r, 34, 1.0)
    v = .60 + r.normal(0, .022) - .040 * ring - .042 * pore + .020 * streak + .022 * broad + .026 * fine
    warm = r.normal(0, .010); col = np.stack([v * 1.05 + warm, v * .955, v * .835 - warm], -1); col -= (np.clip(ring * .5 + pore * .4, 0, 1) * .05)[..., None] * np.array([.6, 1, 1.25])
    rows.append(np.clip(col, 0, 1)); hts.append(np.clip(.62 - .30 * np.clip(pore, 0, 1.4) - .05 * ring + .05 * fine, 0, 1))
Image.fromarray((np.concatenate(rows) * 255).astype(np.uint8)).save(out + '/planks.png'); Image.fromarray((np.concatenate(hts) * 255).astype(np.uint8)).save(out + '/planks_h.png')

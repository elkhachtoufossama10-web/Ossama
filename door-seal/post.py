# python post.py in.png|in_dir out_dir : phone-camera finish. Upscale to 1080x1920, mild tone punch, sharpening, bloom round the light, sensor noise.
import numpy as np, sys, os, glob
from PIL import Image
from scipy.ndimage import gaussian_filter as G
def finish(p): n = os.path.basename(p); return grade(Image.open(p).convert('RGB'), n[0], int(n[2:6]), int(n[2:6]) * 7 + ord(n[0]))
def grade(im, shot, k, seed, W=1080, H=1920):
    im = im.resize((W, H), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; night = shot in 'acr'; r = np.random.default_rng(seed)
    a = a * np.array([.985, 1., 1.03] if night else [.995, 1., 1.02], np.float32); b = G(np.clip(a - .80, 0, 1)[::4, ::4], (14, 14, 0)); b = np.asarray(Image.fromarray((np.clip(b * 2, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 510; a = a + b * (.9 if night else .35)
    if shot == 'c': u = np.clip((k - 38) / 22, 0, 1); a = a * (1 + 1.05 * u * u * (3 - 2 * u)); a = a / (1 + .12 * a * u)      # the phone opens up once the light is gone
    l = a @ np.array([.3, .59, .11], np.float32); s = l - G(l, 1.3); a = a + np.clip(s, -.06, .06)[..., None] * .75
    a = np.clip(a, 0, 1); c = a * a * (3 - 2 * a); a = a + (c - a) * .30
    amp = (.034 if night else .015) * (1.15 - l); g = G(r.standard_normal((H, W)), .7) * 1.8; ch = np.stack([G(r.standard_normal((H // 2, W // 2)), .8) for _ in range(3)], -1).repeat(2, 0).repeat(2, 1); a = a + (g * amp)[..., None] + ch * amp[..., None] * .55
    return Image.fromarray((np.clip(a, 0, 1) * 255 + r.random((H, W, 1))).clip(0, 255).astype(np.uint8))
if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(sys.argv[2], exist_ok=True); fs = sorted(glob.glob(sys.argv[1] + '/?_????.png')) if os.path.isdir(sys.argv[1]) else [sys.argv[1]]
    def one(p): finish(p).save(os.path.join(sys.argv[2], os.path.basename(p)), compress_level=1)
    with Pool(4) as q: q.map(one, fs)

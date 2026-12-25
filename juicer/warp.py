# python warp.py frames : makes the in-between pictures as mid.py describes them; stops when `frames/raw/stop` exists and nothing is left.
import cv2, numpy as np, sys, os, glob, time; from multiprocessing import Pool; from functools import lru_cache
cv2.setNumThreads(1); src = sys.argv[1]; load = lru_cache(4)(lambda s, k: cv2.imread(f'{src}/{s}_{k}.png').astype(np.float32)); key = lru_cache(4)(lambda s, k: np.load(f'{src}/raw/{s}_key{k}.npy'))
def do(p):
    b = os.path.basename(p)[:-4]; s, m, ka, kb = b.split('_'); kk = int(m[3:]); u = (kk / 100 - int(ka)) / (int(kb) - int(ka)); a = np.load(p); h, w = a.shape[:2]; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); V, P, I = a[..., :4], a[..., 4:7], a[..., 7]; O = []; WT = []
    for k, vx, vy, w_ in ((ka, V[..., 0], -V[..., 1], 1 - u), (kb, -V[..., 2], V[..., 3], u)):
        x, y = X + vx, Y + vy; K = key(s, k); Q = cv2.remap(K, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); same = np.abs(Q[..., 3] - I) < .5; d = np.abs(Q[..., :3] - P).max(-1); tol = .0022 + .012 * np.abs(P).max(-1); fit = np.where(I == 1, np.exp(-(d / tol) ** 2), 1.) * same * ((x > -1) & (x < w) & (y > -1) & (y < h)); O.append(cv2.remap(load(s, k), x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)); WT.append(w_ * (cv2.GaussianBlur(cv2.erode(fit.astype(np.float32), np.ones((3, 3))), (0, 0), .6) + 2e-3))
    c = (O[0] * WT[0][..., None] + O[1] * WT[1][..., None]) / (WT[0] + WT[1])[..., None]; z = np.linalg.norm(P - P[h // 2, w // 2], axis=-1); e = np.zeros((h, w), np.float32)
    for ax in (0, 1): g = (np.abs(np.diff(I, axis=ax)) > .5) | (np.abs(np.diff(P, axis=ax)).max(-1) > .010 + .01 * np.abs(P).max(-1).take(range(P.shape[ax] - 1), ax)); e[(slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None))] += g; e[(slice(0, -1), slice(None)) if ax == 0 else (slice(None), slice(0, -1))] += g
    e = np.clip(cv2.GaussianBlur(np.clip(e, 0, 1), (0, 0), .7) * 1.4, 0, 1)[..., None]; c = c * (1 - e) + cv2.GaussianBlur(c, (0, 0), .75) * e; t = f'{src}/mid/{s}_{kk:06d}.t.jpg'; cv2.imwrite(t, np.clip(c, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96]); os.replace(t, t.replace('.t.', '.')); os.remove(p); return 1
if __name__ == '__main__':
    n = 0
    with Pool(int(os.environ.get('J', 2))) as pool:
        while True:
            L = [p for p in sorted(glob.glob(f'{src}/raw/*_mid*.npy')) if not p.endswith('.t.npy')]
            if L: n += sum(pool.map(do, L[:24], 2))
            elif os.path.exists(f'{src}/raw/stop'): break
            else: time.sleep(.3)
    print('warped', n)

"""Colour: linear EXR -> film-like image."""
import numpy as np, OpenEXR
def load(fn):
    with OpenEXR.File(fn, separate_channels=True) as f:
        ch = {k: v for p in f.parts for k, v in p.channels.items()}; pick = lambda s: next(v.pixels for k, v in ch.items() if k.endswith(s)); rgb = np.stack([pick('Combined.' + c) for c in 'RGB'], -1).astype(np.float32); z = next(v.pixels for k, v in ch.items() if 'Depth' in k or k.endswith('.Z') or k == 'Z').astype(np.float32); m = next(v.pixels for k, v in ch.items() if 'Mist' in k).astype(np.float32); return rgb, z, m
def tone(x, ex=1.): x = np.maximum(x * ex * .62, 0); y = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); return np.clip(y, 0, 1) ** (1 / 2.2)

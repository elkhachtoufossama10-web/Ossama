"""Bake the drifting valley: one sky per second, cross-faded by the renderer."""
import os, sys, time, numpy as np, valley as V
P, C = int(os.environ.get('PPD', 48)), sys.argv[1]; os.makedirs(C, exist_ok=True)
for i in range(11):
    f = f'{C}/sky_{P}_{i:02d}.npz'
    if not os.path.exists(f): t = time.time(); np.savez(f + '.tmp.npz', p=V.patch(i, P).astype(np.float16), d=V.dome(i).astype(np.float16)); os.replace(f + '.tmp.npz', f); print(i, round(time.time() - t), flush=True)

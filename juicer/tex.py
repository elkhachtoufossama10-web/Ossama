# python tex.py font.ttf out_dir : the control panel (one image per display reading), strawberry seeds map.
import sys, os; from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
font, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); K = 24; W, H = 35 * K, 39 * K            # 24 px per mm
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', 'P': 'abefg', ' ': ''}
def digit(d, x, y, c):
    w, h, t = 5.0 * K, 8.4 * K, .95 * K; m = h / 2; g = .25 * K
    P = dict(a=(0, 0, w, 0), g=(0, m, w, m), d=(0, h, w, h), f=(0, 0, 0, m), b=(w, 0, w, m), e=(0, m, 0, h), c=(w, m, w, h))
    for k in SEG[c]:
        x0, y0, x1, y1 = P[k]; hz = y0 == y1; a, b = ((x0 + g + t / 2, y0), (x1 - g - t / 2, y1)) if hz else ((x0, y0 + g + t / 2), (x1, y1 - g - t / 2)); u = t / 2
        q = [(a[0] - u, a[1]), (a[0], a[1] - u), (b[0], b[1] - u), (b[0] + u, b[1]), (b[0], b[1] + u), (a[0], a[1] + u)] if hz else [(a[0], a[1] - u), (a[0] + u, a[1]), (b[0] + u, b[1]), (b[0], b[1] + u), (b[0] - u, b[1]), (a[0] - u, a[1])]
        d.polygon([(x + px + .10 * (h - py), y + py) for px, py in q], fill=255)
def panel(txt, ring=None):
    seg = Image.new('L', (W, H)); ds = ImageDraw.Draw(seg); [digit(ds, (9.9 + 7.9 * i) * K, 7.0 * K, c) for i, c in enumerate(txt)]
    pr = Image.new('L', (W, H)); dp = ImageDraw.Draw(pr); f = ImageFont.truetype(font, int(2.05 * K))
    for cx, t in ((9.6, 'Function\nselection'), (25.4, 'Start battery\nlevel')): dp.multiline_text((cx * K, 21.4 * K), t, 215, f, 'mm', spacing=int(.25 * K), align='center')
    for i, cx in enumerate((9.6, 25.4)): r = 4.5 * K; dp.ellipse((cx * K - r, 30.6 * K - r, cx * K + r, 30.6 * K + r), outline=255 if ring == i else 225, width=int(.62 * K))
    s = np.asarray(seg, np.float32) / 255; g = np.asarray(seg.filter(ImageFilter.GaussianBlur(.9 * K)), np.float32) / 255; p = np.asarray(pr, np.float32) / 255; box = Image.new('L', (W, H)); ImageDraw.Draw(box).rectangle((6.5 * K, 4.6 * K, 28.5 * K, 17.6 * K), fill=255); b = np.asarray(box.filter(ImageFilter.GaussianBlur(.4 * K)), np.float32) / 255
    a = s[..., None] * (.92, .86, 1) + g[..., None] * (.22, .10, .42) + b[..., None] * (.018, .008, .030) + p[..., None] * .50 * np.array((1, 1, 1))
    if ring is not None: m = Image.new('L', (W, H)); cx = (9.6, 25.4)[ring] * K; r = 4.5 * K; ImageDraw.Draw(m).ellipse((cx - r, 30.6 * K - r, cx + r, 30.6 * K + r), fill=255); a = a + (np.asarray(m.filter(ImageFilter.GaussianBlur(.6 * K)), np.float32) / 255)[..., None] * (.10, .09, .16) + p[..., None] * .5
    Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(f'{out}/p_{txt.replace(" ", "_")}{"" if ring is None else "r%d" % ring}.png')
for t in ['P1', 'P2', 'P3', '  '] + ['%2d' % i for i in range(0, 66)]: panel(t)
panel('P1', 0); panel('P2', 0); panel('P3', 0); panel('P2', 1); panel('55', 1)

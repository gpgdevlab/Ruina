import sys, glob, numpy as np
from PIL import Image
d = sys.argv[1]
fs = sorted(glob.glob(d + "/cap_*.png")); out = []
for f in fs:
    a = np.asarray(Image.open(f).convert("RGB").resize((480, 270), Image.NEAREST)).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (b > g + 35) & (r > g + 10) & (b > 70)
    m[:40] = False
    ys, xs = np.nonzero(m)
    if len(xs) < 20: out.append((f, 0, 0, 0)); continue
    # largura do maior grupo de colunas
    cols = np.bincount(xs, minlength=480) > 1
    x0 = xs.min(); x1 = xs.max()
    out.append((f, x0, x1, ys.min()))
for f, x0, x1, y0 in out: print(f.split("cap_")[1][:-4], x0, x1, x1 - x0, y0)

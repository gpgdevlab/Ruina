import sys, glob, numpy as np
from PIL import Image
for f in sorted(glob.glob(sys.argv[1] + "/cap_*.png")):
    a = np.asarray(Image.open(f).convert("RGB"))[::3, ::3].astype(int)
    r = ((a[..., 0] > 180) & (a[..., 1] < 110) & (a[..., 2] < 100) & (a[..., 0] - a[..., 1] > 110)).sum()
    if r > 30: print(f.split("cap_")[1][:-4], r)

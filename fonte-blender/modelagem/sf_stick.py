"""Bonecos de palito de um BVH com PIL (sem matplotlib). uso: sf_stick.py arquivo f0 f1 n out.png [side|front|top]"""
import sys, math, numpy as np
from PIL import Image, ImageDraw
src = open("/home/ruina/work/scripts/bvh_plot.py").read().replace('import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt', "")
src = src.split('if __name__ == "__main__":')[0]
exec(src)
path, f0, f1, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
view = sys.argv[6] if len(sys.argv) > 6 else "side"
joints, data, ft = parse(path)
f1 = min(f1, len(data) - 1)
frames = np.linspace(f0, f1, n).astype(int)
cols = min(n, 8); rows = (n + cols - 1) // cols
W, H, S = 150, 200, 4.2
im = Image.new("RGB", (cols * W, rows * H), (255, 255, 255)); d = ImageDraw.Draw(im)
for k, f in enumerate(frames):
    P = fk(joints, data[f]); ox, oy = (k % cols) * W, (k // cols) * H
    h = {"side": 2, "front": 0}.get(view, 2)
    c = P[0]
    def tp(p): return (ox + W / 2 + (p[h] - c[h]) * S, oy + H - 12 - p[1] * S)
    d.line([(ox, oy + H - 12), (ox + W, oy + H - 12)], fill=(200, 200, 200))
    for j, jj in enumerate(joints):
        if jj["parent"] >= 0:
            col = (220, 0, 0) if "Left" in jj["name"] else ((0, 0, 220) if "Right" in jj["name"] else (0, 0, 0))
            d.line([tp(P[jj["parent"]]), tp(P[j])], fill=col, width=2)
    d.text((ox + 3, oy + 3), str(f), fill=(0, 0, 0))
im.save(out); print("frames", len(data), "ft", ft)

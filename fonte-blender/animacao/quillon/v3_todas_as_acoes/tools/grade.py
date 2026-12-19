import sys, glob
from PIL import Image, ImageDraw
d, dst, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
fs = [f for f in sorted(glob.glob(d + "/cap_*.png")) if t0 <= float(f.split("cap_")[1][:-4]) <= t1]
box = (140, 110, 340, 265); w, h = box[2] - box[0], box[3] - box[1]; C = 9
out = Image.new("RGB", (w * C, h * ((len(fs) + C - 1) // C)))
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((480, 270), Image.BOX).crop(box)
    out.paste(im, ((i % C) * w, (i // C) * h))
    ImageDraw.Draw(out).text(((i % C) * w + 2, (i // C) * h + 2), f.split("cap_")[1][:-4], fill=(255, 255, 0))
out.save(dst); print(dst, out.size)

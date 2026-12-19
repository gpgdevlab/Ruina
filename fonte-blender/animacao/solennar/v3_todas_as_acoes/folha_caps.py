import sys, glob
from PIL import Image, ImageDraw
d, out, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
fs = [f for f in sorted(glob.glob(d + "/cap_*.png")) if t0 <= float(f.split("cap_")[1][:-4]) <= t1]
cols = 12; tw, th = 150, 120
o = Image.new("RGB", (cols * tw, ((len(fs) + cols - 1) // cols) * th)); dr = ImageDraw.Draw(o)
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((480, 270), Image.NEAREST).crop((100, 90, 350, 270)).resize((tw, int(tw * 180 / 250)))
    o.paste(im, ((i % cols) * tw, (i // cols) * th)); dr.text(((i % cols) * tw + 2, (i // cols) * th + 108), f.split("cap_")[1][:-4], fill=(255, 255, 0))
o.save(out); print(out, o.size, len(fs))

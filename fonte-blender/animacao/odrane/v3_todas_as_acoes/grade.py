import sys, glob
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]; cols = 8
fs = sorted(glob.glob(d + "/cap_*.png"))
# recorta a faixa central onde estão os lutadores (metade de baixo), 480x270 -> recorte 240x110
ims = []
for f in fs:
    im = Image.open(f).convert("RGB").resize((480, 270), Image.BILINEAR).crop((120, 130, 360, 250)); ims.append((im, f))
W, H = 240, 120
g = Image.new("RGB", (W * cols, H * ((len(ims) + cols - 1) // cols)))
for i, (im, f) in enumerate(ims):
    g.paste(im, ((i % cols) * W, (i // cols) * H)); ImageDraw.Draw(g).text(((i % cols) * W + 2, (i // cols) * H + 2), f.split("cap_")[1][:-4], fill=(255, 255, 0))
g.save(out); print(g.size)

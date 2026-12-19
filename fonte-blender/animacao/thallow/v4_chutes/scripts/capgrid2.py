import sys, glob
from PIL import Image, ImageDraw
d, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
fs = sorted(glob.glob(d + "/cap_*.png"))[a:b]
cols = 10; box = (20, 110, 220, 250); W, H = (box[2]-box[0])*1, (box[3]-box[1])*1
g = Image.new("RGB", (cols * W, ((len(fs) + cols - 1) // cols) * H))
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((480, 270), Image.BILINEAR).crop(box)
    g.paste(im, ((i % cols) * W, (i // cols) * H)); ImageDraw.Draw(g).text(((i % cols) * W + 2, (i // cols) * H + 2), f.split("cap_")[1][:-4], fill=(255, 255, 0))
g.save(out)

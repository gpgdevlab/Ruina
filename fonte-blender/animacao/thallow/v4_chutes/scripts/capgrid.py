"""grade de miniaturas das capturas (480x270, recorte em volta do P1). uso: capgrid.py pasta out [ini fim]"""
import sys, glob
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(d + "/cap_*.png"))
a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, len(fs))
fs = fs[a:b]
cols = 10; W, H = 240, 135
g = Image.new("RGB", (cols * W, ((len(fs) + cols - 1) // cols) * H))
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((480, 270), Image.NEAREST).crop((0, 60, 480, 270)).resize((W, H))
    g.paste(im, ((i % cols) * W, (i // cols) * H)); ImageDraw.Draw(g).text(((i % cols) * W + 2, (i // cols) * H + 2), f.split("cap_")[1][:-4], fill=(255, 255, 0))
g.save(out)

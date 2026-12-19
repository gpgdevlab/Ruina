import glob, sys
from PIL import Image, ImageDraw
d, t0, t1, dst = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
fs = [f for f in sorted(glob.glob(d + '/cap_*.png')) if t0 <= float(f[-10:-4]) <= t1]
cw, ch = 160, 110; cols = 10
o = Image.new('RGB', (cw * 2 * cols, ch * 2 * ((len(fs) + cols - 1) // cols)))
for i, f in enumerate(fs):
    im = Image.open(f).resize((480, 270), Image.BILINEAR)
    # acha a Crysse: ela é P1 (esquerda); recorta 160x110 em volta do centro dos dois lutadores à esquerda
    c = im.crop((40, 150, 40 + cw, 150 + ch)) if len(sys.argv) < 6 else im.crop(tuple(map(int, sys.argv[5].split(','))))
    c = c.resize((cw * 2, ch * 2), Image.NEAREST)
    o.paste(c, ((i % cols) * cw * 2, (i // cols) * ch * 2)); ImageDraw.Draw(o).text(((i % cols) * cw * 2 + 3, (i // cols) * ch * 2 + 3), f[-10:-4], fill=(255, 255, 0))
o.save(dst); print(len(fs), o.size)

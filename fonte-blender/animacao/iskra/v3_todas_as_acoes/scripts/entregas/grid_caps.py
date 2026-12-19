import glob, sys
from PIL import Image, ImageDraw
d, dst = sys.argv[1], sys.argv[2]; box = tuple(int(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else (60, 360, 780, 790)
fs = sorted(glob.glob(d + '/cap_*.png')); cols = 10
w, h = (box[2] - box[0]) // 3, (box[3] - box[1]) // 3
out = Image.new('RGB', (w * cols, h * ((len(fs) + cols - 1) // cols)))
for i, f in enumerate(fs):
    im = Image.open(f).resize((480, 270), Image.BILINEAR).crop(tuple(v // 3 for v in box))
    out.paste(im, ((i % cols) * w, (i // cols) * h))
    ImageDraw.Draw(out).text(((i % cols) * w + 2, (i // cols) * h + 2), f.split('cap_')[1][:-4], fill=(255, 255, 0))
out.save(dst); print(out.size)

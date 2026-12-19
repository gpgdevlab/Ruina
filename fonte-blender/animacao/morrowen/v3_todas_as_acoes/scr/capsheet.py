import glob, sys
from PIL import Image, ImageDraw
src, dst, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
fs = sorted(glob.glob(src + '/cap_*.png'))[a:b]
cw, ch = 280, 170; n = 10
out = Image.new('RGB', (cw * n, ch * ((len(fs) + n - 1) // n)))
for i, f in enumerate(fs):
    im = Image.open(f).resize((480, 270), Image.NEAREST).crop((100, 100, 380, 270))
    out.paste(im, ((i % n) * cw, (i // n) * ch))
    ImageDraw.Draw(out).text(((i % n) * cw + 2, (i // n) * ch + 2), str(a + i), fill=(255, 255, 0))
out.save(dst)

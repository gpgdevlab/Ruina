"""Amplia quadros do render pixel do Solennar lado a lado (inspeção). uso: python3 solennar_zoom.py saida.png dir_frames q1 q2 ... [--s 4]"""
import sys
from PIL import Image
a = sys.argv[1:]; s = 4
if "--s" in a: i = a.index("--s"); s = int(a[i + 1]); a = a[:i] + a[i + 2:]
out, d, names = a[0], a[1], a[2:]
ims = []
for n in names:
    im = Image.open("%s/%s.png" % (d, n)); im = im.resize((im.size[0] * s, im.size[1] * s), Image.NEAREST)
    bg = Image.new("RGBA", im.size, (70, 62, 92, 255)); bg.alpha_composite(im); ims.append(bg.convert("RGB"))
W = sum(i.size[0] for i in ims) + 10 * len(ims); H = max(i.size[1] for i in ims)
o = Image.new("RGB", (W, H), (70, 62, 92)); x = 0
for i in ims: o.paste(i, (x, H - i.size[1])); x += i.size[0] + 10
o.save(out); print(o.size)

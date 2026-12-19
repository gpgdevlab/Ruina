"""Tira de quadros (frames/*.png) ampliados lado a lado, alinhados pela origem. uso: quillon_strip.py DIR out.png escala nome1 nome2 ..."""
import sys, json, os
from PIL import Image, ImageDraw
d, out, S = sys.argv[1], sys.argv[2], int(sys.argv[3]); names = sys.argv[4:]
tiles = []
for nm in names:
    an, i = nm.rsplit("_", 1); m = json.load(open(os.path.join(d, "meta", an + ".json")))
    q = [q for q in m["quadros"] if q["i"] == int(i)][0]
    tiles.append((Image.open(os.path.join(d, "frames", nm + ".png")).convert("RGBA"), q["origem"]))
up = max(o[1] for _, o in tiles); dn = max(im.size[1] - o[1] for im, o in tiles)
W = sum(im.size[0] for im, _ in tiles) + 8 * len(tiles)
img = Image.new("RGBA", (W, up + dn + 6), (64, 50, 90, 255)); x = 4
dr = ImageDraw.Draw(img); dr.line([(0, up + 2), (W, up + 2)], fill=(100, 85, 130, 255))
for im, o in tiles:
    img.alpha_composite(im, (x, up + 2 - o[1])); x += im.size[0] + 8
img = img.resize((img.size[0] * S, img.size[1] * S), Image.NEAREST)
img.convert("RGB").save(out); print(img.size)

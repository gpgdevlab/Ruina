"""Folha de prévia (frames + meta, sem empacotar). uso: python3 crysse_folha.py saida.png acao1,acao2 [passo] [escala]"""
import sys, json, os
from PIL import Image, ImageDraw
D = "/home/ruina/work/out/pixelB/crysse/"
out = sys.argv[1]; acts = sys.argv[2].split(","); step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
S = int(sys.argv[4]) if len(sys.argv) > 4 else 2
rows = []
for an in acts:
    m = json.load(open(D + "meta/%s.json" % an))
    tiles = []
    for q in m["quadros"][::step]:
        im = Image.open(D + "frames/" + q["arquivo"]).convert("RGBA")
        tiles.append((im, q["origem"][0], q["origem"][1], q["i"]))
    rows.append((an, tiles, m.get("props", {})))
lw = max(t[1] for r in rows for t in r[1]); rw = max(t[0].size[0] - t[1] for r in rows for t in r[1])
up = max(t[2] for r in rows for t in r[1]); dn = max(t[0].size[1] - t[2] for r in rows for t in r[1])
cw = lw + rw + 2; rh = up + dn + 12
ncol = max(len(r[1]) for r in rows)
img = Image.new("RGBA", ((cw * ncol + 60) * S, rh * len(rows) * S), (70, 58, 96, 255))
dr = ImageDraw.Draw(img)
for ri, (an, tiles, pr) in enumerate(rows):
    y0 = ri * rh
    dr.text((3, (y0 + 3) * S), an, fill=(255, 255, 255, 255))
    if "evento" in pr: dr.text((3, (y0 + 14) * S), str(pr["evento"]), fill=(255, 220, 120, 255))
    gy = (y0 + 4 + up) * S
    dr.line([(60 * S, gy), (img.size[0], gy)], fill=(110, 95, 140, 255))
    for ci, (im, ox, oy, i) in enumerate(tiles):
        x = 60 + ci * cw + lw - ox
        img.alpha_composite(im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST), (x * S, (y0 + 4 + up - oy) * S))
        dr.text(((60 + ci * cw + 2) * S, (y0 + rh - 9) * S), str(i), fill=(200, 200, 220, 255))
img.convert("RGB").save(out); print(img.size)

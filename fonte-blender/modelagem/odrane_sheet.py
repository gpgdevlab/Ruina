"""Folha de prévia de quadros do Odrane a partir de out/pixelB/odrane/frames + meta (sem empacotar).
uso: python3 odrane_sheet.py saida.png escala acao:i,acao:i,...   |  acao (todas as do meta) | acao/passo"""
import sys, json, os
from PIL import Image, ImageDraw
D = "/home/ruina/work/out/pixelB/odrane/"
out, S = sys.argv[1], int(sys.argv[2])
specs = sys.argv[3].split(",")
rows = []
cur = []
for sp in specs:
    if sp == "|":
        if cur: rows.append(cur); cur = []
        continue
    if ":" in sp:
        a, i = sp.split(":"); cur.append((a, int(i)))
    else:
        if cur: rows.append(cur); cur = []
        a, _, st = sp.partition("/"); st = int(st or 1)
        m = json.load(open(D + "meta/%s.json" % a))
        rows.append([(a, q["i"]) for q in m["quadros"]][::st])
if cur: rows.append(cur)
tiles = []
for r in rows:
    tr = []
    for a, i in r:
        m = json.load(open(D + "meta/%s.json" % a))
        q = [q for q in m["quadros"] if q["i"] == i][0]
        im = Image.open(D + "frames/" + q["arquivo"]).convert("RGBA")
        tr.append((a, i, im, q["origem"]))
    tiles.append(tr)
lw = max(t[3][0] for r in tiles for t in r) + 4; rw = max(t[2].size[0] - t[3][0] for r in tiles for t in r) + 4
up = max(t[3][1] for r in tiles for t in r) + 10; dn = max(t[2].size[1] - t[3][1] for r in tiles for t in r) + 2
cw, rh = lw + rw, up + dn
nc = max(len(r) for r in tiles)
img = Image.new("RGBA", (cw * nc * S, rh * len(tiles) * S), (70, 58, 96, 255))
dr = ImageDraw.Draw(img)
for ri, r in enumerate(tiles):
    y0 = ri * rh
    dr.line([(0, (y0 + up) * S), (img.size[0], (y0 + up) * S)], fill=(110, 95, 140, 255))
    for ci, (a, i, im, (ox, oy)) in enumerate(r):
        im2 = im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST)
        img.alpha_composite(im2, ((ci * cw + lw - ox) * S, (y0 + up - oy) * S))
        dr.text(((ci * cw + 2) * S, (y0 + 1) * S), "%s %d" % (a, i), fill=(255, 255, 255, 255))
img.convert("RGB").save(out); print(out, img.size)

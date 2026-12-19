"""Folha de prévia de todas as ações do pacote pixelB (lê <id>.json + páginas). uso: python3 pixelB_sheet.py ID [passo] [escala]"""
import sys, json, os
from PIL import Image, ImageDraw
cid = sys.argv[1]; step = int(sys.argv[2]) if len(sys.argv) > 2 else 2; S = int(sys.argv[3]) if len(sys.argv) > 3 else 2
d = "/home/ruina/work/out/pixelB/%s/" % cid
j = json.load(open(d + cid + ".json")); pages = {}
rows = []
for an, A in j["animacoes"].items():
    tiles = []
    for q in A["quadros"][::step]:
        p = q["pagina"]
        if p not in pages: pages[p] = Image.open(d + "%s_%d.png" % (cid, p)).convert("RGBA")
        x, y, w, h = q["rect"]; ox, oy = q["origem"]
        tiles.append((pages[p].crop((x, y, x + w, y + h)), ox, oy))
    rows.append((an, tiles))
cw = max(max(t[0].size[0] for t in r[1]) for r in rows) + 4
up = max(max(t[2] for t in r[1]) for r in rows); dn = max(max(t[0].size[1] - t[2] for t in r[1]) for r in rows)
lw = max(t[1] for r in rows for t in r[1]); rw = max(t[0].size[0] - t[1] for r in rows for t in r[1])
cw = lw + rw + 4; rh = up + max(dn, 0) + 12
ncol = max(len(r[1]) for r in rows)
out = Image.new("RGBA", ((cw * ncol + 70) * S, rh * len(rows) * S), (64, 50, 90, 255))
dr = ImageDraw.Draw(out)
for ri, (an, tiles) in enumerate(rows):
    y0 = ri * rh
    dr.text((4, (y0 + 4) * S), an, fill=(255, 255, 255, 255))
    dr.line([(70 * S, (y0 + up + 2) * S), (out.size[0], (y0 + up + 2) * S)], fill=(90, 75, 120, 255))
    for ci, (im, ox, oy) in enumerate(tiles):
        im2 = im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST)
        out.alpha_composite(im2, ((70 + ci * cw + lw - ox) * S, (y0 + 2 + up - oy) * S))
out.convert("RGB").save("/home/ruina/work/out/quillon/folha_%s.png" % cid)
print(out.size)

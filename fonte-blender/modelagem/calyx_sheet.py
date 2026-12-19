"""Folha de prévia do pacote pixel da Calyx. uso: python3 calyx_sheet.py SAIDA.png acao1,acao2 [passo] [escala] [dir]"""
import sys, json
from PIL import Image, ImageDraw
outp, acts = sys.argv[1], sys.argv[2].split(",")
step = int(sys.argv[3]) if len(sys.argv) > 3 else 1; S = int(sys.argv[4]) if len(sys.argv) > 4 else 3
d = sys.argv[5] if len(sys.argv) > 5 else "/home/ruina/work/out/pixelB/calyx/"
j = json.load(open(d + "calyx.json")); pages = {}
rows = []
for an in acts:
    A = j["animacoes"][an]; tiles = []
    for k, q in list(enumerate(A["quadros"]))[::step]:
        p = q["pagina"]
        if p not in pages: pages[p] = Image.open(d + "calyx_%d.png" % p).convert("RGBA")
        x, y, w, h = q["rect"]; ox, oy = q["origem"]
        tiles.append((pages[p].crop((x, y, x + w, y + h)), ox, oy, k))
    rows.append((an, tiles))
lw = max(t[1] for r in rows for t in r[1]); rw = max(t[0].size[0] - t[1] for r in rows for t in r[1])
up = max(t[2] for r in rows for t in r[1]); dn = max(t[0].size[1] - t[2] for r in rows for t in r[1])
cw = lw + rw + 2; rh = up + max(dn, 0) + 10
ncol = max(len(r[1]) for r in rows)
im = Image.new("RGBA", (70 + ncol * cw, len(rows) * rh), (66, 56, 84, 255)); dr = ImageDraw.Draw(im)
for ri, (an, tiles) in enumerate(rows):
    y0 = ri * rh; gy = y0 + up + 2
    dr.text((2, y0 + 2), an, fill=(230, 230, 230, 255))
    dr.line([(70, gy), (70 + ncol * cw, gy)], fill=(110, 96, 130, 255))
    for ci, (t, ox, oy, k) in enumerate(tiles):
        x = 70 + ci * cw + lw - ox; y = gy - oy
        im.alpha_composite(t, (x, y)); dr.text((70 + ci * cw + 1, y0 + 1), str(k), fill=(150, 140, 170, 255))
im = im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST)
im.save(outp); print(outp, im.size)

"""Folha de prévia do pacote pixel do Solennar (cópia de solennar_folha.py). uso: python3 grael_folha.py saida.png acao1,acao2,... [passo] [escala] [pkgdir]"""
import sys, json
from PIL import Image, ImageDraw
out = sys.argv[1]; acts = sys.argv[2].split(",")
step = int(sys.argv[3]) if len(sys.argv) > 3 else 1; S = int(sys.argv[4]) if len(sys.argv) > 4 else 3
d = sys.argv[5] if len(sys.argv) > 5 else "/home/ruina/work/out/pixelB/solennar/"
j = json.load(open(d + "solennar.json")); pages = {}
rows = []
for an in acts:
    A = j["animacoes"][an]; tiles = []
    for k, q in list(enumerate(A["quadros"]))[::step]:
        p = q["pagina"]
        if p not in pages: pages[p] = Image.open(d + "solennar_%d.png" % p).convert("RGBA")
        x, y, w, h = q["rect"]; ox, oy = q["origem"]
        tiles.append((pages[p].crop((x, y, x + w, y + h)), ox, oy, k))
    rows.append((an, tiles))
up = max(t[2] for r in rows for t in r[1]); dn = max(t[0].size[1] - t[2] for r in rows for t in r[1])
lw = max(t[1] for r in rows for t in r[1]); rw = max(t[0].size[0] - t[1] for r in rows for t in r[1])
cw = lw + rw + 4; rh = up + max(dn, 0) + 10
ncol = max(len(r[1]) for r in rows)
im = Image.new("RGBA", ((cw * ncol + 60) * S, rh * len(rows) * S), (70, 62, 92, 255))
dr = ImageDraw.Draw(im)
for ri, (an, tiles) in enumerate(rows):
    y0 = ri * rh
    dr.text((4, (y0 + 4) * S), an, fill=(255, 255, 255, 255))
    dr.line([(60 * S, (y0 + up + 2) * S), (im.size[0], (y0 + up + 2) * S)], fill=(110, 100, 140, 255))
    for ci, (t, ox, oy, k) in enumerate(tiles):
        t2 = t.resize((t.size[0] * S, t.size[1] * S), Image.NEAREST)
        im.alpha_composite(t2, ((60 + ci * cw + lw - ox) * S, (y0 + 2 + up - oy) * S))
        dr.text(((60 + ci * cw) * S + 2, (y0 + rh - 9) * S), str(k), fill=(200, 200, 220, 255))
im.convert("RGB").save(out)
print(im.size)

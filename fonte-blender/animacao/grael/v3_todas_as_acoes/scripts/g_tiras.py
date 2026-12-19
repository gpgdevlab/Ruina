"""tiras de uma pasta de render (frames/ + meta/): python3 g_tiras.py <pasta> <saida.png> acao1,acao2 [escala] [passo]"""
import json, sys, os
from PIL import Image, ImageDraw
d, outp, acts = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
esc = int(sys.argv[4]) if len(sys.argv) > 4 else 2
rows = []
for a in acts:
    m = json.load(open(f"{d}/meta/{a}.json"))
    q = m["quadros"]
    ims = [Image.open(f"{d}/frames/{r['arquivo']}").convert("RGBA") for r in q]
    L = max(r["origem"][0] for r in q); R = max(im.width - r["origem"][0] for im, r in zip(ims, q))
    T = max(r["origem"][1] for r in q); B = max(im.height - r["origem"][1] for im, r in zip(ims, q))
    cw = L + R + 4
    row = Image.new("RGBA", (cw * len(q), T + B + 14), (28, 28, 40, 255))
    dr = ImageDraw.Draw(row)
    for k, (im, r) in enumerate(zip(ims, q)):
        row.alpha_composite(im, (k * cw + L - r["origem"][0], T - r["origem"][1] + 12))
        dr.text((k * cw + 2, 0), str(k), fill=(200, 200, 120, 255))
        dr.line([(k * cw + L - 30, T + 12), (k * cw + L + 30, T + 12)], fill=(70, 70, 90, 255))
    dr.text((2, row.height - 12), a, fill=(255, 255, 255, 255))
    rows.append(row)
W = max(r.width for r in rows); H = sum(r.height for r in rows)
o = Image.new("RGBA", (W, H), (28, 28, 40, 255)); y = 0
for r in rows: o.alpha_composite(r, (0, y)); y += r.height
o = o.resize((o.width * esc, o.height * esc), Image.NEAREST)
o.save(outp); print(outp, o.size)

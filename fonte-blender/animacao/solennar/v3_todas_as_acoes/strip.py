# tira de quadros de um render (frames/<acao>_NN.png + meta) alinhados pela origem, escala k
import sys, json, glob
from PIL import Image, ImageDraw
d, out, k = sys.argv[1], sys.argv[2], int(sys.argv[3]); acts = sys.argv[4].split(",")
rows = []
for a in acts:
    m = json.load(open(f"{d}/meta/{a}.json")); qs = m["quadros"]
    ims = [Image.open(f"{d}/frames/{q['arquivo']}").convert("RGBA") if 'arquivo' in q else None for q in qs]
    rows.append((a, ims, qs))
CW = 130; H = 200
W = CW * max(len(r[1]) for r in rows)
o = Image.new("RGBA", (W, H * len(rows)), (28, 28, 40, 255)); dr = ImageDraw.Draw(o)
for j, (a, ims, qs) in enumerate(rows):
    for i, (im, q) in enumerate(zip(ims, qs)):
        ox, oy = q["origem"]
        o.alpha_composite(im, (int(CW * i + 40 - ox), int(H * j + 185 - oy)))
        dr.text((CW * i + 2, H * j + 2), str(i), fill=(255, 220, 120))
    dr.text((2, H * j + 188), a, fill=(255, 220, 120))
o = o.resize((o.width * k, o.height * k), Image.NEAREST); o.save(out); print(out, o.size)

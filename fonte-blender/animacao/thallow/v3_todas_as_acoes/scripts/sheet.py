"""folha: uma linha por (pasta, ação); quadros alinhados pela origem. uso: sheet.py out.png escala acao1,acao2 pasta1 [pasta2 ...]"""
import sys, json
from PIL import Image, ImageDraw
out, sc, acts = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(",")
dirs = sys.argv[4:]
rows = []
for a in acts:
    for d in dirs:
        js = json.load(open(f"{d}/thallow.json")); pg = {}
        an = js["animacoes"].get(a)
        if not an: continue
        fr = []
        for q in an["quadros"]:
            p = q["pagina"]
            if p not in pg: pg[p] = Image.open(f"{d}/thallow_{p}.png").convert("RGBA")
            x, y, w, h = q["rect"]; fr.append((pg[p].crop((x, y, x + w, y + h)), q["origem"]))
        rows.append((a, d, fr))
CW, CH, OX, OY = 130, 120, 50, 112
W = max(len(r[2]) for r in rows) * CW
img = Image.new("RGBA", (W, CH * len(rows)), (70, 66, 84, 255)); dr = ImageDraw.Draw(img)
for ri, (a, d, fr) in enumerate(rows):
    for i, (im, o) in enumerate(fr):
        img.alpha_composite(im, (i * CW + OX - o[0], ri * CH + OY - o[1]))
    dr.line((0, ri * CH + OY, W, ri * CH + OY), fill=(110, 110, 120, 255))
    dr.text((2, ri * CH + 2), f"{a} {d.split('/')[-1]}", fill=(255, 255, 0, 255))
img = img.resize((img.width * sc, img.height * sc), Image.NEAREST)
img.save(out); print(out, img.size)

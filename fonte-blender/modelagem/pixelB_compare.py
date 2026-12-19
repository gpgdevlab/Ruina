"""Comparativo: render ilustrado | pixelA | pixelB (ampliados 3x nearest; ilustrado a 3/4 = mesma escala).
uso: python3 pixelB_compare.py ID [acao:i,...] [saida.png]"""
import sys, os, json
import numpy as np
from PIL import Image
cid = sys.argv[1]
picks = [tuple(x.split(":")) for x in (sys.argv[2] if len(sys.argv) > 2 else "idle:0,jab:5,kick_round:9,hit_high:3").split(",")]
outp = sys.argv[3] if len(sys.argv) > 3 else "/home/ruina/work/out/pixelB/comparativo_%s.png" % cid
ILL = "/home/ruina/work/out/sprites/%s" % cid
PA = "/home/ruina/pdm/assets/%s/pixel" % cid
PB = "/home/ruina/work/out/pixelB/%s" % cid
ja = json.load(open(os.path.join(PA, cid + ".json"))); pages = {}
S = 3
rows = []
for an, k in picks:
    k = int(k)
    q = json.load(open(os.path.join(ILL, "meta", an + ".json")))["quadros"][k]
    ill = Image.open(os.path.join(ILL, "frames", q["arquivo"])).convert("RGBA")
    ill = ill.resize((ill.size[0] * S // 4, ill.size[1] * S // 4), Image.LANCZOS)
    fa = ja["animacoes"][an]["quadros"][k]
    if fa["pagina"] not in pages: pages[fa["pagina"]] = Image.open(os.path.join(PA, "%s_%d.png" % (cid, fa["pagina"]))).convert("RGBA")
    x, y, w, h = fa["rect"]; pa = pages[fa["pagina"]].crop((x, y, x + w, y + h))
    pa = pa.resize((w * S, h * S), Image.NEAREST)
    pb = Image.open(os.path.join(PB, "frames", "%s_%02d.png" % (an, k))).convert("RGBA")
    bb = pb.getbbox(); pb = pb.crop(bb)
    pb = pb.resize((pb.size[0] * S, pb.size[1] * S), Image.NEAREST)
    rows.append((ill, pa, pb))
colw = max(max(t.size[0] for t in r) for r in rows) + 16
H = sum(max(t.size[1] for t in r) + 16 for r in rows)
out = Image.new("RGBA", (colw * 3, H), (64, 50, 90, 255))
y = 0
for r in rows:
    hh = max(t.size[1] for t in r) + 16
    for ci, t in enumerate(r):
        out.alpha_composite(t, (ci * colw + 8, y + hh - 8 - t.size[1]))
    y += hh
out.convert("RGB").save(outp)
print(outp, out.size)

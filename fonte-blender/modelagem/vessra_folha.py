"""Folha de conferência do Thallow a partir de frames/ + meta/ (alinha pela origem, linha do chão).
uso: python3 thallow_folha.py DIR SAIDA.png [acao[:passo],...] [escala]"""
import sys, os, json, glob
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
acts = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
S = int(sys.argv[4]) if len(sys.argv) > 4 else 2
metas = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(d + "/meta/*.json")}
order = ["idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block",
         "knockdown", "getup", "victory", "intro", "crouch", "crouch_down", "crouch_block", "crouch_punch", "crouch_kick",
         "jump", "jump_kick", "jump_punch", "special"]
rows = []
for spec in (acts or [a for a in order if a in metas]):
    if "@" in spec:
        an, ii = spec.split("@"); sel = [q for q in metas.get(an, {"quadros": []})["quadros"] if q["i"] in map(int, ii.split("."))]
    else:
        an, st = (spec.split(":") + ["1"])[:2]; sel = metas.get(an, {"quadros": []})["quadros"][::int(st)]
    if an not in metas: continue
    tiles = []
    for q in sel:
        fp = d + "/frames/" + q["arquivo"]
        if not os.path.exists(fp): continue
        im = Image.open(fp).convert("RGBA")
        tiles.append((im, q["origem"][0], q["origem"][1], q["i"]))
    if tiles: rows.append((an, tiles))
up = max(t[2] for r in rows for t in r[1]); dn = max(t[0].size[1] - t[2] for r in rows for t in r[1])
lw = max(t[1] for r in rows for t in r[1]); rw = max(t[0].size[0] - t[1] for r in rows for t in r[1])
cw = lw + rw + 2; rh = up + dn + 10
ncol = max(len(r[1]) for r in rows)
img = Image.new("RGBA", ((cw * ncol + 60) * S, rh * len(rows) * S), (78, 70, 96, 255))
dr = ImageDraw.Draw(img)
for ri, (an, tiles) in enumerate(rows):
    y0 = ri * rh
    dr.text((3, (y0 + 3) * S), an, fill=(255, 255, 255, 255))
    dr.line([(60 * S, (y0 + up + 1) * S), (img.size[0], (y0 + up + 1) * S)], fill=(120, 110, 140, 255))
    for ci, (im, ox, oy, i) in enumerate(tiles):
        im2 = im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST)
        img.alpha_composite(im2, ((60 + ci * cw + lw - ox) * S, (y0 + 1 + up - oy) * S))
        dr.text(((60 + ci * cw + 2) * S, (y0 + rh - 9) * S), str(i), fill=(200, 200, 220, 255))
img.convert("RGB").save(out)
print(img.size)

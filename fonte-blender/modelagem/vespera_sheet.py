"""Folha de prévia da Vespera direto de frames/ + meta/ (sem precisar empacotar).
uso: python3 vespera_sheet.py SAIDA.png [acao1,acao2] [passo] [escala]"""
import sys, json, os, glob
from PIL import Image, ImageDraw
d = "/home/ruina/work/out/pixelB/vespera/"
out = sys.argv[1]; acts = [a for a in (sys.argv[2] if len(sys.argv) > 2 else "").split(",") if a]
step = int(sys.argv[3]) if len(sys.argv) > 3 else 1; S = int(sys.argv[4]) if len(sys.argv) > 4 else 2
ORDER = ["idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block",
         "knockdown", "getup", "victory", "intro", "crouch", "crouch_down", "crouch_block", "crouch_punch", "crouch_kick",
         "jump", "jump_kick", "jump_punch", "special"]
names = [a for a in ORDER if os.path.exists(d + "meta/%s.json" % a) and (not acts or a in acts)]
rows = []
for an in names:
    m = json.load(open(d + "meta/%s.json" % an)); oc = [int(v) for v in m["origem_canvas"]]
    tiles = []
    for q in m["quadros"][::step]:
        im = Image.open(d + "frames/" + q["arquivo"]).convert("RGBA")
        x, y, w, h = q["rect_canvas"]
        tiles.append((im, x - oc[0], y - oc[1], q["i"]))
    rows.append((an, tiles))
L = min(t[1] for r in rows for t in r[1]); R = max(t[1] + t[0].size[0] for r in rows for t in r[1])
T = min(t[2] for r in rows for t in r[1]); B = max(t[2] + t[0].size[1] for r in rows for t in r[1])
cw = R - L + 6; rh = B - T + 14
ncol = max(len(r[1]) for r in rows)
img = Image.new("RGBA", ((cw * ncol + 70) * S, rh * len(rows) * S), (70, 58, 96, 255))
dr = ImageDraw.Draw(img)
for ri, (an, tiles) in enumerate(rows):
    y0 = ri * rh
    dr.text((4, (y0 + 4) * S), an, fill=(255, 255, 255, 255))
    gy = y0 + 10 - T
    dr.line([(70 * S, gy * S), (img.size[0], gy * S)], fill=(110, 95, 140, 255))
    for ci, (im, ox, oy, i) in enumerate(tiles):
        x0 = 70 + ci * cw - L
        dr.text(((70 + ci * cw) * S, (y0 + 2) * S), str(i), fill=(200, 200, 200, 255))
        img.alpha_composite(im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST), ((x0 + ox) * S, (gy + oy) * S))
img.convert("RGB").save(out); print(out, img.size)

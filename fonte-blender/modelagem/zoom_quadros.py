"""(18/12) Amplia quadros escolhidos (dir com <id>.json/atlas): uso: python zoom_quadros.py <id> <dir> <saida> anim:q,anim:q,..."""
import json, sys
from PIL import Image, ImageDraw
cid, base, out, lst = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
j = json.load(open(f"{base}/{cid}.json")); atl = Image.open(f"{base}/{cid}_0.png").convert("RGBA")
S = 4; CW, CH = 130, 135; o = Image.new("RGB", (CW * S * len(lst), CH * S), (34, 34, 44)); d = ImageDraw.Draw(o)
for i, it in enumerate(lst):
    an, q = it.split(":"); q = j["animacoes"][an]["quadros"][int(q)]
    x, y, w, h = q["rect"]; ox, oy = q["origem"]
    im = atl.crop((x, y, x + w, y + h)).resize((w * S, h * S), Image.NEAREST)
    bx = i * CW * S + 45 * S; by = (CH - 5) * S
    o.paste(im, (int(bx - ox * S), int(by - oy * S)), im)
    d.line((i * CW * S, by, (i + 1) * CW * S - 4, by), fill=(90, 90, 110)); d.text((i * CW * S + 6, 6), it, fill=(255, 255, 0))
o.save(out); print(out, o.size)

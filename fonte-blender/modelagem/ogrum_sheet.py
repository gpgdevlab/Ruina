"""Folha de prévia dos quadros pixel do Ogrum: python3 ogrum_sheet.py FRAMES_DIR OUT.png [acoes] [escala] [passo]"""
import sys, os, glob, json
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
acts = [a for a in (sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] != "-" else []) if a]
sc = int(sys.argv[4]) if len(sys.argv) > 4 else 2
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
meta = os.path.join(os.path.dirname(d.rstrip("/")), "meta")
if not acts:
    acts = sorted({os.path.basename(p).rsplit("_", 1)[0] for p in glob.glob(d + "/*.png")})
rows = []
for a in acts:
    m = json.load(open(os.path.join(meta, a + ".json")))
    fr = []
    for q in m["quadros"][::step]:
        im = Image.open(os.path.join(d, q["arquivo"])).convert("RGBA")
        fr.append((im, q["origem"], q["i"]))
    rows.append((a, fr))
CW = max(max(im.size[0] for im, _, _ in fr) for _, fr in rows) + 6
UP = max(max(o[1] for _, o, _ in fr) for _, fr in rows) + 4
DN = max(max(im.size[1] - o[1] for im, o, _ in fr) for _, fr in rows) + 4
RH = UP + DN + 10
ncol = max(len(fr) for _, fr in rows)
W = 60 + ncol * CW; H = len(rows) * RH
sheet = Image.new("RGBA", (W, H), (58, 50, 86, 255))
dr = ImageDraw.Draw(sheet)
for r, (a, fr) in enumerate(rows):
    y0 = r * RH; gy = y0 + 10 + UP
    dr.line([(55, gy), (W, gy)], fill=(90, 80, 120, 255))
    dr.text((2, y0 + 2), a, fill=(230, 230, 230, 255))
    for c, (im, o, i) in enumerate(fr):
        cx = 60 + c * CW + CW // 2
        sheet.alpha_composite(im, (cx - o[0], gy - o[1]))
        dr.text((60 + c * CW + 1, y0 + 1), str(i), fill=(160, 160, 190, 255))
sheet = sheet.resize((W * sc, H * sc), Image.NEAREST)
sheet.save(out); print(out, sheet.size)

"""folha de contato dos quadros brutos (frames/) de ações: python3 animY_sheet.py out.png scale acao1 acao2 ..."""
import sys, json, os
from PIL import Image, ImageDraw
root = "/home/ruina/work/out/sprites/ysolde"
out, sc = sys.argv[1], float(sys.argv[2]); acts = sys.argv[3:]
rows = []
for an in acts:
    m = json.load(open(f"{root}/meta/{an}.json"))
    ims = []
    for q in m["quadros"]:
        im = Image.open(f"{root}/frames/{q['arquivo']}")
        x, y, w, h = q["rect_canvas"]
        ims.append((im, x, y))
    rows.append((an, ims, m))
# canvas common bounding per row
W = 0; tiles = []
for an, ims, m in rows:
    x0 = min(x for _, x, _ in ims); y0 = min(y for _, _, y in ims)
    x1 = max(x + im.size[0] for im, x, _ in ims); y1 = max(y + im.size[1] for im, _, y in ims)
    cw, ch = int((x1 - x0) * sc), int((y1 - y0) * sc)
    tiles.append((an, ims, x0, y0, cw, ch, m))
    W = max(W, cw * len(ims))
H = sum(t[5] + 14 for t in tiles)
S = Image.new("RGBA", (W, H), (60, 60, 70, 255)); d = ImageDraw.Draw(S); yy = 0
for an, ims, x0, y0, cw, ch, m in tiles:
    oc = m["origem_canvas"]
    for k, (im, x, y) in enumerate(ims):
        t = Image.new("RGBA", (cw, ch), (90, 90, 100, 255) if k % 2 else (80, 80, 92, 255))
        im2 = im.resize((max(1, int(im.size[0] * sc)), max(1, int(im.size[1] * sc))))
        t.alpha_composite(im2, (int((x - x0) * sc), int((y - y0) * sc)))
        dd = ImageDraw.Draw(t); gy = int((oc[1] - y0) * sc); dd.line([(0, gy), (cw, gy)], fill=(255, 255, 0, 255))
        dd.text((2, 2), str(k), fill=(255, 255, 255, 255))
        S.alpha_composite(t, (k * cw, yy + 14))
    d.text((2, yy), an, fill=(255, 255, 255, 255)); yy += ch + 14
S.convert("RGB").save(out)
print(S.size)

"""python3 animY_rows.py ROOT out.png scale acao[:i0-i1] ... — uma linha por ação, mesmo enquadramento na linha"""
import sys, json
from PIL import Image, ImageDraw
root, out, sc = sys.argv[1], sys.argv[2], float(sys.argv[3])
rows = []
for spec in sys.argv[4:]:
    an, _, rg = spec.partition(":")
    m = json.load(open(f"{root}/meta/{an}.json")); Q = m["quadros"]
    if rg: a, b = map(int, rg.split("-")); Q = [q for q in Q if a <= q["i"] <= b]
    rows.append((an, m, Q))
tiles = []
for an, m, Q in rows:
    x0 = min(q["rect_canvas"][0] for q in Q); y0 = min(q["rect_canvas"][1] for q in Q)
    x1 = max(q["rect_canvas"][0] + q["rect_canvas"][2] for q in Q); y1 = max(q["rect_canvas"][1] + q["rect_canvas"][3] for q in Q)
    oc = m["origem_canvas"]; y1 = max(y1, oc[1] + 4)
    tiles.append((an, m, Q, x0, y0, int((x1 - x0) * sc), int((y1 - y0) * sc)))
W = max(t[5] * len(t[2]) for t in tiles); H = sum(t[6] + 12 for t in tiles)
S = Image.new("RGB", (W, H), (40, 40, 48)); d = ImageDraw.Draw(S); yy = 0
for an, m, Q, x0, y0, cw, ch in tiles:
    oc = m["origem_canvas"]
    d.text((2, yy), an + (" evento=%s" % m.get("evento") if m.get("evento") else ""), fill=(255, 255, 255))
    for k, q in enumerate(Q):
        im = Image.open(f"{root}/frames/{q['arquivo']}"); x, y = q["rect_canvas"][:2]
        t = Image.new("RGBA", (cw, ch), (92, 92, 104, 255) if k % 2 else (78, 78, 90, 255))
        t.alpha_composite(im.resize((max(1, int(im.size[0] * sc)), max(1, int(im.size[1] * sc)))), (int((x - x0) * sc), int((y - y0) * sc)))
        dd = ImageDraw.Draw(t); gy = int((oc[1] - y0) * sc); gx = int((oc[0] - x0) * sc)
        dd.line([(0, gy), (cw, gy)], fill=(255, 220, 0)); dd.line([(gx, gy - 5), (gx, gy + 5)], fill=(255, 0, 0))
        dd.text((2, 2), str(q["i"]), fill=(255, 255, 255)); S.paste(t.convert("RGB"), (k * cw, yy + 12))
    yy += ch + 12
S.save(out); print(S.size)

"""folha de prévia do pixel final (3x, nearest): python3 animY_pixsheet.py out.png escala acao ..."""
import sys, json
from PIL import Image, ImageDraw
D = "/home/ruina/pdm/assets/ysolde/pixel/"
J = json.load(open(D + "ysolde.json")); pages = {}
out, sc = sys.argv[1], int(sys.argv[2]); acts = sys.argv[3:]
def page(i):
    if i not in pages: pages[i] = Image.open(D + "ysolde_%d.png" % i).convert("RGBA")
    return pages[i]
rows = []
for an in acts:
    A = J["animacoes"][an]; Q = A["quadros"]
    L = max(q["origem"][0] for q in Q); R = max(q["rect"][2] - q["origem"][0] for q in Q)
    T = max(q["origem"][1] for q in Q); B = max(q["rect"][3] - q["origem"][1] for q in Q)
    rows.append((an, A, Q, L, R, T, B))
W = max((r[3] + r[4]) * len(r[2]) for r in rows) * sc; H = sum((r[5] + r[6]) * sc + 12 for r in rows)
S = Image.new("RGB", (W, H), (36, 30, 52)); d = ImageDraw.Draw(S); yy = 0
for an, A, Q, L, R, T, B in rows:
    d.text((2, yy), "%s %s" % (an, {k: v for k, v in A.items() if k not in ("quadros",)}), fill=(255, 255, 255))
    cw, ch = (L + R), (T + B)
    for k, q in enumerate(Q):
        x, y, w, h = q["rect"]; im = page(q["pagina"]).crop((x, y, x + w, y + h))
        t = Image.new("RGBA", (cw, ch), (70, 60, 96, 255) if k % 2 else (58, 50, 82, 255))
        t.alpha_composite(im, (L - q["origem"][0], T - q["origem"][1]))
        t = t.resize((cw * sc, ch * sc), Image.NEAREST); dd = ImageDraw.Draw(t)
        dd.line([(0, T * sc), (cw * sc, T * sc)], fill=(255, 210, 0)); dd.line([(L * sc, T * sc - 6), (L * sc, T * sc + 6)], fill=(255, 0, 0))
        dd.text((2, 2), str(k), fill=(255, 255, 255)); S.paste(t.convert("RGB"), (k * cw * sc, yy + 12))
    yy += ch * sc + 12
S.save(out); print(S.size)

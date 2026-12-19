"""Folha de prévia (3x, nearest) das ações pixel do Morrowen. uso: python3 sf_folha_pixel_morrowen.py acoes out.png [cols]"""
import sys, json
from PIL import Image, ImageDraw
D = "/home/ruina/pdm/assets/morrowen/pixel/"
J = json.load(open(D + "morrowen.json")); pages = {}
acts = sys.argv[1].split(","); out = sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 10
SC = 3; PXM = J["px_por_metro"]
STRIKE = {"crouch_punch": "hand_l", "crouch_kick": "foot_r", "jump_kick": "foot_r", "jump_punch": "hand_l",
          "special": "hand_r", "jab": "hand_l", "kick_front": "foot_r"}
cw, ch = int(sys.argv[4]) if len(sys.argv) > 4 else 150, 170; gy = 148; ox = int(sys.argv[5]) if len(sys.argv) > 5 else 50
lines = []
for an in acts:
    A = J["animacoes"][an]; cells = []
    for i, q in enumerate(A["quadros"]):
        p = q["pagina"]
        if p not in pages: pages[p] = Image.open(D + "morrowen_%d.png" % p).convert("RGBA")
        x, y, w, h = q["rect"]; spr = pages[p].crop((x, y, x + w, y + h))
        c = Image.new("RGBA", (cw, ch), (58, 46, 84, 255)); d = ImageDraw.Draw(c)
        d.line([(0, gy), (cw, gy)], fill=(100, 90, 120))
        for m in range(-1, 3): d.point((ox + m * PXM // 2, gy + 1), fill=(200, 200, 220))
        c.alpha_composite(spr, (ox - q["origem"][0], gy - q["origem"][1]))
        if an in STRIKE:
            fx, fy = q["ossos"][STRIKE[an]]
            d.point((ox + round(fx * PXM), gy - round(fy * PXM)), fill=(255, 40, 40))
        d.text((2, 1), "%s %d" % (an[:12], i), fill=(255, 255, 190))
        if A.get("evento", {}).get("lancar") == i: d.text((2, 11), "LANCAR", fill=(120, 255, 120))
        cells.append(c)
    for j in range(0, len(cells), cols): lines.append(cells[j:j + cols])
S = Image.new("RGBA", (cw * cols, ch * len(lines)), (20, 16, 30, 255))
for r, row in enumerate(lines):
    for k, c in enumerate(row): S.paste(c, (k * cw, r * ch))
S = S.resize((S.width * SC, S.height * SC), Image.NEAREST)
S.save(out); print(out, S.size)

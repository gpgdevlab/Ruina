"""ref_x_novo_<grupo>.png (1x e 2x): referência (comparação interna) | 17/12 | novo. uso: folhas_ref.py <json_novo>"""
import sys, json, os
from PIL import Image, ImageDraw
NOVO = sys.argv[1]; OLD = "/mnt/project-files/ruina-arcana/assets/odrane/pixel/odrane.json"
G = {"socos": ["jab", "cross"], "chutes": ["kick_front", "kick_round"],
     "agachados": ["crouch_punch", "crouch_kick", "crouch_block"], "pulo_ar": ["jump", "jump_punch", "jump_kick"],
     "dano_queda": ["hit_high", "hit_low", "knockdown", "getup"]}
def faixa(jp, acts):
    d = json.load(open(jp)); base = os.path.dirname(jp); pags = {}; cols = []
    for a in acts:
        q = d["animacoes"][a]["quadros"]
        ox = max(r["origem"][0] for r in q); oy = max(r["origem"][1] for r in q)
        W = max(r["rect"][2] - r["origem"][0] for r in q) + ox; H = max(r["rect"][3] - r["origem"][1] for r in q) + oy
        im = Image.new("RGBA", (W * len(q) + 8, max(H, 130)), (28, 28, 40, 255))
        for k, r in enumerate(q):
            p = r["pagina"]
            if p not in pags: pags[p] = Image.open(f"{base}/odrane_{p}.png").convert("RGBA")
            x, y, w, h = r["rect"]
            im.alpha_composite(pags[p].crop((x, y, x + w, y + h)), (k * W + ox - r["origem"][0], im.height - H + oy - r["origem"][1]))
        cols.append(im)
    out = Image.new("RGBA", (sum(c.width for c in cols), max(c.height for c in cols)), (10, 10, 14, 255)); x = 0
    for c in cols: out.paste(c, (x, out.height - c.height)); x += c.width
    return out
for g, acts in G.items():
    ref = Image.open(f"/root/anim3/odrane/ref/ref_{g}.png").convert("RGBA")
    ref = ref.resize((int(ref.width * 125 / ref.height), 125), Image.NEAREST)
    rows = [("referencia SF2 (so comparacao interna)", ref), ("17/12", faixa(OLD, acts)), ("novo", faixa(NOVO, acts))]
    W = max(r.width for _, r in rows); H = sum(r.height + 14 for _, r in rows)
    o = Image.new("RGBA", (W, H), (0, 0, 0, 255)); y = 0; dr = ImageDraw.Draw(o)
    for t, r in rows:
        dr.text((2, y), t + "  (" + ",".join(acts) + ")", fill=(255, 220, 90)); o.paste(r, (0, y + 13)); y += r.height + 14
    o.save(f"/root/anim3/odrane/ref_x_novo_{g}_1x.png"); o.resize((W * 2, H * 2), Image.NEAREST).save(f"/root/anim3/odrane/ref_x_novo_{g}_2x.png")
    print(g, o.size)

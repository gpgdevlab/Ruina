"""ref_x_novo_<grupo>.png: 3 faixas (referência SF2 recortada | 17/12 | novo), 1x e 2x."""
import json, sys
from PIL import Image, ImageDraw
REF = "/root/ref_sf2/791128e2.png"
V2 = "/mnt/project-files/ruina-arcana/assets/iskra/pixel"; NOVO = sys.argv[1] if len(sys.argv) > 1 else "/root/anim3/jogo_iskra/assets/iskra/pixel"
OUT = "/root/anim3/iskra/"
G = {"socos": ((284, 28, 1000, 128), ["jab", "cross"]),
     "chutes": ((284, 155, 1095, 256), ["kick_front", "kick_round"]),
     "agachados": ((392, 402, 1045, 476), ["crouch_punch", "crouch_kick", "crouch_block"]),
     "pulo_ar": ((0, 640, 445, 746), ["jump", "jump_kick", "jump_punch"]),
     "dano_queda": ((730, 645, 1230, 742), ["hit_high", "hit_low", "knockdown", "getup"])}
BG = (40, 38, 52, 255)
def tira(d, acao):
    j = json.load(open(f"{d}/iskra.json"))["animacoes"]
    if acao not in j: return None
    q = j[acao]["quadros"]; pages = {}
    def pg(n):
        if n not in pages: pages[n] = Image.open(f"{d}/iskra_{n}.png").convert("RGBA")
        return pages[n]
    ims = [pg(r.get("pagina", 0)).crop((r["rect"][0], r["rect"][1], r["rect"][0] + r["rect"][2], r["rect"][1] + r["rect"][3])) for r in q]
    ox = max(r["origem"][0] for r in q); oy = max(r["origem"][1] for r in q)
    W = max(im.width - r["origem"][0] for im, r in zip(ims, q)) + ox + 2
    H = max(im.height - r["origem"][1] for im, r in zip(ims, q)) + oy
    c = Image.new("RGBA", (W * len(q), H + 2), BG)
    for k, (im, r) in enumerate(zip(ims, q)):
        c.alpha_composite(im, (k * W + ox - r["origem"][0], oy - r["origem"][1] + 1))
    return c
def faixa(d, acoes):
    ts = [t for t in (tira(d, a) for a in acoes) if t]
    W = sum(t.width for t in ts) + 8 * (len(ts) - 1); H = max(t.height for t in ts)
    c = Image.new("RGBA", (W, H), (20, 20, 28, 255)); x = 0
    for t in ts: c.alpha_composite(t, (x, H - t.height)); x += t.width + 8
    return c
for g, (box, acoes) in G.items():
    ref = Image.open(REF).convert("RGBA").crop(box)
    fs = [("referencia (so logica)", ref), ("17/12", faixa(V2, acoes)), ("novo", faixa(NOVO, acoes))]
    W = max(f.width for _, f in fs); H = sum(f.height + 12 for _, f in fs)
    c = Image.new("RGBA", (W, H), (20, 20, 28, 255)); dr = ImageDraw.Draw(c); y = 0
    for nome, f in fs:
        dr.text((2, y), nome + "  " + ",".join(acoes) if nome != fs[0][0] else nome, fill=(230, 230, 230, 255)); y += 11
        c.alpha_composite(f, (0, y)); y += f.height + 1
    c.save(f"{OUT}ref_x_novo_{g}.png"); c.resize((W * 2, H * 2), Image.NEAREST).save(f"{OUT}ref_x_novo_{g}_2x.png")
    print(g, c.size)

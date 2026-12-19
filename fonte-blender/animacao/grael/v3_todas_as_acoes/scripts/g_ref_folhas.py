"""ref_x_novo_<grupo>.png (1x e 2x): referência (só comparação interna) | 17/12 | novo.  uso: python3 g_ref_folhas.py <pixel_novo_dir> <saida_dir>"""
import json, sys, os
from PIL import Image, ImageDraw
NOVO, OUT = sys.argv[1], sys.argv[2]
V17 = "/mnt/project-files/ruina-arcana/assets/grael/pixel"
REF = "/root/ref_sf2/791128e2.png"
GR = {"socos": (["jab", "cross"], [(283, 28, 1000, 128)]),
      "chutes": (["kick_front", "kick_round"], [(283, 155, 1095, 255)]),
      "agachados": (["crouch_punch", "crouch_kick"], [(390, 285, 1105, 475)]),
      "pulo_ar": (["jump", "jump_punch", "jump_kick"], [(0, 505, 275, 612), (0, 640, 445, 745)]),
      "dano_queda": (["hit_high", "hit_low", "knockdown", "getup"], [(728, 645, 1424, 745)])}
BG = (28, 28, 40, 255)
def tira(d, acao):
    j = json.load(open(f"{d}/grael.json")); q = j["animacoes"][acao]["quadros"]; pags = {}
    L = max(r["origem"][0] for r in q); R = max(r["rect"][2] - r["origem"][0] for r in q)
    T = max(r["origem"][1] for r in q); B = max(r["rect"][3] - r["origem"][1] for r in q)
    cw = L + R + 2
    out = Image.new("RGBA", (cw * len(q), T + B + 10), BG); dr = ImageDraw.Draw(out)
    for k, r in enumerate(q):
        p = r["pagina"]
        if p not in pags: pags[p] = Image.open(f"{d}/grael_{p}.png").convert("RGBA")
        x, y, w, h = r["rect"]; im = pags[p].crop((x, y, x + w, y + h))
        out.alpha_composite(im, (k * cw + L - r["origem"][0], T - r["origem"][1] + 9))
    dr.text((1, 0), acao, fill=(230, 230, 140, 255))
    return out
def banda(d, acts, titulo):
    ts = [tira(d, a) for a in acts]
    W = sum(t.width for t in ts) + 8 * len(ts); H = max(t.height for t in ts) + 12
    b = Image.new("RGBA", (W, H), BG); x = 0
    for t in ts: b.alpha_composite(t, (x, 12 + H - 12 - t.height)); x += t.width + 8
    ImageDraw.Draw(b).text((2, 0), titulo, fill=(255, 255, 255, 255))
    return b
ref = Image.open(REF).convert("RGBA")
for g, (acts, boxes) in GR.items():
    cs = [ref.crop(bx) for bx in boxes]
    rw = sum(c.width for c in cs); rh = max(c.height for c in cs)
    rb = Image.new("RGBA", (rw, rh + 12), BG); x = 0
    for c in cs: rb.alpha_composite(c, (x, 12)); x += c.width
    ImageDraw.Draw(rb).text((2, 0), "referencia (so comparacao interna: logica do movimento, nao copiar)", fill=(255, 255, 255, 255))
    b1 = banda(V17, acts, "17/12"); b2 = banda(NOVO, acts, "novo (v3)")
    # a referência vai na escala da altura do lutador (~110 px)
    W = max(rb.width, b1.width, b2.width); H = rb.height + b1.height + b2.height + 8
    o = Image.new("RGBA", (W, H), BG)
    o.alpha_composite(rb, (0, 0)); o.alpha_composite(b1, (0, rb.height + 4)); o.alpha_composite(b2, (0, rb.height + b1.height + 8))
    o.save(f"{OUT}/ref_x_novo_{g}.png"); o.resize((W * 2, H * 2), Image.NEAREST).save(f"{OUT}/ref_x_novo_{g}_2x.png")
    print(g, o.size)

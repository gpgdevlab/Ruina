"""folha de comparação: em cima a referência (recorte), no meio 17/12, embaixo o novo. Gera 1x e 2x.
uso: python ref_x_novo.py <dir_velho_com_json> <dir_novo_com_json> <saida_base>"""
import json, sys
from PIL import Image, ImageDraw
OLD, NEW, OUT = sys.argv[1:4]
REF = "/root/ref_sf2/791128e2.png"
GR = {"socos": ((285, 28, 1000, 128), ["jab", "cross"]),
      "chutes": ((285, 155, 1095, 256), ["kick_front", "kick_round"]),
      "agachados": ((390, 285, 1105, 476), ["crouch_punch", "crouch_kick"]),
      "pulo_ar": ((0, 505, 670, 742), ["jump", "jump_punch", "jump_kick"]),
      "dano_queda": ((730, 645, 1424, 770), ["hit_high", "hit_low", "knockdown", "getup"])}
def strip(base, acts):
    d = json.load(open(f"{base}/vespera.json")); pags = {}; ims = []
    for a in acts:
        if a not in d["animacoes"]: continue
        q = d["animacoes"][a]["quadros"]
        oy = max(r["origem"][1] for r in q); ox = max(r["origem"][0] for r in q)
        W2 = max(r["rect"][2] - r["origem"][0] for r in q) + ox
        H = max(r["rect"][3] - r["origem"][1] for r in q) + oy
        out = Image.new("RGBA", (W2 * len(q), H + 4), (28, 28, 40, 255))
        for k, r in enumerate(q):
            p = r["pagina"]
            if p not in pags: pags[p] = Image.open(f"{base}/vespera_{p}.png").convert("RGBA")
            x, y, w, h = r["rect"]; out.alpha_composite(pags[p].crop((x, y, x + w, y + h)), (k * W2 + ox - r["origem"][0], oy - r["origem"][1] + 2))
        ims.append(out)
    W = sum(i.width for i in ims) + 8 * len(ims); H = max(i.height for i in ims)
    o = Image.new("RGBA", (W, H), (20, 20, 28, 255)); x = 0
    for i in ims: o.paste(i, (x, H - i.height)); x += i.width + 8
    return o
for g, (box, acts) in GR.items():
    acts = [x for x in acts if x in json.load(open(f"{NEW}/vespera.json"))["animacoes"]]
    if not acts: continue
    ref = Image.open(REF).convert("RGBA").crop(box)
    a = strip(OLD, acts); b = strip(NEW, acts)
    s = 130 / ref.height if ref.height > 130 else 1.0
    ref = ref.resize((int(ref.width * s), int(ref.height * s)))
    W = max(ref.width, a.width, b.width); lab = 12
    o = Image.new("RGBA", (W, ref.height + a.height + b.height + 3 * lab), (12, 12, 18, 255)); dr = ImageDraw.Draw(o); y = 0
    for txt, im in (("referencia (so comparacao interna)", ref), ("17/12", a), ("novo (18/12, 3a passada)", b)):
        dr.text((2, y), txt + "  " + ",".join(acts), fill=(240, 220, 120)); y += lab; o.paste(im, (0, y)); y += im.height
    o.save(f"{OUT}_{g}.png"); o.resize((o.width * 2, o.height * 2), Image.NEAREST).save(f"{OUT}_{g}_2x.png")
    print(g, o.size)

"""ref_x_novo_<grupo>.png: faixa de cima = referência SF2 recortada (só comparação interna), meio = 17/12, baixo = novo.
uso: refsheet.py <pasta_novo> <pasta_1712> <saida_dir>"""
import sys, json
from PIL import Image, ImageDraw
NOVO, VELHO, OUT = sys.argv[1:4]
REF = "/root/ref_sf2/791128e2.png"
GR = {
    "socos": (["jab", "cross"], [(283, 28, 1000, 128)]),
    "chutes": (["kick_front", "kick_round"], [(283, 155, 1093, 255)]),
    "agachados": (["crouch_punch", "crouch_kick"], [(455, 285, 1105, 357), (390, 402, 1105, 475)]),
    "pulo_ar": (["jump", "jump_punch", "jump_kick"], [(0, 503, 670, 610), (0, 640, 445, 740)]),
    "dano_queda": (["hit_high", "hit_low", "knockdown", "getup"], [(728, 645, 1424, 770)]),
}
ref = Image.open(REF).convert("RGBA")
def frames(d, acts):
    js = json.load(open(f"{d}/thallow.json"))["animacoes"]; pg = {}; out = []
    for a in acts:
        for q in js[a]["quadros"]:
            p = q["pagina"]; pg.setdefault(p, Image.open(f"{d}/thallow_{p}.png").convert("RGBA"))
            x, y, w, h = q["rect"]; out.append((pg[p].crop((x, y, x + w, y + h)), q["origem"], a))
    return out
def band(fr, cw=92, ch=118, oy=112, ox=40):
    acts = []; cols = 0
    W = cw * len(fr) + 12 * len(set(a for *_, a in fr))
    img = Image.new("RGBA", (W, ch), (70, 66, 84, 255)); dr = ImageDraw.Draw(img); x = 0; last = None
    for im, o, a in fr:
        if a != last:
            if last is not None: x += 12
            dr.text((x + 2, 2), a, fill=(255, 255, 0, 255)); last = a
        img.alpha_composite(im, (x + ox - o[0], oy - o[1])); x += cw
    dr.line((0, oy, W, oy), fill=(110, 110, 120, 255))
    return img
for g, (acts, boxes) in GR.items():
    rb = [ref.crop(b) for b in boxes]
    rw = sum(r.width for r in rb) + 10 * (len(rb) - 1); rh = max(r.height for r in rb)
    rimg = Image.new("RGBA", (rw, rh), (160, 140, 170, 255)); x = 0
    for r in rb: rimg.alpha_composite(r, (x, 0)); x += r.width + 10
    bv = band(frames(VELHO, acts)); bn = band(frames(NOVO, acts))
    W = max(rw, bv.width, bn.width); H = 16 + rh + 16 + bv.height + 16 + bn.height
    img = Image.new("RGBA", (W, H), (30, 28, 38, 255)); dr = ImageDraw.Draw(img); y = 0
    for t, b in (("referencia SF2 (so comparacao interna; nao decalcar)", rimg), ("17/12", bv), ("novo (v3)", bn)):
        dr.text((2, y + 2), t, fill=(255, 255, 255, 255)); y += 16; img.alpha_composite(b, (0, y)); y += b.height
    img.save(f"{OUT}/ref_x_novo_{g}.png"); img.resize((W * 2, H * 2), Image.NEAREST).save(f"{OUT}/ref_x_novo_{g}_2x.png")
    print(g, img.size)

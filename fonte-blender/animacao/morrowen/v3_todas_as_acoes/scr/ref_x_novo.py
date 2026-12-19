"""ref_x_novo_<grupo>.png: referência (recorte SF2, só comparação interna) | 17/12 | novo.  python3 ref_x_novo.py <pasta_pixel_novo> <saida_dir>"""
import json, sys
from PIL import Image, ImageDraw
OLD = "/mnt/project-files/ruina-arcana/assets/morrowen/pixel"
NEW, OUT = sys.argv[1], sys.argv[2]
KEN = "/root/ref_sf2/791128e2.png"
GR = {
    "socos": ([(283, 28, 1000, 128)], ["jab", "cross"]),
    "chutes": ([(283, 155, 1095, 255)], ["kick_front", "kick_round"]),
    "agachados": ([(390, 285, 1105, 360), (390, 400, 1105, 475)], ["crouch_punch", "crouch_kick"]),
    "pulo_ar": ([(0, 505, 670, 610), (0, 640, 445, 740)], ["jump", "jump_punch", "jump_kick"]),
    "dano_queda": ([(728, 645, 1235, 740), (1230, 645, 1424, 770)], ["hit_high", "hit_low", "knockdown:2", "getup"]),
}
def strip(base, acts, bg=(34, 36, 48, 255)):
    d = json.load(open(f"{base}/morrowen.json")); A = d["animacoes"]; pags = {}; cells = []
    for a in acts:
        a, _, st = a.partition(":"); st = int(st or 1)
        for k, q in list(enumerate(A[a]["quadros"]))[::st]:
            p = q["pagina"]
            if p not in pags: pags[p] = Image.open(f"{base}/morrowen_{p}.png").convert("RGBA")
            x, y, w, h = q["rect"]; cells.append((f"{a[:6]}{k}", pags[p].crop((x, y, x + w, y + h)), q["origem"]))
    up = max(o[1] for _, im, o in cells); dn = max(im.height - o[1] for _, im, o in cells)
    W = sum(max(44, im.width) + 2 for _, im, o in cells); H = up + dn + 10
    out = Image.new("RGBA", (W, H), bg); dr = ImageDraw.Draw(out); x = 0
    for lab, im, o in cells:
        w = max(44, im.width); out.alpha_composite(im, (x + (w - im.width) // 2, 10 + up - o[1]))
        dr.text((x, 0), lab, fill=(220, 220, 110, 255)); x += w + 2
    return out
ken = Image.open(KEN).convert("RGBA")
for g, (boxes, acts) in GR.items():
    refs = [ken.crop(b) for b in boxes]
    rw = sum(r.width for r in refs) + 4 * len(refs); rh = max(r.height for r in refs)
    ref = Image.new("RGBA", (rw, rh + 10), (60, 50, 70, 255)); x = 0
    for r in refs: ref.alpha_composite(r, (x, 10)); x += r.width + 4
    ImageDraw.Draw(ref).text((2, 0), "REFERENCIA (SF2, so comparacao interna: logica do movimento)", fill=(255, 255, 255, 255))
    a, b = strip(OLD, acts), strip(NEW, acts)
    for im, t in ((a, "17/12"), (b, "NOVO 18/12 v3")): ImageDraw.Draw(im).text((im.width - 90, 0), t, fill=(120, 255, 160, 255))
    W = max(ref.width, a.width, b.width); H = ref.height + a.height + b.height + 8
    out = Image.new("RGBA", (W, H), (20, 20, 26, 255)); y = 0
    for im in (ref, a, b): out.alpha_composite(im, (0, y)); y += im.height + 4
    out.save(f"{OUT}/ref_x_novo_{g}_1x.png"); out.resize((W * 2, H * 2), Image.NEAREST).save(f"{OUT}/ref_x_novo_{g}_2x.png")
    print(g, out.size)

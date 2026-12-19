"""ref_x_novo_<grupo>.png (1x e 2x): faixa de cima = categoria recortada das folhas de referência (só comparação
interna), meio = 17/12, embaixo = novo. uso: folhas_ref.py <jogo_novo> <dest>"""
import sys
sys.path.insert(0, "/root/auditoria")
from tira import tira
from PIL import Image, ImageDraw
NOVO, DEST = sys.argv[1], sys.argv[2]
OLD = "/mnt/project-files/ruina-arcana"
KEN = "/root/ref_sf2/791128e2.png"; CHUN = "/root/ref_sf2/ce000cd2.png"
REF = {   # (folha, caixa) recortes por categoria
    "socos": [(KEN, (285, 28, 1000, 126))],
    "chutes": [(KEN, (285, 155, 1095, 253)), (CHUN, (0, 420, 640, 530))],
    "agachados": [(KEN, (455, 285, 860, 357)), (KEN, (393, 400, 1105, 474))],
    "pulo_ar": [(KEN, (0, 505, 275, 612)), (KEN, (0, 640, 445, 748))],
    "dano_queda": [(KEN, (730, 645, 1230, 742)), (KEN, (1230, 645, 1424, 767)), (CHUN, (0, 108, 660, 210))],
}
ACOES = {"socos": ["jab", "cross"], "chutes": ["kick_front", "kick_round"], "agachados": ["crouch_punch", "crouch_kick"],
         "pulo_ar": ["jump", "jump_kick", "jump_punch"], "dano_queda": ["hit_high", "hit_low", "knockdown", "getup"]}
def faixa(base, acoes):
    ims = [tira(base, "crysse", a, 1)[0] for a in acoes]
    W = sum(i.width for i in ims) + 6 * len(ims); H = max(i.height for i in ims)
    o = Image.new("RGBA", (W, H), (28, 28, 40, 255)); x = 0
    for i in ims: o.alpha_composite(i, (x, H - i.height)); x += i.width + 6
    return o
for g, acoes in ACOES.items():
    refs = [Image.open(f).convert("RGBA").crop(b) for f, b in REF[g]]
    rh = 110; refs = [r.resize((int(r.width * rh / r.height), rh), Image.NEAREST) for r in refs]
    ref = Image.new("RGBA", (sum(r.width for r in refs) + 6 * len(refs), rh), (60, 60, 70, 255)); x = 0
    for r in refs: ref.alpha_composite(r, (x, 0)); x += r.width + 6
    a, b = faixa(OLD, acoes), faixa(NOVO, acoes)
    W = max(ref.width, a.width, b.width) + 90; H = ref.height + a.height + b.height + 4 * 14
    o = Image.new("RGBA", (W, H), (240, 240, 240, 255)); d = ImageDraw.Draw(o); y = 2
    for lab, im in (("referencia (so comparacao)", ref), ("17/12", a), ("novo", b)):
        d.text((2, y), lab, fill=(0, 0, 0)); o.alpha_composite(im, (88, y)); y += im.height + 14
    o.save(f"{DEST}/ref_x_novo_{g}.png"); o.resize((o.width * 2, o.height * 2), Image.NEAREST).save(f"{DEST}/ref_x_novo_{g}_2x.png")
    print(g, o.size)

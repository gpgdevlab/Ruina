"""Folhas de entrega: ref_x_novo_<grupo>.png (referência | 17/12 | novo, 1x e 2x) e antes_depois_tela.png (480x270).
uso: python3 v3_folhas.py <jogo_novo> <pasta_saida>"""
import sys, os, json
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_strip import strip_game, stack, BG

NOVO, OUT = sys.argv[1], sys.argv[2]
OLD = "/mnt/project-files/ruina-arcana"
REF = Image.open("/root/ref_sf2/791128e2.png").convert("RGBA")
CROP = {"socos": [(285, 28, 1000, 128)], "chutes": [(285, 155, 1095, 255)], "agachados": [(390, 258, 1105, 475)],
        "pulo_ar": [(0, 505, 670, 610), (0, 615, 445, 740)], "dano_queda": [(728, 645, 1424, 770)]}
GRUPOS = {"socos": ["jab", "cross"], "chutes": ["kick_front", "kick_round"], "agachados": ["crouch_punch", "crouch_kick"],
          "pulo_ar": ["jump", "jump_kick", "jump_punch"], "dano_queda": ["hit_high", "hit_low", "knockdown", "getup"]}


def faixa(titulo, ims):
    body = stack(ims)
    out = Image.new("RGBA", (body.width, body.height + 14), (60, 40, 40, 255))
    ImageDraw.Draw(out).text((3, 1), titulo, fill=(255, 230, 160, 255))
    out.paste(body, (0, 14)); return out


for g, acts in GRUPOS.items():
    ref = [REF.crop(b) for b in CROP[g]]
    ref = [r.resize((r.width // 2, r.height // 2), Image.LANCZOS) for r in ref]   # ~ mesma altura da lutadora
    f1 = faixa("REFERENCIA (SF2, só lógica do movimento; comparação interna)", ref)
    f2 = faixa("17/12", [strip_game(OLD, a, a) for a in acts])
    f3 = faixa("NOVO (v3)", [strip_game(NOVO, a, a) for a in acts])
    sh = stack([f1, f2, f3])
    sh.save(os.path.join(OUT, f"ref_x_novo_{g}_1x.png"))
    sh.resize((sh.width * 2, sh.height * 2), Image.NEAREST).save(os.path.join(OUT, f"ref_x_novo_{g}.png"))
    print("folha", g, sh.size)

# antes/depois na tela do jogo: 5 golpes, cada um num painel 480x270 (tamanho real do jogo), quadros-chave lado a lado
CHAVE = ["jab", "cross", "kick_front", "kick_round", "crouch_kick"]


def painel(base, a, label):
    dj = json.load(open(f"{base}/assets/vessra/pixel/vessra.json")); qs = dj["animacoes"][a]["quadros"]
    pgs = {}
    P = Image.new("RGBA", (480, 270), (46, 40, 52, 255)); dr = ImageDraw.Draw(P)
    dr.rectangle([0, 232, 480, 270], fill=(84, 70, 58, 255)); dr.line([0, 232, 480, 232], fill=(120, 100, 80, 255))
    n = len(qs); idx = list(range(n)) if n <= 9 else [round(i * (n - 1) / 8) for i in range(9)]
    step = 480 // (len(idx) + 1)
    for k, i in enumerate(idx):
        q = qs[i]; x, y, w, h = q["rect"]
        if q["pagina"] not in pgs: pgs[q["pagina"]] = Image.open(f"{base}/assets/vessra/pixel/vessra_{q['pagina']}.png").convert("RGBA")
        im = pgs[q["pagina"]].crop((x, y, x + w, y + h))
        P.alpha_composite(im, (step // 2 + k * step - q["origem"][0] + 10, 232 - q["origem"][1]))
        dr.text((step // 2 + k * step + 4, 236), str(i), fill=(220, 220, 220, 255))
    dr.text((4, 4), f"{a} — {label}", fill=(255, 230, 160, 255))
    return P


cols = []
for a in CHAVE:
    cols.append(stack([painel(OLD, a, "17/12"), painel(NOVO, a, "NOVO")]))
W = sum(c.width for c in cols[:3]) + 8
top = Image.new("RGBA", (480 * 3 + 8, 540 * 2 + 4), BG)
for k, c in enumerate(cols):
    top.paste(c, ((k % 3) * 484, (k // 3) * 544))
top.save(os.path.join(OUT, "antes_depois_tela.png")); print("antes_depois_tela", top.size)

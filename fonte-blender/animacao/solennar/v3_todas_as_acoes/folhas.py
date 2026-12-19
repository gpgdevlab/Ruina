"""ref_x_novo_<grupo>.png (referência / 17-12 / novo) em 1x e 2x e antes_depois_tela.png."""
import sys
sys.path.insert(0, "/root/auditoria")
from tira import tira
from PIL import Image, ImageDraw
OLD = "/mnt/project-files/ruina-arcana"; NEW = "/root/anim3/jogo_solennar"; OUT = "/root/anim3/solennar/"
REF = Image.open("/root/ref_sf2/791128e2.png").convert("RGBA")
CROPS = {"socos": [(283, 28, 1000, 127)], "chutes": [(283, 155, 1093, 253)],
         "agachados": [(455, 285, 1105, 358), (390, 400, 1105, 475)],
         "pulo_ar": [(0, 505, 275, 610), (0, 615, 445, 745)],
         "dano_queda": [(728, 645, 1424, 770), (1000, 28, 1155, 128)]}
GR = {"socos": ["jab", "cross"], "chutes": ["kick_front", "kick_round"], "agachados": ["crouch_punch", "crouch_kick"],
      "pulo_ar": ["jump", "jump_punch", "jump_kick"], "dano_queda": ["hit_high", "hit_low", "knockdown", "getup"]}
def strip(base, acts, k):
    ims = [tira(base, "solennar", a, esc=k)[0] for a in acts]
    W = sum(i.width for i in ims) + 6 * k * (len(ims) - 1); H = max(i.height for i in ims)
    o = Image.new("RGBA", (W, H), (28, 28, 40, 255)); x = 0
    for i in ims: o.alpha_composite(i, (x, H - i.height)); x += i.width + 6 * k
    return o
def faixa(lbl, im, W, k):
    o = Image.new("RGBA", (W, im.height + 12 * k), (16, 16, 22, 255)); o.alpha_composite(im, (0, 12 * k))
    ImageDraw.Draw(o).text((2, 1), lbl, fill=(255, 220, 120)); return o
for g, acts in GR.items():
    for k in (1, 2):
        refs = [REF.crop(c) for c in CROPS[g]]
        rw = sum(r.width for r in refs) + 6 * (len(refs) - 1); rh = max(r.height for r in refs)
        ref = Image.new("RGBA", (rw, rh), (28, 28, 40, 255)); x = 0
        for r in refs: ref.alpha_composite(r, (x, 0)); x += r.width + 6
        ref = ref.resize((rw * k, rh * k), Image.NEAREST)
        a, b = strip(OLD, acts, k), strip(NEW, acts, k)
        W = max(ref.width, a.width, b.width)
        fs = [faixa("referencia (logica do movimento, so comparacao interna)", ref, W, k),
              faixa("17/12: " + ", ".join(acts), a, W, k), faixa("novo (v3): " + ", ".join(acts), b, W, k)]
        o = Image.new("RGBA", (W, sum(f.height for f in fs)), (16, 16, 22, 255)); y = 0
        for f in fs: o.alpha_composite(f, (0, y)); y += f.height
        o.save(f"{OUT}ref_x_novo_{g}_{k}x.png")
print("ok")

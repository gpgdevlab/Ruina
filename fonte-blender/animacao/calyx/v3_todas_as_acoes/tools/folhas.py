"""folhas ref x 17/12 x novo, e antes_depois_tela."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cmp import frames
from PIL import Image, ImageDraw
OUT = "/root/anim3/calyx"; ANT = "/mnt/project-files/ruina-arcana/assets/calyx/pixel"; NOV = "/root/anim3/jogo_calyx/assets/calyx/pixel"
REF = Image.open("/root/ref_sf2/791128e2.png").convert("RGBA")
GR = {"socos": (["jab", "cross"], [(283, 28, 1000, 127)]),
      "chutes": (["kick_front", "kick_round"], [(283, 155, 1095, 253)]),
      "agachados": (["crouch_punch", "crouch_kick", "crouch_block"], [(455, 285, 860, 360), (390, 400, 1045, 475)]),
      "pulo_ar": (["jump", "jump_punch", "jump_kick"], [(0, 505, 275, 610), (0, 640, 445, 745)]),
      "dano_queda": (["hit_high", "hit_low", "knockdown", "getup"], [(728, 645, 1424, 770)])}
def banda(d, acts, cw, top, bot):
    fr = [(a, x) for a in acts for x in frames(d, a)]
    im = Image.new("RGBA", (cw * len(fr) + 8 * len(acts), top + bot), (30, 30, 44, 255)); x = 0; last = None
    for a, (f, o) in fr:
        if last and a != last: x += 8
        im.alpha_composite(f, (x + cw // 2 - o[0], top - o[1])); x += cw; last = a
    return im
def rotulo(im, txt):
    ImageDraw.Draw(im).text((3, 2), txt, fill=(255, 230, 120, 255)); return im
for g, (acts, rects) in GR.items():
    allf = [x for d in (ANT, NOV) for a in acts for x in frames(d, a)]
    cw = max(f.width for f, o in allf) + 4
    top = max(o[1] for f, o in allf) + 12; bot = max(f.height - o[1] for f, o in allf) + 3
    b1 = rotulo(banda(ANT, acts, cw, top, bot), "17/12 (" + ", ".join(acts) + ")")
    b2 = rotulo(banda(NOV, acts, cw, top, bot), "NOVO (v3)")
    refs = [REF.crop(r) for r in rects]
    rw = sum(r.width for r in refs) + 8 * (len(refs) - 1); rh = max(r.height for r in refs) + 12
    b0 = Image.new("RGBA", (rw, rh), (40, 30, 50, 255)); x = 0
    for r in refs: b0.alpha_composite(r, (x, 12)); x += r.width + 8
    rotulo(b0, "referencia SF2 (so comparacao interna: logica do movimento)")
    W = max(b0.width, b1.width, b2.width)
    sh = Image.new("RGBA", (W, b0.height + b1.height + b2.height + 8), (0, 0, 0, 255))
    sh.alpha_composite(b0, (0, 0)); sh.alpha_composite(b1, (0, b0.height + 4)); sh.alpha_composite(b2, (0, b0.height + b1.height + 8))
    sh.save(f"{OUT}/ref_x_novo_{g}.png"); sh.resize((W * 2, sh.height * 2), Image.NEAREST).save(f"{OUT}/ref_x_novo_{g}_2x.png")
    print(g, sh.size)
# tela do jogo 480x270: 5 golpes, 17/12 em cima e novo embaixo
CA = {"jab": "003.30", "direto": "004.40", "chute": "005.70", "chute_alto": "007.20", "rasteira": "008.80"}
CN = {"jab": "003.30", "direto": "004.40", "chute": "005.70", "chute_alto": "007.30", "rasteira": "008.80"}
def cap(d, t): return Image.open(f"{OUT}/{d}/cap_{t}.png").convert("RGB").resize((480, 270), Image.BOX).crop((100, 100, 300, 265))
cols = list(CA)
w, h = 200, 165
sh = Image.new("RGB", (w * len(cols), h * 2 + 12), (0, 0, 0)); dr = ImageDraw.Draw(sh)
for i, k in enumerate(cols):
    sh.paste(cap("caps_antes", CA[k]), (i * w, 12)); sh.paste(cap("caps", CN[k]), (i * w, h + 12))
    dr.text((i * w + 3, 0), k, fill=(255, 230, 120))
dr.text((3, 14), "17/12", fill=(255, 255, 255)); dr.text((3, h + 14), "novo", fill=(255, 255, 255))
sh.save(f"{OUT}/antes_depois_tela.png"); sh.resize((sh.width * 2, sh.height * 2), Image.NEAREST).save(f"{OUT}/antes_depois_tela_2x.png")
# também as telas inteiras 480x270 do novo
for k in cols:
    Image.open(f"{OUT}/caps/cap_{CN[k]}.png").convert("RGB").resize((480, 270), Image.BOX).save(f"{OUT}/tela_novo_{k}.png")
print("ok")

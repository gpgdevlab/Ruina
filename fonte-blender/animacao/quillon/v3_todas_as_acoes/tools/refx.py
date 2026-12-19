"""ref_x_novo_<grupo>.png: em cima a categoria recortada da folha de referência (só comparação interna), no meio 17/12,
embaixo o novo. Gera 1x e 2x."""
import sys, subprocess
from PIL import Image, ImageDraw
REF = "/root/ref_sf2/791128e2.png"
G = {"socos": (["jab", "cross"], [(283, 30, 1000, 127)]),
     "chutes": (["kick_front", "kick_round"], [(283, 155, 1095, 252)]),
     "agachados": (["crouch", "crouch_punch", "crouch_kick"], [(390, 285, 1105, 358), (390, 403, 1045, 477)]),
     "pulo_ar": (["jump", "jump_punch", "jump_kick"], [(0, 505, 275, 610), (0, 640, 445, 742)]),
     "dano_queda": (["hit_high", "hit_low", "knockdown", "getup"], [(728, 645, 1232, 742), (1232, 645, 1424, 767)])}
novo, dst = sys.argv[1], sys.argv[2]
ref = Image.open(REF).convert("RGBA")
for g, (acts, boxes) in G.items():
    tmp = f"/tmp/q3_{g}.png"
    subprocess.run(["python3", "/root/anim3/quillon/tools/sheet.py", tmp, "1", ",".join(acts), novo], check=True, capture_output=True)
    sh = Image.open(tmp)
    crops = [ref.crop(b) for b in boxes]
    W = max(sh.width, sum(c.width for c in crops) + 10); Hr = max(c.height for c in crops) + 14
    out = Image.new("RGBA", (W, Hr + sh.height + 4), (16, 16, 22, 255))
    x = 0
    for c in crops: out.alpha_composite(c, (x, 14)); x += c.width + 10
    ImageDraw.Draw(out).text((2, 1), "referencia (logica do movimento, so comparacao interna) | abaixo: 17/12 e novo", fill=(230, 230, 120, 255))
    out.alpha_composite(sh, (0, Hr + 4))
    out.save(f"{dst}/ref_x_novo_{g}.png"); out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(f"{dst}/ref_x_novo_{g}_2x.png")
    print(g, out.size)

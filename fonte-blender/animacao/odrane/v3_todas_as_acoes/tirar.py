"""tira de uma ação direto dos frames do render (antes do pack). uso: tirar.py <dir_render> <acao> <saida> [esc]"""
import json, sys
from PIL import Image
d, a, dst = sys.argv[1:4]; esc = int(sys.argv[4]) if len(sys.argv) > 4 else 2
m = json.load(open(f"{d}/meta/{a}.json"))["quadros"]
ims = [Image.open(f"{d}/frames/{q['arquivo']}").convert("RGBA") for q in m]
ox = max(q["origem"][0] for q in m); oy = max(q["origem"][1] for q in m)
W = max(im.width - q["origem"][0] for im, q in zip(ims, m)) + ox; H = max(im.height - q["origem"][1] for im, q in zip(ims, m)) + oy
o = Image.new("RGBA", (W * len(m), H + 2), (28, 28, 40, 255))
for k, (im, q) in enumerate(zip(ims, m)): o.alpha_composite(im, (k * W + ox - q["origem"][0], oy - q["origem"][1]))
o.resize((o.width * esc, o.height * esc), Image.NEAREST).save(dst); print(dst, o.size)

import sys
from PIL import Image, ImageDraw
A = {"jab": "003.20", "direto": "004.50", "chute": "005.80", "chute alto": "007.50", "rasteira": "009.00"}
N = {"jab": "003.30", "direto": "004.50", "chute": "005.80", "chute alto": "007.30", "rasteira": "009.00"}
box = (70, 105, 340, 265); w, h = box[2] - box[0], box[3] - box[1]
out = Image.new("RGB", (w * 5, (h + 12) * 2), (16, 16, 22)); dr = ImageDraw.Draw(out)
for r, (d, sel, nome) in enumerate([("/tmp/isk3/cap1712", A, "17/12"), ("/tmp/isk3/capnovo", N, "novo")]):
    for c, (g, t) in enumerate(sel.items()):
        im = Image.open(f"{d}/cap_{t}.png").resize((480, 270), Image.BILINEAR).crop(box)
        out.paste(im, (c * w, r * (h + 12) + 12)); dr.text((c * w + 3, r * (h + 12) + 1), f"{nome} - {g}", fill=(255, 230, 120))
out.save("/root/anim3/iskra/antes_depois_tela.png"); out.resize((out.width * 2, out.height * 2), Image.NEAREST).save("/root/anim3/iskra/antes_depois_tela_2x.png"); print(out.size)

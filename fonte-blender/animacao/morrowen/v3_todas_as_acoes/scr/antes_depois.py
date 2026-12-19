import glob, sys
from PIL import Image, ImageDraw
pick = {"d1712": [12, 32, 57, 85, 117], "novo": [12, 32, 57, 85, 117]}
if len(sys.argv) > 2: pick["d1712"] = [int(x) for x in sys.argv[1].split(",")]; pick["novo"] = [int(x) for x in sys.argv[2].split(",")]
nomes = ["jab", "direto", "chute frontal", "chute alto", "rasteira"]
out = Image.new("RGB", (480 * 5, 270 * 2 + 24), (16, 16, 20)); d = ImageDraw.Draw(out)
for r, k in enumerate(["d1712", "novo"]):
    fs = sorted(glob.glob(f"capturas/{k}/cap_*.png"))
    for c, i in enumerate(pick[k]):
        im = Image.open(fs[i]).resize((480, 270), Image.NEAREST)
        out.paste(im, (c * 480, 12 + r * (270 + 12)))
        d.text((c * 480 + 4, r * (270 + 12)), ("17/12 " if r == 0 else "NOVO 18/12 v3 ") + nomes[c], fill=(255, 230, 90))
out.save("antes_depois_tela.png"); print(out.size)

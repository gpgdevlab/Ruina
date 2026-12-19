"""folha de quadros (render pixelB): python3 folha.py <pasta_render> <saida.png> esc acao:i,acao:i,..."""
import json, sys, os
from PIL import Image, ImageDraw
def quadro(base, a, i):
    m = json.load(open(f"{base}/meta/{a}.json"))
    q = [x for x in m["quadros"] if x["i"] == i][0]
    im = Image.open(f"{base}/frames/{q['arquivo']}").convert("RGBA")
    return im, q["origem"]
def folha(base, lst, esc=3, bg=(34, 36, 48, 255)):
    ims = [(a, i) + quadro(base, a, i) for a, i in lst]
    up = max(o[1] for *_, im, o in ims); dn = max(im.height - o[1] for *_, im, o in ims)
    W = sum(max(70, im.width) + 6 for *_, im, o in ims); H = up + dn + 14
    out = Image.new("RGBA", (W, H), bg); d = ImageDraw.Draw(out); x = 0
    for a, i, im, o in ims:
        w = max(70, im.width)
        out.alpha_composite(im, (x + (w - im.width) // 2, 12 + up - o[1]))
        d.text((x + 1, 0), f"{a[:10]}{i}", fill=(230, 230, 120, 255)); x += w + 6
    return out.resize((W * esc, H * esc), Image.NEAREST)
if __name__ == "__main__":
    base, dst, esc = sys.argv[1], sys.argv[2], int(sys.argv[3])
    lst = [(x.split(":")[0], int(x.split(":")[1])) for x in sys.argv[4].split(",")]
    folha(base, lst, esc).save(dst); print(dst)

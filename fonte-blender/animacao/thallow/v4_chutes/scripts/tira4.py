"""tira de uma ação a partir de uma pasta com thallow.json: tira4.py <pasta> <acao> <saida> [esc]"""
import json, sys
from PIL import Image
def tira(d, acao, esc=1, W2=None, H=None, oy=None, ox=None):
    js = json.load(open(f"{d}/thallow.json"))["animacoes"][acao]["quadros"]; pg = {}
    ox = ox or 110; oy = oy or 150; W2 = W2 or 200; H = H or 170
    out = Image.new("RGBA", (W2 * len(js), H), (28, 28, 40, 255))
    for k, r in enumerate(js):
        p = r["pagina"]; pg.setdefault(p, Image.open(f"{d}/thallow_{p}.png").convert("RGBA"))
        x, y, w, h = r["rect"]; im = pg[p].crop((x, y, x + w, y + h))
        out.alpha_composite(im, (k * W2 + ox - r["origem"][0], oy - r["origem"][1]))
    return out.resize((out.width * esc, out.height * esc), Image.NEAREST)
if __name__ == "__main__":
    e = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    tira(sys.argv[1], sys.argv[2], e, W2=130).save(sys.argv[3])

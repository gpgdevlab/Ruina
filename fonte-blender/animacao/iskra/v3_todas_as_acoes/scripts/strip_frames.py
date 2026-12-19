"""tira de uma ação a partir de <out>/frames + <out>/meta (render de teste), alinhada pela origem."""
import json, sys
from PIL import Image
def tira(out, acao, esc=3, bg=(28, 28, 40, 255)):
    m = json.load(open(f"{out}/meta/{acao}.json")); q = m["quadros"]
    ims = [Image.open(f"{out}/frames/{r['arquivo']}").convert("RGBA") for r in q]
    ox = max(r["origem"][0] for r in q); oy = max(r["origem"][1] for r in q)
    W = max(im.width - r["origem"][0] for im, r in zip(ims, q)) + ox
    H = max(im.height - r["origem"][1] for im, r in zip(ims, q)) + oy
    c = Image.new("RGBA", (W * len(q), H + 4), bg)
    for k, (im, r) in enumerate(zip(ims, q)):
        c.alpha_composite(im, (k * W + ox - r["origem"][0], oy - r["origem"][1] + 2))
    return c.resize((c.width * esc, c.height * esc), Image.NEAREST)
if __name__ == "__main__":
    out, acao, dst = sys.argv[1:4]; esc = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    tira(out, acao, esc).save(dst); print(dst)

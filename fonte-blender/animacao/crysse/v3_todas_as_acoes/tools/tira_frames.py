"""tira de uma ação a partir de frames/ + meta/ do pixel_render (antes do pack). uso: tira_frames.py <out> <acao> <dst> [esc]"""
import json, sys
from PIL import Image
def tira(out, an, esc=3, bg=(28, 28, 40, 255)):
    m = json.load(open(f"{out}/meta/{an}.json")); q = m["quadros"]
    ims = [Image.open(f"{out}/frames/{r['arquivo']}").convert("RGBA") for r in q]
    ox = max(r["origem"][0] for r in q); oy = max(r["origem"][1] for r in q)
    W = max(im.width - r["origem"][0] for im, r in zip(ims, q)) + ox
    H = max(im.height - r["origem"][1] for im, r in zip(ims, q)) + oy
    o = Image.new("RGBA", (W * len(q), H + 4), bg)
    for k, (im, r) in enumerate(zip(ims, q)):
        o.alpha_composite(im, (int(k * W + ox - r["origem"][0]), int(oy - r["origem"][1] + 2)))
    return o.resize((o.width * esc, o.height * esc), Image.NEAREST)
if __name__ == "__main__":
    out, an, dst = sys.argv[1:4]; e = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    tira(out, an, e).save(dst); print(dst)

"""Tiras de quadros alinhadas pela origem (pés), a partir de uma pasta de render (frames/ + meta/) ou de um jogo
instalado (<base>/assets/vessra/pixel/vessra.json). uso como módulo: strip_render(dir, acao) / strip_game(base, acao)."""
import json, os, sys
from PIL import Image, ImageDraw

BG = (28, 28, 40, 255)


def _compose(items, label=None, pad=6):
    # items: lista de (img RGBA, (ox, oy)) com origem em px dentro da imagem
    if not items: return Image.new("RGBA", (10, 10), BG)
    L_ = max(o[0] for _, o in items); R_ = max(im.width - o[0] for im, o in items)
    U = max(o[1] for _, o in items); D = max(im.height - o[1] for im, o in items)
    cw = L_ + R_ + pad; H = U + D + 12
    out = Image.new("RGBA", (cw * len(items), H), BG)
    dr = ImageDraw.Draw(out)
    for k, (im, o) in enumerate(items):
        out.alpha_composite(im, (k * cw + L_ - o[0], 10 + U - o[1]))
        dr.text((k * cw + 2, 0), str(k), fill=(150, 150, 170, 255))
    if label: dr.text((2, H - 11), label, fill=(230, 210, 120, 255))
    return out


def strip_render(d, acao, label=None):
    m = json.load(open(os.path.join(d, "meta", acao + ".json")))
    items = []
    for q in m["quadros"]:
        im = Image.open(os.path.join(d, "frames", q["arquivo"])).convert("RGBA")
        items.append((im, tuple(q["origem"])))
    return _compose(items, label)


def strip_game(base, acao, label=None, cid="vessra"):
    dj = json.load(open(f"{base}/assets/{cid}/pixel/{cid}.json"))
    qs = dj["animacoes"][acao]["quadros"]; pags = {}; items = []
    for q in qs:
        p = q["pagina"]
        if p not in pags: pags[p] = Image.open(f"{base}/assets/{cid}/pixel/{cid}_{p}.png").convert("RGBA")
        x, y, w, hh = q["rect"]
        items.append((pags[p].crop((x, y, x + w, y + hh)), tuple(q["origem"])))
    return _compose(items, label)


def stack(ims, scale=1):
    W = max(i.width for i in ims); H = sum(i.height for i in ims)
    out = Image.new("RGBA", (W, H), BG); y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height
    if scale != 1: out = out.resize((out.width * scale, out.height * scale), Image.NEAREST)
    return out


if __name__ == "__main__":
    d, acts, dst = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
    sc = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    ims = []
    for a in acts:
        ims.append(strip_game("/mnt/project-files/ruina-arcana", a, a + " 17/12"))
        ims.append(strip_render(d, a, a + " NOVO"))
    stack(ims, sc).save(dst); print(dst)

"""folha comparativa: por ação, 17/12 (atlas do jogo) em cima e o novo (frames do render) embaixo.
uso: python3 sheet.py <saida.png> <escala> <acoes,...> <pasta_render_novo> [base_antiga]"""
import json, sys, os
from PIL import Image, ImageDraw
OLD = "/mnt/project-files/ruina-arcana"
def quadros_atlas(base, acao, i="quillon"):
    d = json.load(open(f"{base}/assets/{i}/pixel/{i}.json")); q = d["animacoes"][acao]["quadros"]
    pags = {}; out = []
    for r in q:
        p = r["pagina"]
        if p not in pags: pags[p] = Image.open(f"{base}/assets/{i}/pixel/{i}_{p}.png").convert("RGBA")
        x, y, w, h = r["rect"]; out.append((pags[p].crop((x, y, x + w, y + h)), tuple(r["origem"])))
    return out
def quadros_render(pasta, acao):
    m = json.load(open(f"{pasta}/meta/{acao}.json"))
    return [(Image.open(f"{pasta}/frames/{q['arquivo']}").convert("RGBA"), tuple(q["origem"])) for q in m["quadros"]]
def faixa(qs, cw, up, down):
    im = Image.new("RGBA", (cw * len(qs), up + down), (40, 40, 56, 255))
    d = ImageDraw.Draw(im)
    for k, (q, (ox, oy)) in enumerate(qs):
        im.alpha_composite(q, (k * cw + cw // 3 - ox, up - oy))
        d.line([(k * cw, 0), (k * cw, up + down)], fill=(70, 70, 90, 255))
        d.text((k * cw + 2, 1), str(k), fill=(200, 200, 120, 255))
    d.line([(0, up), (im.width, up)], fill=(90, 70, 70, 255))
    return im
def main():
    dst, esc, acoes, novo = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(","), sys.argv[4]
    old = sys.argv[5] if len(sys.argv) > 5 else OLD
    rows = []
    for a in acoes:
        A = quadros_atlas(old, a) if old != "-" else []
        B = quadros_render(novo, a) if os.path.isdir(novo + "/meta") else quadros_atlas(novo, a)
        allq = A + B
        cw = max(max(q.width - ox, ox * 2) for q, (ox, oy) in allq) + 8
        cw = max(cw, 90)
        up = max(oy for q, (ox, oy) in allq) + 4; down = max(q.height - oy for q, (ox, oy) in allq) + 2
        for lab, qs in (("17/12", A), ("novo", B)):
            if not qs: continue
            f = faixa(qs, cw, up, down)
            r = Image.new("RGBA", (f.width + 60, f.height), (24, 24, 34, 255)); r.alpha_composite(f, (60, 0))
            ImageDraw.Draw(r).text((2, 4), a[:10] + "\n" + lab, fill=(230, 230, 230, 255))
            rows.append(r)
    W = max(r.width for r in rows); H = sum(r.height + 3 for r in rows)
    out = Image.new("RGBA", (W, H), (16, 16, 22, 255)); y = 0
    for r in rows: out.alpha_composite(r, (0, y)); y += r.height + 3
    out = out.resize((W * esc, H * esc), Image.NEAREST); out.save(dst); print(dst, out.size)
main()

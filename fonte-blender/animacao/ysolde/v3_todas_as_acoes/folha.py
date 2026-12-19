"""Tiras de quadros a partir de um <id>.json do jogo (alinhadas pela origem).
uso: python3 folha.py saida.png esc acao1,acao2 rotulo1=json1 [rotulo2=json2 ...]"""
import json, sys, os
from PIL import Image, ImageDraw

def carrega(jp):
    d = json.load(open(jp)); pags = {}; base = os.path.dirname(jp); cid = os.path.basename(jp)[:-5]
    def img(p):
        if p not in pags: pags[p] = Image.open(f"{base}/{cid}_{p}.png").convert("RGBA")
        return pags[p]
    return d, img

def tira(jp, acao, fundo=(28, 28, 40, 255), ALT=150, LARG=None):
    d, img = carrega(jp)
    q = d["animacoes"][acao]["quadros"]
    ox = max(r["origem"][0] for r in q); W = LARG or max(r["rect"][2] - r["origem"][0] for r in q) + ox
    out = Image.new("RGBA", (W * len(q), ALT), fundo)
    dr = ImageDraw.Draw(out)
    for k, r in enumerate(q):
        x, y, w, h = r["rect"]; im = img(r["pagina"]).crop((x, y, x + w, y + h))
        out.alpha_composite(im, (k * W + 40 - r["origem"][0] if LARG else k * W + ox - r["origem"][0], ALT - 6 - r["origem"][1]))
        dr.line([(k * W, ALT - 6), (k * W + W - 2, ALT - 6)], fill=(70, 70, 90, 255))
        dr.text((k * W + 2, 2), str(k), fill=(140, 140, 160, 255))
    return out

if __name__ == "__main__":
    dst, esc, acoes = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(",")
    fontes = [a.split("=", 1) for a in sys.argv[4:]]
    linhas = []
    for a in acoes:
        for rot, jp in fontes:
            try: t = tira(jp, a, LARG=130)
            except KeyError: continue
            lab = Image.new("RGBA", (t.width, 14), (15, 15, 22, 255)); ImageDraw.Draw(lab).text((3, 1), f"{a}  [{rot}]", fill=(230, 200, 120, 255))
            linhas += [lab, t]
    W = max(l.width for l in linhas); H = sum(l.height for l in linhas)
    out = Image.new("RGBA", (W, H), (15, 15, 22, 255)); y = 0
    for l in linhas: out.alpha_composite(l, (0, y)); y += l.height
    out = out.resize((out.width * esc, out.height * esc), Image.NEAREST)
    out.save(dst); print(dst, out.size)

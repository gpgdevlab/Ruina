"""(18/12) Antes x depois de um golpe: todos os sprites em sequência (linha de cima = jogo atual, de baixo = teste),
escala x3, com coxa/canela das duas pernas desenhadas (vermelho = esquerda, azul = direita) e o chão.
uso: python compara_golpe.py <id> <dir_teste> <saida_prefixo> anim1,anim2,..."""
import json, sys
from PIL import Image, ImageDraw
A = "C:/ruina/jogo/assets/"
cid, dt, pre, anims = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
def load(base):
    return json.load(open(f"{base}/{cid}.json")), Image.open(f"{base}/{cid}_0.png").convert("RGBA")
old = load(f"{A}{cid}/pixel"); new = load(dt)
S = 3; CW, CH = 120, 132
for an in anims:
    rows = [(n, j, a, j["animacoes"][an]["quadros"]) for n, (j, a) in (("atual", old), ("novo", new))]
    nmax = max(len(r[3]) for r in rows)
    o = Image.new("RGB", (CW * S * nmax, CH * S * 2), (30, 30, 38)); d = ImageDraw.Draw(o)
    for r, (nome, j, atl, qs) in enumerate(rows):
        ppm = j["px_por_metro"]
        for i, q in enumerate(qs):
            x, y, w, h = q["rect"]; ox, oy = q["origem"]
            im = atl.crop((x, y, x + w, y + h)).resize((w * S, h * S), Image.NEAREST)
            bx = i * CW * S + 40 * S; by = r * CH * S + (CH - 6) * S
            o.paste(im, (int(bx - ox * S), int(by - oy * S)), im)
            P = lambda n: (bx + q["ossos"][n][0] * ppm * S, by - q["ossos"][n][1] * ppm * S)
            for s, c in (("l", (255, 70, 70)), ("r", (70, 200, 255))):
                d.line([P("thigh_" + s), P("calf_" + s), P("foot_" + s)], fill=c, width=2)
            d.line((i * CW * S, by, (i + 1) * CW * S - 3, by), fill=(90, 90, 110))
            d.text((i * CW * S + 4, r * CH * S + 4), f"{nome} q{i}", fill=(255, 255, 0))
    o.save(f"{pre}_{an}.png"); print(f"{pre}_{an}.png", o.size)

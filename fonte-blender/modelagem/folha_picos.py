"""(18/12) Folha de leitura: para cada lutador, a guarda (idle) e o quadro de pico de cada golpe, em escala de jogo x2,
com a linha do chão e a marca do alcance. uso: python folha_picos.py saida_prefixo"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
from medir_golpes_jogo import G, medir, A
ids = sorted(d for d in os.listdir(A) if os.path.isfile(f"{A}{d}/pixel/{d}.json"))
S = 2; CW, CH = 150, 130
cols = [("guarda", "idle", None)] + [(n, v[0], v[1]) for n, v in G.items()]
def sheet(lista, path):
    o = Image.new("RGB", (CW * S * len(cols) + 90, CH * S * len(lista) + 24), (30, 30, 38)); d = ImageDraw.Draw(o)
    for c, (n, _, _) in enumerate(cols): d.text((90 + c * CW * S + 6, 6), n, fill=(255, 230, 120))
    for r, cid in enumerate(lista):
        j = json.load(open(f"{A}{cid}/pixel/{cid}.json")); atl = Image.open(f"{A}{cid}/pixel/{cid}_0.png").convert("RGBA")
        ppm = j["px_por_metro"]; y0 = 24 + r * CH * S
        d.text((6, y0 + CH * S // 2), cid.upper(), fill=(220, 220, 220))
        for c, (n, anim, cands) in enumerate(cols):
            a = j["animacoes"].get(anim)
            if not a: continue
            i = 0 if cands is None else medir(a["quadros"], cands)["pico"]
            q = a["quadros"][i]; x, y, w, h = q["rect"]; ox, oy = q["origem"]
            im = atl.crop((x, y, x + w, y + h)).resize((w * S, h * S), Image.NEAREST)
            bx = 90 + c * CW * S + 40 * S; by = y0 + (CH - 8) * S       # pé (origem) da célula
            o.paste(im, (int(bx - ox * S), int(by - oy * S)), im)
            d.line((90 + c * CW * S, by, 90 + (c + 1) * CW * S - 4, by), fill=(80, 80, 96))
            if cands:
                m = medir(a["quadros"], cands); px = bx + m["alc"] * ppm * S
                d.line((px, by - 4, px, by + 4), fill=(255, 80, 80))
    o.save(path)
pre = sys.argv[1] if len(sys.argv) > 1 else "folha"
sheet(ids[:7], pre + "_1.png"); sheet(ids[7:], pre + "_2.png"); print("ok", ids)

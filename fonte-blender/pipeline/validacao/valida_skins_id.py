"""Confere as skins geradas de um lutador (17/12).
1) cada página de skin tem o mesmo tamanho da página normal nova;
2) nos quadros que não mudaram (mesmo tamanho/origem no atlas antigo e no novo, fora dos golpes refeitos),
   a skin nova é igual à skin original do jogo (mostra a % de pixels diferentes).
uso: python valida_skins_id.py <id>"""
import json, os, sys
import numpy as np
from PIL import Image
cid = sys.argv[1]
O = f"C:/home/ruina/backup/{cid}_assets_original/pixel"; N = f"C:/home/ruina/pdm/assets/{cid}/pixel"
GOLPES = {"jab", "cross", "kick_front", "kick_round", "crouch_punch", "crouch_kick", "jump_punch", "jump_kick"}
jo = json.load(open(f"{O}/{cid}.json"))["animacoes"]; jn = json.load(open(f"{N}/{cid}.json"))["animacoes"]
for sk in sorted(os.listdir(f"{N}/skins")):
    ok = True
    for f in sorted(os.listdir(f"{N}/skins/{sk}")):
        if f.endswith(".png") and f.startswith(cid + "_"):
            a = Image.open(f"{N}/skins/{sk}/{f}").size; b = Image.open(f"{N}/{f}").size
            if a != b: print(f"  ERRO {sk}/{f}: {a} != página normal {b}"); ok = False
    pg = lambda base, q: f"{base}_{q.get('pagina', 0)}.png"
    cache = {}
    def img(p):
        if p not in cache: cache[p] = np.array(Image.open(p).convert("RGBA"))
        return cache[p]
    tot = dif = 0
    for a in jo:
        if a in GOLPES or a not in jn: continue
        for fo, fn in zip(jo[a]["quadros"], jn[a]["quadros"]):
            if fo["rect"][2:] != fn["rect"][2:] or fo["origem"] != fn["origem"]: continue
            so = f"{O}/skins/{sk}/{cid}_{fo.get('pagina', 0)}.png"; sn = f"{N}/skins/{sk}/{cid}_{fn.get('pagina', 0)}.png"
            if not (os.path.exists(so) and os.path.exists(sn)): continue
            x, y, w, h = fo["rect"]; A = img(so)[y:y+h, x:x+w]
            x, y, w, h = fn["rect"]; Bq = img(sn)[y:y+h, x:x+w]
            m = (A[..., 3] > 0) | (Bq[..., 3] > 0); d = (np.abs(A.astype(int) - Bq.astype(int)).max(-1) > 0) & m
            tot += m.sum(); dif += d.sum()
    print(f"  skin {sk}: tamanho {'ok' if ok else 'ERRADO'}, quadros sem mudança iguais ao original: "
          f"{100 - 100 * dif / max(tot, 1):.1f}%")

"""quanto cada ação mudou na tela (1x) em relação a 17/12: pixels da silhueta que diferem (XOR) / união, média e
máximo nos quadros (quadros pareados pela fração do tempo, alinhados pela origem). uso: t_mudou.py velho novo"""
import sys, json, numpy as np
from PIL import Image
def load(d):
    js = json.load(open(f"{d}/thallow.json"))["animacoes"]; pg = {}
    def fr(a, i):
        q = js[a]["quadros"][i]; p = q["pagina"]
        pg.setdefault(p, np.asarray(Image.open(f"{d}/thallow_{p}.png").convert("RGBA")))
        x, y, w, h = q["rect"]; m = pg[p][y:y + h, x:x + w, 3] > 0
        c = np.zeros((200, 260), bool); ox, oy = q["origem"]; X, Y = 100 - ox, 180 - oy
        c[Y:Y + h, X:X + w] = m; return c
    return js, fr
jo, fo = load(sys.argv[1]); jn, fn = load(sys.argv[2])
for a in jn:
    if a not in jo: continue
    no, nn = len(jo[a]["quadros"]), len(jn[a]["quadros"]); v = []
    for i in range(nn):
        j = min(no - 1, round(i * (no - 1) / max(1, nn - 1)))
        A, B = fo(a, j), fn(a, i); v.append((A ^ B).sum() / max(1, (A | B).sum()))
    print(f"MUDOU {a:13s} media {100*np.mean(v):4.0f}%  max {100*max(v):4.0f}%")

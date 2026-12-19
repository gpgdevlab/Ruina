"""Pinta a folha do passinho (extra/<id>_passinho_0.png) com as cores de cada skin.
As skins foram feitas quadro a quadro para a folha normal; o passinho veio depois e ficava sempre com a roupa normal.
Aqui aprendo, na folha normal x skin (mesmo layout), qual cor da skin vai em cada cor normal *em cada parte do corpo*
(parte = osso mais próximo do pixel, pelos ossos do .json) e aplico isso nos quadros do passinho.
uso: python3 tools/skin_passinho.py [ASSETS]"""
import sys, os, json, collections
import numpy as np
from PIL import Image

ASSETS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets")
IDS = ["ysolde", "morrowen", "calyx", "grael", "vespera", "ogrum", "crysse", "quillon", "thallow", "odrane"]
PARTE = {"head": 0, "neck_01": 0, "spine_03": 1, "spine_01": 1, "pelvis": 2,
         "upperarm_l": 3, "lowerarm_l": 3, "hand_l": 4, "upperarm_r": 3, "lowerarm_r": 3, "hand_r": 4,
         "thigh_l": 5, "thigh_r": 5, "calf_l": 6, "calf_r": 6, "foot_l": 7, "foot_r": 7}

def chave(a):
    return (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]

def partes(fr, ppm, h, w):
    ox, oy = fr["origem"]
    ys, xs = np.mgrid[0:h, 0:w]
    mx = (xs - ox) / ppm; my = (oy - ys) / ppm
    nomes = [n for n in fr["ossos"] if n in PARTE]
    d = np.stack([(mx - fr["ossos"][n][0]) ** 2 + (my - fr["ossos"][n][1]) ** 2 for n in nomes])
    return np.array([PARTE[n] for n in nomes])[d.argmin(0)]

def recortes(js, pagina_de):
    for an in js["animacoes"].values():
        for fr in an["quadros"]:
            x, y, w, h = fr["rect"]
            yield fr, pagina_de(fr["pagina"])[y:y + h, x:x + w], (x, y, w, h)

for cid in IDS:
    base = os.path.join(ASSETS, cid, "pixel")
    J = json.load(open(os.path.join(base, cid + ".json"))); ppm = J["px_por_metro"]
    ext = os.path.join(base, "extra", cid + "_passinho.json")
    if not os.path.exists(ext): continue
    JP = json.load(open(ext))
    norm = {}
    def pn(i): 
        if i not in norm: norm[i] = np.array(Image.open(os.path.join(base, "%s_%d.png" % (cid, i))).convert("RGBA"))
        return norm[i]
    for sid in sorted(os.listdir(os.path.join(base, "skins"))):
        sd = os.path.join(base, "skins", sid)
        if not os.path.exists(os.path.join(sd, cid + "_0.png")): continue
        skp = {}
        def ps(i):
            if i not in skp: skp[i] = np.array(Image.open(os.path.join(sd, "%s_%d.png" % (cid, i))).convert("RGBA"))
            return skp[i]
        porparte = collections.defaultdict(collections.Counter); porcor = collections.defaultdict(collections.Counter)
        for fr, a, (x, y, w, h) in recortes(J, pn):
            b = ps(fr["pagina"])[y:y + h, x:x + w]
            m = (a[..., 3] > 0) & (b[..., 3] > 0)
            if not m.any(): continue
            pt = partes(fr, ppm, h, w)
            ka = chave(a)[m]; kb = (chave(b) | (b[..., 3].astype(np.int64) << 24))[m]; pp = pt[m]
            for c, p, s in zip(ka.tolist(), pp.tolist(), kb.tolist()):
                porparte[(c, p)][s] += 1; porcor[c][s] += 1
        pag = np.array(Image.open(os.path.join(base, "extra", cid + "_passinho_0.png")).convert("RGBA"))
        out = pag.copy(); falta = 0
        for fr, a, (x, y, w, h) in recortes(JP, lambda i: pag):
            pt = partes(fr, ppm, h, w); ka = chave(a); o = out[y:y + h, x:x + w]
            for yy, xx in zip(*np.nonzero(a[..., 3] > 0)):
                c = int(ka[yy, xx]); cnt = porparte.get((c, int(pt[yy, xx]))) or porcor.get(c)
                if not cnt: falta += 1; continue
                s = cnt.most_common(1)[0][0]
                o[yy, xx, 0] = (s >> 16) & 255; o[yy, xx, 1] = (s >> 8) & 255; o[yy, xx, 2] = s & 255
        Image.fromarray(out).save(os.path.join(sd, cid + "_passinho_0.png"))
        print(cid, sid, "pixels sem cor conhecida:", falta)

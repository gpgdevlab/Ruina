"""Rampas de pixel de VAELOR (cavaleiro de basalto refeito). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
LUZ = dict(glow=True, voto=6.)
CATS = [
    c("energia", [(255, 128, 40), (255, 206, 96), (255, 250, 214)], (.05, .12), line=(71, 35, 11), luz="fixa", **LUZ),
    c("basalto", [(16, 14, 20), (30, 28, 38), (50, 48, 62), (82, 80, 98)], (.16, .44, .78), line=(6, 5, 7)),
    c("crosta", [(38, 36, 48), (70, 68, 84), (112, 110, 130), (172, 170, 188)], (.16, .44, .76), line=(14, 13, 18)),
    c("lava", [(150, 10, 26), (226, 34, 36), (255, 104, 66)], (.05, .12), line=(42, 2, 7), luz="brasa", **LUZ),
    c("presa", [(20, 16, 24), (44, 40, 52), (84, 80, 96)], (.30, .75), voto=9.),
    c("pano", [(58, 44, 50), (94, 76, 78), (136, 114, 108), (182, 160, 146)], (.14, .40, .74)),
    c("couro", [(44, 24, 22), (78, 44, 34), (118, 72, 50), (162, 108, 74)]),
    c("escuro", [(14, 8, 12), (24, 14, 18)], (.9,), voto=1.5),
]
VISUAIS = {
    "futurista": dict(energia=[(62, 188, 255), (150, 230, 255), (240, 252, 255)], basalto=[(20, 20, 36), (34, 38, 56), (60, 66, 90), (96, 104, 130)], crosta=[(77, 82, 111), (138, 146, 172), (196, 204, 220), (240, 246, 252)], lava=[(24, 120, 220), (80, 190, 255), (220, 248, 255)], pano=[(30, 36, 66), (50, 62, 104), (82, 98, 146), (128, 146, 190)]),
    "propria": dict(energia=[(150, 226, 50), (206, 252, 110), (244, 255, 206)], basalto=[(38, 19, 21), (68, 36, 25), (104, 60, 30), (146, 92, 44)], crosta=[(75, 44, 27), (130, 84, 36), (194, 138, 54), (241, 201, 111)], lava=[(54, 150, 22), (120, 214, 44), (214, 255, 120)], pano=[(36, 52, 34), (58, 82, 48), (92, 118, 68), (138, 160, 98)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

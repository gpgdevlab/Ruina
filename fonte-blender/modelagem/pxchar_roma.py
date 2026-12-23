"""Rampas de pixel de ROMA (armadura refeita). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4); LUZ = dict(glow=True, voto=6., luz="corrente")
CATS = [
    c("pele", [(84, 42, 38), (132, 74, 56), (180, 110, 78), (222, 156, 112)], (.10, .34, .70), line=(30, 14, 14)),
    c("malha", [(20, 18, 30), (36, 32, 50), (58, 52, 76), (88, 82, 108)]),
    c("bronze", [(74, 34, 20), (128, 66, 30), (182, 108, 48), (226, 164, 84), (254, 224, 156)], (.14, .40, .68, .92), **METAL),
    c("ferro", [(28, 32, 48), (50, 58, 80), (84, 96, 122), (132, 146, 170), (198, 210, 224)], (.14, .40, .68, .92), **METAL),
    c("crista", [(98, 10, 30), (160, 20, 34), (216, 42, 42), (250, 98, 70)], (.12, .38, .72)),
    c("nucleo", [(14, 150, 150), (50, 226, 206), (206, 255, 244)], (.05, .12), line=(3, 42, 42), **LUZ),
    c("cabelo", [(20, 12, 18), (38, 24, 30), (62, 42, 46), (94, 68, 66)]),
    c("couro", [(56, 16, 24), (96, 28, 32), (140, 48, 42), (184, 80, 58)]),
    c("escuro", [(16, 10, 14), (28, 18, 22)], (.9,), voto=1.5),
    c("sobrancelha", [(24, 14, 18), (44, 26, 28)], (.55,), voto=1.5),
    c("boca", [(104, 34, 34), (146, 58, 50), (180, 86, 70)], (.12, .55), voto=3.2),
    c("olho", [(206, 210, 222), (240, 242, 248), (255, 255, 255)], (.02, .30), line=(40, 20, 20), voto=1.7),
    c("iris", [(120, 62, 14), (196, 116, 30)], (.45,), voto=2.6, fixo=True),
]
VISUAIS = {
    "futurista": dict(bronze=[(77, 82, 111), (138, 146, 172), (204, 212, 226), (236, 242, 248), (255, 254, 252)], ferro=[(18, 20, 30), (34, 38, 54), (58, 64, 86), (96, 104, 130), (157, 166, 187)], crista=[(97, 12, 69), (172, 25, 108), (246, 62, 156), (255, 150, 210)], nucleo=[(222, 34, 140), (255, 120, 200), (255, 226, 244)], couro=[(20, 22, 36), (34, 38, 56), (65, 71, 93), (96, 104, 130)], malha=[(12, 13, 24), (24, 27, 42), (44, 48, 68), (74, 80, 104)]),
    "propria": dict(bronze=[(85, 81, 105), (141, 137, 159), (204, 200, 214), (238, 236, 244), (255, 254, 252)], ferro=[(75, 51, 26), (132, 91, 32), (200, 146, 46), (240, 198, 92), (255, 240, 182)], crista=[(22, 29, 91), (34, 52, 152), (62, 98, 218), (122, 162, 250)], nucleo=[(210, 148, 30), (255, 214, 92), (255, 250, 210)], couro=[(25, 30, 73), (40, 51, 110), (66, 84, 158), (110, 132, 204)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

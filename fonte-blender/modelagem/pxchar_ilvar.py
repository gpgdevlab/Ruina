"""Rampas de pixel do ILVAR. VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4); LUZ = dict(glow=True, voto=3., luz="corrente")
CATS = [
    c("pele", [(92, 54, 48), (142, 92, 74), (190, 136, 106), (226, 180, 146)], (.10, .34, .70)),
    c("pelo", [(20, 15, 22), (37, 28, 37), (61, 47, 56), (98, 79, 84)], (.20, .50, .82)),
    c("pelo_c", [(34, 26, 34), (60, 47, 55), (92, 74, 79), (134, 112, 110)], (.20, .50, .82)),
    c("osso", [(112, 94, 88), (172, 152, 132), (222, 206, 178), (250, 243, 222)], (.06, .20, .46), voto=1.4),
    c("osso_e", [(66, 50, 52), (108, 86, 78), (152, 128, 110)], (.2, .6)),
    c("escuro", [(12, 9, 18), (20, 15, 28)], (.9,), voto=2.4),
    c("olho", [(70, 200, 165), (150, 248, 212), (232, 255, 246)], (.05, .12), line=(12, 50, 48), glow=True, voto=7., luz="corrente"),
    c("tunica", [(56, 16, 34), (98, 28, 50), (144, 46, 66), (190, 84, 94)], (.16, .46, .80)),
    c("tunica_e", [(34, 12, 28), (58, 20, 40), (88, 34, 54), (124, 58, 74)], (.16, .46, .80)),
    c("calca", [(34, 30, 40), (58, 52, 62), (88, 80, 86), (126, 116, 116)], (.18, .48, .82)),
    c("couro", [(32, 21, 24), (58, 39, 37), (92, 64, 54), (132, 98, 78)]),
    c("couro_c", [(78, 50, 38), (122, 84, 56), (168, 124, 82), (208, 168, 118)], (.16, .46, .80), voto=1.4),
    c("sola", [(20, 16, 22), (36, 29, 34), (56, 46, 50)], (.2, .6)),
    c("chifre", [(76, 58, 56), (124, 100, 90), (174, 148, 126), (220, 196, 166)], (.16, .44, .76), ks=.25, sp=16, voto=1.3),
    c("lamina", [(52, 56, 76), (92, 100, 122), (142, 152, 170), (196, 206, 216)], (.12, .40, .74), **METAL),
    c("fio", [(168, 178, 192), (222, 230, 236), (252, 254, 255)], (.12, .46), kd=.75, ka=.25, ks=.5, sp=24, voto=2.),
    c("fita", [(60, 178, 150), (122, 236, 200), (216, 255, 238)], (.10, .62), line=(40, 128, 116), **LUZ),
    c("fita_m", [(116, 112, 200), (170, 164, 242), (226, 222, 255)], (.10, .62), line=(88, 84, 168), **LUZ),
    c("fita_p", [(196, 78, 146), (246, 138, 190), (255, 214, 232)], (.10, .62), line=(158, 58, 118), **LUZ),
]
VISUAIS = {}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "ilvar_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

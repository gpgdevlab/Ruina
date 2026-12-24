"""Rampas de pixel do KOBAR. VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4); LUZ = dict(glow=True, voto=6., luz="corrente")
CATS = [
    c("pele", [(58, 30, 30), (96, 54, 44), (138, 84, 62), (182, 122, 90)], (.08, .28, .66)),
    c("barba", [(28, 16, 20), (44, 27, 28), (64, 42, 40)], (.12, .55)),
    c("boca", [(74, 32, 36), (112, 56, 54)], (.4,), voto=1.6),
    c("cabelo", [(13, 9, 15), (25, 18, 24), (43, 32, 37), (74, 57, 58)], (.16, .42, .76)),
    c("cabelo_c", [(20, 13, 18), (38, 26, 29), (60, 43, 42), (92, 70, 64)], (.16, .42, .76)),
    c("ponta", [(38, 25, 26), (64, 44, 38), (94, 68, 54), (126, 95, 74)], (.16, .42, .76)),
    c("conta", [(98, 66, 28), (168, 122, 54), (226, 184, 98), (252, 232, 170)], (.14, .44, .80), **METAL),
    c("sobrancelha", [(16, 10, 15), (30, 20, 24)], (.55,), voto=1.5),
    c("traje", [(14, 14, 32), (26, 28, 54), (44, 50, 84), (76, 86, 126)], (.18, .48, .82)),
    c("painel", [(22, 24, 46), (38, 44, 74), (60, 70, 106), (96, 110, 148)], (.18, .48, .82)),
    c("linha", [(120, 106, 96), (176, 162, 142), (224, 214, 190)], (.12, .45), voto=2.0),
    c("jaqueta", [(104, 48, 22), (164, 86, 30), (214, 132, 46), (246, 184, 92)], (.16, .44, .78)),
    c("jaqueta_e", [(62, 28, 20), (104, 52, 26), (150, 82, 38), (194, 122, 62)], (.16, .44, .78), voto=1.3),
    c("forro", [(12, 38, 46), (22, 64, 70), (40, 98, 100), (76, 142, 136)], (.16, .44, .78)),
    c("faixa", [(104, 86, 80), (156, 138, 122), (206, 190, 164), (240, 230, 206)], (.14, .42, .74)),
    c("couro", [(28, 18, 22), (52, 34, 34), (84, 56, 48), (124, 88, 70)]),
    c("sola", [(84, 72, 70), (132, 118, 108), (184, 170, 150)], (.2, .6)),
    c("madeira", [(36, 20, 20), (68, 40, 32), (106, 66, 46), (152, 104, 70)], (.16, .46, .80)),
    c("lamina", [(34, 46, 64), (68, 88, 112), (116, 142, 164), (178, 202, 214), (238, 250, 250)], (.12, .36, .64, .90), **METAL),
    c("dobra", [(40, 176, 160), (118, 240, 212), (228, 255, 244)], (.05, .12), line=(10, 48, 54), **LUZ),
    c("escuro", [(16, 10, 14), (24, 16, 20)], (.9,), voto=1.15),
    c("olho", [(212, 208, 212), (244, 241, 238), (255, 253, 248)], (.02, .30), line=(44, 24, 26), voto=1.9),
    c("iris", [(38, 20, 18), (72, 40, 26)], (.55,), voto=2.2, fixo=True),
]
VISUAIS = {}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "kobar_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

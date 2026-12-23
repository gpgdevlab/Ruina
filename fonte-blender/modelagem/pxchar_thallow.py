"""Rampas de pixel de THALLOW (máscara de porcelana, manto de sombra, duas adagas). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("sombra", [(14, 14, 34), (26, 28, 58), (42, 48, 88), (72, 82, 132)], (.14, .42, .76), line=(4, 4, 12)),
    c("ponta", [(46, 28, 92), (80, 52, 148), (126, 92, 200), (178, 148, 240)], (.12, .38, .72)),
    c("porcelana", [(92, 84, 104), (142, 134, 150), (194, 186, 192), (236, 230, 226)], (.14, .40, .74), line=(38, 32, 40), voto=1.2),
    c("brasa", [(226, 96, 8), (255, 148, 20), (255, 196, 60)], (.05, .30), line=(44, 16, 8), glow=True, voto=8., luz="fixa"),
    c("traje", [(22, 18, 26), (40, 34, 42), (64, 54, 60), (96, 82, 84)], (.16, .46, .80)),
    c("couro", [(36, 20, 20), (68, 40, 32), (106, 66, 46), (152, 104, 70)]),
    c("faixa", [(50, 40, 44), (86, 72, 72), (126, 108, 102), (172, 152, 138)], (.14, .42, .76)),
    c("prata", [(54, 60, 84), (104, 114, 142), (170, 182, 204), (228, 236, 246), (255, 255, 255)], (.10, .30, .54, .82), voto=1.6, **MET),
    c("ouro", [(98, 54, 20), (166, 102, 30), (228, 164, 50), (255, 218, 116), (255, 244, 196)], (.12, .34, .60, .88), voto=1.5, **MET),
    c("escuro", [(8, 6, 14), (16, 13, 24)], (.9,), voto=2.),
]
VISUAIS = {
    "futurista": dict(sombra=[(15, 15, 29), (25, 28, 44), (42, 48, 66), (70, 76, 94)], ponta=[(150, 86, 14), (214, 136, 30), (255, 190, 64), (255, 232, 160)], porcelana=[(70, 76, 94), (120, 130, 152), (186, 196, 214), (244, 248, 255)], traje=[(12, 12, 22), (22, 24, 38), (38, 42, 60), (64, 70, 92)], couro=[(16, 16, 30), (30, 34, 50), (50, 56, 78), (84, 92, 118)], faixa=[(30, 34, 50), (52, 58, 80), (84, 92, 118), (130, 140, 166)], ouro=[(120, 66, 10), (196, 122, 22), (255, 184, 50), (255, 220, 120), (255, 246, 206)]),
    "tesouro": dict(sombra=[(27, 9, 24), (49, 14, 34), (80, 24, 50), (128, 58, 85)], ponta=[(108, 62, 20), (170, 108, 34), (226, 164, 56), (255, 222, 128)], porcelana=[(124, 76, 28), (190, 128, 40), (240, 188, 76), (255, 236, 158)], traje=[(23, 16, 31), (38, 26, 44), (60, 44, 66), (92, 72, 96)], faixa=[(64, 34, 36), (104, 60, 50), (148, 96, 70), (196, 146, 104)], brasa=[(40, 170, 130), (110, 236, 186), (226, 255, 240)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

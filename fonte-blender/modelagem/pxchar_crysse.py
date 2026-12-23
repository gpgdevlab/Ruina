"""Rampas de pixel de CRYSSE (bordado azul-marinho, gelo lapidado, vestido que congela na barra). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("tecido", [(7, 14, 32), (14, 32, 62), (28, 58, 100), (52, 94, 146)], (.10, .30, .62), crev=1., line=(3, 6, 16)),
    c("metal", [(30, 32, 44), (62, 68, 86), (110, 120, 142), (172, 182, 202), (236, 242, 252)], (.20, .48, .76, 1.), crev=.5, line=(10, 10, 20), voto=1.3, **MET),
    c("prata", [(62, 72, 100), (116, 130, 158), (178, 190, 212), (238, 244, 252)], (.12, .40, .72), voto=1.5, **MET),
    c("cristal", [(44, 96, 172), (90, 160, 228), (160, 214, 250), (226, 248, 255)], (.26, .56, .86), kd=.72, ka=.28, ks=.6, sp=18, line=(12, 26, 66), voto=1.6),
    c("miolo", [(104, 134, 182), (172, 200, 232), (226, 240, 255), (255, 255, 255)], (.24, .52, .88), kd=.75, ka=.25, ks=.4, sp=20, crev=.6, line=(34, 52, 92), voto=1.6),
    c("mascara_n", [(84, 118, 176), (144, 182, 224), (204, 228, 250), (255, 255, 255)], (.22, .46, .74), kd=.80, ka=.20, ks=.5, sp=20, line=(22, 40, 84), voto=1.4),
    c("manto", [(12, 20, 58), (24, 42, 98), (44, 74, 144), (80, 120, 190)], (.14, .42, .76), line=(5, 8, 26)),
    c("gelo", [(66, 122, 192), (118, 180, 232), (178, 224, 250), (240, 252, 255)], (.14, .42, .74), line=(20, 42, 86), voto=1.2),
    c("cabelo", [(112, 136, 184), (172, 194, 226), (222, 234, 250), (255, 255, 255)], (.16, .42, .72), line=(38, 50, 88)),
    c("cabelo_s", [(76, 108, 170), (124, 164, 214), (180, 210, 242)], (.24, .62), line=(24, 38, 80)),
    c("forro", [(6, 9, 26), (12, 18, 44), (20, 32, 70)], (.34, .76)),
    c("escuro", [(8, 14, 36), (16, 28, 60)], (.9,), voto=1.7),
    c("geada", [(110, 196, 255), (186, 236, 255), (255, 255, 255)], (.5, 1.6), line=(18, 46, 96), glow=True, voto=6., luz="cristal"),
]
VISUAIS = {
    "futurista": dict(tecido=[(8, 8, 16), (16, 16, 30), (24, 28, 44), (42, 48, 68)], metal=[(14, 16, 30), (43, 47, 69), (93, 102, 128), (166, 176, 198), (237, 242, 252)], cristal=[(20, 44, 70), (44, 96, 128), (96, 182, 210), (170, 236, 255)], manto=[(12, 13, 26), (24, 27, 44), (42, 47, 70), (74, 84, 112)], gelo=[(40, 110, 150), (84, 176, 214), (150, 226, 250), (226, 250, 255)], cabelo=[(60, 68, 96), (104, 116, 148), (160, 172, 200), (222, 230, 244)], cabelo_s=[(44, 120, 160), (96, 192, 226), (176, 238, 255)], mascara_n=[(44, 48, 70), (93, 102, 128), (166, 176, 198), (237, 242, 252)], miolo=[(77, 86, 112), (140, 150, 176), (204, 212, 228), (250, 252, 255)]),
    "degelo": dict(tecido=[(8, 24, 24), (18, 49, 45), (30, 82, 64), (70, 128, 96)], cristal=[(12, 46, 91), (22, 95, 145), (70, 160, 200), (170, 226, 238)], manto=[(12, 36, 34), (22, 66, 54), (42, 104, 78), (90, 156, 112)], gelo=[(70, 134, 60), (126, 186, 84), (190, 226, 126), (246, 255, 206)], cabelo=[(120, 96, 116), (184, 150, 168), (232, 204, 214), (255, 242, 244)], cabelo_s=[(176, 84, 122), (226, 134, 164), (252, 190, 206)], forro=[(4, 14, 14), (8, 26, 24), (16, 44, 38)], prata=[(92, 84, 44), (150, 138, 72), (206, 194, 118), (250, 244, 190)], geada=[(196, 226, 90), (236, 250, 150), (255, 255, 230)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def lum(x): return x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722
def classify(matname, alb, emi, cats, idx):
    nm = matname.astype(str); cat = np.full(alb.shape[:2], -1, np.int16); R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]; L, E = lum(alb), lum(emi)
    sat = (alb.max(-1) - alb.min(-1)) / np.maximum(alb.max(-1), 1e-4); tec, cri = nm == "crysse_tecido", nm == "crysse_cristal"
    for n in idx: cat[nm == "crysse_" + n] = idx[n]
    cat[tec & (L > .18) & (sat < .45)] = idx["metal"]; cat[cri & (L > .55) & (alb.min(-1) / np.maximum(alb.max(-1), 1e-4) > .78)] = idx["miolo"]; cat[(nm != "") & (E > .07)] = idx["geada"]      # debruns de prata e miolo do gelo vêm da textura
    return cat
def prep(arm, S): pass

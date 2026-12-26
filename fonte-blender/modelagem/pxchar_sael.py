"""Rampas de pixel de SAEL (refeito pela referência). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4); LUZ = dict(glow=True, voto=6., luz="cristal")
CATS = [
    c("pele", [(190, 122, 104), (222, 158, 132), (248, 200, 170), (255, 232, 210)], (.05, .20, .56), line=(68, 38, 34)),
    c("cabelo", [(124, 84, 34), (182, 134, 54), (228, 186, 88), (255, 230, 150)], (.16, .42, .76)),
    c("la", [(116, 126, 160), (172, 182, 206), (222, 228, 240), (252, 253, 255)], (.12, .34, .62)),
    c("linho", [(52, 58, 82), (84, 92, 118), (124, 134, 158), (172, 180, 198)], (.16, .44, .78)),
    c("agua", [(10, 66, 74), (18, 112, 114), (42, 164, 154), (116, 214, 196)], (.16, .44, .78)),
    c("couro", [(24, 27, 42), (42, 47, 68), (68, 75, 100), (108, 116, 142)]),
    c("aco", [(44, 52, 70), (80, 92, 114), (128, 142, 162), (184, 196, 210), (238, 244, 250)], (.14, .40, .68, .92), **METAL),
    c("cristal", [(16, 176, 150), (70, 240, 206), (214, 255, 244)], (.05, .12), line=(4, 49, 42), **LUZ),
    c("latao", [(84, 54, 20), (142, 98, 34), (196, 148, 60), (236, 200, 112), (255, 240, 192)], (.14, .40, .68, .92), **METAL),
    c("escuro", [(28, 18, 26), (42, 28, 36)], (.9,), voto=1.5),
    c("sombra", [(172, 70, 62), (218, 104, 86), (242, 142, 116)], (.10, .50)),
    c("sobrancelha", [(122, 80, 36), (168, 118, 52)], (.55,), voto=1.5),
    c("boca", [(150, 62, 60), (196, 92, 84), (226, 130, 116)], (.12, .55), voto=3.2),
    c("olho", [(206, 210, 226), (240, 244, 250), (255, 255, 255)], (.02, .30), line=(78, 56, 60), voto=1.7),
    c("iris", [(20, 82, 170), (48, 134, 222)], (.45,), voto=2.6, fixo=True),
    # a roupa de agora (sael.py: guarda da cidadela); macacão, arnês e cristal são da skin Sentinela
    c("verde", [(8, 40, 34), (16, 70, 52), (32, 106, 74), (78, 154, 108)]), c("verde_e", [(8, 18, 24), (14, 34, 36), (26, 54, 52), (48, 84, 78)]),
    c("malha", [(46, 54, 74), (84, 94, 116), (132, 142, 162), (188, 196, 212)], (.16, .42, .74), voto=1.2),
    c("fogo", [(20, 150, 80), (60, 220, 120), (160, 255, 170)], (.05, .30), line=(10, 80, 50), glow=True, voto=5., luz="fixa"),
]
LIGA = [(86, 94, 120), (146, 156, 180), (204, 212, 226), (236, 242, 248), (255, 255, 255)]
GRAF = [(18, 20, 30), (34, 38, 54), (58, 64, 86), (96, 104, 130), (150, 160, 186)]
CROMO = [(40, 48, 70), (84, 98, 128), (140, 158, 188), (202, 216, 234), (252, 254, 255)]
LARA = [(120, 30, 0), (196, 64, 8), (255, 112, 24), (255, 176, 90), (255, 226, 170)]
OUTRO_MODELO = ("sentinela", "futurista", "propria")      # roupas do modelo anterior (sael_sentinela.py), com folha própria; as duas últimas são só cores dele
VISUAIS = {
    "sentinela": {},
    "futurista": dict(la=LIGA[:4], agua=GRAF[:4], latao=CROMO, couro=GRAF[:4], linho=[(44, 50, 74), (74, 84, 114), (116, 128, 160), (166, 178, 206)], cristal=[(20, 110, 255), (90, 180, 255), (220, 244, 255)]),
    "propria": dict(la=[(92, 54, 78), (146, 92, 112), (200, 142, 152), (240, 192, 190)], linho=[(58, 34, 58), (92, 56, 84), (134, 88, 112), (180, 130, 146)], agua=[(58, 24, 74), (96, 46, 116), (142, 80, 164), (190, 124, 202)], couro=[(40, 24, 44), (68, 42, 68), (102, 68, 96), (146, 106, 130)], cristal=[(255, 110, 20), (255, 172, 70), (255, 238, 190)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

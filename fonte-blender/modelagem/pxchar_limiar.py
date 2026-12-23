"""Rampas de pixel de LIMIAR (refeito pela referência). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4); LUZ = dict(glow=True, voto=6., luz="corrente")
CATS = [
    c("ouro", [(96, 48, 16), (162, 94, 26), (216, 152, 44), (246, 204, 92), (255, 242, 178)], (.14, .40, .68, .92), line=(36, 18, 6), **METAL),
    c("velho", [(62, 28, 12), (112, 58, 20), (160, 96, 30), (204, 142, 52), (244, 200, 108)], (.14, .40, .68, .92), line=(26, 12, 5), **METAL),
    c("obsidiana", [(10, 12, 28), (22, 26, 52), (40, 50, 88), (76, 96, 144), (150, 186, 224)], (.14, .40, .68, .92), line=(3, 4, 10), **METAL),
    c("tecido", [(130, 66, 18), (190, 112, 30), (234, 166, 60), (255, 214, 122)], (.16, .44, .78)),
    c("escuro", [(10, 8, 18), (20, 14, 26)], (.9,), voto=1.5),
    c("salto", [(236, 150, 34), (255, 214, 92), (255, 250, 214)], (.05, .12), line=(66, 42, 9), **LUZ),
    c("portal", [(20, 150, 160), (72, 232, 222), (220, 255, 250)], (.05, .12), line=(3, 34, 40), **LUZ),
]
LIGA = [(77, 82, 111), (138, 146, 172), (204, 212, 226), (236, 242, 248), (255, 254, 252)]; GRAF = [(18, 20, 30), (34, 38, 54), (58, 64, 86), (96, 104, 130), (157, 166, 187)]
VISUAIS = {
    "futurista": dict(ouro=LIGA, velho=[(44, 50, 74), (84, 92, 120), (128, 138, 164), (176, 186, 208), (222, 230, 242)], obsidiana=GRAF, tecido=[(24, 36, 70), (40, 62, 112), (70, 104, 162), (128, 170, 214)], salto=[(255, 110, 20), (255, 176, 84), (255, 246, 200)], portal=[(255, 90, 16), (255, 164, 70), (255, 240, 206)]),
    "propria": dict(ouro=[(13, 52, 53), (20, 95, 80), (44, 154, 116), (110, 208, 160), (209, 249, 217)], velho=[(42, 24, 19), (80, 47, 21), (140, 88, 28), (200, 142, 56), (247, 210, 126)], obsidiana=[(4, 20, 22), (8, 38, 40), (16, 62, 60), (40, 104, 92), (110, 176, 150)], tecido=[(58, 18, 22), (100, 32, 34), (150, 56, 48), (204, 102, 78)], portal=[(210, 120, 20), (255, 196, 70), (255, 246, 200)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

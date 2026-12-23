"""Rampas de pixel de TISNE (refeito pela referência). O contorno de fora é a coroa acesa do sol; o de dentro é escuro, senão a luz riscava o corpo inteiro."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
COROA, DENTRO = (255, 178, 44), (82, 62, 134)
CATS = [
    c("mancha", [(12, 8, 24), (22, 16, 42), (40, 30, 72), (72, 56, 118)], line=COROA, dentro=DENTRO),
    c("bruma", [(17, 11, 34), (31, 22, 58), (54, 40, 94), (96, 74, 150)], line=COROA, dentro=DENTRO),
    c("sol", [(244, 140, 20), (255, 200, 60), (255, 246, 184)], (.05, .12), line=COROA, dentro=(66, 34, 3), glow=True, voto=6., luz="fixa"),
]
VISUAIS = {      # contorno aceso (coroa), linha de dentro e a cor de cada material
    "futurista": ((40, 190, 255), (74, 104, 164), dict(mancha=[(10, 12, 26), (18, 22, 44), (34, 44, 78), (68, 88, 134)], bruma=[(12, 24, 48), (22, 44, 80), (40, 78, 126), (86, 140, 186)], sol=[(40, 170, 255), (96, 222, 255), (226, 250, 255)])),
    "propria": ((206, 216, 240), (134, 60, 90), dict(mancha=[(20, 8, 20), (38, 13, 31), (70, 23, 46), (118, 46, 74)], bruma=[(36, 10, 28), (66, 18, 42), (108, 32, 60), (166, 66, 94)], sol=[(170, 184, 226), (226, 234, 250), (255, 255, 255)])),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    if nome not in VISUAIS: return [dict(k) for k in CATS]
    coroa, dentro, m = VISUAIS[nome]; return [dict(k, pal=m[k["nome"]], line=coroa, dentro=dentro) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

"""Rampas de pixel de GRAEL (sino de bronze com pátina, trapos cinza, correntes). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("la", [(27, 30, 46), (46, 52, 72), (72, 82, 102), (108, 118, 138)], (.14, .42, .76)),
    c("forro", [(12, 13, 24), (22, 24, 40), (34, 38, 58)], (.30, .72)),
    c("bronze", [(58, 28, 12), (112, 60, 24), (170, 102, 42), (218, 154, 78), (250, 214, 146)], (.20, .48, .76, .98), line=(30, 12, 6), kd=.75, ka=.25, ks=.5, sp=26, crev=.5, voto=1.3),      # o metal do sino antigo
    c("patina", [(16, 42, 46), (30, 78, 76), (54, 122, 108), (100, 170, 146), (168, 218, 192)], (.18, .46, .76, .98), line=(8, 22, 24), ks=.25, sp=16, crev=.35, voto=1.2),
    c("ferro", [(26, 28, 42), (48, 52, 70), (82, 88, 108), (132, 140, 160), (196, 204, 220)], (.12, .34, .60, .86), **MET),
    c("corrente", [(40, 36, 44), (84, 78, 84), (140, 134, 136), (204, 200, 198)], (.14, .42, .74), voto=1.8, **MET),
    c("faixa", [(56, 50, 52), (92, 84, 82), (134, 124, 116), (180, 170, 154)], (.14, .42, .76)),
    c("espectro", [(96, 156, 214), (168, 218, 252), (236, 250, 255)], (.5, 1.6), line=(16, 40, 70), glow=True, voto=6., luz="fixa"),
    c("escuro", [(6, 8, 18), (13, 16, 30)], (.9,), voto=1.6),
    c("roupa", [(18, 19, 30), (32, 34, 50), (50, 54, 74), (76, 82, 104)], (.16, .46, .80)),
]
VISUAIS = {
    "futurista": dict(la=[(16, 16, 30), (28, 30, 48), (46, 50, 72), (74, 80, 106)], bronze=[(26, 30, 48), (48, 56, 80), (82, 94, 122), (138, 152, 180), (214, 226, 244)], patina=[(18, 40, 84), (32, 68, 128), (53, 107, 175), (98, 164, 226), (180, 226, 255)], faixa=[(30, 32, 48), (52, 56, 78), (82, 90, 116), (128, 138, 166)], roupa=[(10, 10, 20), (18, 20, 34), (32, 36, 54), (54, 60, 84)]),
    "trovao": dict(la=[(34, 30, 64), (45, 41, 80), (64, 58, 112), (98, 92, 156)], forro=[(14, 11, 32), (24, 20, 50), (36, 32, 70)], bronze=[(54, 46, 72), (92, 82, 112), (146, 136, 164), (204, 196, 216), (250, 246, 255)], patina=[(70, 48, 14), (128, 92, 22), (196, 150, 38), (246, 212, 82), (255, 246, 172)], espectro=[(255, 214, 40), (255, 240, 90), (255, 255, 230)], faixa=[(48, 40, 66), (78, 68, 98), (114, 104, 134), (162, 152, 180)], roupa=[(20, 17, 40), (34, 30, 62), (52, 47, 90), (80, 74, 128)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16); nm = matname.astype(str)
    for n in idx: cat[np.char.endswith(nm, "_" + n)] = idx[n]
    cat[nm == "grael_latao"] = idx["bronze"]; cat[nm == "grael_luz"] = idx["espectro"]; cat[(nm == "grael_bronze") & (alb[..., 1] > .85 * alb[..., 0])] = idx["patina"]      # a pátina do sino é pintada na malha
    return cat
def prep(arm, S): pass

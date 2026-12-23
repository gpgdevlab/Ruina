"""Rampas de pixel de YSOLDE (aço azul gravado, ouro, runas violeta, penacho e cota de armas). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("aco", [(18, 20, 46), (30, 36, 80), (48, 62, 122), (86, 112, 182), (176, 200, 244)], (.22, .50, .78, 1.), crev=.6, line=(8, 8, 24), **MET),
    c("aco_c", [(30, 36, 80), (52, 66, 128), (88, 112, 180), (142, 170, 224), (214, 230, 252)], (.16, .40, .68, .94), line=(10, 12, 32), **MET),
    c("ouro", [(104, 54, 20), (168, 102, 34), (220, 162, 60), (244, 208, 112), (255, 240, 186)], (.15, .47, .80, 1.), crev=.4, line=(44, 18, 8), voto=1.5, **MET),
    c("tecido", [(22, 16, 36), (38, 28, 60), (60, 46, 88), (94, 76, 126)], (.08, .22, .58), crev=1., line=(12, 6, 20)),
    c("cota", [(38, 16, 72), (66, 30, 112), (102, 52, 158), (146, 88, 204)], (.14, .42, .76), line=(16, 6, 34)),
    c("forro", [(16, 10, 34), (28, 18, 52), (42, 28, 74)], (.34, .76)),
    c("penacho", [(66, 22, 104), (112, 44, 162), (164, 84, 218), (212, 146, 250)], (.14, .42, .74), line=(28, 8, 50)),
    c("penacho_p", [(142, 86, 206), (194, 142, 244), (236, 208, 255)], (.24, .62), line=(56, 26, 92)),
    c("escuro", [(8, 6, 20), (16, 12, 34)], (.9,), voto=1.6),
    c("runa", [(112, 52, 212), (172, 112, 255), (234, 210, 255)], (.5, 1.6), line=(40, 14, 72), glow=True, voto=6., luz="corrente"),
]
VISUAIS = {
    "futurista": dict(aco=[(43, 47, 69), (77, 86, 112), (120, 131, 157), (182, 192, 214), (240, 244, 252)], aco_c=[(68, 75, 99), (110, 120, 146), (166, 176, 198), (222, 228, 240), (255, 254, 252)], ouro=[(31, 19, 65), (54, 30, 107), (87, 46, 168), (140, 90, 230), (206, 170, 255)], tecido=[(6, 6, 14), (14, 16, 30), (28, 30, 49), (54, 58, 82)], cota=[(16, 18, 34), (28, 30, 49), (48, 52, 76), (84, 92, 120)], penacho=[(42, 24, 86), (70, 38, 138), (110, 50, 220), (176, 120, 255)]),
    "vitral": dict(aco=[(17, 14, 29), (33, 40, 98), (51, 92, 185), (90, 144, 232), (167, 203, 247)], aco_c=[(74, 34, 136), (123, 71, 197), (170, 118, 240), (217, 182, 252), (250, 230, 255)], ouro=[(64, 37, 26), (121, 80, 38), (190, 140, 60), (226, 190, 116), (255, 236, 184)], cota=[(96, 20, 44), (150, 34, 60), (206, 62, 78), (244, 122, 116)], forro=[(40, 10, 26), (64, 18, 40), (92, 30, 56)], penacho=[(20, 88, 84), (32, 140, 124), (70, 196, 168), (150, 240, 212)], penacho_p=[(190, 140, 60), (236, 200, 110), (255, 240, 186)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def lum(x): return x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722
def classify(matname, alb, emi, cats, idx):
    nm = matname.astype(str); cat = np.full(alb.shape[:2], -1, np.int16); R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]; L, E = lum(alb), lum(emi)
    aco = nm == "armadura_aco"; gib = nm == "gibao"
    for n in idx: cat[(nm == "ysolde_" + n) | (nm == "ysolde_" + n + "_n")] = idx[n]
    cat[aco] = idx["aco"]; cat[aco & (R > 1.45 * B) & (L > .07)] = idx["ouro"]; cat[np.char.startswith(nm, "armadura_ouro")] = idx["ouro"]; cat[gib] = idx["tecido"]; cat[gib & (B > 1.8 * R) & (L < .08)] = idx["aco"]; cat[(nm != "") & (E > .07)] = idx["runa"]      # gravura e runas da armadura vêm da textura
    return cat
def prep(arm, S): pass

"""Rampas de pixel de QUILLON (porcelana trincada, latão, veludo de hussardo, rubi). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("porcelana", [(84, 70, 94), (148, 132, 144), (206, 194, 182), (238, 228, 206), (255, 250, 236)], (.14, .36, .62, .90), kd=.75, ka=.25, ks=.35, sp=22, crev=.7, line=(34, 24, 40)),
    c("latao", [(92, 50, 18), (150, 96, 32), (206, 150, 58), (240, 204, 112), (255, 240, 178)], (.18, .46, .78, 1.), crev=.4, line=(42, 20, 6), voto=1.6, **MET),
    c("galao", [(128, 76, 22), (190, 130, 42), (238, 190, 84), (255, 234, 158)], (.12, .38, .70), line=(48, 24, 8), voto=1.4),
    c("engrenagem", [(96, 40, 16), (156, 76, 30), (210, 124, 54), (244, 178, 100)], (.2, .5, .82), crev=.5, line=(46, 16, 6), voto=2., **MET),
    c("juntas", [(16, 16, 26), (32, 34, 48), (56, 60, 80), (96, 102, 128)], (.25, .55, .85), crev=.6, line=(6, 6, 12), **MET),
    c("esmalte", [(96, 12, 24), (156, 24, 38), (204, 50, 60)], (.3, .7), line=(40, 4, 12), voto=1.3),
    c("veludo", [(56, 10, 30), (98, 18, 40), (146, 32, 50), (196, 62, 66)], (.16, .46, .80), line=(24, 4, 14)),
    c("veludo_s", [(22, 10, 24), (40, 18, 38), (62, 28, 52)], (.34, .76)),
    c("pele", [(110, 92, 98), (166, 148, 142), (214, 200, 184), (248, 240, 222)], (.14, .42, .74), line=(44, 32, 40)),
    c("escuro", [(24, 14, 24), (42, 26, 36)], (.9,), voto=1.6),
    c("rubi", [(150, 8, 30), (214, 26, 50), (255, 70, 84)], (.25, .8), line=(54, 4, 16), glow=True, voto=6., luz="fixa"),
]
VISUAIS = {
    "futurista": dict(porcelana=[(43, 47, 69), (93, 102, 128), (166, 176, 198), (222, 228, 240), (255, 254, 252)], latao=[(28, 30, 49), (68, 75, 99), (120, 131, 157), (194, 202, 219), (242, 246, 252)], galao=[(68, 75, 99), (120, 131, 157), (194, 202, 219), (242, 246, 252)], engrenagem=[(48, 12, 32), (89, 17, 39), (148, 22, 49), (242, 112, 128)], veludo=[(39, 2, 18), (68, 14, 36), (110, 20, 46), (176, 40, 70)], pele=[(20, 22, 36), (43, 47, 69), (77, 86, 112), (120, 131, 157)]),
    "ebano": dict(porcelana=[(12, 9, 17), (23, 17, 25), (42, 32, 38), (76, 64, 70), (157, 147, 154)], latao=[(31, 32, 44), (71, 74, 91), (140, 146, 162), (200, 206, 220), (250, 250, 252)], galao=[(71, 74, 91), (120, 126, 144), (173, 179, 194), (226, 230, 246)], engrenagem=[(36, 62, 72), (72, 112, 124), (144, 178, 190), (214, 238, 244)], veludo=[(14, 26, 34), (24, 46, 58), (42, 76, 90), (82, 124, 138)], veludo_s=[(8, 10, 16), (16, 20, 28), (26, 34, 44)], pele=[(78, 80, 96), (130, 134, 150), (184, 188, 204), (234, 236, 246)], esmalte=[(36, 62, 72), (72, 112, 124), (144, 178, 190)], rubi=[(60, 150, 180), (130, 214, 236), (230, 252, 255)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def lum(x): return x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722
def classify(matname, alb, emi, cats, idx):
    nm = matname.astype(str); cat = np.full(alb.shape[:2], -1, np.int16); R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]; L, E = lum(alb), lum(emi)
    por = nm == "quillon_porcelana"
    for n in idx: cat[(nm == "quillon_" + n) | (nm == "quillon_" + n + "_n")] = idx[n]
    cat[por & (R > 2.6 * G) & (R > .18)] = idx["esmalte"]; cat[(nm != "") & (E > .07)] = idx["rubi"]      # o filete vermelho é pintado na porcelana
    return cat
def prep(arm, S): pass

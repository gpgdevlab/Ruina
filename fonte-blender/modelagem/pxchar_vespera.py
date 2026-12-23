"""Rampas de pixel de VESPERA (quitina índigo, penugem, asas e saia de seda com o mesmo desenho, luar). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("quitina", [(12, 10, 30), (24, 22, 58), (38, 36, 92), (58, 58, 136), (92, 96, 184)], (.14, .40, .68, .93), kd=.75, ka=.25, ks=.30, sp=26, crev=.7, line=(6, 4, 16)),
    c("prata", [(78, 80, 108), (128, 132, 160), (184, 190, 214), (234, 238, 250)], (.22, .52, .82), kd=.72, ka=.28, ks=.6, sp=20, crev=.3, line=(20, 18, 40), voto=2.2),
    c("penugem", [(104, 106, 142), (160, 164, 194), (212, 216, 236), (248, 250, 255)], (.15, .42, .72), crev=.3, line=(26, 24, 48), voto=1.4, cob=4),
    c("penugem_s", [(62, 60, 96), (98, 98, 140), (142, 144, 184), (190, 194, 224)], (.15, .42, .74), line=(20, 18, 40)),
    c("asa_indigo", [(22, 16, 48), (42, 32, 86), (66, 52, 124), (98, 84, 164)], (.12, .36, .66), kd=.55, ka=.45, crev=.4, line=(8, 4, 20)),
    c("asa_rosa", [(118, 66, 94), (172, 108, 138), (220, 158, 180), (246, 204, 216)], (.12, .34, .62), kd=.55, ka=.45, crev=.3, line=(56, 20, 40), voto=1.3),
    c("asa_creme", [(128, 102, 78), (184, 158, 122), (224, 204, 168), (250, 240, 214)], (.12, .34, .62), kd=.55, ka=.45, crev=.3, line=(56, 38, 22), voto=1.3),
    c("seda", [(30, 22, 64), (52, 40, 106), (82, 66, 150), (122, 104, 194)], (.14, .42, .76), line=(12, 8, 28)),
    c("forro", [(12, 9, 28), (22, 16, 48), (34, 26, 70)], (.34, .76)),
    c("garra", [(92, 96, 130), (150, 156, 190), (214, 220, 242)], (.22, .58), line=(22, 20, 44), voto=1.5),
    c("escuro", [(8, 6, 20), (18, 14, 40)], (.9,), voto=1.8),
    c("luar", [(150, 168, 228), (206, 220, 255), (252, 252, 255)], (.6, 1.8), line=(24, 28, 70), glow=True, voto=6., luz="cristal"),
]
VISUAIS = {
    "futurista": dict(quitina=[(14, 16, 30), (43, 47, 69), (93, 102, 128), (166, 176, 198), (222, 228, 240)], prata=[(111, 49, 100), (175, 114, 165), (232, 160, 214), (255, 220, 242)], penugem=[(111, 49, 100), (190, 110, 168), (255, 188, 230), (255, 236, 246)], penugem_s=[(55, 22, 42), (96, 46, 88), (162, 74, 134), (215, 151, 197)], asa_indigo=[(43, 17, 33), (77, 33, 65), (111, 49, 100), (162, 84, 142)], asa_rosa=[(143, 81, 133), (215, 121, 187), (255, 160, 220), (255, 214, 240)], asa_creme=[(150, 100, 140), (215, 151, 197), (255, 200, 234), (255, 238, 248)], seda=[(36, 42, 58), (68, 75, 99), (120, 131, 157), (194, 202, 219)], garra=[(162, 74, 134), (255, 160, 220), (255, 233, 243)], luar=[(255, 120, 200), (255, 188, 230), (255, 244, 250)]),
    "aurora": dict(quitina=[(4, 12, 26), (15, 30, 61), (23, 58, 99), (40, 100, 142), (84, 160, 192)], prata=[(96, 70, 30), (150, 117, 71), (220, 186, 120), (250, 232, 176)], penugem=[(148, 96, 27), (196, 148, 60), (236, 206, 120), (255, 240, 190)], penugem_s=[(106, 50, 30), (164, 84, 44), (212, 128, 69), (244, 180, 110)], asa_indigo=[(56, 14, 12), (106, 34, 36), (160, 50, 48), (212, 98, 69)], asa_rosa=[(24, 90, 104), (40, 140, 150), (70, 196, 196), (150, 236, 226)], asa_creme=[(170, 84, 40), (240, 126, 84), (255, 190, 90), (255, 232, 150)], seda=[(12, 44, 72), (22, 78, 110), (44, 120, 150), (92, 172, 192)], garra=[(150, 117, 71), (236, 190, 72), (255, 240, 180)], luar=[(240, 160, 60), (255, 220, 100), (255, 248, 210)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def lum(x): return x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722
def classify(matname, alb, emi, cats, idx):
    nm = matname.astype(str); cat = np.full(alb.shape[:2], -1, np.int16); R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]; L, E = lum(alb), lum(emi)
    q, a = nm == "vespera_quitina", nm == "vespera_asa"; clara = a & (L > .10); cat[q] = idx["quitina"]; cat[q & (L > .14)] = idx["prata"]; cat[nm == "vespera_penugem"] = idx["penugem"]; cat[a] = idx["asa_indigo"]
    cat[clara & (R > 1.32 * G)] = idx["asa_rosa"]; cat[clara & (R <= 1.32 * G) & (R > 1.12 * B)] = idx["asa_creme"]; cat[clara & (B >= R * .98) & (L > .5)] = idx["prata"]      # o desenho das asas vem da textura
    for n in idx: cat[(nm == "vespera_" + n + "_n")] = idx[n]
    for n, m in (("penugem_s", "penugem_s"), ("seda", "seda"), ("rosa", "asa_rosa"), ("creme", "asa_creme"), ("forro", "forro"), ("garra", "garra"), ("escuro", "escuro")): cat[nm == "vespera_" + n] = idx[m]
    cat[(nm != "") & (E > .07)] = idx["luar"]
    return cat
def prep(arm, S): pass

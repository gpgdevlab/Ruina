"""Rampas de pixel de ODRANE (escafandro de ferro, lona, algas que boiam, arpão). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("ferro", [(12, 16, 24), (26, 36, 48), (46, 62, 78), (78, 100, 116), (136, 160, 170)], (.18, .45, .74, .97), line=(5, 7, 12), crev=.35, **MET),
    c("couro", [(32, 17, 11), (60, 33, 20), (94, 56, 33), (134, 88, 52)], (.10, .30, .62), line=(15, 7, 4), crev=.4),
    c("cracas", [(88, 80, 70), (136, 126, 108), (186, 176, 152), (226, 218, 196)], (.15, .45, .75), line=(38, 32, 26)),
    c("coral", [(132, 46, 52), (206, 86, 72), (250, 142, 102), (255, 204, 160)], (.15, .45, .75), line=(42, 8, 12), voto=1.8),
    c("alga", [(24, 44, 26), (42, 74, 36), (70, 108, 48), (108, 146, 68)], (.2, .5, .8), line=(8, 18, 10), voto=1.2),
    c("alga_p", [(84, 122, 48), (134, 170, 70), (190, 216, 112)], (.24, .62), line=(24, 40, 14), voto=1.2),
    c("lona", [(50, 42, 38), (84, 72, 62), (122, 108, 90), (164, 148, 124)], (.14, .42, .76), line=(20, 15, 14)),
    c("forro", [(14, 14, 20), (24, 24, 32), (36, 36, 46)], (.34, .76)),
    c("corda", [(84, 62, 36), (134, 104, 62), (184, 152, 98), (224, 198, 146)], (.14, .44, .78), line=(36, 24, 12)),
    c("lamina", [(60, 78, 92), (112, 134, 148), (178, 198, 208), (236, 246, 250)], (.10, .32, .60), voto=1.6, **MET),
    c("vidro", [(8, 22, 28), (16, 46, 54), (38, 92, 98), (148, 218, 212)], (.35, .65, .97), kd=.45, ka=.25, ks=.9, sp=40, line=(3, 9, 11), voto=1.4),
    c("abissal", [(22, 146, 128), (78, 230, 198), (204, 255, 236)], (.5, 1.6), line=(5, 38, 34), glow=True, voto=3.5, luz="fixa"),
]
VISUAIS = {
    "futurista": dict(ferro=[(16, 18, 32), (32, 36, 54), (56, 62, 86), (94, 104, 132), (158, 170, 196)], couro=[(14, 15, 28), (26, 28, 46), (44, 48, 70), (72, 78, 104)], coral=[(18, 96, 92), (36, 156, 142), (84, 214, 192), (170, 250, 230)], cracas=[(60, 68, 92), (98, 110, 138), (146, 160, 186), (206, 218, 234)], lona=[(28, 32, 50), (48, 54, 78), (76, 84, 112), (118, 128, 156)], corda=[(40, 110, 104), (70, 168, 154), (124, 222, 204), (200, 252, 238)], alga=[(14, 60, 66), (24, 98, 100), (46, 144, 138), (92, 196, 180)]),
    "fossa": dict(ferro=[(14, 8, 24), (30, 18, 46), (52, 34, 76), (86, 62, 118), (150, 120, 184)], couro=[(18, 8, 26), (36, 16, 46), (60, 28, 72), (96, 50, 108)], coral=[(110, 18, 84), (178, 36, 126), (236, 84, 168), (255, 160, 212)], cracas=[(88, 66, 104), (134, 106, 150), (184, 156, 198), (230, 210, 238)], alga=[(48, 16, 62), (82, 30, 98), (126, 54, 140), (180, 96, 188)], alga_p=[(170, 60, 150), (226, 104, 190), (255, 170, 226)], lona=[(40, 26, 52), (70, 48, 86), (106, 78, 124), (150, 120, 168)], corda=[(92, 58, 96), (142, 98, 144), (194, 150, 192), (236, 206, 234)], abissal=[(190, 30, 130), (255, 92, 184), (255, 214, 240)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def lum(x): return x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722
def classify(matname, alb, emi, cats, idx):
    nm = matname.astype(str); cat = np.full(alb.shape[:2], -1, np.int16); R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]; L, E = lum(alb), lum(emi)
    fe, co = nm == "odr_ferro", nm == "odr_couro"; cat[fe] = idx["ferro"]; cat[co] = idx["couro"]; cat[co & (G > 1.15 * R) & (G > 1.4 * B)] = idx["alga"]; cat[(fe | co) & (L > .20)] = idx["cracas"]
    for a, b in (("cracas", "cracas"), ("coral", "coral"), ("vidro", "vidro"), ("vigia", "vidro")): cat[nm == "odr_" + a] = idx[b]
    for n in idx: cat[nm == "odrane_" + n] = idx[n]
    cat[nm == "odrane_luz"] = idx["abissal"]; cat[np.char.startswith(nm, "odr_") & (E > .07)] = idx["abissal"]      # peças antigas: a cor vem pintada na malha
    return cat
def prep(arm, S): pass

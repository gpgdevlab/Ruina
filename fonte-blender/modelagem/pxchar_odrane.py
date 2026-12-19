"""Plugin do pixel_render/pixelB_style para o ODRANE (Mergulhador do Abismo).
Categorias: ferro (placas/capacete/tanque/lançador), couro (traje/mangueiras), cracas (+ crosta de sal), coral,
alga, vidro (vigias laterais), abissal (emissivo verde-água: veios, vigia da frente, boca do lançador)."""
import numpy as np

CATS = [
    dict(nome="ferro", pal=[(12, 16, 24), (24, 32, 44), (40, 54, 68), (66, 86, 100), (116, 138, 148)],
         thr=[0.20, 0.47, 0.76, 1.0], kd=0.75, ka=0.25, ks=0.45, sp=24, crev=0.6, line=(5, 7, 12), voto=1.0),
    dict(nome="couro", pal=[(32, 17, 11), (56, 31, 19), (86, 51, 30), (122, 78, 45)],
         thr=[0.10, 0.30, 0.62], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.8, line=(15, 7, 4)),
    dict(nome="cracas", pal=[(88, 80, 70), (136, 126, 108), (186, 176, 152), (226, 218, 196)],
         thr=[0.15, 0.45, 0.75], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.7, line=(38, 32, 26), voto=1.3),
    dict(nome="coral", pal=[(92, 24, 30), (152, 50, 46), (208, 96, 74), (242, 154, 122)],
         thr=[0.15, 0.45, 0.75], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.4, line=(42, 8, 12), voto=1.6),
    dict(nome="alga", pal=[(28, 38, 16), (50, 64, 26), (78, 94, 40), (112, 126, 60)],
         thr=[0.2, 0.5, 0.8], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.3, line=(10, 16, 6), voto=1.2),
    dict(nome="vidro", pal=[(8, 22, 28), (16, 46, 54), (38, 92, 98), (148, 218, 212)],
         thr=[0.35, 0.65, 0.97], kd=0.45, ka=0.25, ks=0.9, sp=40, crev=0.0, line=(3, 9, 11), voto=1.4),
    dict(nome="abissal", pal=[(22, 146, 128), (78, 230, 198), (204, 255, 236)], glow=True,
         thr=[0.5, 1.6], line=(5, 38, 34), voto=3.5),
]


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]
    L = lum(alb); E = lum(emi)
    fe = matname == "odr_ferro"; co = matname == "odr_couro"
    cat[fe] = idx["ferro"]
    cat[co] = idx["couro"]
    cat[co & (G > 1.15 * R) & (G > 1.4 * B)] = idx["alga"]
    cat[(fe | co) & (L > 0.16)] = idx["cracas"]                     # crosta de sal
    cat[matname == "odr_cracas"] = idx["cracas"]
    cat[matname == "odr_coral"] = idx["coral"]
    cat[matname == "odr_alga"] = idx["alga"]
    cat[matname == "odr_vidro"] = idx["vidro"]
    cat[matname == "odr_vigia"] = idx["vidro"]
    cat[(matname != "") & (E > 0.07)] = idx["abissal"]
    return cat


def prep(arm, S):
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False

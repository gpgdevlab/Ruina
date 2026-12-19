"""Plugin de estilo pixel da VESPERA (A Mariposa do Eclipse) para pixel_render.py / pixelB_style.py.
Categorias: quitina (índigo), prata (bordas/gravuras), penugem (colo/punhos/antenas), asa_indigo, asa_rosa,
asa_creme (textura das asas) e luar (olhos compostos, emissivo)."""
import numpy as np


def _lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


CATS = [
    dict(nome="quitina", pal=[(12, 10, 30), (24, 22, 58), (38, 36, 92), (58, 58, 136), (92, 96, 184)],
         thr=[0.14, 0.40, 0.68, 0.93], kd=0.75, ka=0.25, ks=0.30, sp=26, crev=0.7, line=(6, 4, 16)),
    dict(nome="prata", pal=[(78, 80, 108), (128, 132, 160), (184, 190, 214), (234, 238, 250)],
         thr=[0.22, 0.52, 0.82], kd=0.72, ka=0.28, ks=0.6, sp=20, crev=0.3, line=(20, 18, 40), voto=2.2),
    dict(nome="penugem", pal=[(92, 94, 124), (146, 150, 178), (200, 204, 226), (242, 244, 255)],
         thr=[0.15, 0.42, 0.72], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.3, line=(26, 24, 48), voto=1.6, cob=4),
    dict(nome="asa_indigo", pal=[(22, 16, 48), (42, 32, 86), (66, 52, 124), (98, 84, 164)],
         thr=[0.12, 0.36, 0.66], kd=0.55, ka=0.45, ks=0.0, sp=1, crev=0.4, line=(8, 4, 20)),
    dict(nome="asa_rosa", pal=[(118, 66, 94), (172, 108, 138), (220, 158, 180), (246, 204, 216)],
         thr=[0.12, 0.34, 0.62], kd=0.55, ka=0.45, ks=0.0, sp=1, crev=0.3, line=(56, 20, 40), voto=1.3),
    dict(nome="asa_creme", pal=[(128, 102, 78), (184, 158, 122), (224, 204, 168), (250, 240, 214)],
         thr=[0.12, 0.34, 0.62], kd=0.55, ka=0.45, ks=0.0, sp=1, crev=0.3, line=(56, 38, 22), voto=1.3),
    dict(nome="luar", pal=[(150, 168, 228), (206, 220, 255), (252, 252, 255)], glow=True,
         thr=[0.6, 1.8], line=(24, 28, 70), voto=6.0),
]
GLOW_MIN = 0.07


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]
    L = _lum(alb); E = _lum(emi)
    q = matname == "vespera_quitina"; p = matname == "vespera_penugem"; a = matname == "vespera_asa"
    cat[q] = idx["quitina"]
    cat[q & (L > 0.14)] = idx["prata"]
    cat[p] = idx["penugem"]
    cat[a] = idx["asa_indigo"]
    clara = a & (L > 0.10)
    cat[clara & (R > 1.32 * G)] = idx["asa_rosa"]
    cat[clara & (R <= 1.32 * G) & (R > 1.12 * B)] = idx["asa_creme"]
    cat[clara & (B >= R * 0.98) & (L > 0.5)] = idx["prata"]
    cat[(matname != "") & (E > GLOW_MIN)] = idx["luar"]
    return cat


def prep(arm, S):
    """as poses da Vespera já são feitas à mão com o tronco aberto para a câmera: nada de limit_twist aqui."""
    return

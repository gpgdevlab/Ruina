"""Plugin do render pixel (pixel_render.py / pixelB_style.py) para THALLOW, o Ladrão de Sombras.
Categorias: sombra (capuz/manto azul-negro), fumaca (pontas dos fiapos, azul-violeta), couro (traje), tira (couro
avermelhado das faixas/braçadeiras/bolsinhas), prata (lâminas, fivelas, rebites, adaga), osso (máscara), brasa (olhos)."""
import numpy as np

CATS = [
    dict(nome="sombra", pal=[(10, 10, 24), (20, 22, 44), (34, 38, 70), (54, 60, 102), (86, 94, 140)],
         thr=[0.10, 0.30, 0.58, 0.86], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.9, line=(4, 4, 12)),
    dict(nome="fumaca", pal=[(30, 26, 58), (52, 46, 92), (82, 74, 132), (122, 112, 172)],
         thr=[0.16, 0.45, 0.78], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.2, line=(10, 8, 24)),
    dict(nome="couro", pal=[(18, 15, 18), (34, 28, 32), (56, 46, 48), (84, 70, 66), (118, 100, 88)],
         thr=[0.12, 0.36, 0.62, 0.88], kd=0.78, ka=0.22, ks=0.12, sp=10, crev=0.8, line=(8, 6, 8)),
    dict(nome="tira", pal=[(34, 20, 16), (60, 36, 26), (92, 58, 40), (130, 88, 60)],
         thr=[0.18, 0.48, 0.80], kd=0.78, ka=0.22, ks=0.1, sp=10, crev=0.5, line=(22, 8, 4), voto=1.3),
    dict(nome="prata", pal=[(34, 38, 50), (66, 72, 90), (116, 124, 142), (180, 188, 204), (238, 242, 250)],
         thr=[0.16, 0.44, 0.74, 0.97], kd=0.72, ka=0.28, ks=0.6, sp=26, crev=0.4, line=(10, 12, 20), voto=2.0),
    dict(nome="osso", pal=[(96, 82, 64), (150, 134, 106), (204, 190, 158), (240, 232, 208)],
         thr=[0.16, 0.44, 0.76], kd=0.62, ka=0.40, ks=0.15, sp=12, crev=1.0, line=(40, 28, 18), voto=1.6),
    dict(nome="brasa", pal=[(196, 92, 18), (252, 174, 48), (255, 238, 164)], glow=True,
         thr=[0.5, 1.6], line=(70, 26, 6), voto=6.0),
]
GLOW_MIN = 0.07


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    L = lum(alb); E = lum(emi)
    som = matname == "thallow_sombra"
    cat[som] = idx["sombra"]
    cat[som & (L > 0.030)] = idx["fumaca"]
    cat[matname == "thallow_couro"] = idx["couro"]
    cat[matname == "thallow_tira"] = idx["tira"]
    cat[matname == "thallow_prata"] = idx["prata"]
    cat[matname == "thallow_osso"] = idx["osso"]
    cat[(matname == "thallow_brasa") | ((matname != "") & (E > GLOW_MIN))] = idx["brasa"]
    return cat


def prep(arm, S):
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False

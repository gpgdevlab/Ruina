"""Plugin de estilo pixel do QUILLON (O Autômato de Corda) para pixel_render.py / pixelB_style.py.
Categorias: porcelana (marfim, sombras frias lilás), latao (bordas/rebites/crista/chave), engrenagem (latão
avermelhado das engrenagens do peito), juntas (metal escuro), esmalte (filete vermelho pintado na porcelana),
rubi (olhos e coração, emissivo)."""
import numpy as np

CATS = [
    dict(nome="porcelana", pal=[(84, 70, 94), (148, 132, 144), (206, 194, 182), (238, 228, 206), (255, 250, 236)],
         thr=[0.14, 0.36, 0.62, 0.90], kd=0.75, ka=0.25, ks=0.35, sp=22, crev=0.7, line=(34, 24, 40), voto=1.0),
    dict(nome="latao", pal=[(92, 50, 18), (150, 96, 32), (206, 150, 58), (240, 204, 112), (255, 240, 178)],
         thr=[0.18, 0.46, 0.78, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=24, crev=0.4, line=(42, 20, 6), voto=1.6),
    dict(nome="engrenagem", pal=[(96, 40, 16), (156, 76, 30), (210, 124, 54), (244, 178, 100)],
         thr=[0.2, 0.5, 0.82], kd=0.75, ka=0.25, ks=0.45, sp=20, crev=0.5, line=(46, 16, 6), voto=2.0),
    dict(nome="juntas", pal=[(16, 16, 26), (32, 34, 48), (56, 60, 80), (96, 102, 128)],
         thr=[0.25, 0.55, 0.85], kd=0.75, ka=0.25, ks=0.5, sp=18, crev=0.6, line=(6, 6, 12), voto=1.0),
    dict(nome="esmalte", pal=[(96, 12, 24), (156, 24, 38), (204, 50, 60)],
         thr=[0.3, 0.7], kd=0.75, ka=0.25, ks=0.2, sp=10, crev=0.0, line=(40, 4, 12), voto=1.3),
    dict(nome="rubi", pal=[(150, 8, 30), (214, 26, 50), (255, 70, 84)], glow=True,
         thr=[0.25, 0.8], line=(54, 4, 16), voto=6.0),
]
GLOW_MIN = 0.07


def _lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    R, G = alb[..., 0], alb[..., 1]
    E = _lum(emi)
    por = matname == "quillon_porcelana"
    cat[por] = idx["porcelana"]
    cat[por & (R > 2.6 * G) & (R > 0.18)] = idx["esmalte"]
    cat[matname == "quillon_latao"] = idx["latao"]
    cat[matname == "quillon_engrenagem"] = idx["engrenagem"]
    cat[matname == "quillon_juntas"] = idx["juntas"]
    cat[(matname == "quillon_rubi") | ((matname != "") & (E > GLOW_MIN))] = idx["rubi"]
    return cat


def prep(arm, S):
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False

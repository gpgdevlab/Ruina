"""Plugin de estilo pixel (pixelB) da CALYX, a Alquimista de Vidro: categorias, rampas e classificação."""
import numpy as np

CATS = [
    dict(nome="couro", pal=[(12, 30, 34), (20, 50, 54), (32, 78, 78), (54, 114, 106), (100, 160, 142)],
         thr=[0.14, 0.40, 0.68, 0.92], kd=0.78, ka=0.22, ks=0.25, sp=12, crev=0.7, line=(6, 14, 16)),
    dict(nome="couro2", pal=[(30, 18, 14), (52, 32, 22), (82, 54, 34), (122, 86, 54)],
         thr=[0.20, 0.50, 0.80], kd=0.78, ka=0.22, ks=0.2, sp=10, crev=0.6, line=(16, 8, 6)),
    dict(nome="latao", pal=[(88, 52, 16), (146, 98, 30), (206, 156, 54), (242, 208, 104), (255, 244, 180)],
         thr=[0.16, 0.46, 0.78, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=22, crev=0.4, line=(40, 20, 6), voto=1.6),
    dict(nome="vidro", pal=[(22, 50, 40), (40, 88, 66), (70, 136, 96), (126, 192, 140), (214, 248, 206)],
         thr=[0.20, 0.48, 0.76, 0.98], kd=0.7, ka=0.3, ks=0.7, sp=40, crev=0.3, line=(8, 22, 16), voto=1.2),
    dict(nome="tecido", pal=[(22, 20, 26), (36, 34, 42), (56, 54, 64), (84, 82, 94)],
         thr=[0.12, 0.38, 0.70], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.8, line=(8, 6, 10)),
    dict(nome="ambar", pal=[(206, 98, 12), (252, 166, 34), (255, 236, 158)], glow=True,
         thr=[0.6, 1.8], line=(70, 30, 4), voto=6.0),
]
GLOW_MIN = 0.07
MAP = {"calyx_couro": "couro", "calyx_couro2": "couro2", "calyx_latao": "latao", "calyx_vidro": "vidro",
       "calyx_frasco_vidro": "vidro", "calyx_traje": "tecido", "calyx_ambar": "ambar"}


def _lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    for m, c in MAP.items():
        cat[matname == m] = idx[c]
    E = _lum(emi.astype(np.float32))
    cat[(matname != "") & (E > GLOW_MIN)] = idx["ambar"]
    return cat


def prep(arm, S):
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False

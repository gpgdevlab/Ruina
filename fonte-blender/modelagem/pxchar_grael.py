"""Plugin de estilo pixel do GRAEL para pixel_render.py / pixelB_style.py.
Categorias: bronze (arestas vivas), patina (verde-azulada nas reentrâncias, mesmo material, separada pelo albedo),
ferro (manoplas/escarpes), corrente (elos), la (capelete/tabardo cinza-ardósia), pano (tiras do corpo, cinto),
espectro (fenda do elmo, emissivo azul-pálido)."""
import numpy as np

CATS = [
    dict(nome="bronze", pal=[(58, 28, 12), (112, 60, 24), (170, 102, 42), (218, 154, 78), (250, 214, 146)],
         thr=[0.20, 0.48, 0.76, 0.98], kd=0.75, ka=0.25, ks=0.5, sp=26, crev=0.5, line=(30, 12, 6), voto=1.3),
    dict(nome="patina", pal=[(16, 42, 46), (30, 78, 76), (54, 122, 108), (100, 170, 146), (168, 218, 192)],
         thr=[0.18, 0.46, 0.76, 0.98], kd=0.78, ka=0.22, ks=0.25, sp=16, crev=0.35, line=(8, 22, 24), voto=1.2),
    dict(nome="ferro", pal=[(16, 18, 26), (40, 46, 60), (74, 82, 100), (122, 132, 152), (186, 194, 208)],
         thr=[0.20, 0.48, 0.80, 1.0], kd=0.75, ka=0.25, ks=0.55, sp=30, crev=0.5, line=(6, 6, 10), voto=1.2),
    dict(nome="corrente", pal=[(34, 30, 32), (78, 72, 72), (128, 120, 114), (186, 178, 166)],
         thr=[0.18, 0.50, 0.85], kd=0.75, ka=0.25, ks=0.5, sp=20, crev=0.0, line=(8, 6, 8), voto=1.6, cob=3),
    dict(nome="la", pal=[(22, 25, 34), (40, 46, 60), (64, 72, 88), (96, 106, 124), (134, 144, 160)],
         thr=[0.10, 0.32, 0.60, 0.88], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.6, line=(10, 10, 16)),
    dict(nome="pano", pal=[(44, 40, 36), (78, 72, 64), (116, 108, 96), (158, 150, 134)],
         thr=[0.12, 0.38, 0.70], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=1.0, line=(16, 12, 10)),
    dict(nome="roupa", pal=[(16, 16, 24), (30, 30, 42), (48, 48, 64), (72, 72, 92)],
         thr=[0.12, 0.40, 0.72], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.4, line=(6, 6, 10)),
    dict(nome="espectro", pal=[(96, 156, 214), (168, 218, 252), (236, 250, 255)], glow=True,
         thr=[0.5, 1.6], line=(16, 40, 70), voto=6.0),
]
GLOW_MIN = 0.07


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]
    E = lum(emi)
    brz = matname == "grael_bronze"
    cat[brz] = idx["bronze"]
    cat[brz & (G > 0.85 * R)] = idx["patina"]
    cat[matname == "grael_ferro"] = idx["ferro"]
    cat[matname == "grael_corrente"] = idx["corrente"]
    cat[matname == "grael_la"] = idx["la"]
    cat[matname == "grael_pano"] = idx["pano"]
    cat[matname == "grael_roupa"] = idx["roupa"]
    cat[(matname == "grael_espectro") | ((matname != "") & (E > GLOW_MIN))] = idx["espectro"]
    return cat


def prep(arm, S):
    """Grael: poses feitas à mão já com o peito aberto para a câmera; nada a limitar. Garante malhas visíveis."""
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False

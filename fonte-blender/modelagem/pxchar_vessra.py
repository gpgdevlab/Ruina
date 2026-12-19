"""Plugin do render pixel (pixel_render.py / pixelB_style.py) para VESSRA, a Andarilha das Dunas.
Categorias: tecido (roupa de tecido cru), lenco (capuz/capa/lenço areia), veu (pano do rosto, marrom), couro
(tiras ocre/marrom, botas, luvas, joelheiras), cobre (óculos, respirador, fivelas, rebites), osso (adaga curva),
ambar (lentes, brilho fraco)."""
import numpy as np

CATS = [
    # (17/12) visual novo: macacão areia-terra mais escuro, xale de gaze cinza-areia, rosto e locs à mostra
    dict(nome="tecido", pal=[(66, 52, 40), (108, 88, 66), (150, 126, 96), (188, 164, 128), (218, 198, 162)],
         thr=[0.12, 0.36, 0.62, 0.88], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.8, line=(34, 22, 14)),
    dict(nome="lenco", pal=[(70, 64, 56), (110, 102, 90), (150, 142, 126), (186, 178, 160), (214, 208, 192)],
         thr=[0.12, 0.36, 0.62, 0.88], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.8, line=(40, 24, 10)),
    dict(nome="veu", pal=[(36, 24, 16), (62, 42, 28), (94, 66, 44), (128, 94, 64)],
         thr=[0.16, 0.45, 0.78], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.9, line=(18, 10, 6)),
    dict(nome="couro", pal=[(44, 36, 28), (76, 62, 48), (112, 94, 74), (148, 128, 102), (180, 162, 134)],
         thr=[0.14, 0.40, 0.68, 0.92], kd=0.78, ka=0.22, ks=0.12, sp=10, crev=0.6, line=(24, 10, 4), voto=1.3),
    dict(nome="cobre", pal=[(38, 34, 30), (68, 62, 54), (104, 96, 84), (144, 136, 122), (190, 184, 170)],
         thr=[0.16, 0.44, 0.74, 0.97], kd=0.72, ka=0.28, ks=0.6, sp=26, crev=0.4, line=(30, 10, 4), voto=2.0),
    dict(nome="osso", pal=[(110, 94, 70), (162, 146, 114), (212, 198, 164), (242, 234, 210)],
         thr=[0.16, 0.44, 0.76], kd=0.62, ka=0.40, ks=0.15, sp=12, crev=1.0, line=(44, 32, 20), voto=1.6),
    dict(nome="pele", pal=[(34, 20, 16), (62, 38, 28), (96, 62, 44), (132, 92, 66)],
         thr=[0.16, 0.45, 0.78], kd=0.75, ka=0.25, ks=0.15, sp=10, crev=0.6, line=(14, 7, 5), voto=1.6),
    dict(nome="cabelo", pal=[(10, 8, 8), (24, 18, 16), (44, 34, 28)],
         thr=[0.30, 0.75], kd=0.75, ka=0.25, ks=0.3, sp=14, crev=0.5, line=(4, 3, 3), voto=1.8),
    dict(nome="ambar", pal=[(150, 80, 14), (214, 136, 36), (250, 200, 110)], glow=True,
         thr=[0.3, 0.8], line=(60, 26, 6), voto=6.0),
]
GLOW_MIN = 0.07


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    L = lum(alb); E = lum(emi)
    tec = matname == "vessra_tecido"
    cat[tec] = idx["tecido"]
    cat[tec & (L < 0.12)] = idx["couro"]          # botas, luvas, joelheiras (albedo escuro)
    # (17/12) a cabeça tem material próprio (vessra_pele): a faixa escura do tecido não vira mais "veu"
    cat[matname == "vessra_lenco"] = idx["lenco"]
    cat[matname == "vessra_veu"] = idx["veu"]
    cat[matname == "vessra_couro"] = idx["couro"]
    cat[matname == "vessra_pele"] = idx["pele"]
    cat[matname == "vessra_cabelo"] = idx["cabelo"]
    cat[matname == "vessra_cobre"] = idx["cobre"]
    cat[matname == "vessra_osso"] = idx["osso"]
    cat[(matname == "vessra_ambar") | ((matname != "") & (E > GLOW_MIN))] = idx["ambar"]
    return cat


def prep(arm, S):
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False

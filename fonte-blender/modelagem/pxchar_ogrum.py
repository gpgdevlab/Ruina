"""Plugin do pixel_render/pixelB_style para o OGRUM (o Ferreiro de Basalto).
Materiais: ogrum_pedra (basalto + magma por emissão + cinza nas faces de cima), ogrum_couro (avental, cinto,
alças), ogrum_ferro (braçadeiras, elos, rebites, tachas, punho-bigorna), ogrum_brasa (olhos)."""
import numpy as np

CATS = [
    dict(nome="basalto", pal=[(14, 13, 20), (28, 27, 38), (48, 46, 62), (76, 72, 92), (116, 110, 132)],
         thr=[0.20, 0.46, 0.72, 0.95], kd=0.78, ka=0.22, ks=0.12, sp=14, crev=0.7, line=(5, 4, 9)),
    dict(nome="cinza", pal=[(70, 66, 70), (104, 98, 98), (142, 136, 130), (180, 174, 164)],
         thr=[0.25, 0.55, 0.85], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.4, line=(28, 26, 30)),
    dict(nome="couro", pal=[(44, 22, 12), (78, 42, 20), (118, 68, 32), (158, 102, 52), (196, 140, 80)],
         thr=[0.16, 0.42, 0.70, 0.93], kd=0.78, ka=0.22, ks=0.05, sp=8, crev=0.8, line=(22, 9, 4)),
    dict(nome="ferro", pal=[(20, 22, 28), (44, 48, 56), (78, 84, 96), (126, 132, 144), (192, 196, 206)],
         thr=[0.22, 0.47, 0.72, 0.92], kd=0.72, ka=0.22, ks=0.5, sp=22, crev=0.5, line=(7, 8, 12), voto=1.4),
    dict(nome="magma", pal=[(150, 36, 8), (226, 92, 14), (255, 170, 40), (255, 236, 150)], glow=True,
         thr=[0.45, 1.2, 2.3], line=(64, 12, 2), voto=2.6),
]
GLOW_MIN = 0.07


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    L = lum(alb); E = lum(emi)
    mx = np.max(alb, -1); mn = np.min(alb, -1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    ped = matname == "ogrum_pedra"; cou = matname == "ogrum_couro"; fer = matname == "ogrum_ferro"
    bra = matname == "ogrum_brasa"
    cat[ped] = idx["basalto"]
    cat[ped & (L > 0.085) & (sat < 0.35)] = idx["cinza"]
    cat[cou] = idx["couro"]
    cat[fer] = idx["ferro"]
    cat[bra] = idx["basalto"]
    cat[(bra | ped | fer) & (E > GLOW_MIN)] = idx["magma"]
    cat[bra & (E > GLOW_MIN * 0.3)] = idx["magma"]
    return cat


def prep(arm, S):
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False
    arm["brilho"] = 1.0

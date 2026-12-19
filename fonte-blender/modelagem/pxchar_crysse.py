"""Plugin do pixel_render/pixelB_style para a CRYSSE (Senhora da Geada).
Categorias: tecido (azul-marinho), metal (prata/aço), cristal (gelo azul), miolo (gelo branco / máscara), geada (emissão).
"""
import numpy as np

CATS = [
    dict(nome="tecido", pal=[(7, 14, 32), (14, 32, 62), (28, 58, 100), (52, 94, 146)],
         thr=[0.10, 0.30, 0.62], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=1.0, line=(3, 6, 16)),
    dict(nome="metal", pal=[(30, 32, 44), (62, 68, 86), (110, 120, 142), (172, 182, 202), (236, 242, 252)],
         thr=[0.20, 0.48, 0.76, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=26, crev=0.5, line=(10, 10, 20), voto=1.3),
    dict(nome="cristal", pal=[(44, 96, 172), (90, 160, 228), (160, 214, 250), (226, 248, 255)],
         thr=[0.26, 0.56, 0.86], kd=0.72, ka=0.28, ks=0.6, sp=18, crev=0.0, line=(12, 26, 66), voto=1.6),
    dict(nome="miolo", pal=[(104, 134, 182), (172, 200, 232), (226, 240, 255), (255, 255, 255)],
         thr=[0.24, 0.52, 0.88], kd=0.75, ka=0.25, ks=0.4, sp=20, crev=0.6, line=(34, 52, 92), voto=1.6),
    dict(nome="geada", pal=[(110, 196, 255), (186, 236, 255), (255, 255, 255)], glow=True,
         thr=[0.5, 1.6], line=(18, 46, 96), voto=6.0),
]
GLOW_MIN = 0.07


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    L = lum(alb); E = lum(emi)
    mx = np.max(alb, -1); mn = np.min(alb, -1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    tec = matname == "crysse_tecido"; met = matname == "crysse_metal"
    cri = matname == "crysse_cristal"; mas = matname == "crysse_mascara"; gea = matname == "crysse_geada"
    cat[tec] = idx["tecido"]
    cat[tec & (L > 0.18) & (sat < 0.45)] = idx["metal"]          # debruns e filigrana de prata
    cat[met] = idx["metal"]
    cat[cri] = idx["cristal"]
    cat[cri & (L > 0.55) & (mn / np.maximum(mx, 1e-4) > 0.78)] = idx["miolo"]
    cat[mas] = idx["miolo"]
    cat[gea | ((matname != "") & (E > GLOW_MIN))] = idx["geada"]
    return cat


def prep(arm, S):
    """sem limit_twist (as poses já foram feitas abertas para a câmera). O pé do bastão/lâmina não pode empurrar o
    corpo para cima no 'pés no chão': os pontos do Glaive nunca ficam abaixo do ponto mais baixo do corpo."""
    import bpy
    orig = S.mesh_points

    def mp(objs):
        g = [o for o in objs if o.name == "Glaive"]
        rest = [o for o in objs if o.name != "Glaive"]
        if not g or not rest: return orig(objs)
        a = orig(rest); b = orig(g).copy()
        b[:, 2] = np.maximum(b[:, 2], a[:, 2].min())
        return np.concatenate([a, b], 0)
    S.mesh_points = mp

"""Plugin do pixel_render/pixelB_style para o SOLENNAR (O Rei Sem Coroa — chefe, não jogável).
Materiais: solennar_obsidiana (corpo de vidro vulcânico + rachaduras violeta por emissão), solennar_manto (fumaça
petrificada + veias), solennar_mascara (pedra-lua lisa + uma rachadura), solennar_cristal (estilhaços da coroa,
miolo aceso), solennar_ouro (o único fio de ouro velho).
Paleta: preto-azulado, violeta do Cristal-Mãe e um fio de ouro velho.
prep(): escala 1,27 no objeto (corpo de 1,80 m -> ≈2,29 m, ~1,3x os lutadores) e o manto/gola/coroa não entram
no cálculo do "pés no chão" abaixo do ponto mais baixo do corpo (a barra do manto não ergue o boneco ao agachar).
"""
import numpy as np

ESCALA = 1.27

CATS = [
    dict(nome="obsidiana", pal=[(7, 7, 14), (14, 14, 28), (26, 25, 48), (46, 42, 80), (100, 92, 160)],
         thr=[0.16, 0.42, 0.74, 1.0], kd=0.72, ka=0.25, ks=0.75, sp=42, crev=0.6, line=(2, 1, 6)),
    dict(nome="manto", pal=[(13, 14, 22), (24, 26, 40), (40, 43, 62), (64, 68, 92), (98, 102, 128)],
         thr=[0.10, 0.34, 0.62, 0.88], kd=0.80, ka=0.22, ks=0.0, sp=1, crev=1.0, line=(4, 4, 10)),
    dict(nome="mascara", pal=[(66, 60, 90), (112, 106, 138), (164, 158, 188), (214, 210, 232)],
         thr=[0.18, 0.48, 0.80], kd=0.75, ka=0.25, ks=0.45, sp=22, crev=0.4, line=(24, 18, 40), voto=1.4),
    dict(nome="cristal", pal=[(56, 22, 112), (104, 52, 190), (166, 112, 246), (230, 206, 255)],
         thr=[0.22, 0.52, 0.84], kd=0.70, ka=0.30, ks=0.7, sp=20, crev=0.0, line=(26, 8, 56), voto=2.5),
    dict(nome="ouro", pal=[(72, 46, 16), (126, 88, 32), (184, 138, 62), (228, 194, 112)],
         thr=[0.18, 0.50, 0.82], kd=0.75, ka=0.25, ks=0.5, sp=20, crev=0.3, line=(34, 18, 6), voto=3.5),
    dict(nome="luz", pal=[(118, 48, 214), (184, 116, 255), (244, 224, 255)], glow=True,
         thr=[0.5, 1.6], line=(36, 10, 70), voto=3.0),
]
GLOW_MIN = 0.07
CRISTAL_GLOW = 1.25


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    E = lum(emi)
    obs = matname == "solennar_obsidiana"; man = matname == "solennar_manto"
    mas = matname == "solennar_mascara"; cri = matname == "solennar_cristal"; our = matname == "solennar_ouro"
    cat[obs] = idx["obsidiana"]
    cat[man] = idx["manto"]
    cat[mas] = idx["mascara"]
    cat[cri] = idx["cristal"]
    cat[our] = idx["ouro"]
    cat[(obs | man | mas) & (E > GLOW_MIN)] = idx["luz"]
    cat[cri & (E > CRISTAL_GLOW)] = idx["luz"]
    return cat


def prep(arm, S):
    import bpy
    arm.scale = (ESCALA, ESCALA, ESCALA)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False
    bpy.context.view_layer.update()
    orig = S.mesh_points
    SOLTOS = ("Manto", "Gola", "Coroa", "Fio")

    def mp(objs):
        sol = [o for o in objs if o.name in SOLTOS]
        rest = [o for o in objs if o.name not in SOLTOS]
        if not sol or not rest: return orig(objs)
        a = orig(rest); b = orig(sol).copy()
        b[:, 2] = np.maximum(b[:, 2], a[:, 2].min())
        return np.concatenate([a, b], 0)
    S.mesh_points = mp

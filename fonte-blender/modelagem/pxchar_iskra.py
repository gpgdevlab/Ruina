"""Plugin do pixel_render/pixelB_style para a ISKRA (A Voz das Gerações).
Categorias: veu (branco-creme), tunica (areia clara), veste (ocre), couro, pedra, osso, cobre, ouro (pó), ambar (olhos, emissão).
"""
import numpy as np

CATS = [   # (17/12) visual novo: véu e roupa brancos ensanguentados, rosto à mostra, cabelo preto, olhos azuis
    dict(nome="veu", pal=[(104, 104, 116), (166, 166, 176), (214, 214, 218), (246, 245, 242)],
         thr=[0.12, 0.36, 0.70], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.7, line=(36, 34, 44)),
    dict(nome="tunica", pal=[(96, 94, 104), (156, 154, 162), (204, 202, 204), (236, 234, 230)],
         thr=[0.12, 0.36, 0.68], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.9, line=(32, 30, 40)),
    dict(nome="veste", pal=[(60, 58, 66), (100, 98, 106), (142, 140, 146), (182, 180, 182)],
         thr=[0.12, 0.38, 0.70], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.8, line=(22, 20, 28)),
    dict(nome="couro", pal=[(34, 20, 12), (66, 42, 24), (104, 70, 40), (146, 102, 62)],
         thr=[0.14, 0.42, 0.74], kd=0.75, ka=0.25, ks=0.2, sp=10, crev=0.8, line=(16, 8, 4)),
    dict(nome="pedra", pal=[(20, 18, 22), (40, 36, 42), (66, 62, 66), (100, 94, 94)],
         thr=[0.16, 0.44, 0.78], kd=0.72, ka=0.28, ks=0.3, sp=14, crev=0.6, line=(6, 5, 8), voto=1.2),
    dict(nome="osso", pal=[(104, 90, 70), (164, 150, 122), (216, 204, 176), (244, 238, 220)],
         thr=[0.14, 0.42, 0.74], kd=0.75, ka=0.25, ks=0.2, sp=12, crev=0.8, line=(44, 34, 22), voto=1.4),
    dict(nome="cobre", pal=[(64, 26, 14), (124, 58, 28), (192, 104, 54), (240, 170, 112)],
         thr=[0.20, 0.48, 0.80], kd=0.75, ka=0.25, ks=0.5, sp=24, crev=0.4, line=(30, 10, 4), voto=1.6),
    dict(nome="pele", pal=[(150, 100, 92), (204, 156, 138), (236, 200, 180), (252, 228, 212)],
         thr=[0.14, 0.42, 0.74], kd=0.75, ka=0.25, ks=0.1, sp=8, crev=0.6, line=(52, 22, 20), voto=1.6),
    dict(nome="cabelo", pal=[(10, 8, 12), (26, 24, 32), (52, 50, 62)],
         thr=[0.30, 0.75], kd=0.75, ka=0.25, ks=0.6, sp=20, crev=0.3, line=(4, 3, 6), voto=1.8),
    dict(nome="sangue", pal=[(66, 6, 8), (116, 12, 12), (164, 22, 18), (204, 42, 30)],
         thr=[0.14, 0.40, 0.72], kd=0.75, ka=0.25, ks=0.3, sp=16, crev=0.4, line=(36, 2, 4), voto=1.5),
    dict(nome="azul", pal=[(40, 110, 220), (110, 180, 255), (210, 240, 255)], glow=True,
         thr=[0.5, 1.6], line=(10, 30, 70), voto=6.0),
]
GLOW_MIN = 0.07
# (v3) contraste: membros (veste/pele) sobre o pano branco (túnica/véu) ganham contorno e sombra; cores iguais
CONTRASTE = dict(membro=["iskra_veste", "iskra_pele"], pano=["iskra_tunica", "iskra_veu"], zline=0.035)


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(matname, alb, emi, cats, idx):
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    E = lum(emi)
    mx = np.max(alb, -1); mn = np.min(alb, -1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    for nm, c in (("iskra_veu", "veu"), ("iskra_tunica", "tunica"), ("iskra_veste", "veste"), ("iskra_couro", "couro"),
                  ("iskra_pedra", "pedra"), ("iskra_osso", "osso"), ("iskra_cobre", "cobre"),
                  ("iskra_pele", "pele"), ("iskra_cabelo", "cabelo")):
        cat[matname == nm] = idx[c]
    # sangue: vermelho saturado pintado no véu, na roupa e no rosto
    verm = (sat > 0.70) & (alb[..., 0] > 0.20) & (alb[..., 0] > alb[..., 1] * 4.0)
    pano = np.isin(matname, ["iskra_veu", "iskra_tunica", "iskra_veste", "iskra_pele"])
    cat[pano & verm] = idx["sangue"]
    cat[(matname != "") & (E > GLOW_MIN)] = idx["azul"]
    return cat


def prep(arm, S):
    """o pé do cajado e as pontas das tiras do véu não podem empurrar o corpo para cima no 'pés no chão'."""
    orig = S.mesh_points

    def mp(objs):
        g = [o for o in objs if o.name in ("Cajado", "Veu")]
        rest = [o for o in objs if o.name not in ("Cajado", "Veu")]
        if not g or not rest: return orig(objs)
        a = orig(rest); b = orig(g).copy()
        b[:, 2] = np.maximum(b[:, 2], a[:, 2].min())
        return np.concatenate([a, b], 0)
    S.mesh_points = mp

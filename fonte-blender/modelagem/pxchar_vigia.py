"""Rampas de pixel do VIGIA OCO (chefe). Manto claro de folhas costuradas por fora, vazio estrelado por dentro."""
import numpy as np
from pxchar_rei import MARCA
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4)
CATS = [
    c("papel", [(104, 88, 112), (162, 146, 154), (214, 200, 192), (246, 238, 222)], (.14, .42, .76)),
    c("papel_e", [(66, 54, 84), (104, 90, 116), (150, 134, 148), (192, 178, 178)], (.16, .46, .80)),
    c("manto", [(34, 30, 60), (62, 58, 98), (100, 98, 142), (150, 150, 188)], (.14, .42, .78)),
    c("manto_e", [(22, 18, 44), (40, 36, 70), (66, 62, 104), (104, 100, 146)], (.16, .46, .80)),
    c("costura", [(74, 50, 72), (118, 84, 98), (160, 122, 124)], (.2, .6), voto=1.5),
    c("vinho", [(54, 22, 42), (92, 38, 54), (136, 62, 68), (182, 98, 92)], (.14, .42, .78)),
    c("vinho_e", [(32, 14, 34), (56, 24, 44), (86, 38, 54), (122, 62, 72)], (.16, .46, .80)),
    c("ouro", [(104, 66, 44), (172, 118, 58), (228, 180, 90), (255, 234, 158)], (.12, .36, .70), **METAL),
    c("ouro_e", [(62, 38, 40), (104, 68, 50), (150, 106, 66), (200, 152, 92)], (.16, .46, .78), **METAL),
    c("vazio", [(12, 6, 30), (22, 10, 48), (40, 18, 78)], (.45, .85)),
    c("escuro", [(8, 4, 20), (15, 8, 34)], (.8,), voto=1.6),
    c("luz", [(196, 160, 255), (244, 232, 255)], (.3,), voto=3., glow=True),
    c("madeira", [(58, 30, 38), (104, 56, 50), (150, 90, 66), (196, 134, 90)], (.14, .42, .78)),
    c("madeira_e", [(30, 15, 26), (54, 28, 36), (84, 46, 46)], (.25, .65)),
    c("luva", [(44, 24, 40), (78, 44, 56), (118, 72, 76), (164, 112, 104)], (.14, .42, .76)),
    c("sola", [(20, 12, 24), (36, 24, 36), (56, 42, 52)], (.2, .6)),
] + MARCA
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "vigia_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

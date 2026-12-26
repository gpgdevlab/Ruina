"""Rampas de pixel da MÃE DAS MIL FACES (chefe). Casca de árvore e folha escura no corpo; as máscaras são o que há de claro, cada uma da sua cor."""
import numpy as np
from pxchar_rei import MARCA
from pxchar_porteiro import c
CATS = [
    c("casca", [(38, 32, 40), (68, 58, 56), (104, 92, 74), (150, 136, 102)], (.16, .44, .78)),
    c("casca_e", [(22, 18, 30), (42, 34, 44), (68, 58, 60)], (.24, .66)),
    c("folha", [(22, 48, 44), (42, 88, 62), (84, 134, 74), (150, 184, 96)], (.16, .44, .78)),
    c("folha_e", [(14, 30, 36), (26, 58, 52), (48, 92, 66)], (.24, .66)),
    c("folha_c", [(46, 84, 58), (94, 136, 74), (150, 184, 96), (206, 222, 136)], (.16, .44, .78)),
    c("carne", [(74, 32, 58), (122, 54, 78), (172, 90, 100), (218, 142, 132)], (.16, .44, .78)),
    c("osso", [(120, 98, 94), (176, 154, 130), (222, 204, 170), (250, 240, 212)], (.16, .42, .74), voto=1.4),
    c("osso_v", [(56, 86, 78), (98, 138, 112), (150, 188, 144), (208, 226, 184)], (.16, .42, .74), voto=1.4),
    c("osso_r", [(110, 52, 56), (168, 88, 76), (214, 134, 102), (246, 192, 150)], (.16, .42, .74), voto=1.4),
    c("escuro", [(10, 8, 22), (22, 18, 40)], (.8,), voto=1.6),
    c("seiva", [(236, 150, 60), (255, 214, 110), (255, 246, 196)], (.3, .75), voto=3., glow=True),
] + MARCA
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "mae_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

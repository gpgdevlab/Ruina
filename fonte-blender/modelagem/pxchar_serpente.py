"""Rampas de pixel da SERPENTE DO SAL (chefe). Placas de sal da cor de Ossara, barriga de água funda e a luz da água acesa na garganta."""
import numpy as np
from pxchar_rei import MARCA
from pxchar_vigia import c, METAL
CATS = [
    c("sal", [(128, 112, 138), (184, 170, 178), (228, 218, 212), (254, 250, 240)], (.16, .42, .74)),
    c("sal_e", [(84, 70, 100), (130, 112, 132), (176, 158, 166), (216, 202, 200)], (.16, .46, .80)),
    c("ventre", [(24, 50, 70), (40, 84, 102), (66, 126, 136), (120, 178, 176)], (.16, .44, .78)),
    c("ventre_e", [(12, 26, 44), (24, 50, 70), (42, 82, 98)], (.24, .66)),
    c("bronze", [(74, 40, 40), (130, 76, 52), (188, 124, 66), (240, 190, 112)], (.14, .40, .72), **METAL),
    c("agua", [(60, 190, 214), (140, 240, 244), (226, 255, 252)], (.3, .75), voto=2.5, glow=True),
    c("escuro", [(10, 8, 22), (22, 18, 40)], (.8,), voto=1.3),
    c("osso", [(120, 98, 94), (176, 154, 130), (222, 204, 170), (250, 240, 212)], (.16, .42, .74), voto=1.4),
] + MARCA
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "serpente_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

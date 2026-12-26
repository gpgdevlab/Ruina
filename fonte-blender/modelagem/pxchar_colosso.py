"""Rampas de pixel do COLOSSO DE FERRO (chefe). Tinta oliva gasta por fora, aço escuro e cobre por dentro, âmbar na lanterna."""
import numpy as np
from pxchar_rei import MARCA
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.4, sp=20)
CATS = [
    c("tinta", [(46, 52, 44), (78, 88, 60), (118, 126, 78), (168, 170, 112)], (.14, .42, .76), **METAL),
    c("tinta_e", [(32, 36, 38), (54, 62, 50), (84, 92, 64), (122, 126, 88)], (.16, .46, .80), **METAL),
    c("faixa", [(122, 104, 92), (182, 162, 128), (228, 212, 168), (250, 242, 210)], (.14, .42, .76), voto=1.2),
    c("ferrugem", [(66, 32, 32), (112, 56, 40), (164, 88, 50), (212, 136, 78)], (.16, .46, .78), voto=1.3),
    c("aco", [(48, 50, 66), (82, 88, 106), (128, 138, 152), (188, 200, 206)], (.12, .38, .72), **METAL),
    c("aco_e", [(22, 22, 36), (40, 42, 58), (66, 70, 88), (104, 110, 126)], (.16, .46, .80), **METAL),
    c("escuro", [(10, 9, 20), (20, 18, 32)], (.8,), voto=1.2),
    c("cobre", [(82, 40, 40), (138, 72, 54), (196, 116, 72), (242, 178, 118)], (.14, .42, .74), **METAL),
    c("couro", [(58, 28, 36), (100, 50, 48), (146, 80, 62)], (.2, .6), voto=1.3),
    c("pano", [(68, 22, 40), (112, 36, 50), (154, 58, 60), (196, 96, 82)], (.14, .42, .78)),
    c("pano_e", [(44, 14, 34), (74, 24, 42), (108, 40, 52)], (.2, .6)),
    c("luz", [(255, 168, 60), (255, 236, 160)], (.3,), voto=3., glow=True),
] + MARCA
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "colosso_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

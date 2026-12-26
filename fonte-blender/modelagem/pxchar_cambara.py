"""Rampas de pixel da CAMBARA."""
import numpy as np
def c(nome, pal, thr=(.16, .44, .78), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4)
CATS = [
    c("ardosia", [(34, 40, 64), (58, 70, 100), (92, 108, 138), (146, 162, 184)]),
    c("creme", [(140, 118, 124), (198, 178, 166), (236, 220, 196), (255, 248, 228)], (.16, .42, .74)),
    c("breu", [(16, 16, 36), (32, 34, 66), (60, 68, 112), (150, 176, 214)], (.20, .60, .90), kd=.75, ka=.25, ks=.6, sp=30, voto=1.8),
    c("couro", [(44, 24, 28), (78, 46, 38), (118, 74, 50), (166, 114, 74)]),
    c("sola", [(20, 16, 26), (38, 32, 44), (62, 54, 66)], (.24, .66)),
    c("mostarda", [(112, 68, 30), (168, 112, 38), (214, 158, 56), (250, 210, 110)]),
    c("latao", [(82, 48, 36), (146, 92, 44), (208, 150, 64), (252, 222, 136)], (.14, .40, .72), **METAL),
    c("coral", [(146, 44, 56), (202, 76, 68), (238, 114, 90), (255, 172, 136)], (.10, .30, .66)),
    c("coral_e", [(90, 26, 50), (134, 44, 58), (176, 66, 66), (218, 104, 88)], (.12, .36, .72)),
    c("nervura", [(170, 96, 84), (220, 150, 118), (250, 206, 164), (255, 236, 206)], (.10, .34, .70), voto=1.5),
]
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "cambara_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

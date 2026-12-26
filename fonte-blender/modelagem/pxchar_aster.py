"""Rampas de pixel do ASTER. VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4)
CATS = [
    c("marfim", [(120, 108, 124), (178, 166, 164), (224, 214, 196), (252, 247, 230)], (.16, .42, .74)),
    c("marfim_e", [(80, 72, 94), (126, 114, 126), (174, 162, 160), (214, 204, 188)], (.16, .46, .80)),
    c("cara", [(168, 156, 162), (212, 202, 190), (240, 231, 210), (255, 252, 240)], (.08, .24, .60), voto=1.4),
    c("petroleo", [(12, 30, 48), (20, 52, 72), (34, 82, 100), (70, 128, 138)], (.16, .44, .78)),
    c("petroleo_e", [(8, 18, 34), (14, 34, 52), (24, 56, 74)], (.24, .66)),
    c("calca", [(12, 30, 48), (20, 52, 72), (34, 84, 102), (72, 132, 142)], (.14, .42, .76)),
    c("coral", [(120, 36, 56), (182, 62, 70), (232, 104, 88), (255, 164, 128)], (.16, .44, .78)),
    c("latao", [(96, 58, 38), (166, 106, 48), (226, 170, 78), (255, 232, 156)], (.12, .36, .68), kd=.75, ka=.25, ks=.5, sp=24, voto=1.8),
    c("latao_e", [(48, 30, 34), (84, 54, 40), (128, 88, 52), (180, 134, 78)], (.14, .44, .78), **METAL),
    c("pele", [(74, 38, 40), (120, 70, 54), (168, 108, 76), (212, 152, 108)], (.14, .42, .76)),
    c("bota", [(76, 66, 82), (122, 110, 118), (170, 158, 154), (212, 202, 188)], (.16, .46, .80)),
    c("couro", [(40, 24, 26), (74, 48, 40), (112, 76, 56), (150, 108, 78)]),
    c("sola", [(22, 16, 26), (42, 34, 42), (70, 58, 62)], (.2, .6)),
    c("escuro", [(10, 10, 20), (18, 20, 34)], (.9,), voto=2.4),
    c("aco", [(52, 60, 84), (96, 110, 134), (152, 170, 186), (214, 226, 230)], (.12, .38, .70), **METAL),
    c("fio", [(168, 184, 198), (222, 234, 238), (254, 255, 252)], (.12, .46), kd=.75, ka=.25, ks=.5, sp=24, voto=2.),
    c("luz", [(236, 168, 72), (255, 222, 128), (255, 248, 206)], (.10, .5), line=(96, 58, 30), voto=2.6, glow=True),
]
VISUAIS = {}
def visual(nome):
    cats = [dict(k) for k in CATS]
    for k in cats: k.update(VISUAIS.get(nome, {}).get(k["nome"], {}))
    return cats
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "aster_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

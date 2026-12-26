"""Rampas de pixel do PORTEIRO CELESTE (chefe). Marfim e azul-lazúli na roupa, ouro nos arcos e na chave, e um pedaço de céu aceso lá dentro."""
import numpy as np
from pxchar_rei import MARCA
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4)
CATS = [
    c("pedra", [(74, 72, 112), (124, 126, 164), (174, 180, 208), (224, 230, 244)], (.14, .42, .78)),
    c("pedra_e", [(48, 46, 82), (80, 80, 122), (120, 122, 164), (164, 168, 200)], (.16, .46, .80)),
    c("marfim", [(170, 150, 146), (200, 182, 168), (236, 222, 196), (255, 250, 232)], (.14, .42, .76), line=(48, 41, 46)),      # sombra clara: a do braço caía na saia como mancha
    c("marfim_e", [(96, 78, 102), (146, 126, 130), (190, 170, 158), (222, 206, 188)], (.16, .46, .80)),
    c("lazuli", [(22, 30, 86), (36, 60, 142), (62, 100, 196), (118, 160, 234)], (.14, .42, .78)),
    c("lazuli_e", [(12, 14, 52), (22, 32, 88), (38, 58, 130), (68, 96, 172)], (.16, .46, .80)),
    c("ouro", [(116, 66, 40), (184, 118, 46), (236, 180, 76), (255, 236, 156)], (.12, .36, .70), **METAL),
    c("ouro_e", [(66, 36, 38), (112, 68, 44), (160, 108, 56), (208, 156, 84)], (.16, .46, .78), **METAL),
    c("ouro_c", [(168, 104, 48), (228, 168, 74), (255, 220, 126), (255, 248, 208)], (.10, .32, .64), kd=.75, ka=.25, ks=.5, sp=24, voto=1.8),
    c("ceu", [(58, 142, 226), (104, 190, 250)], (.35,), voto=3., glow=True),
    c("ceu_c", [(126, 210, 252), (180, 236, 255)], (.35,), voto=3., glow=True),
    c("nuvem", [(224, 246, 255), (255, 255, 255)], (.3,), voto=3.4, glow=True),
    c("escuro", [(14, 12, 40), (28, 26, 66)], (.8,), voto=1.4),
    c("sola", [(38, 22, 30), (66, 42, 42), (98, 66, 54)], (.2, .6)),
] + MARCA
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "porteiro_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

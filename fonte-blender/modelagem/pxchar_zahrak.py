"""Rampas de pixel do ZAHRAK. VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4)
CATS = [
    c("areia", [(122, 84, 58), (176, 134, 88), (220, 182, 126), (248, 222, 172)], (.14, .42, .76)),
    c("areia_e", [(74, 48, 42), (116, 78, 58), (158, 114, 78), (196, 154, 108)], (.16, .46, .80)),
    c("ocre", [(82, 40, 36), (132, 68, 46), (182, 104, 60), (222, 152, 90)], (.16, .46, .80)),
    c("ocre_e", [(50, 26, 32), (84, 44, 42), (122, 70, 54), (160, 102, 72)], (.18, .48, .82)),
    c("faixa", [(18, 44, 66), (30, 86, 108), (56, 134, 144), (118, 192, 184)], (.12, .36, .70)),
    c("faixa_e", [(14, 28, 44), (22, 52, 68), (36, 82, 94), (66, 122, 124)], (.18, .48, .82)),
    c("bronze", [(80, 44, 36), (142, 84, 48), (202, 136, 68), (246, 204, 124)], (.12, .38, .72), **METAL),
    c("bronze_e", [(42, 24, 30), (78, 46, 38), (120, 76, 50), (164, 114, 72)], (.16, .46, .78), **METAL),
    c("bronze_c", [(148, 92, 48), (212, 154, 78), (250, 214, 132), (255, 244, 200)], (.10, .32, .66), kd=.75, ka=.25, ks=.5, sp=24, voto=2.),
    c("zinabre", [(36, 72, 70), (62, 112, 100), (100, 156, 132), (156, 204, 170)], (.14, .44, .78), voto=1.3),
    c("escuro", [(14, 9, 16), (26, 17, 24)], (.9,), voto=2.4),
    c("pele", [(48, 26, 32), (82, 48, 44), (122, 78, 60), (166, 114, 82)], (.12, .38, .74)),
    c("calca", [(36, 28, 36), (60, 46, 50), (90, 70, 68), (126, 102, 92)], (.18, .48, .82)),
    c("couro", [(36, 22, 26), (64, 40, 38), (98, 64, 52), (138, 98, 74)]),
    c("couro_c", [(70, 44, 40), (112, 74, 56), (158, 112, 78), (200, 156, 112)], (.16, .46, .80)),
    c("sola", [(22, 16, 22), (40, 30, 34), (62, 48, 50)], (.2, .6)),
    c("ferro", [(38, 34, 46), (74, 68, 80), (120, 114, 122), (182, 178, 180)], (.12, .40, .72), kd=.75, ka=.25, ks=.5, sp=20, voto=1.8),
    c("lamina", [(56, 56, 72), (98, 100, 116), (150, 154, 166), (204, 208, 212)], (.12, .40, .74), **METAL),
    c("fio", [(176, 180, 188), (226, 230, 232), (254, 254, 252)], (.12, .46), kd=.75, ka=.25, ks=.5, sp=24, voto=2.),
    c("gaze", [(122, 98, 84), (172, 148, 120), (214, 192, 158), (244, 230, 200)], (.14, .42, .76)),
]
VISUAIS = {}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * (.62 if k.get("glow") else .38)) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "zahrak_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

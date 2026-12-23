"""Rampas de pixel de CALYX (casaco longo, máscara de filtros, braço de vidro). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
LUZ = dict(glow=True, voto=5., luz="corrente"); MET = dict(kd=.75, ka=.25, ks=.5, sp=24)
CATS = [
    c("pele", [(122, 66, 62), (184, 116, 94), (228, 168, 132), (252, 212, 176)], (.10, .34, .70), line=(46, 22, 24)),
    c("cabelo", [(112, 70, 40), (170, 118, 58), (220, 174, 92), (250, 222, 150)], (.12, .38, .74)),
    c("ponta", [(140, 48, 20), (206, 84, 22), (250, 138, 36), (255, 192, 92)], (.12, .38, .74)),
    c("casaco", [(16, 34, 44), (26, 62, 68), (42, 100, 98), (82, 148, 134)], (.14, .42, .76)),
    c("forro", [(14, 12, 20), (28, 24, 34), (46, 40, 52)], (.35, .80)),
    c("couro", [(36, 20, 20), (66, 38, 30), (104, 64, 42), (150, 100, 64)]),
    c("latao", [(84, 46, 22), (144, 86, 32), (204, 138, 48), (244, 194, 96), (255, 234, 170)], (.12, .34, .60, .88), voto=1.3, **MET),
    c("vidro", [(26, 74, 78), (62, 132, 116), (124, 196, 160), (206, 246, 214)], (.12, .36, .68), kd=.7, ka=.3, ks=.5, sp=18),
    c("elixir", [(232, 110, 14), (255, 176, 44), (255, 236, 160)], (.05, .12), line=(74, 32, 6), **LUZ),
    c("calca", [(26, 24, 34), (44, 42, 54), (70, 68, 82), (104, 102, 116)], (.16, .46, .80)),
    c("linho", [(110, 96, 88), (164, 148, 130), (212, 198, 174), (244, 234, 212)], (.12, .38, .72)),
    c("escuro", [(16, 12, 18), (28, 20, 28)], (.9,), voto=1.5),
    c("sobrancelha", [(64, 36, 28), (98, 58, 38)], (.55,), voto=1.5),
    c("olho", [(206, 216, 232), (240, 245, 252), (255, 255, 255)], (.02, .30), line=(24, 14, 20), voto=1.7),
    c("iris", [(196, 84, 10), (255, 158, 30)], (.45,), voto=2.6, fixo=True),
]
VISUAIS = {
    "futurista": dict(casaco=[(20, 22, 38), (36, 42, 60), (62, 72, 98), (108, 122, 154)], couro=[(14, 16, 30), (26, 30, 48), (44, 52, 76), (78, 90, 120)], latao=[(77, 86, 112), (130, 142, 170), (190, 202, 222), (232, 240, 250), (255, 255, 255)], vidro=[(34, 65, 112), (62, 118, 184), (140, 198, 243), (230, 248, 255)], cabelo=[(96, 104, 132), (150, 160, 186), (206, 214, 230), (248, 250, 255)], calca=[(12, 12, 24), (22, 24, 40), (38, 42, 64), (64, 72, 100)]),
    "elixir_rubro": dict(casaco=[(110, 92, 80), (158, 140, 118), (204, 188, 158), (238, 228, 202)], couro=[(33, 12, 22), (62, 21, 31), (98, 36, 40), (146, 72, 70)], vidro=[(80, 20, 36), (144, 40, 54), (212, 88, 92), (255, 190, 184)], elixir=[(206, 16, 44), (250, 58, 76), (255, 200, 200)], ponta=[(98, 14, 32), (164, 24, 44), (230, 50, 66), (255, 130, 130)], cabelo=[(28, 18, 26), (52, 34, 42), (84, 60, 66), (128, 100, 100)], sobrancelha=[(28, 18, 26), (52, 34, 42)], calca=[(26, 22, 26), (46, 40, 42), (72, 62, 60), (106, 94, 88)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

"""Rampas de pixel da NYRA (refeita pela referência). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4); LUZ = dict(glow=True, voto=6., luz="raio")
CATS = [
    c("pele", [(178, 110, 92), (212, 146, 118), (244, 190, 156), (255, 226, 198)], (.05, .20, .56), line=(64, 32, 30)),      # sombra clara: escura demais, o queixo parecia barba
    c("cabelo", [(78, 14, 14), (136, 32, 20), (196, 64, 28), (240, 118, 54)], (.16, .42, .76)),
    c("malha", [(16, 18, 28), (32, 36, 50), (56, 62, 82), (96, 106, 130)], (.18, .46, .78)),
    c("colete", [(8, 34, 46), (14, 66, 78), (28, 108, 116), (74, 160, 158)], (.16, .44, .76)),
    c("cobre", [(78, 34, 26), (134, 66, 38), (190, 108, 60), (232, 162, 98), (255, 222, 168)], (.14, .40, .68, .92), **METAL),
    c("couro", [(32, 20, 24), (62, 42, 44), (98, 70, 66), (142, 108, 96)]),
    c("preto", [(8, 9, 16), (20, 22, 32), (38, 42, 56), (66, 72, 90)], (.20, .52, .84)),
    c("raio", [(196, 176, 20), (246, 236, 70), (255, 255, 206)], (.05, .12), line=(54, 49, 5), **LUZ),
    c("escuro", [(24, 12, 20), (36, 18, 26)], (.9,), voto=1.5),
    c("sombra", [(112, 60, 66), (150, 86, 84), (178, 112, 100)], (.10, .50)),
    c("sobrancelha", [(96, 24, 18), (146, 44, 24)], (.55,), voto=1.5),
    c("boca", [(134, 44, 48), (176, 70, 68), (212, 110, 98)], (.12, .55), voto=3.2),
    c("olho", [(206, 210, 222), (240, 244, 246), (255, 255, 255)], (.02, .30), line=(70, 40, 44), voto=1.7),
    c("iris", [(10, 104, 82), (30, 168, 122)], (.45,), voto=2.6, fixo=True),
    # a roupa de agora (nyra.py: mergulhadora); colete, malha e o resto de cima são da skin Mensageira
    c("mar", [(6, 44, 62), (14, 82, 98), (30, 130, 136), (86, 186, 178)]), c("mar_c", [(24, 100, 108), (58, 158, 154), (120, 212, 196), (200, 246, 228)]), c("fundo", [(8, 16, 34), (14, 34, 56), (26, 58, 82), (58, 98, 118)]),
    c("concha", [(110, 92, 146), (172, 156, 200), (226, 218, 238), (255, 255, 255)], (.16, .42, .70)), c("concha_e", [(52, 24, 62), (88, 44, 92), (128, 72, 124)], (.4, .8), voto=2.2), c("coral", [(112, 30, 46), (176, 56, 62), (228, 100, 88), (255, 164, 136)]),
    c("ouro", [(112, 66, 24), (178, 116, 32), (232, 176, 58), (255, 230, 134)], (.14, .40, .72), **METAL), c("linho", [(126, 104, 92), (182, 160, 132), (224, 206, 172), (252, 242, 214)], (.16, .42, .74)),
]
LIGA = [(86, 94, 120), (146, 156, 180), (204, 212, 226), (236, 242, 248), (255, 255, 255)]
GRAF = [(18, 20, 30), (34, 38, 54), (58, 64, 86), (96, 104, 130), (150, 160, 186)]
CROMO = [(40, 48, 70), (84, 98, 128), (140, 158, 188), (202, 216, 234), (252, 254, 255)]
LARA = [(120, 30, 0), (196, 64, 8), (255, 112, 24), (255, 176, 90), (255, 226, 170)]
OUTRO_MODELO = ("mensageira", "futurista", "propria")      # roupas do modelo anterior (nyra_mensageira.py), com folha própria; as duas últimas são só cores dele
VISUAIS = {
    "mensageira": {},
    "futurista": dict(malha=GRAF[:4], colete=LIGA[:4], cobre=CROMO, couro=GRAF[:4], preto=GRAF[:4], raio=[(255, 90, 10), (255, 160, 50), (255, 236, 180)], iris=[(190, 70, 8), (255, 140, 40)]),
    "propria": dict(malha=[(40, 16, 58), (68, 30, 92), (106, 58, 136), (152, 96, 180)], colete=[(110, 74, 20), (164, 118, 36), (212, 168, 68), (250, 220, 130)], cobre=CROMO, couro=[(24, 18, 40), (44, 34, 68), (72, 58, 104), (112, 94, 146)], raio=[(130, 50, 230), (180, 120, 255), (240, 222, 255)], iris=[(110, 50, 190), (164, 104, 246)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

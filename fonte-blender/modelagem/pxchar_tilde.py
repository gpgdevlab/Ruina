"""Rampas de pixel da TILDE. As skins dela têm modelo próprio: cada uma traz os seus materiais, com as cores aqui no fim da lista."""
import numpy as np
def c(nome, pal, thr=(.16, .44, .78), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
METAL = dict(kd=.75, ka=.25, ks=.5, sp=24, voto=1.4)
CATS = [
    c("pele", [(108, 62, 58), (160, 98, 76), (210, 146, 104), (246, 196, 150)], (.08, .30, .66), line=(50, 24, 30)),
    c("sombra", [(104, 52, 50), (140, 78, 62), (176, 108, 80)], (.12, .55)),
    c("ruga", [(96, 46, 48), (128, 70, 58), (158, 94, 72)], (.12, .55), voto=2.2),      # só aparece no retrato: no jogo a face tem dez pixels
    c("cabelo", [(112, 104, 134), (168, 164, 188), (218, 216, 230), (252, 252, 255)], (.16, .42, .74)),
    c("acafrao", [(130, 54, 24), (196, 94, 30), (240, 144, 48), (255, 198, 98)]),
    c("acafrao_e", [(74, 28, 26), (114, 46, 28), (156, 74, 32), (200, 110, 48)]),
    c("creme", [(142, 120, 124), (200, 180, 166), (236, 220, 196), (255, 248, 228)], (.16, .42, .74)),
    c("ardosia", [(36, 40, 62), (62, 70, 96), (98, 110, 136), (150, 162, 182)]),
    c("tinta", [(12, 12, 34), (24, 24, 64), (46, 50, 108), (96, 108, 180)], (.22, .62, .90), voto=2.2),
    c("couro", [(44, 24, 28), (78, 46, 38), (118, 74, 50), (166, 114, 74)]),
    c("sola", [(20, 16, 26), (38, 32, 44), (62, 54, 66)], (.24, .66)),
    c("latao", [(82, 48, 36), (146, 92, 44), (208, 150, 64), (252, 222, 136)], (.14, .40, .72), **METAL),
    c("escuro", [(28, 18, 26), (42, 28, 36)], (.9,), voto=1.5),
    c("sobrancelha", [(150, 146, 168), (206, 204, 220)], (.55,), voto=1.5),
    c("boca", [(116, 50, 52), (154, 76, 66), (190, 108, 86)], (.12, .55), voto=3.2),
    c("olho", [(206, 210, 226), (240, 244, 250), (255, 255, 255)], (.02, .30), line=(78, 56, 60), voto=1.7),
    c("iris", [(28, 34, 84), (54, 66, 140)], (.45,), voto=2.6, fixo=True),
    # as skins com modelo próprio
    c("borracha", [(20, 18, 36), (38, 36, 60), (62, 60, 92), (104, 102, 144)], (.18, .50, .82)),
    c("borracha_c", [(44, 40, 72), (74, 70, 112), (112, 108, 156), (164, 160, 204)]),
    c("neon_m", [(236, 44, 128), (255, 86, 164), (255, 190, 226)], (.30, 1.3), line=(110, 20, 76), voto=2.6, glow=True),
    c("neon_c", [(28, 176, 220), (78, 226, 246), (206, 252, 255)], (.30, 1.3), line=(18, 74, 110), voto=2.6, glow=True),
    c("cabelo_s", [(24, 16, 30), (46, 30, 44), (78, 50, 60), (126, 86, 84)], (.16, .46, .80)),
    c("verde", [(18, 48, 58), (32, 82, 88), (60, 126, 122), (118, 178, 162)]),
    c("coral", [(112, 34, 46), (172, 62, 58), (222, 104, 80), (252, 164, 122)]),
]
def visual(nome): return [dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "tilde_" + n)] = idx[n]
    return cat
def prep(arm, S): pass

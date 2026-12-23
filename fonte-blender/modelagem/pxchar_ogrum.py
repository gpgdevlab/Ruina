"""Rampas de pixel do OGRUM (basalto rachado com magma, couro queimado, ferro de bigorna). VISUAIS guarda as roupas extras: cada uma troca só as rampas, sem renderizar de novo.
ogrum_pedra é o corpo antigo: basalto, magma por emissão e cinza nas faces de cima."""
import numpy as np
def c(nome, pal, thr=(.18, .48, .80), line=None, **k):
    d = dict(nome=nome, pal=[tuple(p) for p in pal], thr=list(thr), kd=.78, ka=.22, ks=0., sp=1, crev=0., line=line or tuple(int(v * .38) for v in pal[0])); d.update(k); return d
MET = dict(kd=.72, ka=.24, ks=.5, sp=22)
CATS = [
    c("basalto", [(14, 13, 20), (28, 27, 38), (48, 46, 62), (76, 72, 92), (116, 110, 132)], (.20, .46, .72, .95), line=(5, 4, 9), ks=.12, sp=14, crev=.7),
    c("cinza", [(70, 66, 70), (104, 98, 98), (142, 136, 130), (180, 174, 164)], (.25, .55, .85), line=(28, 26, 30), crev=.4),
    c("couro", [(44, 22, 12), (78, 42, 20), (118, 68, 32), (158, 102, 52), (196, 140, 80)], (.16, .42, .70, .93), line=(22, 9, 4), ks=.05, sp=8, crev=.6),
    c("couro_e", [(24, 12, 10), (44, 24, 16), (70, 40, 26), (100, 62, 40)], (.18, .50, .84), line=(12, 5, 4), crev=.4),
    c("couro_c", [(92, 54, 26), (142, 90, 46), (188, 132, 76), (226, 178, 116)], (.16, .46, .78)),
    c("ferro", [(20, 22, 28), (44, 48, 56), (78, 84, 96), (126, 132, 144), (192, 196, 206)], (.18, .42, .68, .90), line=(7, 8, 12), voto=1.4, crev=.3, **MET),
    c("latao", [(66, 36, 14), (122, 76, 28), (184, 126, 48), (238, 190, 96)], (.16, .44, .74), voto=1.5, **MET),
    c("magma", [(150, 36, 8), (226, 92, 14), (255, 170, 40), (255, 236, 150)], (.45, 1.2, 2.3), line=(64, 12, 2), glow=True, voto=2.6),
    c("escuro", [(6, 5, 10), (13, 11, 20)], (.9,), voto=1.6),
]
VISUAIS = {
    "forja_apagada": dict(basalto=[(22, 25, 37), (38, 42, 54), (58, 66, 82), (90, 104, 122), (134, 150, 168)], cinza=[(110, 125, 143), (150, 164, 182), (195, 207, 225), (245, 249, 252)], couro=[(12, 15, 21), (29, 35, 47), (47, 59, 68), (62, 78, 92), (90, 108, 122)], couro_e=[(8, 10, 16), (18, 21, 32), (30, 34, 51), (46, 52, 74)],
        couro_c=[(42, 49, 67), (62, 73, 97), (96, 110, 136), (140, 154, 178)], ferro=[(30, 34, 53), (55, 63, 82), (90, 104, 122), (146, 160, 180), (222, 232, 244)], latao=[(30, 40, 70), (62, 78, 112), (112, 134, 170), (190, 208, 232)], magma=[(20, 44, 124), (36, 70, 170), (100, 160, 255), (208, 232, 255)]),
    "futurista": dict(basalto=[(10, 10, 22), (20, 22, 36), (35, 38, 56), (58, 64, 88), (93, 102, 128)], cinza=[(93, 102, 128), (130, 140, 164), (166, 176, 198), (222, 228, 240)], couro=[(43, 47, 69), (68, 75, 99), (110, 120, 146), (166, 176, 198), (222, 228, 240)], couro_e=[(15, 15, 29), (28, 30, 49), (43, 47, 69), (68, 75, 99)],
        couro_c=[(110, 40, 18), (169, 60, 26), (232, 118, 44), (255, 186, 98)], ferro=[(26, 30, 48), (48, 56, 80), (93, 102, 128), (166, 176, 198), (237, 242, 252)], latao=[(77, 30, 26), (169, 60, 26), (242, 140, 50), (255, 232, 170)], magma=[(169, 60, 26), (255, 150, 40), (255, 208, 110), (255, 246, 214)]),
    # a esfera do palco "O Orbe Remendado": marmore branco de sombra anil, rachado e emendado com ouro
    "marmore": dict(basalto=[(78, 86, 124), (136, 143, 179), (188, 192, 218), (238, 237, 251), (255, 255, 255)], cinza=[(188, 192, 218), (222, 224, 240), (244, 244, 253), (255, 255, 255)], couro=[(24, 28, 52), (38, 44, 76), (53, 61, 98), (78, 86, 124), (107, 115, 153)], couro_e=[(16, 19, 38), (28, 33, 60), (44, 51, 84), (66, 74, 110)],
        couro_c=[(106, 72, 18), (172, 136, 51), (216, 173, 69), (254, 243, 128)], ferro=[(65, 42, 9), (106, 72, 18), (172, 136, 51), (216, 173, 69), (255, 243, 150)], latao=[(136, 143, 179), (188, 192, 218), (238, 237, 251), (255, 255, 255)], magma=[(137, 102, 32), (216, 173, 69), (247, 212, 94), (255, 255, 177)]),
}
def visual(nome):
    """a mesma lista de materiais com as rampas da roupa"""
    m = VISUAIS.get(nome, {}); return [dict(k, pal=m[k["nome"]], line=tuple(int(v * .38) for v in m[k["nome"]][0])) if k["nome"] in m else dict(k) for k in CATS]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16); nm = matname.astype(str); L = alb @ np.array([.2126, .7152, .0722]); E = emi @ np.array([.2126, .7152, .0722]); mx, mn = alb.max(-1), alb.min(-1)
    for n in sorted(idx, key=len): cat[np.char.endswith(nm, "_" + n)] = idx[n]
    ped = nm == "ogrum_pedra"; cat[ped] = idx["basalto"]; cat[ped & (L > .085) & ((mx - mn) / np.maximum(mx, 1e-4) < .35)] = idx["cinza"]; cat[ped & (E > .07)] = idx["magma"]
    return cat
def prep(arm, S): pass

"""Grava modelagem/pxchar_<id>.py (rampas de pixel) dos lutadores novos. Categoria = nome do material depois de <id>_."""
import os, colorsys
D = r"C:\home\claude\v4\novos\modelagem"
def fosco(nome, *pal, **k):
    n = len(pal); t = {3: [.28, .66], 4: [.18, .48, .80], 5: [.14, .40, .68, .92]}[n]
    c = dict(nome=nome, pal=list(pal), thr=t, kd=.78, ka=.22, ks=0.0, sp=1, crev=0.0, line=tuple(int(x * .38) for x in pal[0])); c.update(k); return c
def metal(nome, *pal, **k): return fosco(nome, *pal, ks=.5, sp=24, kd=.75, ka=.25, voto=1.4, **k)
def luz(nome, *pal): return dict(nome=nome, pal=list(pal), glow=True, thr=[.05, .12], line=tuple(int(x * .28) for x in pal[0]), voto=6.0)
PELE = fosco("pele", (92, 48, 44), (150, 88, 70), (204, 138, 106), (240, 188, 148))
PRETO = fosco("preto", (16, 14, 24), (30, 27, 42), (54, 50, 70), (92, 88, 112))
ACO = metal("aco", (36, 40, 52), (66, 74, 90), (110, 122, 138), (168, 180, 190), (230, 238, 240))
OURO = metal("ouro", (96, 48, 16), (162, 94, 26), (216, 152, 44), (246, 204, 92), (255, 242, 178))
LISTA = {
 "varko": [PELE, PRETO, ACO,
    fosco("malha", (18, 18, 26), (32, 32, 44), (54, 54, 70), (84, 84, 102)), fosco("calca", (40, 42, 56), (66, 70, 86), (100, 104, 120), (146, 150, 162)),
    fosco("lona", (34, 40, 24), (58, 66, 34), (90, 100, 48), (132, 142, 70), (180, 186, 108)), metal("ferrugem", (66, 24, 14), (116, 46, 20), (170, 78, 32), (218, 122, 56)),
    fosco("borracha", (14, 14, 20), (28, 28, 38), (48, 50, 62), (80, 84, 98)), fosco("pano", (70, 12, 22), (124, 22, 28), (182, 40, 36), (226, 82, 58)),
    fosco("cinza", (70, 68, 82), (108, 106, 122), (154, 152, 166), (206, 204, 214)), fosco("branco", (112, 116, 146), (166, 172, 196), (216, 220, 232), (250, 250, 252), thr=[.05, .22, .50]),
    fosco("osso", (112, 92, 70), (168, 146, 110), (216, 198, 156), (246, 236, 204), voto=1.5), luz("brasa", (224, 40, 16), (255, 96, 30), (255, 200, 110))],
 "tisne": [fosco("mancha", (12, 8, 24), (22, 16, 42), (40, 30, 72), (72, 56, 118), line=(255, 178, 44)), fosco("bruma", (30, 20, 56), (56, 38, 98), (92, 66, 146), (138, 106, 190), line=(255, 178, 44)),
    luz("sol", (236, 124, 14), (255, 190, 46), (255, 244, 176))],
 "roma": [fosco("pele", (62, 30, 30), (106, 56, 44), (156, 92, 64), (204, 138, 96)), fosco("malha", (20, 18, 30), (36, 32, 50), (58, 52, 76), (88, 82, 108)),
    metal("bronze", (74, 34, 20), (128, 66, 30), (182, 108, 48), (226, 164, 84), (254, 224, 156)), metal("ferro", (28, 32, 48), (50, 58, 80), (84, 96, 122), (132, 146, 170), (198, 210, 224)),
    fosco("crista", (88, 8, 28), (152, 18, 32), (214, 40, 40), (250, 98, 70)), luz("nucleo", (14, 150, 150), (50, 226, 206), (206, 255, 244)),
    fosco("cabelo", (20, 12, 18), (38, 24, 30), (62, 42, 46), (94, 68, 66)), fosco("couro", (56, 16, 24), (96, 28, 32), (140, 48, 42), (184, 80, 58))],
 "limiar": [OURO, metal("obsidiana", (10, 12, 28), (22, 26, 52), (40, 50, 88), (76, 96, 144), (150, 186, 224)), luz("salto", (236, 150, 34), (255, 214, 92), (255, 250, 214))],
}
LISTA["varko_lobo"] = LISTA["varko"]; LISTA["sucatao"] = LISTA["varko"]
for cid, cats in LISTA.items():
    open(os.path.join(D, "pxchar_%s.py" % cid), "w", encoding="utf-8").write('''"""Rampas de pixel de %s (gerado por cores.py)."""
import numpy as np
CATS = [
%s
]
def classify(matname, alb, emi, cats, idx):
    cat = np.full(alb.shape[:2], -1, np.int16)
    for n in idx: cat[np.char.endswith(matname.astype(str), "_" + n)] = idx[n]
    return cat
def prep(arm, S): pass
''' % (cid, ",\n".join("    " + repr(c) for c in cats)))
print("cores ok")

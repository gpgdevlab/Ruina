"""(19/12) Palco "A CIDADELA DA CHAMA VERDE" da Ruína Arcana: um pequeno reino-fortaleza gótico nas montanhas, de
pedra escura e ferro, numa noite de neve e tempestade. Ao fundo, o castelo no alto do penhasco com a chama verde
acesa no topo da torre; no meio, a aldeia de telhados íngremes; na frente, o pátio de lajes com o parapeito, os
braseiros de fogo verde, os estandartes com o brasão do reino (uma torre sobre uma chama, inventado) e dois
sentinelas de ferro parados. Tudo desenhado em código (original), no mesmo formato dos outros palcos
(ver scripts/cenario_pixel.gd e gerar_feixe.py).
uso: python gerar_cidadela.py <pasta assets/cenarios>"""
import sys, os, json
import numpy as np
from PIL import Image

DEST = sys.argv[1]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def hexs(s): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)
def bayer(h, w): return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def dith(v, ramp, forca=0.8):
    h, w = v.shape; b = bayer(h, w); n = len(ramp) - 1
    i = np.clip(np.floor(np.clip(v, 0, 1) * n + 0.5 + (b - 0.5) * forca), 0, n).astype(int)
    return ramp[i]


def ruido(x, y, seed, px=0):
    r = np.random.RandomState(seed).rand(257, max(257, px + 1))
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    g = lambda a, b: r[b % 257, (a % px if px else a % 257)]
    return (g(xi, yi) * (1 - fx) + g(xi + 1, yi) * fx) * (1 - fy) + (g(xi, yi + 1) * (1 - fx) + g(xi + 1, yi + 1) * fx) * fy


def fbm(x, y, seed, n=4, px=0):
    s = a = 0; k = 0.5
    for o in range(n):
        s = s + k * ruido(x * 2 ** o, y * 2 ** o, seed + o, px * 2 ** o if px else 0); a += k; k *= 0.5
    return s / a


def malha(w, h): return np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
def vazio(w, h): return np.zeros((h, w, 4), np.uint8)


def pinta(im, masc, cor):
    im[masc, :3] = cor[masc] if getattr(cor, "ndim", 1) == 3 else cor
    im[masc, 3] = 255


def linha(campo, larg):
    gy, gx = np.gradient(campo); return np.abs(campo) / (np.hypot(gx, gy) + 1e-6) < larg


def borda(m, dx, dy):   # pixels da máscara cujo vizinho (dx, dy) está fora
    return m & ~np.roll(np.roll(m, -dy, 0), -dx, 1)


class Palco:
    def __init__(s, id_, nome, ordem, fundo, luz):
        s.d = f"{DEST}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        json.dump({"nome": nome, "ordem": ordem}, open(s.d + "info.json", "w", encoding="utf-8"), ensure_ascii=False)
        s.l = {"cam0": [0, -101], "fundo_rgb": fundo, "luz": luz, "camadas": [], "animados": [], "ruinas_f": 0.5,
               "brilhos": [], "vagalumes": [], "pulsos": []}

    def tex(s, nome, im): Image.fromarray(im).save(s.d + nome, optimize=True)

    def camada(s, nome, im, x, y, f, fy, z, vel=None, ext=0):
        if ext:   # continua a camada pra baixo (nos pulos as camadas se separam: nenhuma borda pode aparecer)
            fim = im[-8:][im[-8:, :, 3] > 0][:, :3]
            cores, cont = np.unique(fim, axis=0, return_counts=True)
            ramp = cores[np.argsort(-cont)[:4]]; ramp = ramp[np.argsort(ramp.sum(1))]
            w = im.shape[1]; xx, yy = malha(w, ext)
            nz = fbm(xx / 40, yy / 14, 991, 4, w // 40) * 0.8 + fbm(xx / 9, yy / 5, 993, 2, w // 9) * 0.4
            add = np.dstack([dith(nz - 0.1, ramp), np.full((ext, w), 255, np.uint8)])
            im = np.concatenate([im, add], 0)
        s.tex(nome + ".png", im)
        c = dict(nome=nome, tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z)
        if vel is not None: c["vel"] = vel
        s.l["camadas"].append(c)

    def anim(s, nome, quadros, fps, lugares, f, fy, z):
        """lugares: lista de (x, y, fase) — o mesmo PNG em vários pontos"""
        s.tex(nome + ".png", np.concatenate(quadros, 1))
        for (x, y, fase) in lugares:
            s.l["animados"].append(dict(tex=nome + ".png", quadros=len(quadros), fps=fps, pos=[x, y], f=f, fy=fy, z=z, fase=fase))

    def pulso(s, nome, im, lugares, f, fy, z, a0, a1, periodo):
        s.tex(nome + ".png", im)
        for (x, y) in lugares:
            s.l["pulsos"].append(dict(tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z, a0=a0, a1=a1, periodo=periodo))

    def chao(s, quadros):
        s.tex("chao.png", np.concatenate(quadros, 0))
        s.l["chao"] = dict(tex="chao.png", x0=-760, y0=-76, h=116, quadros=4, E=152.0, D=700.0, z=-40)

    def fim(s): json.dump(s.l, open(s.d + "layout.json", "w"), indent=1); print("OK", s.d)


def plano():
    c, r = malha(1520, 116); y = -76 + r; f = (y + 152) / 152
    return (c - 760) / f, (1 / f - 1) * 700, f, y


# ---------------------------------------------------------------- paletas (todas originais)
CEU = hexs("030606 050a0a 080e0e 0b1413 0f1a18 13211e 182824 1e302b 253a33 2d443c 374f46 425c51 50695d 61796b 768b7c 90a493")
LUA = hexs("bcd4c4 d8eadc f0faf2")
FOGO = hexs("0a2412 103c1c 175a26 208032 32a83e 52cc4e 8cee70 c8ffa8 f2fff0")
PEDRA = hexs("06080a 0b0f10 111717 171f1e 1e2826 26312e 2f3b37 394641 44524b 516056 616f63 758270")
FERRO = hexs("07080b 0e1117 161a22 1f252f 29313c 35404c 46525f 5c6977 7a8792")
NEVE = hexs("7e928f 9cb0ac bccdc8 d8e6e1 eff8f4")
QUENTE = hexs("3a200e 6c3a14 aa6420 e29e3c ffd47c")
MUSGO = hexs("0d1e10 15301a 1e4622 2a5e2c 3a7834")
PANO = hexs("061a10 0b2617 113520 17462a 1f5a36 297044 368a52")
OURO = hexs("3c2c0e 6a4e18 a07a2a d6ae4e f4dc8a")
LUZ = [206, 232, 214]
VERDE_CLARAO = hexs("06200e 0c3818 145424 1e7432")


def cilindro(x0, x1, xx):
    """coordenada -1..1 numa torre redonda e o sombreamento (lua pela esquerda)"""
    u = (xx - (x0 + x1) / 2) / ((x1 - x0) / 2)
    return u, np.clip(0.62 - 0.55 * u - 0.25 * u * u, 0, 1)


def janela_gotica(xx, yy, cx, topo, larg, alt):
    """janela de arco ogival: retângulo com o alto em ponta"""
    dx = np.abs(xx - cx); base = topo + alt
    corpo = (dx < larg / 2) & (yy > topo + larg * 0.6) & (yy < base)
    arco = (yy >= topo) & (yy <= topo + larg * 0.6 + 0.5) & (dx < (larg / 2) * np.sqrt(np.clip((yy - topo) / (larg * 0.6), 0, 1)))
    return corpo | arco


P = Palco("cidadela", "A CIDADELA DA CHAMA VERDE", 10, [8, 14, 13], LUZ)

# ================================================================ 1. céu de tempestade com lua
W, H = 520, 400; x, y = malha(W, H)
LX, LY, LR = 118, 150, 15                                                          # lua (textura)
dl = np.hypot(x - LX, y - LY)
v = 0.10 + np.clip((y - 60) / 280, 0, 1) ** 1.3 * 0.30 + 0.30 * np.exp(-dl / 70) + 0.10 * np.exp(-np.abs(x - 260) / 90) * np.clip((y - 200) / 120, 0, 1)
c = fbm(x / 80, y / 26, 211, 5) * 0.9 + fbm(x / 24, y / 10, 213, 3) * 0.25 + (y - 210) / 600
m = c > 0.62 - np.clip((y - 250) / 200, 0, 0.12)
nub = fbm(x / 12, y / 7, 215, 3)
luz_lua = np.exp(-dl / 110)
vn = 0.08 + (nub - 0.5) * 0.18 + np.clip(y - 200, 0, 150) / 1400
topo_n = borda(m, 0, -2) | borda(m, -2, -1)                                        # borda que olha pra lua
vn = np.where(topo_n, vn + 0.18 + luz_lua * 0.55, vn)
vn = np.where(m & ~np.roll(m, -4, 0) & ~topo_n, vn + 0.10 + luz_lua * 0.18, vn)   # barriga acesa por baixo (verde)
v = np.where(m, vn, v)
im = dith(v, CEU, 0.7); im = np.dstack([im, np.full((H, W), 255, np.uint8)])
# barriga das nuvens perto do castelo pega o verde da chama
verde = m & ~np.roll(m, -3, 0) & (np.abs(x - 262) < 150) & (y > 150)
k = np.exp(-np.abs(x - 262) / 70) * np.clip((y - 150) / 120, 0, 1)
pinta(im, verde & (k > bayer(H, W) * 0.5 + 0.12), dith(k * 1.1, VERDE_CLARAO))
# lua: disco com manchas, halo pontilhado e uma nuvem fina cortando
lm = dl < LR
mancha = fbm(x / 6, y / 6, 221, 3)
pinta(im, lm, dith(0.62 + (mancha - 0.5) * 0.9 - (x - LX) / (LR * 4), LUA))
halo = (dl > LR) & (dl < LR + 9) & (np.exp(-(dl - LR) / 4) > bayer(H, W) * 0.9 + 0.1) & ~m
pinta(im, halo, CEU[11])
fio = (np.abs(y - LY - 2 - np.sin(x / 9) * 1.5) < 1.2 + fbm(x / 8, y * 0, 223) * 1.4) & (np.abs(x - LX) < 34)
pinta(im, fio, CEU[9]); pinta(im, fio & lm, CEU[12])
rs = np.random.RandomState(5)
for i in range(130):
    ex, ey = rs.randint(2, W - 2), int(rs.rand() ** 1.4 * 190) + 2
    if m[ey, ex] or dl[ey, ex] < LR + 10: continue
    im[ey, ex, :3] = hexs("50665c 8aa494 d4ecdc")[rs.randint(0, 3)]
P.camada("ceu", im, -260, -330, 0.03, 0.25, -100)

# ---- relâmpagos ao longe (aparecem 2-3 quadros a cada volta)
def raio(w, h, sd, n):
    rs = np.random.RandomState(sd); Q = []
    caminho = []; px_ = w / 2 + rs.uniform(-10, 10); py_ = 0.0
    while py_ < h - 2:
        caminho.append((px_, py_)); px_ += rs.uniform(-5, 5); py_ += rs.uniform(2, 5)
    galhos = []
    for _ in range(4):
        i = rs.randint(3, len(caminho) - 3); gx, gy = caminho[i]; d = rs.choice([-1, 1]); g = []
        for k in range(rs.randint(5, 12)):
            g.append((gx, gy)); gx += d * rs.uniform(1, 4); gy += rs.uniform(1, 4)
        galhos.append(g)
    for q in range(n):
        im = vazio(w, h)
        if q < 3:
            cores = [hexs("f2fff6 a8f4c0 4cc884"), hexs("c8f8d8 6cd496 2f8a58"), hexs("6cd496 2f8a58 1a4a32")][q]
            for (cam, nucleo) in [(caminho, True)] + [(g, False) for g in galhos]:
                for (a, b), (c_, d_) in zip(cam[:-1], cam[1:]):
                    for t in np.linspace(0, 1, 8):
                        xx_, yy_ = int(a + (c_ - a) * t), int(b + (d_ - b) * t)
                        if 0 <= xx_ < w and 0 <= yy_ < h:
                            if nucleo and q == 0:
                                for ox in (-1, 1):
                                    if 0 <= xx_ + ox < w: im[yy_, xx_ + ox] = [*cores[2], 255]
                            im[yy_, xx_] = [*cores[0 if nucleo else 1], 255]
        Q.append(im)
    return Q
P.anim("raio_a", raio(70, 150, 31, 34), 8, [(-200, -320, 0)], 0.035, 0.25, -99)
P.anim("raio_b", raio(60, 120, 37, 46), 8, [(150, -310, 19)], 0.035, 0.25, -99)

# ================================================================ 2. serra de picos nevados
W, H = 660, 120; x, y = malha(W, H); im = vazio(W, H)
X = np.arange(W) + 0.5
pico = np.zeros(W)
for cx_, alt, larg in [(40, 70, 70), (130, 96, 80), (210, 60, 60), (300, 84, 90), (390, 108, 70), (470, 70, 80), (560, 92, 70), (640, 66, 60)]:
    pico = np.maximum(pico, alt * np.clip(1 - np.abs(X - cx_) / larg, 0, 1) ** 1.6)
pico = pico + 16 * (1 - np.abs(2 * fbm(X / 11, X * 0, 301, 3) - 1)) + 6 * fbm(X / 4, X * 0, 302, 2) - 10
alt_px = H - pico
dentro = y > alt_px[None, :] + (fbm(x / 5, y * 0, 303) - 0.5) * 2
# facetas: inclinação da crista e ruído de arestas (a lua pela esquerda acende as faces que olham pra ela)
inc = np.gradient(pico)[None, :] * np.ones((H, 1))
ares = fbm(x / 18 + y / 30, y / 12, 305, 4)
face = (np.gradient(ares, axis=1) * 40 + inc * 0.6)
prof = np.clip((y - alt_px[None, :]) / 60, 0, 1)
v = 0.30 + np.clip(face, -1, 1) * 0.28 + (ares - 0.5) * 0.25 - prof * 0.12
neve_lin = alt_px[None, :] + 20 + 18 * fbm(x / 22, y * 0, 307, 3) + np.where(face > 0, 10, -4)
neve = dentro & (y < neve_lin) & ((fbm(x / 7, y / 5, 309, 3) > 0.40 - face * 0.4) | (y < alt_px[None, :] + 6))
pinta(im, dentro, dith(v, PEDRA[2:9]))
NEVE_L = hexs("33433f 4a5c56 62766e 7e928a 9aaea5")
pinta(im, neve, dith(0.30 + np.clip(face, -1, 1) * 0.45 + (ares - 0.5) * 0.3 - prof * 0.3, NEVE_L))
pinta(im, borda(dentro, 0, -1) & (inc < 0.6), NEVE_L[3])
# névoa subindo entre os picos (mais clara embaixo)
nev = np.clip((y - 70) / 50, 0, 1) * (0.6 + 0.4 * fbm(x / 40, y / 10, 311, 3))
pinta(im, dentro & (nev > bayer(H, W) * 0.9 + 0.15), dith(nev * 0.8, CEU[7:12]))
P.camada("serra", im, -330, -214, 0.07, 0.3, -96, ext=140)

# ---- névoa baixa rolando entre a serra e o castelo
def faixa_nevoa(w, h, cores, sd, dens):
    x, y = malha(w, h); im = vazio(w, h)
    n = fbm(x / 60, y / 16, sd, 5, w // 60); s = np.sin(np.pi * y / h)
    v = (n - 0.5) * 2.2 * s + s * 0.35 - (1 - dens)
    b = bayer(h, w)
    pinta(im, v > 0.10 + b * 0.55, cores[0]); pinta(im, v > 0.34 + b * 0.55, cores[1])
    if len(cores) > 2: pinta(im, v > 0.56 + b * 0.5, cores[2])
    return im
P.camada("nevoa_longe", faixa_nevoa(1024, 46, hexs("1e302b 2d443c 425c51"), 321, 0.8), 0, -150, 0.09, 0.35, -95, 4.0)

# ================================================================ 3. o castelo no penhasco
W, H = 380, 150; x, y = malha(W, H); im = vazio(W, H)
CX = 190                                                                          # eixo do castelo (textura)
pedra_c = PEDRA[1:10]
tij = (np.abs(((y) % 5) - 0) < 0.6) | ((np.abs((x + (np.floor(y / 5) % 2) * 4) % 8) < 0.6) & (fbm(x / 9, y / 9, 401) > 0.5))
grao = fbm(x / 7, y / 7, 403, 3)
# penhasco de rocha
pen_l = 150 - (y - 96) * 0.9 + (fbm(y / 10, y * 0, 405, 3) - 0.5) * 30
pen_r = 160 - (y - 96) * 1.1 + (fbm(y / 10, y * 0 + 4, 407, 3) - 0.5) * 30
penh = (y > 96) & (x > CX - pen_l) & (x < CX + pen_r)
fac = np.floor((fbm(x / 14, y / 20, 409, 3) * 3 + (x - CX) / 120) * 3) / 3
pinta(im, penh, dith(0.42 - fac * 0.22 + (grao - 0.5) * 0.3 - (y - 96) / 300, PEDRA[1:8]))
pinta(im, penh & ((fbm(x / 6, y / 4, 411, 3) > 0.62) | borda(penh, 0, -1)) & (x < CX + 40), dith(0.5 + grao * 0.5, NEVE[:3]))


def bloco(x0, x1, y0, y1, ilum=0.0):
    m = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    u = (x - x0) / (x1 - x0)
    v = 0.40 + (0.5 - u) * 0.18 + (grao - 0.5) * 0.18 - tij * 0.12 + ilum - (y - y0) / 500
    pinta(im, m, dith(v, pedra_c)); pinta(im, m & (x < x0 + 1.5), pedra_c[6]); pinta(im, m & (x > x1 - 1.5), pedra_c[0])
    return m


def ameias(x0, x1, ytopo, alt=3, passo=6, dente=3):
    m = (x > x0) & (x < x1) & (y > ytopo - alt) & (y <= ytopo) & (((x - x0) % passo) < dente)
    pinta(im, m, dith(0.40 - (x - x0) / (x1 - x0) * 0.1 + grao * 0.1, pedra_c)); pinta(im, m & (y < ytopo - alt + 1.5), NEVE[1])
    return m


def torre(x0, x1, ytopo, ybase, telhado, ponta_extra=0):
    u, sh = cilindro(x0, x1, x)
    m = (np.abs(u) < 1) & (y > ytopo) & (y < ybase)
    v = 0.12 + sh * 0.58 + (grao - 0.5) * 0.14 - tij * 0.10
    pinta(im, m, dith(v, pedra_c))
    pinta(im, m & (u < -0.86), pedra_c[7])                                         # aro da lua
    # anel de mísulas embaixo do telhado
    anel = (np.abs(u) < 1.18) & (y > ytopo - 3) & (y <= ytopo)
    pinta(im, anel, dith(0.18 + sh * 0.4, pedra_c)); pinta(im, anel & (y > ytopo - 1) & ((x % 3) < 1), pedra_c[0])
    # telhado cônico de ardósia/ferro
    cx_ = (x0 + x1) / 2; r = (x1 - x0) / 2 * 1.22; ht = telhado
    yy = (y - (ytopo - 3 - ht)) / ht
    tm = (yy > 0) & (yy <= 1) & (np.abs(x - cx_) < r * yy)
    uu = (x - cx_) / np.maximum(r * yy, 0.5)
    vt = 0.10 + np.clip(0.55 - 0.6 * uu, 0, 1) * 0.5 + (np.sin(uu * 7) > 0.6) * 0.06
    pinta(im, tm, dith(vt, FERRO[0:7]))
    pinta(im, tm & (uu < -0.2) & (fbm(x / 3, y / 2, 413, 2) > 0.55), NEVE[2])     # neve no lado da lua
    pinta(im, tm & (uu < -0.8), NEVE[3])
    hp = ht * 0.25 + ponta_extra                                                    # agulha + flâmula
    pt = (np.abs(x - cx_) < 0.7) & (y > ytopo - 3 - ht - hp) & (y <= ytopo - 3 - ht)
    pinta(im, pt, FERRO[6])
    yb = ytopo - 3 - ht - hp
    fl = (x > cx_ + 0.5) & (x < cx_ + 7) & (y > yb) & (y < yb + 3 - (x - cx_) * 0.2)
    pinta(im, fl, PANO[4]); pinta(im, fl & (y < yb + 1.3), PANO[6])
    return m, u


def janelas(m, u, linhas, larg=2.4, alt=6, quentes=(), passo=7):
    """janelas ogivais acesas (verde, algumas quentes) no corpo m"""
    rs = np.random.RandomState(int(m.sum()) % 9973)
    ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]
    if len(xs) == 0: return
    for k, yt in enumerate(linhas):
        for cx_ in np.arange(xs.min() + 4, xs.max() - 3, passo):
            if rs.rand() < 0.25: continue
            jm = janela_gotica(x, y, cx_ + 0.5, yt, larg, alt) & m
            q = (k * 7 + int(cx_)) % 11 in quentes
            pal = QUENTE if q else FOGO
            pinta(im, jm, pal[3 if rs.rand() < 0.5 else 4] if not q else pal[3])
            pinta(im, jm & (y > yt + alt - 2), pal[5] if not q else pal[4])
            pinta(im, borda(jm, 0, -1) & ~jm, pedra_c[0])


# muralha baixa em volta (atrás das torres)
mur = bloco(CX - 140, CX + 142, 84, 104, -0.02)
ameias(CX - 140, CX + 142, 84)
janelas(mur, None, [90], 2, 5, quentes=(3, 7), passo=11)
for bx in range(CX - 132, CX + 140, 22):                                          # contrafortes da muralha
    bm = (x > bx) & (x < bx + 5) & (y > 88) & (y < 104)
    pinta(im, bm, dith(0.30 + (bx + 2.5 - x) * 0.05 + grao * 0.1, pedra_c))
# torres secundárias nas pontas
for (a, b, t, base_, ht) in [(CX - 136, CX - 118, 62, 88, 18), (CX + 120, CX + 138, 58, 88, 20)]:
    tm, tu = torre(a, b, t, base_, ht)
    janelas(tm, tu, [t + 6, t + 16], 2, 5, quentes=(2,), passo=6)
# corpo de salões dos dois lados do torreão
for (a, b, t) in [(CX - 96, CX - 40, 66), (CX + 38, CX + 96, 62)]:
    bm = bloco(a, b, t, 92, 0.04 if a < CX else -0.03)
    meio = (a + b) / 2; ht = 24                                                  # telhado em duas águas, bem íngreme
    tm = (y > t - ht + np.abs(x - meio) * ht / ((b - a) / 2)) & (y <= t) & (x > a - 1) & (x < b + 1)
    vt = np.where(x < meio, 0.62, 0.24) + (np.sin(y * 1.6) > 0.7) * 0.06 + (grao - 0.5) * 0.1
    pinta(im, tm, dith(vt, FERRO[1:8]))
    pinta(im, tm & (x < meio) & (fbm(x / 3, y / 2, 415, 2) > 0.62), NEVE[2])
    pinta(im, borda(tm, 0, -1) & (x < meio), NEVE[3])
    for lx in np.arange(a + 8, b - 6, 12):                                       # lucarnas no telhado
        lm = janela_gotica(x, y, lx, t - 11, 3, 5) & tm
        pinta(im, lm, FOGO[4]); pinta(im, borda(lm, 0, -1) & tm, FERRO[1])
    janelas(bm, None, [t + 6, t + 16], 2.6, 7, quentes=(1, 6), passo=8)
for s in (-1, 1):                                                                 # arcobotantes ligando ao torreão
    for k in range(2):
        ab = (np.abs(y - (60 + k * 7) - ((x - CX) * s - 26 - k * 14) ** 2 / 60) < 1.6) & ((x - CX) * s > 26) & ((x - CX) * s < 44 + k * 14)
        pinta(im, ab, pedra_c[3 if s > 0 else 6])
# torres altas e finas ladeando o torreão
tA, uA = torre(CX - 52, CX - 34, 50, 92, 30, 4)
tB, uB = torre(CX + 36, CX + 52, 44, 92, 32, 6)
janelas(tA, uA, [58, 70, 81], 2, 6, quentes=(4,), passo=6)
janelas(tB, uB, [52, 64, 76], 2, 6, quentes=(), passo=6)
# torreão central (quadrado, imponente) com telhado em pirâmide e a coroa de ferro da chama verde
tk = bloco(CX - 24, CX + 24, 62, 94, 0.04)
pinta(im, tk & (np.abs(y - 78) < 1), pedra_c[1]); pinta(im, tk & (np.abs(y - 77) < 0.6), pedra_c[6])
janelas(tk, None, [81], 3.2, 8, quentes=(5,), passo=9)
rr = np.hypot(x - CX, y - 69); aa = np.arctan2(y - 69, x - CX)                    # rosácea de vitral verde
ros = rr < 6
pinta(im, ros, FOGO[2]); pinta(im, ros & ((np.abs(np.sin(aa * 4)) > 0.6) | (rr < 1.8)), FOGO[6])
pinta(im, ros & (np.abs(rr - 4) < 0.6), FOGO[4]); pinta(im, (np.abs(rr - 6.5) < 0.8), pedra_c[1])
ameias(CX - 26, CX + 27, 62, 4, 6, 3)
for gx in (CX - 27, CX + 23):                                                     # guaritas de canto
    torre(gx - 3, gx + 7, 52, 64, 9)
ht = 18
tm = (y > 60 - ht + np.abs(x - CX) * ht / 19) & (y <= 60) & (np.abs(x - CX) < 19)
vt = np.where(x < CX, 0.66, 0.22) + (np.abs((x - CX) % 5) < 0.8) * 0.06
pinta(im, tm, dith(vt, FERRO[1:8])); pinta(im, tm & (x < CX) & (fbm(x / 3, y / 2, 417, 2) > 0.6), NEVE[2])
coroa = (np.abs(x - CX) < 5) & (y > 32) & (y < 43)
pinta(im, coroa & ((np.abs(x - CX) > 3.5) | (np.abs(y - 33) < 1) | (np.abs(y - 42) < 1)), FERRO[5])
pinta(im, (np.abs(x - CX) < 0.7) & (y > 20) & (y < 33), FERRO[6])
# ponte de pedra saindo da muralha para a direita (sobre o vazio, com arcos)
pt = (x > CX + 142) & (x < CX + 186) & (y > 96) & (y < 101)
arc = (x > CX + 142) & (x < CX + 186) & (y >= 101) & (y < 116) & (np.abs(((x - CX - 142) % 14) - 7) ** 2 / 49 + ((y - 116) / 14) ** 2 > 1)
pinta(im, pt | arc, dith(0.32 + grao * 0.2, pedra_c)); pinta(im, borda(pt, 0, -1), NEVE[2])
# neblina na base do castelo
nb = np.clip((y - 96) / 34, 0, 1) * (0.55 + 0.45 * fbm(x / 30, y / 8, 419, 3))
pinta(im, (im[..., 3] > 0) & (nb > bayer(H, W) * 0.8 + 0.2), dith(nb, CEU[6:11]))
alvo = CEU[5].astype(float); op = im[..., 3] > 0                                   # perspectiva aérea leve
im[op, :3] = (im[op, :3] * 0.86 + alvo * 0.14).astype(np.uint8)
CY0 = -226                                                                         # y do topo da textura no mundo
P.camada("castelo", im, -CX, CY0, 0.16, 0.4, -92, ext=60)

# farol: a chama verde dentro da coroa de ferro no topo do torreão
Q = []; w, h = 16, 18; x, y = malha(w, h)
for q in range(8):
    im = vazio(w, h); c_ = np.abs(x - 8)
    alt_f = 12 + 2.5 * np.sin(q * 2 * np.pi / 8 + x * 0.9) - c_ * c_ * 0.35
    hh = 16 - y; mf = (hh > 0) & (hh < alt_f) & (c_ < 4.5)
    pinta(im, mf, dith(1 - hh / np.maximum(alt_f, 1) + 0.15 * np.sin(y * 0.8 + q * 2 * np.pi / 8), FOGO[3:9]))
    Q.append(im)
P.anim("farol", Q, 10, [(-8, CY0 + 26, 0)], 0.16, 0.4, -91)
W, H = 120, 100; x, y = malha(W, H)                                               # clarão em volta do farol
g = np.exp(-np.hypot(x - 60, (y - 40) * 1.1) / 22) * 1.1
im = vazio(W, H); pinta(im, g > bayer(H, W) * 0.9 + 0.06, dith(g, VERDE_CLARAO))
P.pulso("clarao_farol", im, [(-60, CY0 + 36 - 40)], 0.16, 0.4, -91, 0.45, 1.0, 2.4)

# ================================================================ 4. névoa e aldeia na encosta
P.camada("nevoa_meio", faixa_nevoa(1024, 36, hexs("2a3f38 3c5449 567064"), 331, 0.7), 0, -124, 0.2, 0.5, -90, 7.0)

W, H = 740, 84; x, y = malha(W, H); im = vazio(W, H)
CXa = 370
encosta = 30 + 22 * np.exp(-((x - CXa) / 220) ** 2) + 6 * fbm(x / 40, x * 0, 501, 3)    # chão sobe pro meio (rumo ao castelo)
chao_m = y > H - encosta
pinta(im, chao_m, dith(0.20 + (fbm(x / 20, y / 8, 503, 3) - 0.5) * 0.3, PEDRA[1:6]))
pinta(im, chao_m & (fbm(x / 3, y / 2, 505, 3) > 0.70), NEVE[0])
rs = np.random.RandomState(51)
casas = []
for fila, (dens, esc, yb) in enumerate([(30, 0.9, 0), (24, 1.1, 12)]):   # de trás pra frente
    cx_ = rs.uniform(0, dens)
    while cx_ < W:
        casas.append((fila, cx_, rs.uniform(12, 24) * esc, rs.uniform(9, 18) * esc, yb, rs.rand()))
        cx_ += rs.uniform(dens * 0.6, dens * 1.2)
lux = []   # pontos de luz das janelas (para os brilhos)
for (fila, cx_, lw, lh, yb, sorte) in casas:
    base_y = H - encosta[0, int(min(cx_, W - 1))] + yb + 6
    x0, x1 = cx_ - lw / 2, cx_ + lw / 2; yt = base_y - lh
    parede = (x > x0) & (x < x1) & (y > yt) & (y < base_y)
    tom = 0.44 + fila * 0.06 + (sorte - 0.5) * 0.14
    pinta(im, parede, dith(tom + np.where(x < cx_, 0.06, -0.08) + (fbm(x / 4, y / 4, 509) - 0.5) * 0.1, PEDRA[2:11]))
    if sorte > 0.45:                                                              # enxaimel escuro em parte das casas
        vig = parede & ((np.abs(y - yt - lh * 0.45) < 0.6) | (np.abs(((x - x0) % 6) - 0) < 0.6))
        pinta(im, vig, PEDRA[1])
    ht = lw * (0.55 + sorte * 0.3)
    tel = (y > yt - ht + np.abs(x - cx_) * ht / (lw / 2 + 2)) & (y <= yt + 1) & (x > x0 - 2) & (x < x1 + 2)
    pinta(im, tel, dith(np.where(x < cx_, 0.55, 0.12) + fila * 0.06 + (np.abs(((y - yt) % 3)) < 0.7) * -0.08, FERRO[0:7]))
    pinta(im, tel & (x < cx_ - 1) & (fbm(x / 3, y / 2, 511, 2) > 0.72), NEVE[0 + fila])
    pinta(im, borda(tel, 0, -1) & (y < yt - ht * 0.6), NEVE[1 + fila])
    pinta(im, borda(tel, 0, 1) & ~parede, FERRO[0])
    if sorte > 0.3:                                                               # chaminé
        chx = cx_ + lw * 0.22
        ch = (np.abs(x - chx) < 1.6) & (y > yt - ht * 0.75) & (y < yt - ht * 0.3) & ~tel
        pinta(im, ch | ((np.abs(x - chx) < 1.6) & tel & (y < yt - ht * 0.3) & (y > yt - ht * 0.75)), PEDRA[4])
    for k in range(int(lw // 6)):
        jx = x0 + 3.5 + k * 6 + (sorte * 2); jy = yt + lh * 0.3
        jm = (np.abs(x - jx) < 1.2) & (y > jy) & (y < jy + 3.6) & parede
        if not jm.any() or rs.rand() < 0.3: continue
        pal = FOGO if rs.rand() < 0.45 else QUENTE
        pinta(im, jm, pal[4 if pal is QUENTE else 5]); pinta(im, jm & (y > jy + 2), pal[3 if pal is QUENTE else 4])
        lux.append((jx, jy))
# muralha da aldeia na frente, com torreões redondos e ameias
mw = (y > H - 20) & (y < H - 8)
pinta(im, mw, dith(0.26 + (fbm(x / 5, y / 5, 513) - 0.5) * 0.2 - ((y % 4) < 0.6) * 0.08, PEDRA[1:8]))
pinta(im, (y > H - 23) & (y <= H - 20) & ((x % 6) < 3), PEDRA[5]); pinta(im, (y > H - 23) & (y <= H - 22) & ((x % 6) < 3), NEVE[1])
for tx_ in range(30, W, 120):
    u, sh = cilindro(tx_ - 7, tx_ + 7, x); tm = (np.abs(u) < 1) & (y > H - 34) & (y < H - 8)
    pinta(im, tm, dith(0.12 + sh * 0.4, PEDRA[1:9]))
    tt = (y > H - 46 + np.abs(x - tx_) * 1.4) & (y <= H - 34) & (np.abs(x - tx_) < 9)
    pinta(im, tt, dith(np.where(x < tx_, 0.6, 0.2), FERRO[1:7])); pinta(im, tt & (x < tx_), NEVE[2])
    jm = janela_gotica(x, y, tx_, H - 28, 2, 5); pinta(im, jm & tm, FOGO[5])
pinta(im, y >= H - 8, PEDRA[2])
P.camada("aldeia", im, -CXa, -156, 0.3, 0.6, -88, ext=120)

# luzinhas das janelas da aldeia respirando (pulso aditivo, verde e quente)
W, H = 740, 84; im = vazio(W, H); x, y = malha(W, H)
for (jx, jy) in lux:
    g = np.exp(-np.hypot(x - jx, (y - jy - 1.5) * 1.3) / 3.2)
    pinta(im, (g > bayer(H, W) * 0.8 + 0.15) & (im[..., 3] == 0), VERDE_CLARAO[1])
P.pulso("janelas_aldeia", im, [(-CXa, -156)], 0.3, 0.6, -87, 0.25, 0.7, 3.1)

# ================================================================ 5. pátio: parapeito, torres-portão, mastros
W, H = 900, 240; X0, Y0 = -450, -316                                               # mundo = textura + (X0, Y0)
x, y = malha(W, H); X = x + X0; Y = y + Y0; im = vazio(W, H)
grao = fbm(x / 6, y / 6, 601, 3); grao2 = fbm(x / 22, y / 18, 603, 3)
musgo_n = fbm(x / 10, y / 7, 605, 4)
# parapeito: muro de pedra ao longo do fundo do pátio, com ameias e musgo
PT = -92
par = (Y > PT) & (Y < -76)
fiada = (np.abs(((Y - PT) % 7)) < 0.7) | ((np.abs(((X + (np.floor((Y - PT) / 7) % 2) * 6) % 13)) < 0.7))
vp = 0.36 + (grao - 0.5) * 0.24 + (grao2 - 0.5) * 0.2 - fiada * 0.14 - (Y - PT) / 140
pinta(im, par, dith(vp, PEDRA[1:11]))
mer = (Y > PT - 9) & (Y <= PT) & ((np.abs(X) % 18) < 11)
vm = 0.42 + (grao - 0.5) * 0.24 - (((np.abs(X) % 18) > 9.5)) * 0.18
pinta(im, mer, dith(vm, PEDRA[1:11]))
pinta(im, (mer | par) & borda(mer | par, 0, -1), NEVE[2]); pinta(im, mer & (Y < PT - 7.5) & (grao > 0.4), NEVE[3])
pinta(im, par & (Y < PT + 2) & ~mer, NEVE[1])
pinta(im, par & (musgo_n > 0.6) & (Y > -92), dith(musgo_n - 0.3, MUSGO))         # musgo no pé do muro
pinta(im, par & (Y > -79), PEDRA[1])
# torres-portão nos dois lados (emolduram o pátio)
for s in (-1, 1):
    xi, xe = 214, 420                                                             # bordas interna/externa (|X|)
    ax = np.abs(X); lado = (X * s > 0)
    corpo = lado & (ax > xi) & (ax < xe) & (Y < -76)
    u = (ax - xi) / (xe - xi)                                                       # 0 = borda de dentro
    # a face de dentro da torre direita pega a lua (esquerda); a da esquerda fica na sombra
    ilum = 0.10 if s > 0 else -0.06
    fiada2 = (np.abs(((Y + 300) % 8)) < 0.7) | (np.abs(((ax + (np.floor((Y + 300) / 8) % 2) * 7) % 15)) < 0.7)
    vt = 0.30 + ilum + (grao - 0.5) * 0.22 + (grao2 - 0.5) * 0.22 - fiada2 * 0.12 + np.clip(0.12 - u * 2, 0, 0.12) * s
    pinta(im, corpo, dith(vt, PEDRA[1:11]))
    # pilastra/contraforte na borda de dentro, em degraus
    pil = corpo & (ax < xi + 16 + np.clip((Y + 150) / 30, 0, 3) * 3)
    pinta(im, pil, dith(vt + 0.08 * s + (ax < xi + 2) * (0.25 if s > 0 else -0.2), PEDRA[1:11]))
    pinta(im, pil & (np.abs(((Y + 300) % 40)) < 1.2), PEDRA[1])                    # degraus do contraforte
    pinta(im, borda(pil, s * -1, 0) & ~borda(pil, 0, -1), PEDRA[8] if s > 0 else PEDRA[1])
    # cinta de ferro rebitada
    for yb_ in (-210, -134):
        cf = corpo & (np.abs(Y - yb_) < 2.5) & ~pil
        pinta(im, cf, dith(0.45 + (grao - 0.5) * 0.3, FERRO[1:8])); pinta(im, cf & (np.abs(Y - yb_) < 0.7) & ((ax % 6) < 1), FERRO[8])
    # janela gótica alta acesa de verde
    jx = s * (xi + 70)
    jm = janela_gotica(X, Y, jx, -232, 18, 56) & corpo
    pinta(im, jm, dith(0.4 + 0.4 * np.exp(-np.abs(Y + 190) / 30) + (fbm(x / 3, y / 3, 607) - 0.5) * 0.2, FOGO[1:6]))
    caix = jm & ((np.abs(X - jx) < 0.7) | (np.abs(((Y + 232) % 9)) < 0.7) | (np.abs(np.abs(X - jx) - 5) < 0.6))  # caixilho de ferro
    pinta(im, caix, FERRO[1])
    pinta(im, borda(jm, 0, -1) | borda(jm, 1, 0) | borda(jm, -1, 0), PEDRA[1])
    moldura = janela_gotica(X, Y, jx, -236, 24, 62) & corpo & ~jm
    pinta(im, moldura, dith(vt + 0.1, PEDRA[1:11]))
    # portão em arco ogival com a grade de ferro levantada pela metade e luz verde lá dentro
    gx = s * (xi + 80)
    pm = janela_gotica(X, Y, gx, -150, 54, 74) & corpo
    dentro_luz = np.clip((Y + 76) / 70 + 1, 0, 1)
    pinta(im, pm, dith(0.05 + dentro_luz * 0.35 * np.exp(-np.abs(X - gx) / 30), FOGO[0:5]))
    grade = pm & (Y < -112) & ((np.abs(((X - gx) % 7)) < 1.1) | (np.abs(((Y + 150) % 7)) < 1.1))
    pinta(im, grade, dith(0.3 + (np.abs(((X - gx) % 7)) < 0.5) * 0.3, FERRO[1:7]))
    pontas = pm & (Y >= -112) & (Y < -106) & (np.abs(((X - gx) % 7)) < 1.1) & (Y < -106 - np.abs(((X - gx) % 7) - 0.5) * 2 + 4)
    pinta(im, pontas, FERRO[5])
    aduela = janela_gotica(X, Y, gx, -158, 64, 82) & corpo & ~pm
    vad = 0.38 + (np.abs(np.sin(np.arctan2(Y + 100, X - gx) * 9)) < 0.2) * -0.2 + (grao - 0.5) * 0.2
    pinta(im, aduela, dith(vad, PEDRA[1:11]))
    pinta(im, aduela & (np.abs(X - gx) < 3) & (Y < -150), dith(0.6 + grao * 0.2, PEDRA[1:11]))   # pedra-chave
    # musgo e neve acumulada nas saliências
    pinta(im, corpo & (musgo_n > 0.64) & (Y > -130), dith(musgo_n - 0.32, MUSGO))
    pinta(im, corpo & borda(corpo | jm, 0, 1) & False, NEVE[1])
    # suporte de tocha na face de dentro
    sx = s * (xi - 2)
    sup = (np.abs(X - sx) < 3) & (Y > -168) & (Y < -160)
    pinta(im, sup, FERRO[3]); pinta(im, (np.abs(X - sx) < 4) & (np.abs(Y + 168) < 1), FERRO[6])
# mastros dos estandartes, plantados atrás do parapeito
for mx in (-58, 58):
    ms = (np.abs(X - mx) < 1.2) & (Y > -199) & (Y < PT - 8)
    pinta(im, ms, np.where(X < mx, FERRO[6], FERRO[2])[ms] if False else FERRO[4]); pinta(im, ms & (X < mx), FERRO[6])
    tr = (np.abs(X - mx) < 22) & (np.abs(Y + 190) < 1.2)
    pinta(im, tr, FERRO[4]); pinta(im, tr & (Y < -190), FERRO[6])
    po = np.hypot(X - mx, Y + 202) < 2.6
    pinta(im, po, OURO[2]); pinta(im, po & (X < mx) & (Y < -202), OURO[4])
    for ex in (-22, 22):
        pinta(im, np.hypot(X - mx - ex, Y + 190) < 1.8, OURO[2])
P.camada("patio", im, X0, Y0, 0.5, 1.0, -60)

# ---- estandartes (tecido verde com o brasão: uma torre sobre uma chama, bordado em ouro)
def brasao(xx, yy, cx, cy):
    """torre de três ameias sobre uma chama de três línguas, dentro de um losango. original."""
    los = np.abs(xx - cx) / 13 + np.abs(yy - cy) / 17 < 1
    los_b = (np.abs(xx - cx) / 13 + np.abs(yy - cy) / 17 < 1) & (np.abs(xx - cx) / 11.5 + np.abs(yy - cy) / 15.2 >= 1)
    torre_ = (np.abs(xx - cx) < 3.2) & (yy > cy - 7) & (yy < cy + 2)
    torre_ |= (yy > cy - 10) & (yy <= cy - 7) & (np.abs(xx - cx) < 4.2) & ((np.abs(xx - cx) < 0.9) | (np.abs(xx - cx) > 2.6))
    porta = (np.abs(xx - cx) < 1.1) & (yy > cy - 2) & (yy < cy + 2)
    ch = np.zeros_like(xx, bool)
    for dx, alt in ((-3, 5), (0, 7), (3, 5)):
        t = (yy - (cy + 10)) / -alt                                                # 0 na base, 1 na ponta
        ch |= (t >= 0) & (t <= 1) & (np.abs(xx - cx - dx - np.sin(t * 3) * 0.8) < 1.8 * (1 - t) ** 0.7)
    return los, los_b, torre_ & ~porta, ch


Q = []; w, h = 46, 80; x, y = malha(w, h)
for q in range(8):
    im = vazio(w, h)
    onda = np.sin(y / 16 - q * 2 * np.pi / 8) * (y / h) * 2.6 + np.sin(y / 7 - q * 2 * np.pi / 4) * (y / h) * 0.8
    xc = 23 + onda; u = (x - xc) / 19
    cauda = y < h - 10 + 9 * np.abs(((u + 1) * 1.5) % 2 - 1)                       # três pontas embaixo
    m = (np.abs(u) < 1) & (y > 2) & cauda
    dobra = np.sin(u * 4.2 + y / 26 - q * np.pi / 4)
    pinta(im, m, dith(0.46 + 0.26 * dobra - y / h * 0.18 + np.where(u < 0, 0.05, -0.05), PANO))
    los, los_b, to, ch = brasao(x - onda, y, 23, 34)
    pinta(im, m & los, dith(0.30 + 0.2 * dobra, PANO[1:5]))
    pinta(im, m & los_b, OURO[3]); pinta(im, m & to, dith(0.6 + 0.3 * dobra, OURO[1:5])); pinta(im, m & ch, dith(0.55 + 0.3 * dobra + (y < 42) * 0.15, FOGO[4:8]))
    pinta(im, m & (np.abs(np.abs(u) - 0.84) < 0.05), OURO[2])                       # debrum dourado
    pinta(im, m & (y < 6), OURO[1]); pinta(im, m & (y < 4), OURO[3])                # bainha do topo
    pinta(im, m & (np.abs(u) > 0.95), PANO[0])
    Q.append(im)
P.anim("estandarte", Q, 7, [(-58 - 23, -190, 0), (58 - 23, -190, 3)], 0.5, 1.0, -58)

# ---- sentinelas de ferro (autômatos parados no fundo do pátio; o olho e o peito pulsam, às vezes vigiam)
def sentinela(q, n):
    w, h = 64, 100; x, y = malha(w, h); im = vazio(w, h); g = fbm(x / 5, y / 5, 701, 3)
    cx = 32
    def peca(m, v0, aro=True):
        u = (x - cx) / 30
        v = v0 + np.clip(-u, -1, 1) * 0.22 + (g - 0.5) * 0.16
        pinta(im, m, dith(v, FERRO[1:9]))
        if aro: pinta(im, borda(m, -1, 0) & m, FERRO[8]); pinta(im, borda(m, 1, 0) & m, FERRO[0])
    # pernas-pilar e botas largas
    for s in (-1, 1):
        peca((np.abs(x - cx - s * 9) < 5.5) & (y > 62) & (y < 94), 0.32)
        peca((np.abs(x - cx - s * 10) < 8 - (y - 92) * 0.3) & (y >= 90) & (y < 100), 0.38)
        pinta(im, (np.abs(x - cx - s * 9) < 6) & (np.abs(y - 74) < 2), FERRO[2])      # joelheira
        pinta(im, (np.abs(x - cx - s * 9) < 6.5) & (np.abs(y - 73) < 1), FERRO[6])
    # saiote de lâminas
    sk = (np.abs(x - cx) < 17 - (66 - y) * 0.15) & (y > 54) & (y < 68)
    peca(sk, 0.30); pinta(im, sk & (np.abs((x - cx) % 6) < 0.7), FERRO[1])
    # tronco em barril com placas rebitadas
    tr = (np.hypot((x - cx) / 17, (y - 40) / 18) < 1) & (y > 24) & (y < 58)
    peca(tr, 0.40)
    pinta(im, tr & (np.abs(((y - 26) % 9)) < 0.7), FERRO[1])
    pinta(im, tr & (np.abs(((y - 26) % 9) - 2) < 0.6) & (np.abs(((x - cx) % 5)) < 0.7), FERRO[8])
    # fornalha no peito (grelha com fogo verde)
    pulso_ = 0.5 - 0.5 * np.cos(2 * np.pi * q / n * 2)
    fn = np.hypot(x - cx, (y - 40) * 1.1) < 6.5
    pinta(im, fn, dith(0.35 + pulso_ * 0.4 + (6.5 - np.hypot(x - cx, y - 40)) / 12, FOGO[1:8]))
    pinta(im, fn & (np.abs(((x - cx) % 3)) < 0.8), FERRO[1]); pinta(im, np.abs(np.hypot(x - cx, (y - 40) * 1.1) - 7) < 0.9, FERRO[6])
    # ombreiras grandes inclinadas
    for s in (-1, 1):
        om = (np.hypot((x - cx - s * 18) / 11, (y - 26) / 7) < 1) & (y < 30 + (x - cx) * s * 0.0)
        peca(om, 0.46); pinta(im, om & (np.abs(y - 27) < 0.7), FERRO[1])
        pinta(im, om & borda(om, 0, -1), NEVE[2])                                   # neve nas ombreiras
        # braços
        br = (np.abs(x - cx - s * 22) < 4.5) & (y > 30) & (y < 56)
        peca(br, 0.30)
        pinta(im, (np.abs(x - cx - s * 22) < 5) & (np.abs(y - 43) < 1.5), FERRO[2])
    # cabeça: elmo de cúpula baixa com fenda horizontal (o olho)
    hd = (np.hypot((x - cx) / 7.5, (y - 16) / 8) < 1) & (y < 22)
    peca(hd, 0.44)
    pinta(im, (np.abs(x - cx) < 8) & (y >= 20) & (y < 24), FERRO[3])                 # gorjal
    pinta(im, hd & borda(hd, 0, -1), NEVE[3])
    fenda = (np.abs(x - cx) < 5.5) & (np.abs(y - 16) < 1)
    pinta(im, fenda, FOGO[1])
    # olho: brilho que corre pela fenda nos quadros de vigia, parado no meio nos outros
    vig = q / n
    ex = cx + (np.sin((vig - 0.55) / 0.3 * np.pi) * 4 if 0.55 < vig < 0.85 else 0)
    ol = fenda & (np.abs(x - ex) < 1.6)
    pinta(im, ol, FOGO[6 + int(pulso_ > 0.5)]); pinta(im, fenda & (np.abs(x - ex) < 0.6), FOGO[8])
    # alabarda plantada no chão ao lado (mão direita do sentinela = esquerda da tela)
    hx = cx - 22
    pinta(im, (np.abs(x - hx) < 0.9) & (y > 4) & (y < 100), FERRO[5])
    lam = ((x - hx) > 0) & ((x - hx) < 7 - np.abs(y - 12) * 0.6) & (y > 4) & (y < 22)
    lam |= ((hx - x) > 0) & ((hx - x) < 4) & (np.abs(y - 13) < 2.5 - (hx - x) * 0.4)
    lam |= (np.abs(x - hx) < 1.5) & (y > -1) & (y < 5) & (np.abs(x - hx) < (5 - y) * 0.5)
    pinta(im, lam, dith(0.6 + (x - hx) * 0.04, FERRO[3:9])); pinta(im, lam & (x < hx + 1), FERRO[8])
    pinta(im, (np.abs(x - hx) < 3) & (np.abs(y - 43) < 2), FERRO[3])                # mão fechada no cabo
    # ferrugem e musgo nos pés
    fe = (im[..., 3] > 0) & (fbm(x / 3, y / 6, 703, 3) > 0.68) & (y > 50)
    pinta(im, fe, hexs("3a2418 5a3420")[(y[fe] > 80).astype(int)])
    pinta(im, (im[..., 3] > 0) & (y > 92) & (fbm(x / 3, y / 3, 705, 2) > 0.5), MUSGO[3])
    return im


N_S = 24
P.anim("sentinela", [sentinela(q, N_S) for q in range(N_S)], 6, [(-178 - 32, -76 - 100, 0), (178 - 32, -76 - 100, 11)], 0.5, 1.0, -57)
# o sentinela da direita olha para o outro lado (mesmo desenho espelhado)
img = Image.open(P.d + "sentinela.png"); arr = np.array(img)
qs = np.split(arr, N_S, 1); P.tex("sentinela_e.png", np.concatenate([q[:, ::-1] for q in qs], 1))
P.l["animados"][-1]["tex"] = "sentinela_e.png"

# ---- braseiros de fogo verde sobre pedestais, na frente do parapeito
def braseiro(q, n):
    w, h = 40, 70; x, y = malha(w, h); im = vazio(w, h); c_ = np.abs(x - 20); g = fbm(x / 4, y / 4, 801, 2)
    ped = (c_ < 8 - (y > 64) * -2) & (y > 46)
    pinta(im, ped, dith(0.45 - (x - 20) / 28 + (g - 0.5) * 0.2 - ((y - 46) % 6 < 0.8) * 0.15, PEDRA[1:11]))
    pinta(im, ped & (np.abs(y - 47) < 1), NEVE[2])
    cuba = (y > 36) & (y < 47) & (c_ < 14 - (y - 36) * 0.65)
    pinta(im, cuba, dith(0.55 - (x - 20) / 30 + (np.abs(((x - 20) % 5)) < 0.8) * -0.2, FERRO[1:8]))
    pinta(im, cuba & (y < 38), FERRO[7])
    for s in (-1, 1):
        pinta(im, (np.abs(x - 20 - s * 13) < 1.2) & (y > 31) & (y < 38), FERRO[5])    # garras
    ph = q * 2 * np.pi / n
    alt_f = 28 + 6 * np.sin(ph + x * 0.55) + 4 * np.sin(2 * ph - x * 0.9 + 1) - c_ * c_ * 0.16
    hh = 37 - y; mf = (hh > 0) & (hh < alt_f) & (c_ < 13)
    mf &= ~((hh > alt_f * 0.5) & (np.sin(x * 1.3 + y * 0.45 + 2 * ph) > 0.55))           # buracos subindo nas línguas
    v = 0.18 + 0.85 * (1 - hh / np.maximum(alt_f, 1)) * (1 - (c_ / 13) ** 2) + 0.10 * np.sin(y * 0.5 + 2 * ph + x * 0.4)
    pinta(im, mf, dith(v, FOGO[2:9]))
    rs = np.random.RandomState(q * 7 + 3)
    for _ in range(4):                                                            # fagulhas soltas acima
        fx_, fy_ = rs.randint(8, 32), rs.randint(0, 12)
        im[fy_, fx_] = [*FOGO[rs.randint(5, 8)], 255]
    return im


N_B = 8
P.anim("braseiro", [braseiro(q, N_B) for q in range(N_B)], 11, [(-118 - 20, -76 - 70 + 2, 0), (118 - 20, -76 - 70 + 2, 4)], 0.5, 1.0, -56)
# tochas nos suportes das torres
def tocha(q, n):
    w, h = 12, 20; x, y = malha(w, h); im = vazio(w, h); c_ = np.abs(x - 6); ph = q * 2 * np.pi / n
    alt_f = 12 + 2 * np.sin(ph + x * 0.9) - c_ * c_ * 0.4
    hh = 16 - y; mf = (hh > 0) & (hh < alt_f) & (c_ < 4)
    pinta(im, mf, dith(1 - hh / np.maximum(alt_f, 1) + 0.1 * np.sin(y + ph * 2), FOGO[3:9]))
    pinta(im, (c_ < 2.5) & (y >= 16) & (y < 20), FERRO[4])
    return im
P.anim("tocha", [tocha(q, 6) for q in range(6)], 12, [(-216 - 6, -168 - 17, 0), (216 - 6, -168 - 17, 3)], 0.5, 1.0, -57)

# clarões verdes (pulso aditivo) atrás dos braseiros, das tochas e das janelas altas
W, H = 150, 120; x, y = malha(W, H)
g = np.exp(-np.hypot(x - 75, (y - 62) * 1.15) / 34) * 1.15
im = vazio(W, H); pinta(im, g > bayer(H, W) * 0.9 + 0.07, dith(g, VERDE_CLARAO))
P.pulso("clarao_braseiro", im, [(-118 - 75, -76 - 50 - 62), (118 - 75, -76 - 50 - 62)], 0.5, 1.0, -59, 0.5, 1.0, 1.3)
W, H = 60, 60; x, y = malha(W, H)
g = np.exp(-np.hypot(x - 30, y - 30) / 14) * 1.1
im = vazio(W, H); pinta(im, g > bayer(H, W) * 0.9 + 0.08, dith(g, VERDE_CLARAO))
P.pulso("clarao_tocha", im, [(-216 - 30, -178 - 30), (216 - 30, -178 - 30)], 0.5, 1.0, -58, 0.4, 0.9, 0.9)

# ================================================================ 6. chão: lajes do pátio com neve e o anel de bronze
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n = fbm(X / 90, Z / 90, 901); n2 = fbm(X / 14, Z / 20, 903, 3); n3 = fbm(X / 40, Z / 50, 905, 3)
# lajes retangulares desencontradas (fiadas paralelas à câmera)
LZ_ = 62.0; fz = np.floor(Z / LZ_); LX_ = 92.0 + (fz % 3) * 14
fx = np.floor(X / LX_ + fz * 0.37)
tom = rs.rand(8192)[((fx * 53 + fz * 197).astype(int)) % 8192]
ju = linha(Z / LZ_ - np.round(Z / LZ_), 0.6) | linha(X / LX_ + fz * 0.37 - np.round(X / LX_ + fz * 0.37), 0.6)
piso = hexs("080b0c 0f1415 161d1e 1e2727 263130 2f3c3a 394744 445350 52625c 637468 7a8a7c")
luz_lua = np.clip(0.5 - X / 1600, 0, 1) * 0.10                                     # a lua vem da esquerda
v = 0.34 + (tom - 0.5) * 0.16 + (n - 0.5) * 0.30 + (n2 - 0.5) * 0.18 + luz_lua - np.clip(Z - 400, 0, 300) / 2600
# brilho verde dos braseiros no chão do fundo
for bx in (-118, 118):
    d = np.hypot((X - bx) * 0.9, (Z - 700) * 0.6)
    v = v + 0.14 * np.exp(-d / 220)
base = dith(v, piso)
verde_chao = np.exp(-np.minimum(np.hypot((X + 118) * 0.9, (Z - 700) * 0.6), np.hypot((X - 118) * 0.9, (Z - 700) * 0.6)) / 160)
vv = (verde_chao > bayer(116, 1520) * 1.4 + 0.25) & ~ju
base[vv] = dith(verde_chao * 0.8, VERDE_CLARAO)[vv]
base[np.roll(ju, 1, 0)] = dith(v + 0.10, piso)[np.roll(ju, 1, 0)]; base[ju] = piso[1]
# neve: acumula nas juntas, nas bordas do pátio e no fundo, poucas manchas no meio da arena
borda_p = np.clip((np.abs(X) - 300) / 500, 0, 1) + np.clip((Z - 560) / 400, 0, 0.25)
neve_m = (n3 + borda_p * 0.55 + ju * 0.12 * (borda_p > 0.1) > 0.80) | ((n2 > 0.78) & (borda_p > 0.3))
vn = 0.40 + (n2 - 0.5) * 0.6 + luz_lua * 2
base[neve_m] = dith(vn, NEVE)[neve_m]
base[neve_m & ~np.roll(neve_m, -1, 0)] = NEVE[0]                                    # sombra na borda de cá do monte de neve
# musgo nas juntas
mg = ju & (n2 > 0.55) & ~neve_m
base[mg] = MUSGO[2 + (n2[mg] > 0.66).astype(int)]
# grelhas de escoamento de ferro
for gx_, gz_ in [(-560, 120), (520, 60), (-300, 560), (360, 620), (0, 480)]:
    gm = (np.abs(X - gx_) < 26) & (np.abs(Z - gz_) < 16)
    base[gm] = FERRO[1]; base[gm & ((np.abs(((X - gx_) % 6)) < 2.2))] = FERRO[4]
    base[gm & (np.abs(Z - gz_ - 15) < 1.6)] = FERRO[6]
# anel de bronze esverdeado embutido (o "sulco" acende em 4 níveis, como as runas dos outros palcos)
R = np.hypot(X, Z); A = np.arctan2(Z, X)
anel = (np.abs(R - 168) < 9) | (np.abs(R - 62) < 5)
base[anel] = dith(0.40 + (n2[anel] - 0.5) * 0.4 + 0 * R[anel], hexs("10241c 1c3a2c 2a5240 3c6e54 5a8e70"))[...] if False else base[anel]
bronze = hexs("10241c 1c3a2c 2a5240 3c6e54 5a8e70")
base[anel] = dith(0.40 + (n2 - 0.5) * 0.5, bronze)[anel]
k = A * 16 / (2 * np.pi); setor = (k - np.round(k)) * (2 * np.pi / 16) * R
glifo = ((linha(setor, 0.6) & (np.abs(R - 168) < 6)) |
         ((np.abs(R - 168) < 1.2) & (np.round(k).astype(int) % 2 == 0)) |
         (linha(np.abs(setor) - 4, 0.5) & (np.abs(R - 168) < 4) & (np.round(k).astype(int) % 2 == 1)))
k2 = A * 3 / (2 * np.pi); s2 = (k2 - np.round(k2)) * (2 * np.pi / 3) * R
estrela = linha(np.abs(s2) * 0.9 + np.abs(R - 112) - 44, 0.6) & (R < 158) & (R > 66)          # chama de três pontas ligando os anéis
sulco = (glifo | estrela | linha(R - 62, 0.6) | linha(R - 176, 0.6) | linha(R - 160, 0.5)) & ~neve_m
qs = []
for cor in hexs("0a1612 2a7a4e 5ed48a d4ffe2"):
    b = base.copy(); b[sulco] = cor; qs.append(b)
P.chao(qs)

# luz verde espalhada no chão na frente dos braseiros (pulso aditivo, achatado em perspectiva)
W, H = 900, 40; x, y = malha(W, H)
g = np.maximum(np.exp(-((x - 332) / 110) ** 2), np.exp(-((x - 568) / 110) ** 2)) * np.clip(1 - y / H, 0, 1) ** 1.3
im = vazio(W, H); pinta(im, g > bayer(H, W) * 0.9 + 0.05, dith(g, VERDE_CLARAO[:3]))
P.pulso("luz_chao", im, [(-450, -76)], 0.5, 1.0, -39, 0.3, 0.8, 1.3)

# ---- vagalumes = brasas verdes subindo dos braseiros; brilhos = cintilar da neve e do gelo
P.tex("vagalume.png", np.concatenate([np.dstack([np.full((3, 3, 3), c, np.uint8), a]) for c, a in [
    (FOGO[7], np.array([[0, 255, 0], [255, 255, 255], [0, 255, 0]], np.uint8)),
    (FOGO[6], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (FOGO[5], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (FOGO[4], np.zeros((3, 3), np.uint8))]], 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)):
            br[yy_, q * 7 + xx_] = [*NEVE[4 if abs(d) < raio_ else 2], 255]
    br[3, q * 7 + 3] = [255, 255, 255, 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-144, -156, 52, 46], "qtd": 4, "f": 0.5, "fy": 1.0, "z": -55},
                    {"area": [92, -156, 52, 46], "qtd": 4, "f": 0.5, "fy": 1.0, "z": -55}]
P.l["brilhos"] = [[-300, -108], [-236, -110], [262, -108], [330, -109], [-60, -110], [44, -110],
                  [-396, -100], [404, -104], [-140, -110], [150, -111]]
P.fim()

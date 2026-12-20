"""(20/12) Palco "O CÂNION DA FROTA" da Ruína Arcana: uma planície de cânions de arenito vermelho ao pôr do sol,
com mesas e torres em camadas, paredões ao longe, nuvens enormes douradas, e uma frota de naves colossais pairando
no céu (todas inventadas: a nave-cidade de barriga em degraus que corta o alto da tela, a agulha com anel giratório,
a baleia de nervuras e o tridente distante). Na planície, máquinas andantes inventadas atravessam devagar: pernaltas
de três pernas finas com corpo em gota e olho vermelho, e um carregador de seis patas. Na frente, rochedos laranja,
capim seco dourado e o chão de terra rachada com a marca de pouso (fissuras de energia âmbar e um anel de
sinalizadores enterrados) que acende em 4 níveis. Abertura própria: as naves chegam de um salto (scripts/chegada_salto.gd).
Tudo desenhado em código (original), no formato dos outros palcos (ver scripts/cenario_pixel.gd e gerar_cidadela.py).
uso: python gerar_canion.py <pasta assets/cenarios>"""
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
        for lug in lugares:   # (x, y, fase) ou (x, y, fase, [vx, x_min, x_max]) para quem anda pela camada
            a = dict(tex=nome + ".png", quadros=len(quadros), fps=fps, pos=[lug[0], lug[1]], f=f, fy=fy, z=z, fase=lug[2])
            if len(lug) > 3: a["anda"] = list(lug[3])
            s.l["animados"].append(a)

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




def mistura(im, cor, k):
    """perspectiva aérea: puxa as cores opacas para a cor do ar (k 0..1, número ou campo)"""
    op = im[..., 3] > 0
    kk = k[op][:, None] if np.ndim(k) else k
    im[op, :3] = (im[op, :3] * (1 - kk) + np.asarray(cor, float) * kk).astype(np.uint8)
    return im


def reduz(im, cores):
    """depois da mistura, devolve cada pixel para a cor mais próxima de uma paleta (mantém o pixel art limpo)"""
    op = im[..., 3] > 0; c = im[op, :3].astype(int)
    d = ((c[:, None, :] - cores[None, :, :].astype(int)) ** 2).sum(2)
    im[op, :3] = cores[np.argmin(d, 1)]
    return im


def poli(xx, yy, pts):
    """máscara de polígono (par-ímpar) — pts [(x, y), ...]"""
    m = np.zeros(xx.shape, bool); n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        if y1 == y2: continue
        cruza = ((yy >= min(y1, y2)) & (yy < max(y1, y2)))
        xi = x1 + (yy - y1) * (x2 - x1) / (y2 - y1)
        m ^= cruza & (xx < xi)
    return m


def traco(im, p0, p1, cor, larg=1):
    """linha de pixels (para pernas, antenas, cabos)"""
    (x0, y0), (x1, y1) = p0, p1
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 2
    for t in np.linspace(0, 1, n):
        x_ = x0 + (x1 - x0) * t; y_ = y0 + (y1 - y0) * t
        for dx in range(larg):
            xi, yi = int(np.floor(x_ - (larg - 1) / 2 + dx)), int(np.floor(y_))
            if 0 <= xi < im.shape[1] and 0 <= yi < im.shape[0]: im[yi, xi] = [*cor, 255]


# ---------------------------------------------------------------- paletas (todas originais)
CEU = hexs("142235 1a2b40 21354b 2a4056 344b60 40566a 4e6072 5e6a78 70747e 847e82 9a8884 b09282 c49c80 d6a87c e6b67e f2c688 fad69a ffe6b4 fff4d6")
NUVEM = hexs("2c2a3e 363346 423c50 4e465a 5c5064 6c5a6a 7e6470 926e72 a87a72 be8870 d29870 e2aa74 eebe82 f8d498 ffe8ba fff8e4")
ARENITO = hexs("1e1018 2a1418 3a1a1a 4c201c 60281e 763220 8c3c22 a44824 ba5628 cc662e dc7a38 e89444 f2ae58 f8c872 fde09a")
VIOLETA = hexs("1a1426 221a30 2c2038 382842 46304a 563a52 684658 7c525c")
CASCO = hexs("10131b 171b25 1f2430 282e3b 323946 3e4552 4b5260 5a606d 6b707b 7f838a 969799 b0aca4 cac0ae e4d6bc")
QUENTE = hexs("3a1a10 5c2814 84391a a8501e cc6c26 e88e36 f8b452")
AMBAR = hexs("4a2208 7a3a0c b0600e e08c1a f8b840 ffe08a fff6d6")
CIANO = hexs("0c2c3c 124a62 1c728e 2ea2bc 66d2e2 b4f2f6 f0ffff")
VERMELHO = hexs("3a0a0a 6a1010 a8201a e0402a ff7a4a ffc8a0")
CAPIM = hexs("2e1c0e 46280f 603814 7c4c1a 9a641f b8802a d29c38 e6b84c f4d46a fcec98")
TERRA = hexs("1c0c0a 28100c 36140e 44190f 521f12 622614 702e18 80361c 92401f a24a24 b4582a c4663a d47844")
LUZ = [255, 200, 156]
SOL_X, SOL_Y = 136, 186                                                            # sol na textura do céu

P = Palco("canion", "O CÂNION DA FROTA", 13, [26, 14, 16], LUZ)

# ================================================================ 1. céu do pôr do sol com nuvens enormes
W, H = 520, 400; x, y = malha(W, H)
ds = np.hypot((x - SOL_X) * 0.8, (y - SOL_Y) * 1.25)
alt = np.clip((y - 70) / 200, 0, 1)
v = 0.12 + alt ** 1.25 * 0.52 + 0.34 * np.exp(-ds / 60) + 0.16 * np.exp(-ds / 170) + np.clip((y - 240) / 60, 0, 1) * 0.12
v = v + (fbm(x / 90, y / 14, 1101, 4) - 0.5) * 0.06
im = np.dstack([dith(v, CEU, 0.75), np.full((H, W), 255, np.uint8)])
# cirros altos riscados (pegam o rosa do sol por baixo)
ci = fbm(x / 130, y / 3.5, 1103, 4) + fbm(x / 11, y / 2, 1105, 2) * 0.25
mc = (ci > 0.84 - np.clip((150 - y) / 400, 0, 0.1)) & (y < 160) & (y > 30)
pinta(im, mc, dith(0.30 + (ci - 0.78) * 2.5 + np.exp(-ds / 110) * 0.35 + alt * 0.25, NUVEM[5:13]))


def cumulo(im, cx_, base_, larg, alt_, sd, luz=1.0, nevoa=0.0):
    """cúmulo de "metabolas": muitas bolhas gaussianas somadas (lobos redondos que se fundem); a normal sai do
    gradiente do campo, a luz vem do sol (esquerda, baixo), aro aceso na borda virada pra ele, base reta dourada"""
    rs = np.random.RandomState(sd); bol = []
    for k in range(int(larg * 1.5)):
        u = rs.uniform(-1, 1); env_ = alt_ * (1 - u * u) ** 0.8 * (0.55 + 0.45 * np.sin(u * 5.3 + sd) ** 2)
        h_ = rs.uniform(0, 1) ** 0.7 * env_
        r = rs.uniform(4, 8) + (1 - h_ / max(env_, 1)) * rs.uniform(3, 11) * (larg / 120) ** 0.5
        bol.append((cx_ + u * larg, base_ - h_ + r * 0.2, r))
    x0_, x1_ = int(max(cx_ - larg - 40, 0)), int(min(cx_ + larg + 40, W)); y0_ = int(max(base_ - alt_ * 1.5 - 30, 0))
    xs, ys = x[y0_:, x0_:x1_], y[y0_:, x0_:x1_]
    D = np.zeros(xs.shape)
    for (bx, by, r) in bol:
        D += np.exp(-((xs - bx) ** 2 + (ys - by) ** 2) / (r * r))
    det = fbm(xs / 7, ys / 6, sd + 7, 3)
    D = D + (det - 0.5) * 0.35
    m = (D > 0.6) & (ys < base_ + (fbm(xs / 24, ys * 0, sd + 2, 2) - 0.5) * 4)
    gy, gx = np.gradient(D)
    nx, ny, nz = -gx * 3.0, -gy * 3.0, np.ones(D.shape)
    nn = np.sqrt(nx * nx + ny * ny + nz * nz); nx, ny, nz = nx / nn, ny / nn, nz / nn
    lx, ly, lz = SOL_X - xs, SOL_Y - ys, np.full(D.shape, 60.0); ln = np.sqrt(lx * lx + ly * ly + lz * lz)
    lam = (nx * lx + ny * ly + nz * lz) / ln
    v_ = 0.20 + np.clip(0.5 + 0.5 * lam, 0, 1) ** 1.5 * 0.62 + (det - 0.5) * 0.10
    aro = m & ~(np.roll(m, 2, 1) & np.roll(m, 1, 0) & np.roll(m, -1, 0)) & (lam > 0.1)  # borda que olha pro sol
    v_ = np.where(aro, v_ + 0.22, v_)
    perto = np.exp(-np.hypot(xs - SOL_X, ys - SOL_Y) / 170)
    v_ = v_ * (0.80 + 0.38 * perto) * luz
    v_ = np.where(ys > base_ - 6, v_ + 0.05 + (ys - base_ + 6) / 36, v_)
    v_ = v_ * (1 - nevoa) + 0.62 * nevoa
    sub = im[y0_:, x0_:x1_]
    pinta(sub, m, dith(v_, NUVEM, 0.85))
    out = np.zeros((H, W), bool); out[y0_:, x0_:x1_] = m
    return out


nuv = np.zeros((H, W), bool)
for (cx_, b_, l_, a_, sd, lz_, nv) in [(505, 232, 90, 70, 1161, 0.9, 0.3), (30, 250, 70, 34, 1151, 1.0, 0.3),
                                       (345, 246, 150, 118, 1121, 1.0, 0.0), (205, 258, 80, 40, 1141, 1.05, 0.2),
                                       (470, 258, 100, 50, 1131, 0.95, 0.1)]:
    nuv |= cumulo(im, cx_, b_, l_, a_, sd, lz_, nv)
dsol = np.hypot(x - SOL_X, y - SOL_Y)
# sol baixo: disco quase branco, coroa pontilhada, raios curtos
dsol = np.hypot(x - SOL_X, y - SOL_Y)
pinta(im, (dsol < 12 + bayer(H, W) * 3) & ~nuv, CEU[16])
pinta(im, (dsol < 9) & ~nuv, CEU[17]); pinta(im, (dsol < 6.5) & ~nuv, CEU[18])
pinta(im, nuv & (dsol < 26) & (bayer(H, W) > dsol / 30), NUVEM[15])               # sol vazando pela borda da nuvem
P.camada("ceu", im, -260, -330, 0.03, 0.25, -100)

# raios de sol (pulso aditivo bem lento): leques que descem do sol para a direita, recortados pelas nuvens
W, H = 520, 260; x, y = malha(W, H); yy0 = 120                                     # topo dessa textura = linha 120 do céu
ang = np.arctan2(y + yy0 - SOL_Y, x - SOL_X); dr = np.hypot(x - SOL_X, y + yy0 - SOL_Y)
leque = (np.sin(ang * 23 + fbm(ang * 3, ang * 0, 1181, 2) * 4) > 0.35) & (dr > 18)
g = np.exp(-dr / 150) * (ang > -0.5) * (ang < 1.9) * leque
g = g + np.exp(-dr / 40) * 0.55
im = vazio(W, H); pinta(im, g > bayer(H, W) * 0.95 + 0.12, dith(g * 1.2, hexs("3a2412 5a3618 7a4a20 9a6228")))
P.pulso("raios", im, [(-260, -330 + yy0)], 0.03, 0.25, -99, 0.35, 0.75, 7.0)

# ================================================================ 2. formações de arenito (mesas, torres e paredões)
def perfil_torres(W, lista, sd):
    """altura (px a partir do pé) de mesas e torres: topo chato levemente roído, lados quase a prumo com degraus,
    saia de tálus em rampa no pé.  lista: (cx, larg, alt, saia)"""
    X = np.arange(W) + 0.5; h = np.zeros(W)
    for k, (cx_, lg, al, saia) in enumerate(lista):
        d = np.abs(X - cx_) - lg / 2
        deg = np.floor(np.clip(d, 0, None) / 3) * 3                                   # degraus nas paredes
        corpo = np.where(d < 0, al, al - deg * al / 3.5) * (d < 5)
        corpo = corpo - 3 * np.clip(fbm(X / 6, X * 0 + k, sd + k, 2) - 0.6, 0, 1) * 6 * (d < 0)  # topo roído
        tal = al * saia * np.clip(1 - np.clip(d, 0, None) / (lg * 0.45 + 6), 0, 1) ** 1.4
        h = np.maximum(h, np.maximum(corpo, tal))
    return h + (fbm(X / 4, X * 0, sd + 50, 2) - 0.5) * 1.6


def formacao(W, H, alt, rocha, aro, sd, contraluz=False, luz_x=None):
    """rocha estratificada: faces verticais que viram pra esquerda acendem (o sol está à esquerda), estratos
    horizontais com ressaltos (a borda de cima pega luz, a de baixo sombra), sulcos de erosão, capa mais clara no
    topo e tálus de cascalho no pé. contraluz: a massa fica escura e só o contorno virado pro sol acende."""
    x, y = malha(W, H); im = vazio(W, H)
    if alt.ndim == 2:                                                                  # já veio a máscara
        m = alt; alt = H - np.where(m.any(0), np.argmax(m, 0), H).astype(float)
        topo = H - alt[None, :]
    else:
        topo = H - alt[None, :]
        m = y > topo + (fbm(x / 3, y * 0, sd + 1, 2) - 0.5) * 1.2
    rel = fbm(x / 9, y / 46, sd + 3, 4) * 1.0 + fbm(x / 3, y / 20, sd + 5, 2) * 0.25
    gx = np.gradient(rel, axis=1)
    face = np.clip(gx * 26, -1, 1)                                                     # >0: face virada pra esquerda
    warp = fbm(x / 50, y / 50, sd + 7, 2) * 6
    est = (y + warp) / 5.3; banda = np.floor(est); fr = est - banda
    tom_b = np.random.RandomState(sd).rand(4096)[(banda.astype(int) + 2000) % 4096] - 0.5
    ressalto = fr < 0.18
    prof = np.clip((y - topo) / np.maximum(alt[None, :], 1), 0, 1)
    sulco = linha(fbm(x / 2.5, y / 30, sd + 9, 3) - 0.5, 0.45) & (fbm(x / 14, y / 22, sd + 11, 2) > 0.5)
    capa = (y - topo) < 3.5
    if contraluz:
        v = 0.20 + face * 0.16 + tom_b * 0.12 - prof * 0.06 - sulco * 0.10 - ressalto * 0.06 + (rel - 0.5) * 0.16
    else:
        v = 0.40 + face * 0.30 + tom_b * 0.16 - ressalto * 0.14 - prof * 0.10 - sulco * 0.14 + (rel - 0.5) * 0.2
        v = np.where(capa, v + 0.10, v)
    if luz_x is not None: v = v + 0.18 * np.exp(-np.abs(x - luz_x) / 60) * (1 - prof)
    pinta(im, m, dith(v, rocha))
    if not contraluz:
        pinta(im, m & np.roll(ressalto & ~np.roll(ressalto, 1, 0), -1, 0) & (face > -0.2), rocha[min(len(rocha) - 1, 9)])  # ressalto pega sol
    esq = m & ~np.roll(m, 1, 1); cima = m & ~np.roll(m, 1, 0)
    lado_luz = (esq | np.roll(esq, -1, 1)) & m if not contraluz else (esq | np.roll(esq, -1, 1) | np.roll(esq, -2, 1)) & m
    pinta(im, lado_luz & (prof < 0.85), dith(0.45 + (1 - prof) * 0.5 + (rel - 0.5) * 0.4, aro))
    pinta(im, cima | (np.roll(cima, 1, 0) & m & contraluz), dith(0.55 + (rel - 0.5) * 0.5, aro))
    dire = m & ~np.roll(m, -1, 1)
    pinta(im, dire, rocha[0])
    return im, m


def torres_masc(W, H, lista, sd):
    """máscara de torres/agulhas de arenito: largura que afina pra cima em blocos (colunas que se desprendem),
    leve inclinação, topo chato ou em ponta, e saia de tálus no pé. lista: (cx, larg, alt, afina, incl, saia)"""
    x, y = malha(W, H); m = np.zeros((H, W), bool)
    for k, (cx_, lg, al, afina, incl, saia) in enumerate(lista):
        t = (H - y) / al                                                               # 0 no pé, 1 no topo
        blocos = np.floor(t * (5 + k % 3)) / (5 + k % 3)                                # a largura muda em degraus
        lgt = lg / 2 * (1 - afina * blocos ** 1.3) + (fbm(y / 7, y * 0 + k * 7, sd + k, 2) - 0.5) * lg * 0.16
        lado = (fbm(y / 4, y * 0 + k, sd + 20 + k, 2) - 0.5) * 3
        corpo = (np.abs(x - cx_ - incl * t * al + lado) < lgt) & (t <= 1 + (fbm(x / 5, x * 0 + k, sd + 40, 2) - 0.6) * 0.04)
        d = np.abs(x - cx_) - lg / 2
        tal = (t < saia * np.clip(1 - np.clip(d, 0, None) / (lg * 0.55 + 8), 0, 1) ** 1.5) & (t >= 0)
        m |= corpo | tal
    return m


# ---- banco de névoa dourada no horizonte (rola devagar na frente das naves distantes)
def faixa_nuvens(w, h, cores, sd, luz_baixo=0.45, corte=0.0):
    x, y = malha(w, h); im = vazio(w, h)
    n = fbm(x / 64, y / 40, sd, 5, w // 64)
    bol = 1 - np.abs(2 * fbm(x / 32, y / 22, sd + 3, 4, w // 32) - 1) * 2.2
    topo = 30 * fbm(x / 128, y * 0 + 3, sd + 9, 2, w // 128)
    altn = y - topo - bol * 12 - (n - 0.5) * 26; b = bayer(h, w)
    m = altn > (b - 0.5) * 7 + corte
    v = 0.10 + bol * 0.26 + (n - 0.5) * 0.40 + (y / h) ** 1.4 * luz_baixo + np.exp(-np.maximum(altn, 0) / 8) * 0.22
    pinta(im, m, dith(v, cores))
    return im


P.camada("nuvens_longe", faixa_nuvens(1024, 56, NUVEM[7:16], 1201, 0.5), 0, -150, 0.06, 0.4, -96, 2.0, ext=120)

# ---- paredões do cânion ao longe (à direita, acesos de frente pelo sol baixo) e planalto baixo à esquerda
W, H = 640, 80
alt = perfil_torres(W, [(560, 170, 50, 0.5), (420, 120, 40, 0.6), (330, 90, 30, 0.6), (150, 260, 16, 0.5), (625, 70, 58, 0.4)], 1301)
im, m = formacao(W, H, alt, ARENITO[3:13], ARENITO[10:15], 1303)
x, y = malha(W, H)
alt2 = perfil_torres(W, [(500, 260, 62, 0.3), (250, 180, 26, 0.3), (60, 120, 20, 0.3)], 1305)        # segunda fileira, mais longe e mais pálida
im2, m2 = formacao(W, H, alt2, ARENITO[4:13], ARENITO[11:15], 1307)
mistura(im2, (214, 160, 128), 0.32)
fundo = (im[..., 3] == 0) & (im2[..., 3] > 0); im[fundo] = im2[fundo]
mistura(im, (220, 164, 124), np.clip(0.18 - (y / H) * 0.10, 0, 1))
neb = np.clip((y - 62) / 20, 0, 1) * (0.6 + 0.4 * fbm(x / 30, y / 8, 1309, 3))        # pé afundando na névoa
pinta(im, (im[..., 3] > 0) & (neb > bayer(H, W) * 0.8 + 0.18), dith(neb * 0.7 + 0.2, NUVEM[9:15]))
P.camada("paredao", im, -320, -128, 0.1, 0.45, -94, ext=120)

# ---- mesas e torres de arenito: o grupo da esquerda fica contra o sol (silhuetas violáceas com o contorno em
#      fogo), a mesa da direita pega o sol de lado
W, H = 640, 164; x, y = malha(W, H)
mt = torres_masc(W, H, [(-6, 60, 136, 0.25, 0.02, 0.28), (40, 30, 152, 0.45, -0.03, 0.30), (78, 20, 126, 0.55, 0.05, 0.3),
                         (108, 30, 108, 0.3, 0.0, 0.36), (152, 64, 86, 0.18, 0.0, 0.42), (204, 16, 70, 0.7, 0.06, 0.4),
                         (240, 56, 44, 0.2, 0.0, 0.5), (282, 26, 26, 0.3, 0.0, 0.5)], 1401)
im, m = formacao(W, H, mt, np.concatenate([VIOLETA[1:7], ARENITO[4:6]]), np.concatenate([ARENITO[9:13], NUVEM[13:16]]), 1403, contraluz=True)
# névoa de contraluz: as torres mais perto do sol somem no brilho dourado
dsol = np.hypot(x - 196, y - 60)                                                     # sol nessa textura (aprox.)
mistura(im, (226, 170, 120), np.clip(0.06 + 0.42 * np.exp(-dsol / 90) + np.clip((y - 90) / 70, 0, 1) * 0.25, 0, 0.7))
mR = torres_masc(W, H, [(560, 80, 72, 0.12, 0.0, 0.45), (616, 46, 92, 0.3, -0.04, 0.4), (500, 22, 52, 0.5, 0.05, 0.5), (660, 60, 70, 0.15, 0, 0.4)], 1405)
imR, mR = formacao(W, H, mR, ARENITO[2:12], ARENITO[9:15], 1407)
mistura(imR, (214, 150, 118), np.clip(0.22 + np.clip((y - 100) / 64, 0, 1) * 0.3, 0, 1))
im[mR] = imR[mR]
neb = np.clip((y - 116) / 40, 0, 1) * (0.6 + 0.4 * fbm(x / 30, y / 8, 1409, 3))
pinta(im, (im[..., 3] > 0) & (neb > bayer(H, W) * 0.8 + 0.18), dith(neb * 0.6 + 0.3, NUVEM[9:15]))
P.camada("mesas", im, -320, -210, 0.13, 0.5, -91, ext=120)

# ---- névoa dourada rasteira na base das mesas
P.camada("nevoa_meio", faixa_nuvens(1024, 30, NUVEM[9:16], 1451, 0.3, 7.0), 0, -106, 0.2, 0.5, -89, 5.0)

# ================================================================ 3. planície ao fundo (onde as máquinas andam)
W, H = 700, 66; x, y = malha(W, H); im = vazio(W, H)
HZ = 30                                                                             # linha do horizonte na textura
X = x - 350
hz = HZ + (fbm(x / 60, x * 0, 1501, 3) - 0.5) * 3
chao_m = y > hz
prof = np.clip((y - hz) / (H - HZ), 0, 1)                                           # 0 longe, 1 perto
n1 = fbm(x / 50, y / 5, 1503, 4); n2 = fbm(x / 12, y / 2.2, 1505, 3)
sombra_n = fbm(x / 90, y / 10, 1507, 3)                                             # sombras de nuvem correndo pela planície
v = 0.30 + prof * 0.10 + (n1 - 0.5) * 0.30 + (n2 - 0.5) * 0.14 - np.clip(sombra_n - 0.55, 0, 1) * 0.9 + 0.20 * np.exp(-np.abs(X + 110) / 140) * (1 - prof)
pinta(im, chao_m, dith(v, TERRA[3:13]))
# faixas de capim dourado riscadas na horizontal (mais finas ao longe)
cap = chao_m & (fbm(x / 30, y / (1.2 + prof * 2.5), 1509, 3) > 0.58)
pinta(im, cap, dith(0.35 + prof * 0.25 + (n2 - 0.5) * 0.5 - np.clip(sombra_n - 0.55, 0, 1), CAPIM[3:9]))
# moitas e pedras escuras salpicadas, com a sombra pra direita
rs = np.random.RandomState(1511)
for i in range(160):
    px_, py_ = rs.uniform(0, W), rs.uniform(HZ + 1, H)
    pr = (py_ - HZ) / (H - HZ); r = 0.6 + pr * 2.2
    mm = (np.hypot((x - px_) / (r * 1.6), (y - py_) / r) < 1) & chao_m
    pinta(im, mm, TERRA[2 + int(pr * 2)]); pinta(im, mm & (x < px_ - r * 0.4) & (y < py_), CAPIM[5])
# serras baixas e escuras em cima do horizonte (cristas de rocha quebrada, como dentes)
crista = np.zeros(W)
for (cx_, lg, al) in [(70, 130, 15), (190, 70, 9), (300, 40, 5), (560, 90, 8), (650, 70, 12)]:
    crista = np.maximum(crista, al * np.clip(1 - np.abs(np.arange(W) - cx_) / (lg / 2), 0, 1) ** 0.5)
crista = crista * (0.55 + 0.45 * np.abs(np.sin(np.arange(W) / 3.1) + fbm(np.arange(W) / 5, np.arange(W) * 0, 1513, 2)))
cm = (y > hz - crista[None, :]) & (y <= hz + 2) & (crista[None, :] > 1)
fc = fbm(x / 5, y / 9, 1515, 3)
pinta(im, cm, dith(0.20 + (fc - 0.5) * 0.4 + np.where(np.gradient(fc, axis=1) > 0, 0.12, -0.04), TERRA[1:9]))
pinta(im, cm & ~np.roll(cm, 1, 1), CAPIM[6]); pinta(im, cm & ~np.roll(cm, 1, 0), TERRA[9])
mistura(im, (214, 152, 112), np.clip(0.38 - prof * 0.40, 0, 1))                     # ar dourado sobre a planície ao longe
P.camada("planicie", im, -350, -130, 0.3, 0.85, -86, ext=120)

# ================================================================ 4. rochedos laranja na frente (laterais) e capim seco
def rochedo(im, x, y, blocos, sd, escala=1.0):
    """um rochedo de arenito arredondado (blocos empilhados tipo cogumelo/chaminé), aceso pelo sol baixo da
    esquerda: face esquerda laranja-viva, direita na sombra vermelho-violácea, estratos, alvéolos de erosão
    (tafoni) e a base escura. blocos: (cx, cy, rx, ry, p)"""
    H_, W_ = y.shape; dono = np.full((H_, W_), -1); nx_ = np.zeros((H_, W_)); ny_ = np.zeros((H_, W_)); nz_ = np.ones((H_, W_))
    det = fbm(x / 5, y / 5, sd, 3); det2 = fbm(x / 13, y / 9, sd + 1, 3)
    for i, (cx_, cy_, rx, ry, pw) in enumerate(blocos):
        ang = np.arctan2(y - cy_, x - cx_)
        irreg = 1 + 0.22 * (fbm(np.cos(ang) * 1.6 + 5, np.sin(ang) * 1.6 + 5, sd + 7 + i, 3) - 0.5) * 2 + (det - 0.5) * 0.10
        dx_, dy_ = (x - cx_) / (rx * irreg), (y - cy_) / (ry * irreg)
        f_ = np.abs(dx_) ** pw + np.abs(dy_) ** pw
        mm = (f_ < 1) & (y < CH + 1)
        if not mm.any(): continue
        gx_ = np.sign(dx_) * np.abs(dx_) ** (pw - 1) / rx; gy_ = np.sign(dy_) * np.abs(dy_) ** (pw - 1) / ry
        gn = np.hypot(gx_, gy_) + 1e-6
        k = np.clip(f_, 0, 1) ** 0.9
        nx_ = np.where(mm, gx_ / gn * k, nx_); ny_ = np.where(mm, gy_ / gn * k, ny_)
        nz_ = np.where(mm, np.sqrt(np.clip(1 - k * k, 0, 1)), nz_); dono = np.where(mm, i, dono)
    m = dono >= 0
    # facetas: a pedra quebra em planos (a normal ganha degraus de um ruído grosso)
    fac = np.floor(fbm(x / 9, y / 7, sd + 2, 2) * 5) / 5 - 0.5
    nx_ = nx_ + fac * 0.45
    L = np.array([-0.88, -0.30, 0.38]); L = L / np.linalg.norm(L)
    lam = (nx_ * L[0] + ny_ * L[1] + nz_ * L[2]) / np.sqrt(nx_ ** 2 + ny_ ** 2 + nz_ ** 2)
    est_v = (y + det2 * 6) / (3.6 * escala); est = (est_v - np.floor(est_v)) < 0.25
    tom = np.random.RandomState(sd).rand(512)[(np.floor(est_v).astype(int)) % 512] - 0.5
    v = 0.18 + np.clip(lam, 0, 1) ** 0.9 * 0.90 + (det - 0.5) * 0.14 + tom * 0.10 - est * 0.06
    pinta(im, m, dith(v, ARENITO, 0.8))
    sombra = m & (lam < 0.10)
    pinta(im, sombra, dith(0.25 + (det - 0.5) * 0.4 + tom * 0.3 + np.clip(-ny_, 0, 1) * 0.2, VIOLETA[1:8]))
    quique = m & (ny_ > 0.55) & (lam < 0.2)                                             # luz laranja rebatida do chão por baixo
    pinta(im, quique & (bayer(H_, W_) < 0.5), QUENTE[2])
    fenda = m & linha(fbm(x / 3, y / 20, sd + 5, 2) - 0.5, 0.3) & (fbm(x / 16, y / 16, sd + 6, 2) > 0.76)
    pinta(im, fenda, VIOLETA[1]); pinta(im, np.roll(fenda, -1, 1) & m & ~fenda & (lam > 0.2), ARENITO[13])
    tafoni = m & (fbm(x / 5, y / 3.5, sd + 3, 2) > 0.80) & (lam > 0.15) & (lam < 0.7)
    pinta(im, tafoni, ARENITO[2]); pinta(im, np.roll(tafoni, -1, 0) & m & ~tafoni, ARENITO[12])
    junta = m & (np.roll(dono, 1, 0) != dono) & (np.roll(dono, 1, 0) >= 0)
    pinta(im, junta, VIOLETA[0])
    aro = m & (~np.roll(m, 1, 1) | ~np.roll(m, 1, 0)) & (lam > 0.0)
    pinta(im, aro, ARENITO[14])
    return m


def capim(im, x, y, base_y, x0, x1, dens, alt_max, sd, vento=0.0):
    """tufos de capim seco: folhas finas que saem da base inclinadas, ponta clara contra o sol"""
    rs = np.random.RandomState(sd); H_, W_ = y.shape
    for i in range(int((x1 - x0) * dens)):
        bx = rs.uniform(x0, x1); by = base_y(bx) + rs.uniform(-1, 2)
        for j in range(rs.randint(3, 7)):
            h_ = rs.uniform(0.4, 1.0) * alt_max; inc = rs.uniform(-0.6, 0.6) + vento
            for t in range(int(h_)):
                px_ = int(bx + inc * t + vento * (t / h_) ** 2 * 3); py_ = int(by - t)
                if 0 <= px_ < W_ and 0 <= py_ < H_:
                    c = CAPIM[min(9, 2 + int(t / h_ * 7) + (1 if inc < 0 else 0))]
                    im[py_, px_] = [*c, 255]


W, H = 980, 170; X0, Y0 = -490, -246                                               # mundo = textura + (X0, Y0)
x, y = malha(W, H); X = x + X0; Y = y + Y0; im = vazio(W, H)
CH = -76                                                                            # pé dos rochedos (onde começa o chão)
grupos = {   # (só |x| < 360 aparece: camada f = 0.5 com a câmera de -240 a 240)
    # direita: matacões baixos perto da arena; mais pra fora uma chaminé alta com a pedra-chapéu e um maciço de blocos
    "dir": [(198, CH - 5, 12, 6, 2.4), (220, CH - 8, 18, 9, 2.6), (248, CH - 11, 22, 12, 2.3), (244, CH - 24, 12, 8, 2.6),
            (282, CH - 18, 26, 19, 2.2), (300, CH - 40, 18, 16, 2.4), (296, CH - 58, 12, 8, 2.8),
            (334, CH - 26, 30, 27, 2.1), (346, CH - 62, 14, 34, 2.8), (344, CH - 100, 25, 7, 3.6), (362, CH - 40, 22, 40, 2.2)],
    # esquerda: blocos arredondados baixos e, na ponta, as pedras equilibradas e um maciço alto
    "esq": [(-196, CH - 5, 12, 6, 2.4), (-218, CH - 9, 20, 10, 2.4), (-250, CH - 13, 22, 14, 2.2), (-282, CH - 20, 22, 20, 2.3),
            (-280, CH - 44, 13, 8, 2.8), (-312, CH - 30, 24, 30, 2.2), (-316, CH - 66, 18, 10, 3.0), (-314, CH - 84, 11, 8, 2.4),
            (-344, CH - 50, 16, 50, 2.6), (-346, CH - 106, 26, 7, 3.6), (-362, CH - 30, 24, 30, 2.1)],
}
mr = np.zeros((H, W), bool)
for k, (nome, bl) in enumerate(grupos.items()):
    for i, b in enumerate(sorted(bl, key=lambda b: b[1])):                          # de trás (alto) pra frente
        mr |= rochedo(im, X, Y, [b], 1601 + k * 50 + i)
# sombra das rochas no chão à direita e o pé escuro
pinta(im, mr & (Y > CH - 4), VIOLETA[1])
base_capim = lambda bx: CH - 1
capim(im, x, y, lambda bx: CH - Y0 - 1, 0, 300, 0.35, 9, 1611, 0.3)
capim(im, x, y, lambda bx: CH - Y0 - 1, 680, 980, 0.35, 9, 1613, 0.3)
P.camada("rochas", im, X0, Y0, 0.5, 1.0, -60)

# ---- tufos de capim balançando no vento (animados) no pé dos rochedos
def tufo(q, n, sd, larg=22, alt_=16):
    w, h = larg, alt_ + 2; im = vazio(w, h); rs = np.random.RandomState(sd)
    ph = q * 2 * np.pi / n
    for j in range(16):
        bx = rs.uniform(3, w - 3); hh = rs.uniform(0.45, 1.0) * alt_; inc = rs.uniform(-0.35, 0.35); fase = rs.uniform(0, 1)
        sway = 0.9 + 0.7 * np.sin(ph + fase * 1.5) + 0.3 * np.sin(2 * ph + fase * 4)
        for t in range(int(hh)):
            u = t / hh
            px_ = int(round(bx + inc * t + sway * u * u * 4)); py_ = int(h - 1 - t)
            if 0 <= px_ < w: im[py_, px_] = [*CAPIM[min(9, 2 + int(u * 7) + (1 if (inc + sway * u) < 0.6 else 0))], 255]
        if rs.rand() < 0.5:                                                         # espiga de semente
            px_ = int(round(bx + inc * hh + sway * 4)); py_ = int(h - 1 - hh)
            for d in range(3):
                if 0 <= px_ + d < w and 0 <= py_ - d // 2 < h: im[py_ - d // 2, px_ + d] = [*CAPIM[8], 255]
    return im
P.anim("tufo", [tufo(q, 8, 1621) for q in range(8)], 6,
       [(-214, CH - 17, 0), (-266, CH - 17, 3), (-336, CH - 17, 5), (184, CH - 17, 2), (240, CH - 17, 6), (316, CH - 17, 1)], 0.5, 1.0, -57)

# ================================================================ 5. chão: terra vermelha rachada, pedras, capim e a marca de pouso
X, Z, f, yy = plano(); Hc, Wc = X.shape; rs = np.random.RandomState(17)
n = fbm(X / 120, Z / 120, 1701); n2 = fbm(X / 16, Z / 22, 1703, 3); n3 = fbm(X / 45, Z / 60, 1705, 3)
# rachaduras poligonais (voronoi no plano do chão): placas de barro seco
def voronoi(X, Z, passo, sd, area=(-1700, 1700, -200, 760)):
    r_ = np.random.RandomState(sd); nx = int((area[1] - area[0]) / passo); nz = int((area[3] - area[2]) / passo)
    pts = np.array([(area[0] + (i + r_.uniform(0.1, 0.9)) * passo, area[2] + (j + r_.uniform(0.1, 0.9)) * passo) for i in range(nx) for j in range(nz)])
    d1 = np.full(X.shape, 1e9); d2 = np.full(X.shape, 1e9); idx = np.zeros(X.shape, int)
    for k, (px_, pz_) in enumerate(pts):
        d = np.hypot(X - px_, (Z - pz_) * 1.0)
        menor = d < d1
        d2 = np.where(menor, d1, np.minimum(d2, d)); idx = np.where(menor, k, idx); d1 = np.minimum(d1, d)
    return d2 - d1, idx
borda_v, cel = voronoi(X, Z, 64, 1707)
larg_r = 2.2 / f                                                                    # largura da racha no mundo (fica 1-2 px na tela)
racha = borda_v < larg_r * (0.6 + 0.8 * n2)
tom = np.random.RandomState(3).rand(100000)[cel % 100000] - 0.5
luz_sol = np.clip(0.5 - X / 1400, 0, 1) * 0.12                                     # o sol vem da esquerda
v = 0.38 + tom * 0.10 + (n - 0.5) * 0.30 + (n2 - 0.5) * 0.18 + luz_sol + np.clip(Z - 380, 0, 400) / 1800 - np.clip(-Z, 0, 200) / 900
v = v - np.clip(fbm(X / 260, Z / 200, 1709, 3) - 0.56, 0, 1) * 0.8               # sombras grandes de nuvem
v = v + np.clip(fbm(X / 150, Z / 90, 1721, 3) - 0.58, 0, 1) * 0.9 * (Z < 300)     # manchas de sol quente na frente
base = dith(v, TERRA)
lado = racha & ~np.roll(racha, -1, 0)
base[np.roll(racha, 1, 0) & ~racha] = dith(v + 0.12, TERRA)[np.roll(racha, 1, 0) & ~racha]   # lábio de lá da racha pega luz
base[racha] = TERRA[1]
# areia fina soprada em ondinhas no fundo e nas bordas
ond = (np.sin(X / 9 + n3 * 9) > 0.7) & (Z > 300) & (n3 > 0.5)
base[ond] = TERRA[10]
# capim dourado: tufos mais densos nas bordas da arena e no fundo; folhas sobem algumas linhas (perspectiva)
borda_a = np.clip((np.abs(X) - 260) / 420, 0, 1) + np.clip((Z - 330) / 300, 0, 0.9)
cap_d = fbm(X / 70, Z / 70, 1711, 3) * 0.8 + borda_a * 0.55
# campos de capim seco (textura de folhas deitadas pelo vento) nas bordas e no fundo
campo = cap_d > 0.80
fol = fbm(X / 30, Z / 6, 1712, 3) * 0.6 + fbm(X / 6, Z / 3, 1714, 2) * 0.4
vc = 0.30 + (fol - 0.5) * 0.9 + luz_sol * 2 - np.clip(fbm(X / 260, Z / 200, 1709, 3) - 0.56, 0, 1) * 1.2 + np.clip(Z - 300, 0, 400) / 1600
base[campo] = dith(vc, CAPIM[1:9])[campo]
for i in range(2600):
    c_ = rs.randint(0, Wc); r_ = rs.randint(14, Hc)
    if cap_d[r_, c_] < 0.64 + rs.rand() * 0.25: continue
    hh = int(1 + f[r_, 0] * 4.5 * rs.uniform(0.5, 1.0))
    for j in range(rs.randint(2, 5)):
        inc = rs.uniform(-0.5, 0.8)
        for t in range(hh):
            cc = int(c_ + j * 2 - 3 + inc * t); rr = r_ - t
            if 0 <= cc < Wc and 0 <= rr < Hc:
                base[rr, cc] = CAPIM[min(9, 1 + int(t / max(hh, 1) * 5) + (2 if X[r_, c_] < -200 else 0) + (1 if t == hh - 1 else 0))]
# pedras soltas: lado esquerdo aceso, sombra comprida pra direita
for i in range(260):
    px_, pz_ = rs.uniform(-1500, 1500), rs.uniform(-140, 700)
    if abs(px_) < 220 and pz_ < 200 and rs.rand() < 0.75: continue                   # o meio da arena fica mais limpo
    r_ = rs.uniform(3, 9) * (1.6 if abs(px_) > 400 else 1)
    d = np.hypot((X - px_) / r_, (Z - pz_) / (r_ * 0.7))
    sm = (np.hypot((X - px_ - r_ * 1.3) / (r_ * 1.8), (Z - pz_) / (r_ * 0.6)) < 1) & (d >= 1)
    base[sm] = TERRA[2]
    pm = d < 1
    base[pm] = dith(0.55 - (X - px_) / r_ * 0.35 + (n2 - 0.5) * 0.3, ARENITO[3:12])[pm]
# marca de pouso: fissuras de energia num círculo, anel de sinalizadores enterrados e quatro setas de pouso
ZC = 70.0
R = np.hypot(X, (Z - ZC)); A = np.arctan2(Z - ZC, X)
bv2, cel2 = voronoi(X, Z, 44, 1713, (-260, 260, -160, 320))
fiss = (bv2 < 1.4 / f) & (R < 150) & (R > 24) & (fbm(X / 40, Z / 40, 1715, 2) > 0.56)
raio_ = np.zeros(X.shape, bool)
for k in range(7):                                                                  # rachas principais saindo do centro
    a0 = k * 2 * np.pi / 7 + 0.3
    torto = a0 + (fbm(R / 30, R * 0 + k, 1717 + k, 2) - 0.5) * 0.5
    dl = np.abs(np.angle(np.exp(1j * (A - torto)))) * R
    raio_ |= (dl < 1.3 / f) & (R < 196) & (R > 10)
anel_m = (np.abs(R - 205) < 1.0 / f + 0.6)
base[(np.abs(R - 205) < 7) & ~anel_m] = dith(0.30 + (n2 - 0.5) * 0.4, TERRA[2:9])[(np.abs(R - 205) < 7) & ~anel_m]  # trilha batida do anel
luzes = np.zeros(X.shape, bool); placas = np.zeros(X.shape, bool)
for k in range(14):                                                                 # sinalizadores: placa de metal com a lente no meio
    a = k * 2 * np.pi / 14
    px_, pz_ = np.cos(a) * 205, ZC + np.sin(a) * 205
    d = np.hypot(X - px_, (Z - pz_) * 1.3)
    placas |= d < 11; luzes |= d < 4.5
setas = np.zeros(X.shape, bool)
for a in (0, np.pi / 2, np.pi, -np.pi / 2):                                        # setas de pouso (chevrons gastos) apontando pro centro
    u_ = (X * np.cos(a) + (Z - ZC) * np.sin(a)); w_ = (-X * np.sin(a) + (Z - ZC) * np.cos(a))
    for off in (232, 252):
        setas |= (np.abs(u_ - off - np.abs(w_) * 0.7) < 4) & (np.abs(w_) < 20) & (fbm(X / 12, Z / 12, 1719, 2) > 0.36)
base[placas] = dith(0.35 + (n2 - 0.5) * 0.4 - X / 2000, CASCO[2:9])[placas]
base[placas & ~np.roll(placas, 1, 0)] = CASCO[10]
qs = []
sulco = fiss | raio_ | anel_m
for nv, (cs, cl) in enumerate([("2a120c", "3c3634"), ("8c3408", "c4600e"), ("e88a1c", "ffc040"), ("fff0b4", "ffffff")]):
    b = base.copy()
    if nv >= 2:                                                                       # brilho vazando em volta das fissuras
        halo = (np.roll(sulco, 1, 0) | np.roll(sulco, -1, 0) | np.roll(sulco, 1, 1) | np.roll(sulco, -1, 1)) & ~sulco & ~placas
        b[halo & (bayer(Hc, Wc) < (0.35 if nv == 2 else 0.7))] = AMBAR[2 if nv == 2 else 3]
    b[setas & ~sulco] = hexs("5a2810 8a4a1c c8781e f8c04c")[nv]
    b[sulco] = hexs(cs)[0]; b[luzes] = hexs(cl)[0]
    if nv >= 1: b[luzes & (bayer(Hc, Wc) < 0.25 * nv)] = AMBAR[min(6, 3 + nv)]
    qs.append(b)
P.chao(qs)

# ================================================================ 6. a frota: naves colossais inventadas
L_SOL = np.array([-0.82, 0.06, 0.56]); L_SOL = L_SOL / np.linalg.norm(L_SOL)


def casco(im, x, y, x0, x1, topo, fundo, sd, nariz_luz=0.10, faixas=(0.30, 0.55, 0.80), quente=0.0):
    """casco alongado (nariz à esquerda): sombreamento de cilindro deitado pelo sol baixo da esquerda,
    faixas de painéis que seguem o perfil, emendas verticais, greebles, aro aceso em cima, luz rebatida
    da planície (laranja) na barriga.  topo/fundo: funções de u (0 no nariz, 1 na popa) -> y"""
    u = np.clip((x - x0) / (x1 - x0), 0, 1)
    yt, yb = topo(u), fundo(u)
    m = (x >= x0) & (x <= x1) & (y >= yt) & (y <= yb)
    sv = np.clip((y - yt) / np.maximum(yb - yt, 1), 0, 1)
    ny = 2 * sv - 1; nz = np.sqrt(np.clip(1 - ny * ny, 0, 1))
    dyt = np.gradient(yt, axis=1); dyb = np.gradient(yb, axis=1)
    nx = np.clip(-(dyb - dyt) * 0.8, -1, 1) - np.exp(-u * (x1 - x0) / 8) * 0.8     # onde o casco engorda ele olha pra esquerda
    nn = np.sqrt(nx * nx + ny * ny + nz * nz); nx, ny, nz = nx / nn, ny / nn, nz / nn
    lam = nx * L_SOL[0] + ny * L_SOL[1] + nz * L_SOL[2]
    g = fbm(x / 5, y / 3, sd, 2)
    v = 0.14 + np.clip(lam, 0, 1) * 0.46 + (0.5 - sv) * 0.36 - np.clip(ny - 0.55, 0, 1) * 0.30 + (g - 0.5) * 0.08 + quente
    # painéis: faixas ao longo do perfil e emendas verticais desencontradas por faixa
    banda = np.digitize(sv, faixas)
    rs = np.random.RandomState(sd)
    sem = np.zeros(m.shape, bool)
    for b in range(len(faixas) + 1):
        xs_ = np.cumsum(rs.randint(5, 19, 60)) + x0 + rs.randint(0, 8)
        for xx_ in xs_:
            if xx_ < x1: sem |= (banda == b) & (np.abs(x - xx_) < 0.5)
    tom = rs.rand(4096)[((np.floor(x / 7) * 31 + banda * 977).astype(int)) % 4096] - 0.5
    v = v + tom * 0.07
    linha_f = np.zeros(m.shape, bool)
    for fz in faixas: linha_f |= np.abs(sv - fz) * np.maximum(yb - yt, 1) < 0.5
    v = np.where(linha_f | sem, v - 0.12, v)
    v = np.where(np.roll(linha_f, 1, 0) & ~linha_f, v + 0.06, v)                       # borda de baixo da emenda pega luz
    pinta(im, m, dith(v, CASCO, 0.7))
    # greebles: plaquinhas e caixas na lateral
    for k in range(int((x1 - x0) * 0.35)):
        gx_ = rs.uniform(x0 + 4, x1 - 4); uu = (gx_ - x0) / (x1 - x0)
        ytk, ybk = float(topo(np.array(uu))), float(fundo(np.array(uu)))
        gy_ = rs.uniform(ytk + 1, ybk - 1); w_ = rs.randint(1, 5); h_ = rs.randint(1, 3)
        gm = m & (np.abs(x - gx_) < w_ / 2 + 0.5) & (y >= gy_) & (y < gy_ + h_)
        lv = np.clip(lam, 0, 1) * 0.5 + 0.2
        pinta(im, gm, CASCO[int(np.clip((lv.mean() if gm.any() else 0.3) * 13 + rs.choice([-2, 2]), 0, 13))])
    # aro de sol em cima e no nariz; barriga com o laranja da planície
    pinta(im, m & ~np.roll(m, 1, 0) & (u < 0.75), CASCO[12]); pinta(im, m & ~np.roll(m, 1, 1), CASCO[13])
    bar = m & (sv > 0.86)
    pinta(im, bar & (bayer(*m.shape) < 0.55), QUENTE[2]); pinta(im, m & ~np.roll(m, -1, 0), QUENTE[3])
    return m, sv, u


def janelas_fila(im, m, x, y, x0, x1, topo, fundo, s_, passo, cor, sd, falta=0.3):
    """fileira de janelinhas acesas ao longo do casco (na altura relativa s_)"""
    rs = np.random.RandomState(sd); pts = []
    for xx_ in np.arange(x0 + 3, x1 - 3, passo):
        if rs.rand() < falta: continue
        uu = (xx_ - x0) / (x1 - x0); yy_ = float(topo(np.array(uu))) + s_ * (float(fundo(np.array(uu))) - float(topo(np.array(uu))))
        xi, yi = int(xx_), int(yy_)
        if 0 <= yi < im.shape[0] and 0 <= xi < im.shape[1] and m[yi, xi]:
            im[yi, xi] = [*cor, 255]; pts.append((xi, yi))
    return pts


def quadros_flutuando(base, n, amp, extra):
    """quadros da nave pairando: sobe e desce 'amp' px num ciclo e chama extra(im, q) pras luzes"""
    Q = []
    for q in range(n):
        im = base.copy(); extra(im, q)
        dy = int(round(np.sin(2 * np.pi * q / n) * amp))
        im = np.roll(im, dy, 0); Q.append(im)
    return Q


def luz_ponto(im, px_, py_, cor, cruz=False):
    h_, w_ = im.shape[:2]
    for (dx, dy) in ([(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)] if cruz else [(0, 0)]):
        if 0 <= py_ + dy < h_ and 0 <= px_ + dx < w_: im[py_ + dy, px_ + dx] = [*cor, 255]


def motor(im, cx_, cy_, r, nivel, pal):
    """bocal de motor visto de lado: anel escuro e o brilho que pulsa (nivel 0..1)"""
    x, y = malha(im.shape[1], im.shape[0])
    d = np.hypot((x - cx_) * 1.6, y - cy_)
    pinta(im, d < r + 1, CASCO[1])
    pinta(im, d < r, pal[3 + int(nivel * 2)]); pinta(im, d < r * 0.55, pal[5 + int(nivel)])
    cauda = (x > cx_) & (np.abs(y - cy_) < r * (1 - (x - cx_) / (r * (5 + nivel * 4)))) & (x < cx_ + r * (5 + nivel * 4))
    pinta(im, cauda & (bayer(*x.shape) < 0.5 + nivel * 0.3), pal[4])
    pinta(im, cauda & (np.abs(y - cy_) < r * 0.35) & (x < cx_ + r * 3), pal[5])


naves_chegada = []                                                                  # dados da abertura (salto) de cada nave

# ---- C: o tridente distante (bem pequeno, quase sumindo na névoa)
W, H = 76, 22; x, y = malha(W, H); im = vazio(W, H)
m, sv, u = casco(im, x, y, 6, 62, lambda u: 9 - 3.5 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.8), lambda u: 12 + 3 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.8), 1801)
for (dy, ln) in ((-5, 16), (5, 12)):                                                # dentes do tridente na frente
    pm = (x > 2) & (x < 2 + ln) & (np.abs(y - 10.5 - dy * (1 - (x - 2) / 40)) < 1)
    pinta(im, pm, CASCO[6]); pinta(im, pm & (x < 4), CASCO[11])
traco(im, (40, 5), (44, 1), CASCO[7]); traco(im, (48, 6), (49, 2), CASCO[5])
mistura(im, (210, 168, 140), 0.55)
def luzes_c(im, q):
    motor(im, 63, 10.5, 2, (q % 4) / 3 > 0.5, AMBAR)
    if q % 8 < 2: luz_ponto(im, 3, 6, VERMELHO[4])
C_Q = quadros_flutuando(im, 16, 1, luzes_c)
P.anim("nave_c", C_Q, 4, [(-46, -146, 0)], 0.05, 0.3, -98)
naves_chegada.append(dict(tex=["nave_c.png"], nariz=[-46 + 2, -146 + 10], comp=62, alt=6, f=0.05, fy=0.3, z=-98, t=0.25, forca=0.35))

# ---- A: a agulha com anel giratório no meio (longe, na névoa)
W, H = 214, 50; x, y = malha(W, H); CY = 24
topoA = lambda u: CY - (1.2 + 5.5 * np.clip(u / 0.72, 0, 1) ** 0.9) * (u < 0.86) - 7 * (u >= 0.86) - (u > 0.6) * (u < 0.66) * 2.5
fundoA = lambda u: CY + (0.8 + 4.5 * np.clip(u / 0.72, 0, 1) ** 0.9) * (u < 0.86) + 6 * (u >= 0.86) + (u > 0.6) * (u < 0.66) * 2.5
imA = vazio(W, H)
mA, svA, uA = casco(imA, x, y, 4, 196, topoA, fundoA, 1811, faixas=(0.35, 0.65))
# torres e antenas assimétricas em cima da popa, quilha embaixo
for (tx, alt_, lg) in ((150, 8, 6), (162, 12, 4), (176, 6, 9)):
    tm = (np.abs(x - tx) < lg / 2) & (y < CY - 6) & (y > CY - 6 - alt_)
    pinta(imA, tm, dith(0.4 - (x - tx) / lg * 0.3 + 0.1, CASCO[3:12])); pinta(imA, tm & (x < tx - lg / 2 + 1), CASCO[12])
traco(imA, (162, CY - 18), (162, CY - 26), CASCO[8]); traco(imA, (176, CY - 12), (179, CY - 17), CASCO[7])
quilha = (x > 120) & (x < 190) & (y > CY + 5) & (y < CY + 5 + (x - 120) / 70 * 6) & (x < 190)
pinta(imA, quilha, dith(0.2 + (x - 120) / 300, CASCO[1:7]))
janelas_fila(imA, mA, x, y, 30, 190, topoA, fundoA, 0.42, 3, AMBAR[4], 1813, 0.35)
def luzes_a(im, q, n=16):
    # anel girando: elipse vertical em volta da cintura; os módulos andam 1/6 de volta por ciclo
    cx_, cy_, rx, ry = 128, CY, 5, 19
    tt = np.linspace(0, 2 * np.pi, 220)
    for t_ in tt:                                                                      # metade de trás do anel (atrás do casco)
        if np.cos(t_) < 0:
            px_, py_ = int(cx_ + rx * np.cos(t_)), int(cy_ + ry * np.sin(t_))
            if 0 <= py_ < H and not (mA[py_, px_]): im[py_, px_] = [*CASCO[3], 255]
    for t_ in tt:
        if np.cos(t_) >= 0:
            px_, py_ = int(cx_ + rx * np.cos(t_)), int(cy_ + ry * np.sin(t_))
            if 0 <= py_ < H:
                im[py_, px_] = [*CASCO[9 if np.sin(t_) < 0 else 6], 255]
                if px_ + 1 < W: im[py_, px_ + 1] = [*CASCO[4], 255]
    for k in range(6):                                                                 # módulos do anel
        t_ = k * 2 * np.pi / 6 + (q / n) * 2 * np.pi / 6
        px_, py_ = int(round(cx_ + rx * np.cos(t_))), int(round(cy_ + ry * np.sin(t_)))
        frente = np.cos(t_) >= 0
        if not frente and 0 <= py_ < H and mA[py_, px_]: continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0):
                if 0 <= py_ + dy < H: im[py_ + dy, px_ + dx] = [*CASCO[11 if (frente and np.sin(t_) < 0) else (7 if frente else 4)], 255]
        if frente and 0 <= py_ < H: im[py_, px_] = [*CIANO[4], 255]
    pul = 0.5 - 0.5 * np.cos(2 * np.pi * q / 4)
    for k, my in enumerate((CY - 3, CY + 2)):
        motor(im, 197, my, 2.4, pul, AMBAR)
    if q % 8 < 1: luz_ponto(im, 5, CY, hexs("ffffff")[0], True)
    if (q + 4) % 8 < 1: luz_ponto(im, 162, CY - 26, VERMELHO[4])
A_Q = quadros_flutuando(imA, 16, 1, luzes_a)
for qd in A_Q: mistura(qd, (204, 160, 140), 0.34)
P.anim("nave_a", A_Q, 4, [(-206, -180, 0)], 0.06, 0.3, -97)
naves_chegada.append(dict(tex=["nave_a.png", "brilho_a.png"], nariz=[-206 + 4, -180 + CY], comp=192, alt=12, f=0.06, fy=0.3, z=-97, t=0.75, forca=0.6))

# ---- B: a baleia de nervuras (casco curvo de concha, cabeça redonda, cauda partida com motores ciano)
W, H = 214, 70; x, y = malha(W, H); CYB = 34
cabeca = lambda u: np.sqrt(np.clip(1 - (1 - np.clip(u / 0.14, 0, 1)) ** 2, 0, 1))           # nariz arredondado (quarto de círculo)
topoB = lambda u: CYB - 2 - 21 * cabeca(u) * (1 - 0.75 * np.clip((u - 0.45) / 0.55, 0, 1) ** 1.3)
fundoB = lambda u: CYB + 2 + 12 * cabeca(u) ** 1.5 * (1 - 0.8 * np.clip((u - 0.5) / 0.5, 0, 1) ** 1.2)
imB = vazio(W, H)
mB, svB, uB = casco(imB, x, y, 6, 192, topoB, fundoB, 1831, faixas=(0.22, 0.5, 0.76))
# nervuras: costelas curvas atravessando o casco (a borda da esquerda pega o sol)
for k, rx_ in enumerate(np.arange(38, 186, 9.5)):
    uu = (rx_ - 6) / 186
    curva = rx_ + 4 * np.sin((svB - 0.5) * np.pi) * (1 if k % 2 else 0.7)
    cm = mB & (np.abs(x - curva) < 0.8) & (svB > 0.04) & (svB < 0.94)
    pinta(imB, cm, CASCO[3]); pinta(imB, np.roll(cm, -1, 1) & mB & ~cm, CASCO[10])
# barbatanas da barriga e uma crista dorsal com a torre torta perto da cauda
for (fx_, fl) in ((70, 10), (112, 13), (150, 9)):
    fm = poli(x, y, [(fx_, fundoB(np.array((fx_ - 6) / 186)) - 1), (fx_ + fl, fundoB(np.array((fx_ + fl - 6) / 186)) - 1), (fx_ + fl + 6, fundoB(np.array((fx_ - 6) / 186)) + fl * 0.6)])
    pinta(imB, fm, dith(0.25 + (x - fx_) / 60, CASCO[1:8])); pinta(imB, fm & ~np.roll(fm, 1, 1), CASCO[9])
crista = poli(x, y, [(64, topoB(np.array(58 / 186)) + 1), (120, topoB(np.array(114 / 186)) + 1), (128, topoB(np.array(122 / 186)) - 5), (76, topoB(np.array(70 / 186)) - 3)])
pinta(imB, crista & ~mB, dith(0.45 - (x - 64) / 160, CASCO[3:12]))
torre = poli(x, y, [(140, topoB(np.array(134 / 186)) + 2), (152, topoB(np.array(146 / 186)) + 2), (157, 4), (150, 2), (146, 5)])
pinta(imB, torre & ~mB, dith(0.6 - (x - 140) / 20, CASCO[2:12])); pinta(imB, torre & ~np.roll(torre, 1, 1), CASCO[12])
traco(imB, (152, 3), (156, -4), CASCO[8]); traco(imB, (147, 5), (143, 0), CASCO[6])
# cauda partida em duas pás
for s_ in (-1, 1):
    pa = poli(x, y, [(186, CYB + s_ * 2), (206, CYB + s_ * 13), (210, CYB + s_ * 11), (194, CYB + s_ * 1)])
    pinta(imB, pa, dith(0.35 + (0.15 if s_ < 0 else -0.1) + (x - 186) / 80 + y * 0, CASCO[2:10]))
olho = np.hypot(x - 22, (y - CYB + 4) * 1.3) < 3                                    # vigia grande da ponte (âmbar)
pinta(imB, olho, AMBAR[3]); pinta(imB, olho & (x < 22) & (y < CYB - 4), AMBAR[5])
pjan = janelas_fila(imB, mB, x, y, 34, 180, topoB, fundoB, 0.36, 3, AMBAR[4], 1833, 0.25)
pjan += janelas_fila(imB, mB, x, y, 44, 176, topoB, fundoB, 0.62, 4, AMBAR[3], 1835, 0.45)
def luzes_b(im, q, n=16):
    pul = 0.5 - 0.5 * np.cos(2 * np.pi * q / 4)
    motor(im, 193, CYB - 5, 2.6, pul, CIANO); motor(im, 193, CYB + 5, 2.6, 1 - pul, CIANO)
    k = q % 8                                                                           # luz que corre na fileira de janelas
    for i, (px_, py_) in enumerate(pjan):
        if i % 8 == k: im[py_, px_] = [*AMBAR[6], 255]
    if q % 8 < 2: luz_ponto(im, 156, 0, VERMELHO[4], True)
    if (q + 4) % 16 < 1: luz_ponto(im, 8, CYB, hexs("ffffff")[0], True)
B_Q = quadros_flutuando(imB, 16, 1, luzes_b)
for qd in B_Q: mistura(qd, (210, 160, 136), 0.16)
P.anim("nave_b", B_Q, 4, [(36, -176, 5)], 0.09, 0.35, -93)
naves_chegada.append(dict(tex=["nave_b.png", "brilho_b.png"], nariz=[36 + 6, -176 + CYB], comp=200, alt=30, f=0.09, fy=0.35, z=-93, t=1.25, forca=0.8))

# ---- G: a nave-cidade colossal passando por cima (a barriga em gomos corta o alto da tela; o topo fica fora)
W, H = 820, 156; x, y = malha(W, H); imG = vazio(W, H); X1 = np.arange(W) + 0.5
SEGS = [172, 300, 418, 540, 660, 780, 900]
yb0 = 70 + X1 * 0.07
bojo = np.zeros(W); seg_i = np.full(W, -1)
for k in range(len(SEGS) - 1):
    a, b = SEGS[k], SEGS[k + 1]; t = np.clip((X1 - a) / (b - a), 0, 1); dentro = (X1 >= a) & (X1 < b)
    bojo = np.where(dentro, (9 + k * 2.2) * np.sin(np.pi * t) ** 0.55, bojo); seg_i = np.where(dentro, k, seg_i)
ybG = yb0 + bojo
# corpo principal: frente redonda em x=172 subindo até fora da textura
frente = np.clip((X1 - SEGS[0]) / 26, 0, 1)
topoG = np.where(X1 >= SEGS[0], ybG - 24 - 120 * (1 - np.sqrt(np.clip(1 - frente, 0, 1))), H)
corpo = (y >= topoG[None, :]) & (y <= ybG[None, :])
sv = np.clip((ybG[None, :] - y) / 70, 0, 1)                                          # 0 na barriga, 1 lá em cima
gG = fbm(x / 6, y / 4, 1901, 2); gG2 = fbm(x / 30, y / 18, 1903, 3)
dyb = np.gradient(ybG)[None, :] * np.ones((H, 1))
luz_frente = np.clip(dyb * 2.4, 0, 1) * np.clip(1 - sv * 1.6, 0, 1)                  # frente de cada gomo vira pra esquerda/sol
frente_f = np.exp(-np.clip(X1 - SEGS[0], 0, None) / 10)[None, :] * (X1 >= SEGS[0])[None, :]
vG = 0.20 + sv * 0.20 + luz_frente * 0.40 + frente_f * 0.45 + (gG - 0.5) * 0.08 + (gG2 - 0.5) * 0.10
vG = vG - np.clip(0.18 - sv, 0, 0.18) * 1.6                                          # a barriga curva pra baixo e escurece
# andares: faixas paralelas à barriga, com emendas desencontradas e janelas
rsG = np.random.RandomState(1905)
OFS = [7, 14, 24, 36, 50, 66, 84, 104]
andar = np.zeros((H, W), bool)
for o in OFS: andar |= np.abs(ybG[None, :] - o - (bojo[None, :] * (o / 120)) - y) < 0.5
vG = np.where(andar, vG - 0.14, vG)
vG = np.where(np.roll(andar, 1, 0) & ~andar, vG + 0.07, vG)
sem = np.zeros((H, W), bool)
for k in range(len(OFS)):
    for xx_ in np.cumsum(rsG.randint(6, 22, 80)) + 170:
        lo = OFS[k - 1] if k else 0
        sem |= (np.abs(x - xx_) < 0.5) & (ybG[None, :] - y > lo) & (ybG[None, :] - y < OFS[k])
vG = np.where(sem, vG - 0.10, vG)
tomG = rsG.rand(8192)[((np.floor(x / 9) * 37 + np.floor((ybG[None, :] - y) / 9) * 911).astype(int)) % 8192] - 0.5
vG = vG + tomG * 0.06
# cada gomo: o terço da esquerda vira pro sol (quente e claro), a direita afunda na sombra fria
for k in range(len(SEGS) - 1):
    a_, b_ = SEGS[k], SEGS[k + 1]; tt = (x - a_) / (b_ - a_)
    dentro = (tt >= 0) & (tt < 1)
    vG = np.where(dentro, vG + np.clip(0.32 - tt, 0, 0.32) * 0.75 - np.clip(tt - 0.62, 0, 1) * 0.30, vG)
# trincheira escura ao longo do casco (a "avenida" da cidade, cheia de luzes) e placas grandes de blindagem
trin = corpo & (np.abs(ybG[None, :] - y - 31) < 3.2)
vG = np.where(trin, 0.06 + (gG - 0.5) * 0.05, vG)
placa = corpo & (rsG.rand(4096)[((np.floor(x / 23) * 13 + np.floor((ybG[None, :] - y) / 15) * 71).astype(int)) % 4096] > 0.72) & (ybG[None, :] - y > 40)
vG = np.where(placa, vG + 0.08, vG)
radiador = corpo & (ybG[None, :] - y > 52) & (ybG[None, :] - y < 64) & ((x.astype(int) % 3) == 0) & (np.isin(seg_i[None, :] * np.ones((H, 1), int), [1, 3]))
vG = np.where(radiador, vG - 0.10, vG)
pinta(imG, corpo, dith(vG, CASCO, 0.7))
for xx_ in range(176, W, 2):                                                          # luzes dentro da trincheira
    yy_ = int(ybG[xx_] - 31 + (xx_ * 7 % 5) - 2)
    if 0 <= yy_ < H and corpo[yy_, xx_] and rsG.rand() < 0.45: imG[yy_, xx_] = [*(AMBAR[5] if rsG.rand() < 0.7 else AMBAR[3]), 255]
fr_seg = np.zeros(W)
for k in range(len(SEGS) - 1): fr_seg = np.where((X1 >= SEGS[k]) & (X1 < SEGS[k + 1]), (X1 - SEGS[k]) / (SEGS[k + 1] - SEGS[k]), fr_seg)
aro_and = corpo & np.roll(andar, 1, 0) & ~andar & (fr_seg[None, :] < 0.4)
pinta(imG, aro_and & (bayer(H, W) < 0.6), CASCO[11])                                  # beiral dos andares pega o sol
# nervuras curvas nos gomos (costelas da barriga)
for k in range(len(SEGS) - 1):
    a, b = SEGS[k], SEGS[k + 1]
    for rx_ in np.arange(a + 8, b - 4, 11):
        curva = rx_ + (ybG[None, :] - y) * 0.12
        cm = corpo & (np.abs(x - curva) < 0.6) & (ybG[None, :] - y < 22 + k)
        pinta(imG, cm, CASCO[2]); pinta(imG, np.roll(cm, -1, 1) & corpo & ~cm, CASCO[8])
# pescoços entre gomos: cintas grossas com rebites
for k in range(1, len(SEGS) - 1):
    cx_ = SEGS[k]
    cin = corpo & (np.abs(x - cx_) < 3)
    pinta(imG, cin, dith(0.30 + (ybG[None, :] - y) / 300 + (x - cx_) * -0.04, CASCO[1:10]))
    pinta(imG, cin & (np.abs(x - cx_) < 0.6) & ((y.astype(int) % 3) == 0), CASCO[11])
# lança da proa: espeto fino saindo da frente, com a coroa de barbatanas
eixo = 66 - X1 * 0.03; esp = 0.6 + 7.5 * (X1 / SEGS[0]) ** 1.3
lan = (x < SEGS[0] + 6) & (np.abs(y - eixo[None, :]) < esp[None, :]) & (x > 1)
svl = (y - (eixo - esp)[None, :]) / (2 * esp[None, :])
pinta(imG, lan & ~corpo, dith(0.62 - svl * 0.5 + (gG - 0.5) * 0.1 - (x > 120) * 0.06, CASCO))
pinta(imG, lan & ~corpo & ~np.roll(lan, 1, 0), CASCO[13])
for k in range(0, 160, 16):                                                          # anéis na lança
    pinta(imG, lan & ~corpo & (np.abs(x - 20 - k) < 0.6), CASCO[3])
for (fx_, dy, ln) in ((150, -1, 30), (156, 1, 22), (140, -1, 18), (162, 1, 14), (146, 1, 10)):  # barbatanas da coroa
    yb_ = eixo[fx_]
    fm = poli(x, y, [(fx_, yb_), (fx_ + 12, yb_), (fx_ + 22, yb_ + dy * ln), (fx_ + 17, yb_ + dy * ln)])
    pinta(imG, fm & ~corpo, dith(0.25 + (0.3 if dy < 0 else 0) - (x - fx_) / 80 + y * 0, CASCO[1:12]))
    pinta(imG, fm & ~corpo & ~np.roll(fm, 1, 1), CASCO[12])
# agulhas penduradas (torres de cabeça pra baixo) e mastros de antena
pontas = []
for (tx, ln, lg) in ((300, 22, 5), (418, 30, 6), (540, 18, 4), (600, 12, 3), (660, 34, 7), (780, 26, 6), (360, 10, 3), (720, 14, 4)):
    yb_ = ybG[min(tx, W - 1)] - 2
    t_ = np.clip((y - yb_) / ln, 0, 1)
    tm = (np.abs(x - tx) < lg / 2 * (1 - t_) ** 0.8 + 0.5) & (y >= yb_) & (y < yb_ + ln)
    pinta(imG, tm, dith(0.42 - (x - tx) / lg * 0.4 - t_ * 0.15, CASCO[1:12]))
    pinta(imG, tm & (np.abs(y - yb_ - ln * 0.4) < 0.6), CASCO[1])
    pontas.append((tx, int(yb_ + ln)))
for (ax_, ln) in ((250, 9), (470, 7), (590, 11), (735, 8)):
    yb_ = ybG[ax_] - 1; traco(imG, (ax_, yb_), (ax_ + 1, yb_ + ln), CASCO[7]); pontas.append((ax_ + 1, int(yb_ + ln)))
# barriga: aro de luz rebatida (laranja) e as portas de sustentação (ranhuras ciano)
bar = corpo & (ybG[None, :] - y < 2.2)
pinta(imG, bar, QUENTE[3]); pinta(imG, corpo & (np.abs(ybG[None, :] - y - 3) < 0.8) & (bayer(H, W) < 0.5), QUENTE[1])
portas = []
for k in range(len(SEGS) - 1):
    a, b = SEGS[k], SEGS[k + 1]
    for px_ in np.linspace(a + (b - a) * 0.25, a + (b - a) * 0.75, 3):
        pi_ = int(px_)
        if pi_ >= W - 4: continue
        py_ = ybG[pi_] - 6
        pm = (np.abs(x - px_) < 4 + k * 0.4) & (np.abs(y - py_) < 1.2)
        pinta(imG, pm, CIANO[3]); pinta(imG, pm & (np.abs(y - py_) < 0.5), CIANO[5])
        pinta(imG, (np.abs(x - px_) < 5 + k * 0.4) & (np.abs(y - py_) < 2.2) & ~pm & corpo, CASCO[1])
        portas.append((pi_, int(py_)))
# baias de carga com luz âmbar e janelas em fileiras
for (bx_, bo) in ((236, 30), (350, 44), (470, 26), (590, 52), (700, 36)):
    by_ = ybG[bx_] - bo
    bm = (np.abs(x - bx_) < 13) & (np.abs(y - by_) < 4)
    pinta(imG, bm & corpo, dith(0.45 + (y - by_) / 10 + gG * 0.2, AMBAR[0:5]))
    pinta(imG, bm & corpo & (np.abs(((x - bx_) % 5)) < 0.8), CASCO[1])
    pinta(imG, corpo & ~bm & (np.abs(x - bx_) < 14) & (np.abs(y - by_) < 5), CASCO[2])
janG = []
for k, o in enumerate(OFS[:6]):
    for xx_ in np.arange(178 + k * 2, W - 2, 3 + (k % 2)):
        if rsG.rand() < 0.38: continue
        yy_ = int(ybG[int(xx_)] - o - bojo[int(xx_)] * (o / 120) - 3)
        if 0 <= yy_ < H and corpo[yy_, int(xx_)] and not (np.abs(xx_ - np.array(SEGS)) < 4).any():
            imG[yy_, int(xx_)] = [*(AMBAR[4] if rsG.rand() < 0.8 else CIANO[4]), 255]; janG.append((int(xx_), yy_))
# perspectiva aérea: a proa, mais longe, some no ar dourado
mistura(imG, (196, 158, 142), np.clip(0.30 * (1 - x / 520), 0, 0.3) + 0.04)
def luzes_g(im, q, n=8):
    for i, (px_, py_) in enumerate(pontas):
        if (q + i) % 4 == 0: luz_ponto(im, px_, py_, VERMELHO[4], True)
        else: luz_ponto(im, px_, py_, VERMELHO[2])
    for i, (px_, py_) in enumerate(janG):
        if (i * 7 + q) % 23 == 0: im[py_, px_] = [*CASCO[2], 255]
    for i, (px_, py_) in enumerate(portas):
        if (i + q) % 8 < 2: im[py_, px_ - 1:px_ + 2] = [*CIANO[6], 255]
    if q == 0: luz_ponto(im, 2, int(eixo[2]), hexs("ffffff")[0], True)
G_Q = quadros_flutuando(imG, 8, 1, luzes_g)
GY = -288
P.anim("nave_g", G_Q, 2, [(-196, GY, 0)], 0.15, 0.4, -82)
naves_chegada.append(dict(tex=["nave_g.png", "brilho_g.png"], nariz=[-196 + 2, GY + 66], comp=820, alt=60, f=0.15, fy=0.4, z=-82, t=1.85, forca=1.6))
# brilho aditivo das portas de sustentação (pulso)
im = vazio(W, H)
for (px_, py_) in portas:
    gl = np.exp(-np.hypot((x - px_) / 2.2, (y - py_ - 2) * 1.0) / 4)
    pinta(im, (gl > bayer(H, W) * 0.9 + 0.12) & (y > py_ - 2), dith(gl * 1.2, hexs("06202a 0c3a4c 145a72")))
P.pulso("brilho_g", im, [(-196, GY)], 0.15, 0.4, -81, 0.35, 0.95, 2.6)

# ================================================================ 7. máquinas andantes na planície (inventadas)
def ik(quadril, pe, l1, l2, joelho_dir):
    """joelho de uma perna de dois segmentos entre o quadril e o pé (joelho_dir: +1 dobra pra frente)"""
    hx, hy = quadril; fx_, fy_ = pe
    d = min(np.hypot(fx_ - hx, fy_ - hy), l1 + l2 - 0.01)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h_ = np.sqrt(max(l1 * l1 - a * a, 0))
    ux, uy = (fx_ - hx) / max(d, 1e-6), (fy_ - hy) / max(d, 1e-6)
    return (hx + ux * a - uy * h_ * joelho_dir, hy + uy * a + ux * h_ * joelho_dir)


def pernalta(q, n):
    """pernalta de três pernas finíssimas: corpo em gota pendurado, olho vermelho que varre, antenas;
    anda pra direita: cada perna levanta na sua vez (marcha em três tempos)"""
    w, h = 40, 36; im = vazio(w, h); x, y = malha(w, h); CHAO_ = h - 1
    ph = q / n; passo = 9.0
    by = 12 + 0.6 * np.sin(ph * 2 * np.pi * 3)                                        # o corpo balança a cada passo
    bx = 20
    pernas = []
    for k, (ox, abre, cor_k) in enumerate(((-2, -11, 1), (2, 11, 0), (-1, -2, 2))):      # trás, frente, a do outro lado
        fase = (ph + k / 3) % 1
        if fase < 1 / 3:                                                               # no ar: vai pra frente levantando
            t = fase * 3; px_ = bx + abre - passo / 2 + passo * t; py_ = CHAO_ - np.sin(np.pi * t) * 4
        else:                                                                          # no chão: escorrega pra trás (o corpo anda)
            t = (fase - 1 / 3) * 1.5; px_ = bx + abre + passo / 2 - passo * t; py_ = CHAO_
        pernas.append(((bx + ox, by - 2), (px_, py_), cor_k, 1 if abre > 0 else -1))
    pernas.sort(key=lambda p: -p[2])                                                   # a do outro lado primeiro (mais escura)
    for (hp, pe, ck, lado) in pernas:
        j1, j2 = ik(hp, pe, 10, 28, 1), ik(hp, pe, 10, 28, -1)                         # joelho alto, acima do corpo (perna de aranha)
        jn = j1 if j1[1] < j2[1] else j2
        c1 = CASCO[3] if ck == 2 else CASCO[7]; c2 = CASCO[2] if ck == 2 else CASCO[5]
        traco(im, hp, jn, c1, 1); traco(im, jn, pe, c2, 1)
        luz_ponto(im, int(jn[0]), int(jn[1]), CASCO[10 if ck != 2 else 4])
        traco(im, (pe[0] - 1, pe[1]), (pe[0] + 1, pe[1]), c2)                        # pé
    # corpo em gota (ponta pra baixo), aceso pela esquerda
    d = np.hypot((x - bx) / 5.5, (y - by) / 5); gota = (d < 1) | ((y > by) & (np.abs(x - bx) < 5.5 * (1 - (y - by) / 10)) & (y < by + 10))
    u_ = (x - bx) / 5.5
    pinta(im, gota, dith(0.55 - u_ * 0.35 - (y - by) / 40 + (y < by - 4) * 0.1, CASCO[1:12]))
    pinta(im, gota & ~np.roll(gota, 1, 1), CASCO[12])
    pinta(im, gota & (np.abs(y - by + 1) < 0.6) & (np.abs(x - bx) < 5), CASCO[2])     # junta do casco
    # olho vermelho: fenda na frente, o brilho varre de um lado pro outro
    fenda = (np.abs(y - by - 1.5) < 0.6) & (x > bx) & (x < bx + 6) & gota
    pinta(im, fenda, VERMELHO[1])
    ex = bx + 3 + 2 * np.sin(ph * 2 * np.pi * 2)
    pinta(im, fenda & (np.abs(x - ex) < 1.0), VERMELHO[4]); luz_ponto(im, int(ex), int(by + 1.5), VERMELHO[5])
    traco(im, (bx - 1, by - 4), (bx - 3, by - 9), CASCO[6]); traco(im, (bx + 2, by - 4), (bx + 2, by - 7), CASCO[7])
    if q % 6 < 2: luz_ponto(im, int(bx - 3), int(by - 9), VERMELHO[3])
    return im


def carregador(q, n):
    """carregador de seis patas (inseto de carga): corpo comprido em gota deitada, patas em marcha alternada,
    sensor vermelho na frente; anda pra esquerda"""
    w, h = 34, 18; im = vazio(w, h); x, y = malha(w, h); CHAO_ = h - 1
    ph = q / n; passo = 4.0
    by = 7 + 0.4 * np.sin(ph * 2 * np.pi * 2); bx = 17
    for lado in (1, 0):                                                                 # lado de lá primeiro (escuro)
        for k, ox in enumerate((-8, 0, 8)):
            fase = (ph + ((k + lado) % 2) * 0.5) % 1
            if fase < 0.5: t = fase * 2; px_ = bx + ox + passo / 2 - passo * t; py_ = CHAO_ - np.sin(np.pi * t) * 2
            else: t = (fase - 0.5) * 2; px_ = bx + ox - passo / 2 + passo * t; py_ = CHAO_
            hp = (bx + ox * 0.6, by + 2); jn = ik(hp, (px_, py_), 6, 7, 1 if ox < 0 else -1)
            jn = (jn[0], min(jn[1], by - 1))
            c = CASCO[3] if lado else CASCO[6]
            traco(im, hp, jn, c, 1); traco(im, jn, (px_, py_), c, 1)
    d = np.hypot((x - bx) / 11, (y - by) / 4); corpo_ = d < 1
    corpo_ |= (x < bx - 7) & (np.abs(y - by) < 4 * (1 - (bx - 7 - x) / 8)) & (x > bx - 15)   # gota deitada (rabo pra trás/direita?)
    u_ = (x - bx) / 11
    pinta(im, corpo_, dith(0.55 + u_ * -0.3 - (y - by) / 14 + 0.05, CASCO[1:12]))
    pinta(im, corpo_ & (np.abs(((x - bx) % 4)) < 0.7) & (y > by - 3), CASCO[3])
    pinta(im, corpo_ & ~np.roll(corpo_, 1, 0), CASCO[11]); pinta(im, corpo_ & ~np.roll(corpo_, 1, 1), CASCO[12])
    ex = bx - 15 + 1 + int(1 + np.sin(ph * 2 * np.pi * 3))                    # sensor na ponta da frente (esquerda)
    luz_ponto(im, ex, int(by), VERMELHO[4]); luz_ponto(im, ex - 1, int(by), VERMELHO[2])
    carga = (np.abs(x - bx - 1) < 5) & (y > by - 7) & (y < by - 3)                    # contêiner amarrado no lombo
    pinta(im, carga, dith(0.5 - (x - bx) / 30, ARENITO[4:11])); pinta(im, carga & (np.abs(((x - bx) % 3)) < 0.7), ARENITO[3])
    return im


N_P = 24
PQ = [pernalta(q, N_P) for q in range(N_P)]
for qd in PQ: mistura(qd, (196, 140, 112), 0.42)
VXP = 9.0 / ((2 / 3) * N_P / 8)                                                     # passo / tempo no chão = velocidade
P.anim("pernalta", PQ, 8, [(-150, -97 - 35, 0, [VXP, -400, 400]), (90, -96 - 35, 9, [VXP, -400, 400])], 0.3, 0.85, -85)
N_C = 16
CQ = [carregador(q, N_C) for q in range(N_C)]
for qd in CQ: mistura(qd, (196, 140, 112), 0.48)
VXC = -4.0 / (0.5 * N_C / 8)
P.anim("carregador", CQ, 8, [(200, -98 - 17, 0, [VXC, -400, 400])], 0.3, 0.85, -85)

# brilho aditivo dos motores da agulha (âmbar) e da baleia (ciano)
def halo(w, h, pts, pal, r=5.0, achata=1.0):
    x, y = malha(w, h); im = vazio(w, h); g = np.zeros((h, w))
    for (px_, py_) in pts: g = np.maximum(g, np.exp(-np.hypot((x - px_) / (r * 1.8), (y - py_) / (r * achata)) * 1.6))
    pinta(im, g > bayer(h, w) * 0.85 + 0.12, dith(g * 1.15, pal))
    return im
P.pulso("brilho_a", halo(40, 24, [(10, 9), (10, 14)], hexs("2a1406 4a2408 6a360c"), 3.5), [(-206 + 187, -180 + CY - 11)], 0.06, 0.3, -96, 0.3, 0.9, 1.0)
P.pulso("brilho_b", halo(44, 34, [(10, 12), (10, 22)], hexs("061a22 0c3040 144a5e"), 4.0), [(36 + 183, -176 + CYB - 17)], 0.09, 0.35, -92, 0.3, 0.95, 1.0)

# ---- poeira rasteira soprada pelo vento (faixa que rola rápido perto do chão)
W, H = 1024, 30; x, y = malha(W, H); im = vazio(W, H)
nd = fbm(x / 50, y / 6, 2001, 4, W // 50) * np.sin(np.pi * y / H) ** 1.5
pinta(im, nd > 0.42 + bayer(H, W) * 0.3, NUVEM[11]); pinta(im, nd > 0.52 + bayer(H, W) * 0.3, NUVEM[13])
P.camada("poeira", im, 0, -104, 0.55, 1.0, -55, 26.0)

# ---- vagalumes = poeira dourada flutuando contra o sol perto dos rochedos; brilhos = reflexos do sol nas pedras
P.tex("vagalume.png", np.concatenate([np.dstack([np.full((3, 3, 3), c, np.uint8), a]) for c, a in [
    (CAPIM[9], np.array([[0, 255, 0], [255, 255, 255], [0, 255, 0]], np.uint8)),
    (CAPIM[8], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (CAPIM[6], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (CAPIM[5], np.zeros((3, 3), np.uint8))]], 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)):
            br[yy_, q * 7 + xx_] = [*(ARENITO[14] if abs(d) < raio_ else ARENITO[11]), 255]
    br[3, q * 7 + 3] = [255, 250, 230, 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-350, -170, 140, 80], "qtd": 6, "f": 0.5, "fy": 1.0, "z": -55},
                    {"area": [210, -170, 140, 80], "qtd": 6, "f": 0.5, "fy": 1.0, "z": -55}]
P.l["brilhos"] = [[-226, -88], [-262, -96], [-300, -112], [-330, -132], [226, -88], [262, -94], [292, -112], [326, -108], [340, -140]]

# ---- abertura: as naves chegam de um salto (scripts/chegada_salto.gd)
P.l["chegada"] = {"tipo": "salto", "naves": naves_chegada, "esconder": sorted({t for nv in naves_chegada for t in nv["tex"]})}
P.fim()

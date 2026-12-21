"""Palco "O BOSQUE DE OURO E PRATA" da Ruína Arcana: uma clareira ao anoitecer, entre árvores gigantes de casca prateada e
copa dourada. No meio, a árvore-mãe com escada em caracol e casas de arcos em folha acesas por dentro; atrás, fileiras de
troncos sumindo na claridade; na frente, dois troncos enormes e lanternas de cristal. No chão, pedra antiga e musgo cobertos
de folhas caídas e um anel de raízes de prata trançadas cujos veios acendem. Tudo desenhado em código (original), no mesmo
formato dos outros palcos. uso: python gerar_bosque.py <pasta assets/cenarios>"""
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


# ---------------------------------------------------------------- paletas (anoitecer claro: azul-prata no ar, ouro nas copas)
CEU = hexs("121c38 18284a 20365e 2a4672 365886 446c98 5682aa 6c98ba 88aec6 a8c2c8 cad2bc e8dea6 f8ecb4")
PRATA = hexs("1a2030 252d40 333d52 455066 5a667a 727e90 8c98a6 a8b2bc c4ccd0 dee2e0 f4f2e8")
OUROF = hexs("2a1e1c 45301e 684618 8c6018 b07c1c d09a28 e6b63c f4d05c fce688 fff6c0")
MATO = hexs("0e1c22 142a2a 1c3a30 285036 3a683c 548242 74a04c 9cbc60")
PEDRA = hexs("141c28 1e2834 2a3642 384652 4a5864 5e6c76 768288 929c9e b0b6b2")
LUME = hexs("2c6a86 4a9cb4 7accd8 b0eef0 e6fffa ffffff")
QUEN = hexs("a85c20 e09a34 f8cc60 fee89a fffad8 ffffff")
FLORB = hexs("a8c0d0 dcecf0 ffffff")
LUZ = [240, 232, 206]

P = Palco("bosque", "O BOSQUE DE OURO E PRATA", 18, [86, 128, 170], LUZ)
NEVOA = CEU[7].astype(float)


def neblina(im, k, x=None):
    """mistura a camada com o ar do fundo (perspectiva aérea)"""
    op = im[..., 3] > 0; kk = np.broadcast_to(np.asarray(k, float), op.shape)[op][:, None]
    im[op, :3] = (im[op, :3] * (1 - kk) + NEVOA * kk).astype(np.uint8)


def tronco(im, X, Y, cx, base, larg, sd, raiz=1.0, incl=0.0, fuste=0.0):
    """tronco de casca lisa e prateada: abre em raízes no pé, afina subindo; luz fria pela esquerda, reflexo dourado à direita"""
    h = np.maximum(base - Y, 0)
    eixo = cx + h * incl + np.sin(h / 70 + sd) * larg * 0.10
    pe = np.exp(-h / (larg * 0.36)) * raiz
    ang = np.arctan2(X - eixo, larg)
    dedos = 0.72 + 0.28 * np.cos(ang * 9 + sd)                                      # as raízes saem em dedos
    w = larg * 0.5 * (1 - np.clip(h / 900, 0, .35)) * (1 + 1.5 * pe * dedos) + (fbm(Y / 26, X * 0, sd, 2) - .5) * larg * 0.10
    u = (X - eixo) / np.maximum(w, .5)
    m = (np.abs(u) < 1) & (Y < base + pe * larg * .10 * dedos)
    arco = np.arcsin(np.clip(u, -1, 1))
    veio = fbm(arco * larg / 7 + h / 60, Y / 34, sd + 3, 3)                          # sulcos compridos que torcem com o tronco
    lent = (fbm(arco * larg / 9, Y / 2.2, sd + 5, 2) > .70) & (fbm(X / 14, Y / 20, sd + 6, 2) > .48)
    v = .50 - np.sin(arco) * .24 + (veio - .5) * .55 - pe * .10 * (1 - dedos) + fuste
    pinta(im, m, dith(v, PRATA[1:], .55))
    pinta(im, m & lent & (np.abs(u) < .85), PRATA[3])
    fresta = m & (np.abs(veio - .42) < .012 + .01 * pe) & (np.abs(u) < .9)
    pinta(im, fresta, PRATA[1])
    pinta(im, m & borda(m, 1, 0), OUROF[6]); pinta(im, m & borda(m, -1, 0), PRATA[9])
    mg = m & (h < larg * .5) & (fbm(X / 5, Y / 4, sd + 8, 3) > .50 + h / larg * .5)   # musgo no pé
    pinta(im, mg, dith(.4 + (fbm(X / 2, Y / 2, sd + 9, 2) - .5) * .7, MATO[1:], .5))
    return m, eixo


def galho(im, X, Y, x0, y0, x1, y1, e0, sd):
    t = np.clip((X - x0) / (x1 - x0), 0, 1); yy_ = y0 + (y1 - y0) * t ** 1.5 + np.sin(t * 7 + sd) * 2
    m = (np.abs(Y - yy_) < e0 * (1 - t * .75)) & ((X - x0) * np.sign(x1 - x0) > -2) & ((X - x1) * np.sign(x1 - x0) < 0)
    pinta(im, m, dith(.42 - (Y - yy_) / e0 * .3, PRATA[1:], .5)); return m


def folhagem(im, X, Y, cachos, sd, tom=0.0, fura=.0):
    """copa: cachos de folhas miúdas. Embaixo e por dentro a sombra é castanha; o topo de cada cacho pega luz"""
    H, W = X.shape; copa = np.zeros(X.shape, bool); v = np.zeros(X.shape)
    pic = fbm(X / 1.7, Y / 1.5, sd + 60, 2); rec = fbm(X / 3.2, Y / 2.6, sd + 61, 2)
    for (bx, by, br) in sorted(cachos, key=lambda c: c[1]):
        x0, x1 = int(max(0, bx - X[0, 0] - br * 1.5)), int(min(W, bx - X[0, 0] + br * 1.5)); y0, y1 = int(max(0, by - Y[0, 0] - br * 1.4)), int(min(H, by - Y[0, 0] + br * 1.4))
        if x1 <= x0 or y1 <= y0: continue
        s = np.s_[y0:y1, x0:x1]
        d = np.hypot(X[s] - bx, (Y[s] - by) * 1.35) / br
        m = d < 1 + (rec[s] - .5) * .9
        vi = .50 - (Y[s] - by) / br * .34 - (X[s] - bx) / br * .10 + (pic[s] - .5) * .62 + tom
        v[s] = np.where(m, vi, v[s]); copa[s] |= m
    if fura: copa &= ~(fbm(X / 10, Y / 8, sd + 63, 3) > 1 - fura)
    pinta(im, copa, dith(v, OUROF, .45)); pinta(im, copa & borda(copa, 0, 1), OUROF[1])
    return copa


def cachos_de(rs, n, xa, xb, yf, ra, rb):
    r = []
    for _ in range(n):
        x_ = rs.uniform(xa, xb); r.append((x_, yf(x_) - rs.uniform(0, 1) ** 1.4 * 62, rs.uniform(ra, rb)))
    return r


def pavilhao(im, X, Y, cx, y, larg, alt, vaos, telhado=True, luz=LUME):
    """casa na árvore: piso, arcos em folha com luz fria por dentro, telhado de duas curvas e uma mão-francesa embaixo"""
    dx = X - cx; q = np.clip((Y - y) / (larg * .42), 0, 1); ab = larg * (1 - q) ** .5 * np.clip(1.02 - q * .55, 0, 1)
    sob = (Y >= y + 2) & (Y < y + larg * .42); pinta(im, sob & (np.abs(dx) < ab) & (Y < y + 5), PRATA[3])
    for k in (.38, .70, 1.0): pinta(im, sob & (np.abs(np.abs(dx) - ab * k) < 1.0), PRATA[6 if k == 1 else 5])
    corpo = (np.abs(dx) < larg * .92) & (Y < y) & (Y > y - alt); b = larg * 1.84 / vaos
    fr = np.abs((((dx + larg * .92) / b) % 1) - .5) * b
    topo = np.clip((Y - (y - alt + 2)) / (alt * .5), 0, 1) ** .55
    vao = corpo & (fr < (b / 2 - .9) * topo)
    pinta(im, corpo, PRATA[8])
    pinta(im, vao, dith(.50 - np.abs(Y - (y - alt * .42)) / alt * .7 - np.abs(dx) / larg * .22, luz, .7))
    gr = (np.abs(dx) < larg) & (np.abs(Y - (y - 5)) < .6); pinta(im, gr, PRATA[9])
    pinta(im, (np.abs(dx) < larg) & (np.abs(dx) % 3 < 1) & (Y > y - 5) & (Y < y), PRATA[7])
    piso = (np.abs(dx) < larg + 2) & (Y >= y) & (Y < y + 3); pinta(im, piso, PRATA[6]); pinta(im, piso & (Y < y + 1), PRATA[9])
    if telhado:
        hr = larg * .85; q = np.clip((y - alt - Y) / hr, 0, 1); tl = (np.abs(dx) < larg * 1.18 * (1 - q) ** 1.9 + .6) & (Y <= y - alt) & (Y > y - alt - hr)
        pinta(im, tl, dith(.42 - dx / larg * .2 + (fbm(X / 2, Y / 1.5, 77, 2) - .5) * .4, hexs("22364a 2e4a5c 3e6272 547e88 7aa29e"), .4))
        pinta(im, tl & borda(tl, 0, -1), OUROF[7]); pinta(im, (np.abs(dx) < .6) & (Y > y - alt - hr - 5) & (Y <= y - alt - hr + 2), OUROF[8])


def ponte(im, X, Y, x0, y0, x1, y1, flecha, vivo=8):
    """ponte suspensa: piso em curva, corrimão mais esticado e arquinhos embaixo"""
    q = (X - x0) / (x1 - x0); ok = (q > 0) & (q < 1); c = 4 * q * (1 - q); d = Y - np.floor(y0 + (y1 - y0) * q + flecha * c); cor = d + 9 - 3 * (1 - c)
    pinta(im, ok & (d >= 2) & (d < 2 + 5 * np.abs(((q * abs(x1 - x0) / 10) % 1) - .5) * 2), PRATA[vivo - 5])
    pinta(im, ok & (d >= 0) & (d < 2), PRATA[vivo]); pinta(im, ok & (np.abs(cor) < .6), PRATA[vivo]); pinta(im, ok & (d < 0) & (cor > 0) & (np.floor(X) % 6 == 0), PRATA[vivo - 2])


def escada(im, X, Y, eixo, raio, y0, y1, passo, fase=0.0):
    """escada em caracol: só a metade da frente aparece; corrimão fino com balaústres"""
    u = (X - eixo) / raio; th = np.arcsin(np.clip(u, -1, 1)) / np.pi + .5
    for k in range(int((y0 - y1) / passo) + 1):
        yy_ = y0 - passo * (k + fase) - th * passo * .40
        ok = (np.abs(u) < 1) & (yy_ > y1)
        d = Y - np.floor(yy_)
        pinta(im, ok & (d >= 0) & (d < 3), PRATA[2]); pinta(im, ok & (d >= 0) & (d < 2), PRATA[8])
        pinta(im, ok & (np.abs(d + 5) < .6), PRATA[8]); pinta(im, ok & (d < 0) & (d > -5) & (np.floor(X) % 4 == 0), PRATA[6])


def lanterna(im, X, Y, lx, ly, y0):
    """gota de cristal presa num fio"""
    pinta(im, (np.abs(X - lx) < .6) & (Y > y0) & (Y < ly - 4), PRATA[5])
    d = np.abs(X - lx) + np.abs(Y - ly) * .62; pinta(im, d < 3.6, PRATA[3]); pinta(im, d < 2.6, LUME[3]); pinta(im, d < 1.4, LUME[5])


# ================================================================ 1. o ar do bosque: azul fundo em cima, clarão entre os troncos
W, H = 520, 400; x, y = malha(W, H); X = x - 260; Y = y - 340
g = np.exp(-(np.abs(X) / 170) ** 2 - ((Y + 105) / 84) ** 2)
v = .10 + np.clip((Y + 300) / 330, 0, 1) * .36 + g * .52 + (fbm(x / 40, y / 24, 11, 3) - .5) * .10
v = v + .26 * np.clip((fbm(x / 11, y / 90, 13, 2) - .52) * 6, 0, 1) * np.exp(-((Y + 130) / 70) ** 2)
im = np.dstack([dith(v, CEU, .6), np.full((H, W), 255, np.uint8)])
P.camada("ceu", im, -260, -340, .03, .25, -100)

# ================================================================ 2. três fileiras de troncos sumindo na claridade
def fileira(nome, f, fy, z, sd, n, la, lb, nev, vazio_c, copa_y, tom, casas=(), base=-70, pontes=()):
    W, H = 720, 300; x, y = malha(W, H); X = x - 360; Y = y - 320; im = vazio(W, H); rs = np.random.RandomState(sd)
    xs = np.linspace(-350, 350, n) + rs.uniform(-14, 14, n)
    for i, cx in enumerate(xs):
        if abs(cx) < vazio_c: continue
        tronco(im, X, Y, cx, base + rs.uniform(-4, 4), rs.uniform(la, lb), sd + i * 7, .8, rs.uniform(-.03, .03))
        s = 1 if rs.rand() < .5 else -1; galho(im, X, Y, cx, copa_y + 34, cx + s * 46, copa_y - 4, la * .16 + 1, i)
    for p_ in pontes: ponte(im, X, Y, *p_)
    for (cx, yy_, l, a, k) in casas: pavilhao(im, X, Y, cx, yy_, l, a, k)
    folhagem(im, X, Y, cachos_de(rs, 230, -370, 370, lambda q: copa_y + 14 * np.sin(q / 47 + sd) + 10 * np.sin(q / 19), 9, 17), sd, tom, .22)
    folhagem(im, X, Y, [(a, -318 + b, 22) for a in range(-370, 380, 16) for b in range(0, int(copa_y + 262), 14)], sd + 1, tom - .16)
    som = (Y > base - 12) & (fbm(x / 9, y / 5, sd + 70, 3) > .42 - (Y - base + 12) / 30); pinta(im, som, dith(.4 + (fbm(x / 3, y / 2, sd + 71, 2) - .5) * .7, MATO, .5))
    neblina(im, np.clip(nev + np.clip((Y + 130) / 90, 0, 1) * .16, 0, .9))
    P.camada(nome, im, -360, -320, f, fy, z, ext=70)

fileira("longe_3", .06, .30, -98, 101, 24, 7, 11, .70, 0, -196, .10)
fileira("longe_2", .11, .38, -96, 131, 15, 13, 19, .48, 46, -204, .06, [(-118, -150, 17, 16, 5), (-118, -174, 12, 12, 3), (152, -160, 15, 15, 4), (152, -182, 10, 10, 3), (-216, -166, 13, 13, 3)], pontes=[(-216, -150, -118, -146, 9), (152, -146, 270, -160, 10)])

# névoa clara correndo entre as fileiras
w, h = 512, 34; x, y = malha(w, h); im = vazio(w, h)
fo = fbm(x / 42.667, y / 7, 151, 4, 12) - np.abs(y - h / 2) / h * .95; m = (fo > .30) & ((fo - .30) * 4 > bayer(h, w))
pinta(im, m, dith(.62 + (fo - .4) * .8, CEU[5:11], .5)); P.camada("nevoa", im, 0, -112, .13, .42, -95, 2.2)

# ================================================================ 3. a árvore-mãe, com a escada em caracol e as casas
W, H = 640, 330; x, y = malha(W, H); X = x - 320; Y = y - 340; im = vazio(W, H)
m, eixo = tronco(im, X, Y, 0, -68, 64, 211, .72, 0, -.07)
for (a, b, c, d, e) in [(-24, -206, -150, -250, 9), (24, -214, 160, -256, 9), (-20, -232, -96, -286, 8), (20, -236, 104, -290, 8)]: galho(im, X, Y, a, b, c, d, e, a)
escada(im, X, Y, eixo, 33, -92, -170, 27)
ponte(im, X, Y, -56, -168, -300, -172, 20); ponte(im, X, Y, 56, -168, 300, -178, 16)
pavilhao(im, X, Y, 0, -192, 42, 16, 9, False); pavilhao(im, X, Y, 0, -170, 58, 20, 11, False, QUEN)
pavilhao(im, X, Y, -122, -222, 22, 15, 5); pavilhao(im, X, Y, 128, -230, 20, 14, 5)
rs = np.random.RandomState(5)
folhagem(im, X, Y, cachos_de(rs, 210, -300, 300, lambda q: -236 + 34 * np.exp(-((abs(q) - 210) / 60) ** 2) + 8 * np.sin(q / 17), 9, 17), 221, .05, .12)
neblina(im, np.clip(.16 + np.clip((Y + 120) / 60, 0, 1) * .14, 0, 1))
for (lx, ly) in [(-66, -146), (66, -146), (-122, -196), (128, -204)]: lanterna(im, X, Y, lx, ly, ly - 22)
P.camada("arvore_mae", im, -320, -340, .19, .50, -92)

fileira("meio", .28, .62, -88, 301, 9, 24, 32, .13, 132, -214, .02, [(-214, -152, 30, 20, 7), (-214, -182, 20, 15, 5), (236, -166, 28, 19, 7)], pontes=[(236, -150, 380, -170, 12)])

# ================================================================ 4. a margem: barranco de musgo, samambaias e florzinhas brancas
W, H = 820, 56; x, y = malha(W, H); X = x - 410; Y = y - 106; im = vazio(W, H); rs = np.random.RandomState(8)
cr = 20 + (fbm(x / 26, y * 0, 401, 3) - .5) * 16 - 7 * np.exp(-(X / 120) ** 2) * -1; d = y > cr
pinta(im, d, dith(.42 + (fbm(x / 5, y / 3, 403, 3) - .5) * .7 - (y - cr) / 120, MATO, .5))
capim = (y > cr - 7 * fbm(x / 1.3, y * 0, 405, 1)) & ~d; pinta(im, capim, dith(.6 + (fbm(x / 2, y / 3, 407, 2) - .5) * .5, MATO[2:], .5))
for i in range(46):                                                                 # samambaias em leque
    fx, k = rs.uniform(-405, 405), rs.uniform(8, 15)
    if abs(fx) < 60: continue
    fy_ = cr[0, int(fx + 409)] - 106 + 3
    for a in np.linspace(-1.1, 1.1, 7):
        t = np.linspace(0, 1, 18); px, py = fx + np.sin(a) * k * t, fy_ - np.cos(a) * k * t + (t ** 2) * k * .55 * abs(a)
        for q, (qx, qy) in enumerate(zip(px, py)):
            ix, iy = int(qx + 410), int(qy + 106)
            for o in ((0, 0), (0, 1)) if q % 2 else ((0, 0),):
                if 0 <= ix < W and 0 <= iy + o[1] < H: im[iy + o[1], ix] = [*MATO[3 + (a < 0) * 2 + (q % 2)], 255]
for i in range(170):
    fx, fy_ = rs.uniform(-405, 405), rs.uniform(6, 30); ix, iy = int(fx + 410), int(min(H - 2, cr[0, int(fx + 409)] + fy_ - 4))
    im[iy, ix] = [*FLORB[2], 255]; im[iy, max(0, ix - 1)] = [*FLORB[1], 255]; im[iy - 1, ix] = [*(OUROF[8] if i % 4 == 0 else FLORB[2]), 255]
fl = d & (fbm(x / 1.6, y / 1.3, 409, 2) > .70) & (fbm(x / 30, y / 9, 411, 2) > .42); pinta(im, fl, dith(fbm(x / 2, y / 2, 413, 2), OUROF[4:9], .5))
neblina(im, .06); P.camada("margem", im, -410, -106, .42, .82, -82, ext=60)

# ================================================================ 5. frente: dois troncos enormes nas pontas, copa pendurada e lanternas
W, H = 940, 260; x, y = malha(W, H); X = x - 470; Y = y - 330; im = vazio(W, H); rs = np.random.RandomState(12)
for (cx, l, sd) in [(-232, 66, 511), (252, 70, 523), (-420, 60, 531), (430, 62, 537)]:
    m, ex = tronco(im, X, Y, cx, -71, l, sd, (1.35 if cx > 0 else .8), 0, -.17)
    if sd == 511: escada(im, X, Y, ex, 37, -92, -140, 30, .1)
pavilhao(im, X, Y, -232, -170, 40, 17, 7, False, QUEN); pavilhao(im, X, Y, -232, -142, 58, 25, 9, False, QUEN)
for (a, b, c, d_, e) in [(-220, -214, -110, -262, 8), (238, -216, 120, -266, 8)]: galho(im, X, Y, a, b, c, d_, e, a)
fr = folhagem(im, X, Y, cachos_de(rs, 330, -480, 480, lambda q: -302 + 62 * np.clip((abs(q) - 90) / 210, 0, 1) ** 1.3 + 7 * np.sin(q / 13), 8, 16), 541, -.02, .05)
for k in range(34):                                                                 # ramos finos pendurados, com folhas
    lx = rs.uniform(-440, 440)
    if abs(lx) < 130: continue
    col = np.where(fr[:, int(lx + 470)])[0]
    if not len(col): continue
    y0 = col.max() - 330; c = rs.uniform(10, 40); ond = lx + np.sin((Y - y0) / 9 + k) * 1.6
    pinta(im, (np.abs(X - ond) < .6) & (Y > y0 - 2) & (Y < y0 + c), OUROF[2])
    pinta(im, (np.abs(X - ond) < 2.4) & (Y > y0) & (Y < y0 + c) & (fbm(x / 1.4, y / 1.8, 551, 1) > .56), OUROF[4 + k % 4])
LANT = [(-168, -172), (-186, -122), (196, -186), (210, -160), (-292, -122), (330, -176)]
for (lx, ly) in LANT: lanterna(im, X, Y, lx, ly, -300)
cap = (Y > -84 - fbm(x / 1.4, y * 0, 561, 1) * 12) & (Y < -70) & (np.abs(X) > 150) & (im[..., 3] == 0) & (fbm(x / 1.5, y / 6, 563, 2) > .46)
pinta(im, cap, dith(fbm(x / 2, y / 3, 565, 2) + .1, MATO[1:], .5))
for i in range(60):
    fx, fy_ = rs.uniform(-460, 460), rs.uniform(-84, -73)
    if abs(fx) > 150: pinta(im, (np.abs(X - fx) < 1.1) & (np.abs(Y - fy_) < 1.1), FLORB[1 + i % 2])
P.camada("frente", im, -470, -330, .5, 1.0, -60)

# halo das lanternas: respira devagar (pontilhado, sem degradê liso)
w = 45; x, y = malha(w, w); r = np.hypot(x - w / 2, y - w / 2) / (w / 2); im = vazio(w, w); m = np.clip(1 - r, 0, 1) ** 1.7 * .8 > bayer(w, w); pinta(im, m & (r < 1), dith(1.05 - r * 1.1, LUME[1:5], .4))
P.pulso("halo", im, [(lx - 22, ly - 22) for lx, ly in LANT], .5, 1.0, -59, .25, .75, 3.6)
w, h = 151, 65; x, y = malha(w, h); r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)); im = vazio(w, h); pinta(im, np.clip(1 - r, 0, 1) ** 1.6 * .42 > bayer(h, w), QUEN[2])
P.pulso("halo_q", im, [(-232 - 75, -188)], .5, 1.0, -59, .25, .55, 5.0); P.pulso("halo_c", im, [(-75, -212)], .19, .50, -91, .25, .6, 5.6)
P.pulso("halo_m", im[8:37, 8:37], [(lx - 14, ly - 14) for lx, ly in [(-66, -146), (66, -146), (-122, -196), (128, -204)]], .19, .50, -91, .2, .7, 4.4)

# ================================================================ 6. chão: clareira de musgo e pedra antiga coberta de folhas douradas; anel de raízes de prata
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n = fbm(X / 90, Z / 90, 901); n2 = fbm(X / 14, Z / 20, 903, 3); NC = 330
cx_, cz_ = rs.uniform(-1600, 1600, NC), rs.uniform(-80, 900, NC); d1 = np.full(X.shape, 1e9); d2 = d1.copy(); idx = np.zeros(X.shape, int)
for i in range(NC):
    d = np.hypot(X - cx_[i], (Z - cz_[i]) * 1.4); nv = d < d1; d2 = np.where(nv, d1, np.minimum(d2, d)); idx = np.where(nv, i, idx); d1 = np.where(nv, d, d1)
tom = rs.rand(NC)[idx]; junta = (d2 - d1) < 4 + Z * .004; longe = np.clip(Z / 700, 0, 1)
base = dith(.46 + (tom - .5) * .22 + (n - .5) * .3 + (n2 - .5) * .2 - longe * .10, PEDRA[1:], .55); base[junta] = PEDRA[0]
mus = (junta & (n > .42)) | (fbm(X / 46, Z / 60, 905, 3) + (np.abs(X) / 1500) > .60); base[mus] = dith(.44 + (n2 - .5) * .8, MATO[:7], .5)[mus]
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X)
mont = fbm(X / 60, Z / 70, 911, 3) + np.clip((np.abs(X) - 260) / 1400, 0, .22) - .10 * (R < 205)      # folhas se juntam em montes, fora do anel
fol = fbm(X / 3.6, Z / 7, 913, 2); fm = fol > .98 - mont * .72; base[fm] = dith(.40 + (fbm(X / 2.6, Z / 6, 915, 2) - .5) * 1.1, OUROF[2:9], .5)[fm]
base[fm & ~np.roll(fm, -1, 0)] = OUROF[1]
for i in range(150):                                                                # florzinhas nas juntas
    a, b = rs.uniform(-1400, 1400), rs.uniform(-30, 640)
    if np.hypot(a, b - 250) > 215: base[np.hypot(X - a, (Z - b) * .5) < 2.6] = FLORB[1 + i % 2]
# o anel: três raízes de prata trançadas, com folhas de metal; os veios acendem
an = np.zeros(X.shape, bool); vei = an.copy(); vi = np.zeros(X.shape)
for k in range(3):
    rr = 172 + 9 * np.sin(A * 9 + k * 2 * np.pi / 3); q = np.abs(R - rr); mm = q < 4.6; an |= mm; vi = np.where(mm, .75 - q / 9 + .2 * np.cos(A * 9 + k * 2.1), vi); vei |= q < 1.1
fo = np.abs(((A * 18 / (2 * np.pi)) % 1) - .5) * 2 * np.pi / 18 * R; lf = np.abs(R - 194)
folha = (fo / 5 + lf / 10 < 1); an |= folha; vi = np.where(folha, .8 - fo / 9, vi); vei |= folha & (fo < 1.2)
base[np.roll(an, 1, 0) & ~an] = PEDRA[0]; base[an] = dith(vi, PRATA[3:], .45)[an]
qs = []
for c in hexs("5a667a 4a9cb4 9ae4e8 f0fffa"):
    b = base.copy(); b[an & vei] = c; qs.append(b)
P.chao(qs)

pol = []
for c1, c2 in ((OUROF[9], OUROF[6]), (OUROF[8], OUROF[5]), (LUME[4], LUME[2]), (LUME[3], LUME[1])):
    q = vazio(3, 3); q[1, 1] = [*c1, 255]
    if len(pol) % 2 == 0: q[0, 1] = q[1, 0] = q[1, 2] = q[2, 1] = [*c2, 255]
    pol.append(q)
P.tex("vagalume.png", np.concatenate(pol, 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (a, b) in ((3 + d, 3), (3, 3 + d)): br[b, q * 7 + a] = [*LUME[4 if abs(d) < raio_ else 2], 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-220, -190, 440, 110], "qtd": 16, "f": .5, "fy": 1.0, "z": -55}]
P.l["brilhos"] = [list(l) for l in LANT]
P.fim()

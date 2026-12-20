"""(20/12) Palco "O HANGAR DA NAVE-FORTALEZA" da Ruína Arcana: o hangar escuríssimo de uma nave-fortaleza, todo
azul-marinho e preto, iluminado por tubos de luz ciano gelada nos pilares inclinados e no teto. Ao fundo, a janela
enorme em arco semi-elíptico dividida por montantes de luz, dando para o espaço (estrelas, nebulosa, um planeta
anelado cortado pela borda e naves que chegam de um salto e ficam paradas); diante dela, a fileira de soldados
de armadura grafite com viseira âmbar atrás do guarda-corpo. Na frente, o convés preto espelhado com o alvo de
pouso que acende em ciano. Tudo desenhado em código (original), no mesmo formato dos outros palcos
(ver scripts/cenario_pixel.gd e gerar_cidadela.py).
uso: python gerar_hangar.py <pasta assets/cenarios>"""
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
ESP = hexs("010206 02040b 040712 060a19 080e22 0b132c 0f1938 142144 1a2a52")
NAVY = hexs("010207 03050d 050813 080c1b 0b1124 0f172f 141e3b 1a2748 213157 2a3d69 34497b 41588f")
CIANO = hexs("082434 0c3a4e 115468 18748a 2398ac 3cbccc 74dce6 b6f2f6 effeff")
GLOW = hexs("040e16 061822 0a2634 0e3546 13465a")
AMBAR = hexs("1e0e04 4a2208 86420c c06c16 ec9e2c ffd27a fff4d0")
GRAF = hexs("030408 07090f 0c1018 121824 1a2232 232d42 2e3a54 3c4a68 4e5e80")
PLANETA = hexs("05060f 0a0c1c 10142a 161c3a 1e284c 28365e 344772 435a86 5a729c 7a92b6")
NEBU = hexs("070816 0c0c22 130f30 1b1440 22184c")
TINTA = hexs("101828 1a2638 2a3a50 3c5068")                                  # tinta das marcas de pouso
LUZ = [206, 222, 255]
VPX, VPY = 0, -130                                                                   # ponto de fuga (meio da janela)

P = Palco("hangar", "O HANGAR DA NAVE-FORTALEZA", 14, [3, 5, 12], LUZ)


def estrela(im, x_, y_, cor, cruz=0, cor2=None):
    h, w = im.shape[:2]
    if 0 <= x_ < w and 0 <= y_ < h: im[y_, x_] = [*cor, 255]
    for d in range(1, cruz + 1):
        for (a, b) in ((x_ + d, y_), (x_ - d, y_), (x_, y_ + d), (x_, y_ - d)):
            if 0 <= a < w and 0 <= b < h: im[b, a] = [*(cor2 if cor2 is not None else cor), 255]


# ================================================================ 1. o espaço (visto pela janela)
W, H = 640, 420; EX0, EY0 = -320, -370; x, y = malha(W, H); X = x + EX0; Y = y + EY0
v = 0.08 + np.clip((Y + 210) / 150, 0, 1) ** 1.6 * 0.30                              # o vidro pega a luz do hangar embaixo
v += (fbm(x / 70, y / 40, 101, 4) - 0.5) * 0.10
# nebulosa: véus violeta e azul-petróleo no alto à direita, cortados por filamentos escuros
nb = fbm(x / 60 + 3, y / 34, 103, 5) * np.exp(-np.hypot((X - 110) / 190, (Y + 190) / 90) ** 2)
fil = fbm(x / 14, y / 9, 105, 3)
im = dith(v, ESP, 0.7); im = np.dstack([im, np.full((H, W), 255, np.uint8)])
mn = nb > 0.22 + bayer(H, W) * 0.24
pinta(im, mn, dith((nb - 0.2) * 2.0 + (fil - 0.5) * 0.5, NEBU))
pinta(im, mn & (fil < 0.34) & (bayer(H, W) > 0.4), ESP[2])                       # veios escuros de poeira
mn2 = (nb > 0.42 + bayer(H, W) * 0.2) & (fil > 0.5)
pinta(im, mn2, dith((nb - 0.4) * 3 + 0.2, GLOW[1:]))
# estrelas: muitas apagadas, algumas fortes
rs = np.random.RandomState(7); ESTRELAS = []
for i in range(900):
    ex, ey = rs.randint(1, W - 1), rs.randint(1, H - 1)
    b = rs.rand() ** 3
    cor = [ESP[5], ESP[7], hexs("3a4c70")[0], hexs("6c84ac")[0], hexs("b4c8e8")[0]][min(4, int(b * 5))]
    im[ey, ex, :3] = cor
    if b > 0.55: ESTRELAS.append((ex, ey))
for i in range(14):
    ex, ey = rs.randint(10, W - 10), rs.randint(20, 300)
    estrela(im, ex, ey, hexs("d8e6ff")[0], 1, hexs("4a5e88")[0])
P.camada("espaco", im, EX0, EY0, 0.02, 0.2, -100)

# estrelas cintilando (mesma posição do espaço; em cada quadro uma parte acende em cruz)
Q = []; rs = np.random.RandomState(11)
fase_e = rs.randint(0, 8, len(ESTRELAS))
for q in range(8):
    im = vazio(W, H)
    for k, (ex, ey) in enumerate(ESTRELAS):
        d = (q - fase_e[k]) % 8
        if d == 0: estrela(im, ex, ey, hexs("f4f8ff")[0], 1, hexs("7088b8")[0])
        elif d == 1: estrela(im, ex, ey, hexs("b4c8e8")[0])
    Q.append(im)
P.anim("estrelas", Q, 5, [(EX0, EY0, 0)], 0.02, 0.2, -99)

# ================================================================ 2. o planeta anelado (cortado pela borda da janela)
W, H = 340, 300; x, y = malha(W, H); im = vazio(W, H)
PCX, PCY, PR = 170, 160, 66
dx, dy = (x - PCX) / PR, (y - PCY) / PR; rr = np.hypot(dx, dy)
disco = rr < 1
z = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
L = np.array([0.62, -0.46, 0.64]); L = L / np.linalg.norm(L)                       # a estrela vem do alto à direita
lam = np.clip(dx * L[0] + dy * L[1] + z * L[2], 0, 1)
lat = dy + 0.08 * dx                                                                 # faixas levemente inclinadas
faixa = np.sin(lat * 15 + fbm(x / 30, y / 6, 201, 4) * 5) * 0.5 + 0.5
nuv = fbm(x / 14 + lat * 10, y / 5, 203, 4)
vp = lam ** 0.8 * 0.85 + (faixa - 0.5) * 0.22 * (lam + 0.15) + (nuv - 0.5) * 0.18 * lam
pinta(im, disco, dith(vp, PLANETA, 0.9))
# lado noturno: luzinhas de cidades (frias) e um véu de aurora na borda escura
noite = disco & (lam < 0.04) & (fbm(x / 2, y / 2, 205, 3) > 0.72) & (rr < 0.93) & (bayer(H, W) > 0.6)
pinta(im, noite, GLOW[3]); pinta(im, noite & (fbm(x / 3, y / 3, 207, 2) > 0.62), CIANO[2])
# atmosfera: aro ciano no lado da luz e um halo pontilhado fino fora do disco
aro = (rr > 0.955) & disco & (lam > 0.05)
pinta(im, aro, dith(lam * 1.2, CIANO[2:7]))
halo = (rr >= 1) & (rr < 1.07) & (np.clip(dx * L[0] + dy * L[1], 0, 1) * np.exp(-(rr - 1) * 30) > bayer(H, W) * 0.6 + 0.05)
pinta(im, halo, CIANO[2])
# anel fino inclinado (atrás do planeta em cima, na frente embaixo)
ang = -0.22; ux = (x - PCX) * np.cos(ang) + (y - PCY) * np.sin(ang); uy = -(x - PCX) * np.sin(ang) + (y - PCY) * np.cos(ang)
re = np.hypot(ux / 118, uy / 22)
anel = ((np.abs(re - 1) < 0.07) | (np.abs(re - 0.86) < 0.035)) & ~(disco & (uy < 0))
som_anel = disco & (np.abs(np.hypot(ux / 118, (uy - 7) / 22) - 1) < 0.06) & (uy > 0)  # sombra do anel no disco
pinta(im, som_anel, PLANETA[1])
va = 0.15 + 0.5 * np.clip(ux / 118 + 0.6, 0, 1) + (fbm(x / 3, y, 209, 2) - 0.5) * 0.3
pinta(im, anel, dith(va, hexs("141a30 222c48 324264 4a5e84 6c84a8")))
pinta(im, anel & (rr > 1) & (np.abs(re - 1) < 0.03), hexs("8aa2c4")[0])
# lua pequena perto
lx, ly, lr = 268, 92, 10
dl = np.hypot(x - lx, y - ly); lu = dl < lr
lam2 = np.clip(((x - lx) * L[0] + (y - ly) * L[1]) / lr + np.sqrt(np.clip(1 - (dl / lr) ** 2, 0, 1)) * L[2], 0, 1)
pinta(im, lu, dith(lam2 * 0.8 + (fbm(x / 3, y / 3, 211, 2) - 0.5) * 0.25, hexs("0c0e18 1c2030 323a50 54607a 8a98b0")))
P.camada("planeta", im, -150 - PCX, -176 - PCY, 0.06, 0.25, -97)

# ================================================================ 3. naves (originais)
CASCO = hexs("05070e 0b0f1a 121828 1b2438 26324a 344360 4a5c7c 6a7e9e")
MOTOR = hexs("0c3a4e 2398ac 74dce6 effeff")


def casco(im, m, x, y, cy, h_, luzes_topo=True):
    """pinta um casco com sombreamento (luz de cima), aro ciano no topo e linhas de painel"""
    v = 0.62 - (y - cy) / h_ * 0.9 + (fbm(x / 3, y / 2, 301, 2) - 0.5) * 0.12
    pinta(im, m, dith(v, CASCO))
    pinta(im, m & ((x.astype(int) % 7) == 0) & (y > cy - 1), CASCO[1])
    if luzes_topo: pinta(im, borda(m, 0, -1), CIANO[3])
    pinta(im, borda(m, 0, 1), CASCO[0])


def nave_a(w, h, ox, oy, brilho_motor=1, pisca=True, flare=False):
    """a lança-fenda: espinha longa com proa bifurcada, anel-motor atrás e quilha embaixo (44x16)"""
    im = vazio(w, h); x, y = malha(w, h); x = x - ox; y = y - oy
    esp = (x > 6) & (x < 36) & (y > 6 - (x > 28) * (x - 28) * 0.25) & (y < 10.5)
    cab = np.hypot((x - 23) / 6.5, (y - 6) / 3.2) < 1                               # cabine
    pr1 = (x >= 34) & (x < 44 - (y < 7) * 1) & (np.abs(y - 6.5) < 1.0)              # proa em forquilha
    pr2 = (x >= 34) & (x < 42) & (np.abs(y - 9.5) < 1.0)
    qui = (x > 13) & (x < 27) & (y >= 10) & (y < 10 + (x - 13) * 0.42) & (y < 15)      # quilha varrida pra trás
    corpo = esp | cab | pr1 | pr2 | qui
    casco(im, corpo, x, y, 6, 9)
    pinta(im, cab & (np.abs(y - 5) < 0.8) & (x > 19) & (x < 27), CIANO[5])             # vidro da cabine
    anel = (np.abs(np.hypot((x - 5) / 2.6, (y - 8) / 7.2) - 1) < 0.22)               # anel-motor de perfil
    pinta(im, anel, dith(0.5 - (y - 8) / 16, CASCO[2:]))
    nucleo = np.hypot((x - 5) / 1.4, (y - 8) / 5.2) < 1
    pinta(im, nucleo, MOTOR[min(3, brilho_motor)])
    if flare:
        fl = (x < 4) & (x > -14) & (np.abs(y - 8) < 3.2 - (4 - x) * 0.15)
        pinta(im, fl, dith(1 - (4 - x) / 18, MOTOR))
    if pisca:
        for (a, b) in ((43, 6), (41, 9)):
            if 0 <= a + ox < w: im[b + oy, a + ox] = [*AMBAR[5], 255]
    return im


def nave_b(w, h, ox, oy, brilho_motor=1, pisca=True, flare=False):
    """o cargueiro-arco: casco em bloco com o nariz chanfrado, um arco dorsal e três cápsulas de carga (40x18)"""
    im = vazio(w, h); x, y = malha(w, h); x = x - ox; y = y - oy
    corpo = (x > 5) & (x < 36 - np.clip(y - 9, 0, 9) * 0.8) & (y > 8) & (y < 14)
    nariz = (x >= 30) & (x < 39 - np.abs(y - 11) * 0.9) & (y > 9) & (y < 13)
    arco = (np.abs(np.hypot((x - 20) / 13, (y - 9.5) / 8) - 1) < 0.10) & (y < 9)
    caps = np.zeros_like(corpo)
    for cx_ in (11, 18, 25):
        caps |= np.hypot((x - cx_) / 3.2, (y - 15) / 2) < 1
    corpo_ = corpo | nariz | arco | caps
    casco(im, corpo_, x, y, 9, 8)
    pinta(im, caps, dith(0.35 - (y - 15) / 6, CASCO[1:6])); pinta(im, caps & borda(caps, 0, -1), CASCO[5])
    pinta(im, nariz & (np.abs(y - 10.5) < 0.6) & (x > 32), CIANO[5])
    for k, cy_ in enumerate((9.5, 11.5, 13)):
        mm = (x > 2) & (x < 6) & (np.abs(y - cy_) < 0.8)
        pinta(im, mm, MOTOR[min(3, brilho_motor)])
        if flare: pinta(im, (x < 3) & (x > -12) & (np.abs(y - cy_) < 0.9), dith(1 - (3 - x) / 16, MOTOR))
    if pisca:
        for (a, b) in ((20, 1), (38, 11)):
            if 0 <= a + ox < w and 0 <= b + oy < h: im[b + oy, a + ox] = [*AMBAR[5], 255]
    return im


def silhueta_clara(im, cor):
    """a nave inteira num tom só (clarão do salto)"""
    o = im.copy(); o[im[..., 3] > 0, :3] = cor; return o


def clarao(im, cx, cy, r, cores):
    """clarão em degraus de pixel: losango + cruz, do centro (claro) pra fora"""
    h, w = im.shape[:2]; x, y = malha(w, h)
    d = np.abs(x - cx - 0.5) + np.abs(y - cy - 0.5)
    for k, c in enumerate(cores):
        rk = r * (1 - k / len(cores))
        pinta(im, (d < rk) & ((d < rk * 0.5) | ((np.abs(x - cx - 0.5) < 1) | (np.abs(y - cy - 0.5) < 1)) | (bayer(h, w) > 0.5)), c)


def risco(im, x0, x1, cy, grossura, cores):
    """o risco de luz do salto: núcleo claro na frente (x1), cauda que apaga (x0)"""
    h, w = im.shape[:2]; x, y = malha(w, h)
    t = np.clip((x - x0) / max(1, x1 - x0), 0, 1)
    m = (x >= x0) & (x <= x1) & (np.abs(y - cy - 0.5) < grossura * (0.35 + 0.65 * t))
    pinta(im, m & (t > bayer(h, w) * 0.7), dith(t, cores))


def folha_salto(desenha, w, h, sx, sy, sw, sh, n=120, chega=6):
    """quadros de uma nave que chega de um salto (pela esquerda, virada pra direita), fica e salta de novo.
    sx, sy: canto da nave no quadro; sw, sh: tamanho da nave"""
    Q = []; fy_ = sy + sh // 2; frente = sx + sw
    BR = hexs("1e94aa 74dce6 effeff")
    for q in range(n):
        im = vazio(w, h); k = q - chega
        if k < 0:
            pass
        elif k == 0:
            clarao(im, frente - 1, fy_, 3, [CIANO[6], CIANO[8]])
        elif k == 1:
            risco(im, 0, frente, fy_, 1.2, BR)
        elif k == 2:
            risco(im, frente - 52, frente, fy_, 2.2, BR); clarao(im, frente - 2, fy_, 5, [CIANO[5], CIANO[7], CIANO[8]])
        elif k == 3:
            im = silhueta_clara(desenha(w, h, sx, sy, 3, False), CIANO[7])
            risco(im, sx - 18, sx + 4, fy_, 1.5, BR); clarao(im, sx + sw // 2, fy_, 13, [CIANO[3], CIANO[5], CIANO[7]])
            im2 = silhueta_clara(desenha(w, h, sx, sy, 3, False), CIANO[8]); pinta(im, im2[..., 3] > 0, CIANO[8])
        elif k == 4:
            im = desenha(w, h, sx, sy, 3, False)
            clarao(im, sx + sw // 2, fy_, 8, [GLOW[3], CIANO[2]])
            im2 = desenha(w, h, sx, sy, 3, False); pinta(im, im2[..., 3] > 0, im2[..., :3])
            pinta(im, borda(im2[..., 3] > 0, 0, -1), CIANO[6])
        elif k == 5:
            im = desenha(w, h, sx, sy, 2, False); pinta(im, borda(im[..., 3] > 0, 0, -1), CIANO[5])
        elif 6 <= k < n - chega - 14:
            # parada (vai andando devagar pela chave "anda"): motor respira e as luzes de posição piscam
            im = desenha(w, h, sx, sy, 1 + (q % 4 == 0), (q % 6) < 2)
        elif k < n - chega - 12:
            im = desenha(w, h, sx, sy, 3, False, True)                                    # motor acende pro salto
        elif k == n - chega - 12:
            im = silhueta_clara(desenha(w, h, sx, sy, 3, False, True), CIANO[7])
        elif k == n - chega - 11:
            risco(im, sx, frente, fy_, 1.0, BR); clarao(im, frente - 1, fy_, 4, [CIANO[6], CIANO[8]])
        elif k == n - chega - 10:
            risco(im, frente - 14, frente, fy_, 0.8, BR); clarao(im, frente, fy_, 7, [CIANO[4], CIANO[6], CIANO[8]])
        elif k == n - chega - 9:
            clarao(im, frente, fy_, 3, [CIANO[5], CIANO[7]])
        Q.append(im)
    return Q


FPS_SALTO, P_SALTO = 6, 20.0
NS = int(FPS_SALTO * P_SALTO)


def salto(nome, desenha, w, h, sx, sy, sw, sh, chegada_x, y_, vx, fase, espelha=False, f=0.1, fy=0.3, z=-95):
    """coloca a nave que salta: a chave "anda" leva a nave devagar (vx px/s); o período da volta é o mesmo
    da folha de quadros (P_SALTO), e a emenda da volta cai no quadro 0 (vazio)."""
    Q = folha_salto(desenha, w, h, sx, sy, sw, sh, NS)
    if espelha: Q = [q[:, ::-1] for q in Q]
    P.tex(nome + ".png", np.concatenate(Q, 1))
    lar = abs(vx) * P_SALTO
    t_w = (-fase / FPS_SALTO) % P_SALTO                    # instante em que a folha está no quadro 0
    t_c = t_w + (6 + 4) / FPS_SALTO                        # nave inteira na tela (quadro 10)
    # canto do sprite no instante da chegada = chegada_x - (posição da nave dentro do quadro)
    nx = (w - sx - sw) if espelha else sx
    canto_c = chegada_x - nx
    # depois da emenda o sprite está em x0 (vx > 0) ou em x1 (vx < 0) e anda vx
    if vx > 0: x0 = canto_c - (t_c - t_w) * vx
    else: x0 = canto_c - (t_c - t_w) * vx - lar
    x1 = x0 + lar
    bx = x0 + ((-t_w * vx) % lar)
    P.l["animados"].append(dict(tex=nome + ".png", quadros=NS, fps=FPS_SALTO, pos=[round(bx, 2), y_], f=f, fy=fy, z=z,
                                fase=fase, anda=[vx, round(x0, 2), round(x1, 2)]))


# duas naves se revezando: uma chega a cada 10 s e fica uns 16 s parada (andando devagar) antes de saltar de novo
salto("nave_salto_a", nave_a, 132, 22, 86, 3, 44, 16, -84, -168, 2.4, 0)
salto("nave_salto_b", nave_b, 124, 22, 82, 2, 40, 18, 52, -138, -2.0, NS // 2, espelha=True)

# naves ao longe atravessando devagar (silhuetas pequenas, luz piscando)
def nave_longe(tipo, q):
    w, h = 30, 9; im = vazio(w, h); x, y = malha(w, h)
    if tipo == 0:   # comprida, com módulos em contas
        m = ((x > 2) & (x < 27) & (np.abs(y - 4.5) < 1.2)) | (np.hypot((x - 9) / 3, (y - 4.5) / 2.6) < 1) | (np.hypot((x - 17) / 3, (y - 4.5) / 2.6) < 1)
        m |= (x > 24) & (x < 29 - np.abs(y - 4.5)) & (np.abs(y - 4.5) < 2)
    else:           # disco achatado com espinho na frente
        m = (np.hypot((x - 12) / 9, (y - 5) / 2.6) < 1) | ((x > 18) & (x < 28) & (np.abs(y - 5) < 0.7)) | ((np.abs(x - 12) < 3) & (y > 1.5) & (y < 4))
    pinta(im, m, dith(0.55 - (y - 4) / 8, CASCO[1:6])); pinta(im, borda(m, 0, -1), CASCO[5])
    pinta(im, m & (x < 4), MOTOR[1 + (q % 2)])
    if q == 0: im[4 if tipo == 0 else 5, 28 if tipo == 0 else 27] = [*AMBAR[5], 255]
    return im
for k, (yy_, vx, x0) in enumerate([(-196, 4.0, -60), (-120, -3.0, 150)]):
    nome = "nave_longe_%d" % k
    P.tex(nome + ".png", np.concatenate([nave_longe(k, q) if vx > 0 else nave_longe(k, q)[:, ::-1] for q in range(4)], 1))
    P.l["animados"].append(dict(tex=nome + ".png", quadros=4, fps=3, pos=[x0, yy_], f=0.04, fy=0.22, z=-98, fase=k,
                                anda=[vx, -460, 460]))


# ================================================================ utilitários do metal: painéis e tubos
def retangulos(x0, y0, x1, y1, rs, minw=8, minh=5, prof=0, maxp=7):
    """divide um retângulo em painéis de tamanhos variados (árvore de cortes)"""
    w, h = x1 - x0, y1 - y0
    if prof >= maxp or (w < minw * 2 and h < minh * 2) or (prof > 2 and rs.rand() < 0.16):
        return [(x0, y0, x1, y1)]
    if (w / minw > h / minh and w >= minw * 2) or h < minh * 2:
        c = int(x0 + w * rs.uniform(0.3, 0.7)); return retangulos(x0, y0, c, y1, rs, minw, minh, prof + 1, maxp) + retangulos(c, y0, x1, y1, rs, minw, minh, prof + 1, maxp)
    c = int(y0 + h * rs.uniform(0.3, 0.7)); return retangulos(x0, y0, x1, c, rs, minw, minh, prof + 1, maxp) + retangulos(x0, c, x1, y1, rs, minw, minh, prof + 1, maxp)


def paineis(v, x0, y0, x1, y1, seed, minw=8, minh=5, maxp=7, forca=1.0, luzes=None, densas=0.5):
    """relevo de painéis e 'greebles' somado ao mapa de valor v (luz de cima): bisel claro em cima, sombra
    embaixo, juntas escuras, grades de ventilação, canos e luzinhas (devolvidas em luzes)"""
    rs = np.random.RandomState(seed)
    for (a, b, c, d) in retangulos(x0, y0, x1, y1, rs, minw, minh, 0, maxp):
        if c - a < 2 or d - b < 2: continue
        prof = rs.choice([-1, 0, 0, 1])
        sub = v[b:d, a:c]
        sub += (prof * 0.05 + rs.uniform(-0.03, 0.03)) * forca
        sub[0, :] += (0.12 if prof >= 0 else -0.06) * forca; sub[:, 0] += 0.04 * forca
        sub[-1, :] -= 0.16 * forca; sub[:, -1] -= 0.07 * forca
        w, h = c - a, d - b
        tipo = rs.rand()
        if w > 7 and h > 6 and tipo < 0.22 * densas * 2:                              # grade de ventilação
            sub[2:-2:2, 2:-2] -= 0.14 * forca; sub[3:-2:2, 2:-2] += 0.03 * forca
        elif w > 10 and h > 4 and tipo < 0.36 * densas * 2:                           # cano deitado
            cy_ = h // 2; perf = np.array([0.10, 0.06, -0.02, -0.12])
            for i, p in enumerate(perf):
                if 0 <= cy_ - 2 + i < h: sub[cy_ - 2 + i, 1:-1] += p * forca * 1.4
        elif w > 5 and h > 5 and tipo < 0.50 * densas * 2:                            # rebites nos cantos
            for (yy_, xx_) in ((1, 1), (1, w - 2), (h - 2, 1), (h - 2, w - 2)):
                sub[yy_, xx_] += 0.18 * forca
        elif w > 6 and h > 8 and tipo < 0.60 * densas * 2:                            # chapa com nervuras verticais
            sub[2:-2, 2:-2:3] -= 0.08 * forca
        if luzes is not None and w > 6 and h > 4 and rs.rand() < 0.13:
            luzes.append((a + rs.randint(2, w - 2), b + rs.randint(1, h - 2), rs.rand() < 0.25))
    return v


def tubo_luz(im, m_eixo, dist, larg=1.0, caixa=2.5, segmento=None, apagado=False):
    """tubo de luz: núcleo quase branco, borda ciano, caixa escura em volta. dist = distância ao eixo (px)"""
    cx_ = m_eixo & (dist < caixa + larg)
    pinta(im, cx_, NAVY[1])
    nuc = m_eixo & (dist < larg)
    if segmento is not None: nuc &= segmento
    if apagado:
        pinta(im, nuc, CIANO[1]); return nuc
    pinta(im, nuc, CIANO[6]); pinta(im, nuc & (dist < larg * 0.5), CIANO[8])
    return nuc


def halo(w, h, nucleo, raio, cores, forca=1.0, achata=1.0):
    """brilho aditivo em volta de uma máscara (para pulsos): distância aproximada pelo borrão da máscara"""
    from numpy.fft import rfft2, irfft2
    yy, xx = np.mgrid[0:h, 0:w]
    k = np.exp(-np.hypot(np.minimum(xx, w - xx), np.minimum(yy, h - yy) * achata) / raio)
    g = irfft2(rfft2(nucleo.astype(float)) * rfft2(k), (h, w))
    g = g / max(g.max(), 1e-6) * forca
    im = vazio(w, h); pinta(im, g > bayer(h, w) * 0.85 + 0.06, dith(g, cores))
    return im


# ================================================================ 4. a parede do fundo com a janela em arco
W, H = 820, 264; PX0, PY0 = -410, -340                                               # mundo = textura + (PX0, PY0)
x, y = malha(W, H); X = x + PX0; Y = y + PY0; im = vazio(W, H)
JA, JB, JY = 214, 124, -84                                                           # janela: semi-elipse
re = np.hypot(X / JA, (Y - JY) / JB)
gre = np.hypot(X / JA ** 2, (Y - JY) / JB ** 2) / np.maximum(re, 1e-3)
dj = (re - 1) / np.maximum(gre, 1e-6)                                                # distância (px) à borda da janela
janela = (dj < 0) & (Y < JY)
ang = np.arctan2(-(Y - JY) / JB, X / JA)                                             # 0 (direita) .. pi (esquerda)
# luz que banha a parede: a moldura da janela, os tubos dos lados e a faixa do teto
lum = 0.16 * np.exp(-np.clip(dj, 0, None) / 26) * (Y < JY + 4) + 0.05 * np.exp(-np.abs(Y + 250) / 10)
for xt in (-238, 238):
    lum = lum + 0.13 * np.exp(-np.abs(X - xt) / 12)
v = 0.20 + lum - np.clip((np.abs(X) - 250) / 300, 0, 1) * 0.08 - np.clip((-200 - Y) / 200, 0, 1) * 0.04
v += (fbm(x / 9, y / 9, 401, 3) - 0.5) * 0.05
luzes = []
paineis(v, 0, 0, W, H, 403, 9, 6, 8, 1.0, luzes)
# placas grandes por trás (faixas horizontais da estrutura)
for yb_ in (-300, -250, -226):
    v[np.abs(Y - yb_) < 3] = v[np.abs(Y - yb_) < 3] * 0.6 + 0.02
    v[np.abs(Y - yb_ + 3) < 0.6] += 0.12
pinta(im, np.ones((H, W), bool), dith(v, NAVY))
# raios de estrutura nos lados (a parede inclinada dos flancos: nervuras que fogem pro ponto de fuga)
raio_ = np.hypot(X - VPX, Y - VPY); ar_ = np.arctan2(Y - VPY, X - VPX)
for s in (-1, 1):
    for a0 in (0.26, 0.52, 0.80):
        aa = np.pi - a0 if s < 0 else a0
        dl_ = np.abs(np.sin(ar_ - (-aa))) * raio_                                   # distância à semirreta (pra cima)
        m_ = (dl_ < 2.5) & (np.cos(ar_ + aa) > 0) & (raio_ > 250) & ~janela
        pinta(im, m_, NAVY[2]); pinta(im, m_ & (dl_ < 0.8), NAVY[7])
# moldura da janela: lábio de luz por dentro, aro de metal com juntas radiais, filete de luz por fora
fr = (dj >= 0) & (dj < 17) & (Y < JY + 1)
seg = ang * 20 / np.pi; junta = np.abs(seg - np.round(seg)) * np.pi / 20 * (JA + 8) < 0.9
vf = 0.42 - (dj - 4) / 26 + (fbm(x / 4, y / 4, 405, 2) - 0.5) * 0.1 + np.where(X < 0, 0.04, -0.02)
pinta(im, fr, dith(vf, NAVY[2:]))
pinta(im, fr & junta & (dj > 4) & (dj < 14), NAVY[1])
pinta(im, fr & (dj > 13) & (dj < 14.2), CIANO[4])
pinta(im, fr & (dj > 14.2), NAVY[0])
pinta(im, fr & (dj < 3.2), NAVY[0])
lab = fr & (dj < 1.8)
pinta(im, lab, CIANO[6]); pinta(im, fr & (dj < 0.9), CIANO[8])
pontos = fr & (np.abs((seg - np.floor(seg)) - 0.5) * np.pi / 20 * (JA + 8) < 1.0) & (np.abs(dj - 8.5) < 1.0)   # luzinhas no meio de cada aduela
pinta(im, pontos, CIANO[4])
# peitoril embaixo da janela (a luz de baixo da moldura continua reta)
pe = (np.abs(X) < JA + 17) & (Y >= JY) & (Y < -76)
pinta(im, pe, dith(0.30 - (Y - JY) / 20 + (fbm(x / 5, y, 407, 2) - 0.5) * 0.1, NAVY[1:9]))
pinta(im, pe & (Y < JY + 1.8), CIANO[5]); pinta(im, pe & (Y < JY + 0.9), CIANO[6])
im[janela] = 0
# montantes verticais (6) dividindo o vão em 7 panos, cada um com um filete de luz no meio
MONT = (-162, -108, -54, 54, 108, 162)
for mx in MONT:
    dm = np.abs(X - mx)
    mm = janela & (dm < 3.5)
    pinta(im, mm, dith(0.36 - dm / 8 + np.where(X < mx, 0.08, -0.04), NAVY[2:9]))
    fio = janela & (dm < 0.6)
    pinta(im, fio, dith(0.3 + np.clip((JY - Y) / 160, 0, 1) * 0.6, CIANO[2:7]))
    pinta(im, mm & (dm > 3) , NAVY[0])
    for yb_ in range(JY - 30, -260, -30):                                         # braçadeiras
        pinta(im, mm & (np.abs(Y - yb_) < 1.2), NAVY[8])
# segundo arco de luz por fora da moldura (concêntrico, em segmentos)
TUBOS_P = []
seg_a = np.abs(seg * 2 - np.round(seg * 2)) < 0.42
TUBOS_P.append(tubo_luz(im, (Y < JY + 1) & (dj > 19) & (dj < 30) & ~janela, np.abs(dj - 24.5), 0.9, 2.6, seg_a))
# faixa de luz do teto (vista nos pulos)
segh = (np.abs(((X + 410) % 46) - 23) < 21)
TUBO_TETO = tubo_luz(im, (np.abs(X) < 410), np.abs(Y + 262), 0.8, 2.4, segh)
# luzinhas dos painéis (indicadores)
for (lx_, ly_, amb) in luzes:
    if 0 <= ly_ < H and 0 <= lx_ < W and not janela[ly_, lx_] and not fr[ly_, lx_]:
        im[ly_, lx_, :3] = AMBAR[4] if amb else CIANO[4]
# porta de carga selada no flanco esquerdo e baia de carga no direito (aparecem com a câmera nas pontas)
for s in (-1, 1):
    px_ = s * 318
    pm = (np.abs(X - px_) < 46) & (Y > -186) & (Y < -76)
    dx_ = X - px_
    dente = np.abs(dx_ - 4 * np.sign(((Y + 300) % 16) - 8)) < 1.0                      # junta em dentes no meio
    pinta(im, pm, dith(0.24 + (fbm(x / 6, y / 8, 409, 2) - 0.5) * 0.12 - (np.abs(dx_) > 43) * 0.1 + np.where(dx_ < 0, 0.03, -0.03), NAVY[1:9]))
    pinta(im, pm & dente, NAVY[0])
    faixa_ = pm & (Y > -94)
    pinta(im, faixa_, np.where((((X + Y) // 5) % 2 == 0)[..., None], AMBAR[2], NAVY[1])[faixa_])
    pinta(im, pm & (np.abs(Y + 186) < 1.5), CIANO[4]); pinta(im, borda(pm, 0, -1), NAVY[8])
    for k in range(3):
        lx_ = int(px_ - 12 + k * 12 - PX0); ly_ = int(-192 - PY0)
        im[ly_:ly_ + 2, lx_:lx_ + 3, :3] = AMBAR[3 + (k == 1)]; im[ly_:ly_ + 2, lx_:lx_ + 3, 3] = 255
PAREDE_IM = im.copy()
P.camada("parede", im, PX0, PY0, 0.5, 1.0, -60)
PAREDE_FR = fr; PAREDE_LAB = lab

# brilho aditivo da moldura e dos tubos (zumbido: pulsa rápido e fraco) e o clarão da moldura (lento)
nuc = lab | (pe & (Y < JY + 1.8))
P.pulso("brilho_moldura", halo(W, H, nuc | (fr & (dj > 13) & (dj < 14.2)), 7, GLOW[1:], 1.15), [(PX0, PY0)], 0.5, 1.0, -59, 0.55, 0.95, 3.2)
P.pulso("brilho_tubos_p", halo(W, H, TUBOS_P[0] | TUBO_TETO, 6, GLOW[1:], 1.1), [(PX0, PY0)], 0.5, 1.0, -59, 0.6, 0.8, 0.45)


# ================================================================ 5. a fileira de soldados diante da janela
def soldado(q, n, var):
    """soldado de armadura grafite com placas angulares, elmo de viseira única e meia-capa num ombro; contraluz
    da janela atrás. var 0: lança-energia; 1: escudo alto; 2: oficial (capa longa, crista, viseira ciano)"""
    w, h = 22, 56; im = vazio(w, h); x, y = malha(w, h)
    ph = q / n
    resp = int((np.sin(ph * 4 * np.pi) > 0.3))                                       # respira (2 vezes por volta)
    troca = int(0.62 < ph < 0.84)                                                    # troca o peso de perna
    cx = 11.0; T0 = 7                                                                # topo do elmo
    yu = lambda yy_: yy_ + resp                                                      # parte de cima desce ao expirar
    def peca(m, v0, aro=True):
        v = v0 - (y - T0) / 160 + np.where(x < cx, 0.06, -0.04) + (fbm(x / 2, y / 2, 501 + var, 2) - 0.5) * 0.08
        pinta(im, m, dith(v, GRAF))
        if aro:
            pinta(im, m & borda(m, -1, 0) & (x < cx + 2), GRAF[7])
            pinta(im, m & borda(m, 1, 0) & (x > cx - 2), GRAF[5])
            pinta(im, m & borda(m, 0, -1), CIANO[3])
    # meia-capa no ombro direito da tela (atrás do braço), mais longa no oficial
    cl = T0 + (40 if var == 2 else 27)
    capa = (x > cx + 3) & (x < cx + 10.5 + (y - T0) * 0.04) & (y > yu(T0 + 11)) & (y < cl - (x - cx - 3) * 0.6)
    if var == 2: capa |= (x < cx - 3) & (x > cx - 10.5 - (y - T0) * 0.04) & (y > yu(T0 + 11)) & (y < cl - (cx - 3 - x) * 0.6)
    pinta(im, capa, dith(0.30 - (y - T0) / 70 + np.sin(x * 1.4 + y * 0.2) * 0.06, hexs("05070e 0b101c 121a2c 1a2440 24305a")))
    pinta(im, capa & borda(capa, 1, 0), CIANO[1])
    # pernas: coxas, joelheiras, grevas angulares e botas; vão entre as pernas
    for s_ in (-1, 1):
        dxp = s_ * 2.6 + (troca * 0.6 if s_ > 0 else 0)
        coxa = (np.abs(x - cx - dxp) < 2.0) & (y > T0 + 29) & (y < T0 + 38)
        grev = (np.abs(x - cx - dxp - s_ * 0.3) < 1.9 + (y - T0 - 38) * 0.06) & (y >= T0 + 38) & (y < T0 + 46)
        peca(coxa, 0.30); peca(grev, 0.36)
        pinta(im, (np.abs(x - cx - dxp) < 2.0) & (np.abs(y - (T0 + 38)) < 1), GRAF[6])   # joelheira
        bota = (np.abs(x - cx - dxp - s_ * 0.6) < 2.5) & (y >= T0 + 46) & (y < T0 + 49)
        peca(bota, 0.20, False)
    # escarcelas (lâminas do saiote) com o vão no meio
    sa = (np.abs(x - cx) < 4.8 + (y - T0 - 24) * 0.25) & (y > yu(T0 + 23)) & (y < T0 + 30) & ~((np.abs(x - cx) < 0.8) & (y > T0 + 26))
    peca(sa, 0.32); pinta(im, sa & (np.abs(np.abs(x - cx) - 2.6) < 0.5), GRAF[1])
    # tronco: couraça em V que afina na cintura
    tr = (np.abs(x - cx) < 5.4 - np.clip(y - yu(T0 + 16), 0, 9) * 0.22) & (y > yu(T0 + 10)) & (y < yu(T0 + 24))
    peca(tr, 0.42)
    pinta(im, tr & (np.abs(np.abs(x - cx) - (y - yu(T0 + 12)) * 0.45) < 0.55) & (y < yu(T0 + 21)), GRAF[1])
    pinta(im, tr & (np.abs(x - cx) < 0.6) & (y > yu(T0 + 12)) & (y < yu(T0 + 19)), GRAF[6])
    pinta(im, tr & (np.abs(y - yu(T0 + 22.5)) < 0.8), GRAF[1])                       # cinto
    pinta(im, (np.abs(x - cx) < 0.9) & (np.abs(y - yu(T0 + 22.5)) < 0.8), CIANO[3])  # fivela de luz
    pinta(im, (np.abs(x - cx) < 0.9) & (np.abs(y - yu(T0 + 14)) < 0.9), CIANO[2 + (q % 8 < 2)])   # núcleo no peito
    # braços (com vão de 1 px até o tronco) e manoplas
    for s_ in (-1, 1):
        br = (np.abs(x - cx - s_ * 7.7) < 1.5) & (y > yu(T0 + 13)) & (y < yu(T0 + 23))
        mao = (np.abs(x - cx - s_ * 7.4) < 1.7) & (y >= yu(T0 + 23)) & (y < yu(T0 + 27))
        peca(br, 0.30); peca(mao, 0.24, False)
        # ombreira angulosa: alta perto do pescoço, cai pra fora
        dxo = (x - cx) * s_
        om = (dxo > 2.5) & (dxo < 10) & (y > yu(T0 + 9) + (dxo - 2.5) * 0.45) & (y < yu(T0 + 15) + (dxo > 7.5) * 1)
        peca(om, 0.50)
        pinta(im, om & (np.abs(y - (yu(T0 + 12) + (dxo - 2.5) * 0.45)) < 0.5), GRAF[2])
    # elmo: capuz anguloso, queixo em ponta, viseira única
    el = (np.abs(x - cx) < 4.4 - np.clip(yu(T0 + 3) - y, 0, 9) * 0.8) & (y > yu(T0)) & (y < yu(T0 + 8))
    el |= (np.abs(x - cx) < 3.6 - (y - yu(T0 + 8)) * 0.9) & (y >= yu(T0 + 8)) & (y < yu(T0 + 11))
    if var == 2: el |= (np.abs(x - cx) < 0.7) & (y > yu(T0 - 3)) & (y <= yu(T0 + 1))   # crista
    peca(el, 0.44)
    pinta(im, el & borda(el, 0, -1), CIANO[5])
    pinta(im, (np.abs(x - cx) < 2.6) & (y >= yu(T0 + 10)) & (y < yu(T0 + 11)) & ~el, GRAF[2])   # gorjal
    vis = (np.abs(x - cx) < 3.4) & (np.abs(y - yu(T0 + 4.5)) < 0.7)
    pisca = (q % 16) == ((5 + var * 3) % 16)
    pal = (CIANO[3], CIANO[6], CIANO[8]) if var == 2 else (AMBAR[2], AMBAR[3], AMBAR[5])
    pinta(im, vis, pal[0] if pisca else pal[1])
    if not pisca: pinta(im, vis & (np.abs(x - cx - np.sin(ph * 2 * np.pi) * 1.5) < 0.8), pal[2])
    if var == 0:   # lança-energia em pé, na mão esquerda da tela
        lx_ = 3.5 + troca
        haste = (np.abs(x - lx_) < 0.6) & (y > 4) & (y < T0 + 49)
        pinta(im, haste, GRAF[5]); pinta(im, haste & (y < T0 + 22), GRAF[7])
        pinta(im, (np.abs(x - lx_) < 1.6) & (np.abs(y - yu(T0 + 24)) < 1.5), GRAF[4])   # mão na haste
        lam_ = (np.abs(x - lx_) + np.abs(y - 3) * 0.45 < 1.6) & (y < 7) & (y > -1)
        pulsa = (q % 4) < 2
        pinta(im, lam_, CIANO[5 if pulsa else 4]); pinta(im, lam_ & (np.abs(x - lx_) < 0.6), CIANO[8 if pulsa else 6])
    if var == 1:   # escudo alto e anguloso na frente do braço
        es = (x > 0.5) & (x < 8.5) & (y > yu(T0 + 13)) & (y < yu(T0 + 38) - np.abs(x - 4.5) * 0.9)
        pinta(im, es, dith(0.34 - (y - T0) / 110 + (x < 2) * 0.14, GRAF))
        pinta(im, es & borda(es, -1, 0), GRAF[7]); pinta(im, es & borda(es, 0, -1), CIANO[4])
        pinta(im, es & (np.abs(x - 4.5) < 0.6) & (y > yu(T0 + 16)) & (y < yu(T0 + 32)), CIANO[3 + (q % 8 < 4)])
    return im


N_SOL = 32
SOLD = {k: [soldado(q, N_SOL, k) for q in range(N_SOL)] for k in (0, 1, 2)}
for k in (0, 1, 2):
    P.tex("soldado_%d.png" % k, np.concatenate(SOLD[k], 1))
    P.tex("soldado_%de.png" % k, np.concatenate([q_[:, ::-1] for q_ in SOLD[k]], 1))
rs = np.random.RandomState(31)
SOLD_POS = []
xs_sold = list(range(-198, -43, 22)) + [0] + list(range(44, 199, 22))
for i, sx_ in enumerate(xs_sold):
    if sx_ == 0: var = 2
    else: var = 1 if (i % 4 == 1) else 0
    lado = "e" if sx_ > 0 else ""
    SOLD_POS.append((sx_ - 11, -136, SOLD[var][0][:, ::-1] if lado else SOLD[var][0]))
    P.l["animados"].append(dict(tex="soldado_%d%s.png" % (var, lado), quadros=N_SOL, fps=6, pos=[sx_ - 11, -80 - 49 - 7],
                                f=0.5, fy=1.0, z=-58, fase=int(rs.randint(0, N_SOL))))

# ---- guarda-corpo diante da fileira (contraluz da janela) e o degrau do estrado
W, H = 520, 30; GX0, GY0 = -260, -106; x, y = malha(W, H); X = x + GX0; Y = y + GY0; im = vazio(W, H)
lim = np.abs(X) < JA + 18
posto = lim & (np.abs(((X + 600) % 24) - 12) < 1.0) & (Y > -92)
cor_t = lim & (np.abs(Y + 92) < 1.0)                                                 # corrimão
meio_ = lim & (np.abs(Y + 87) < 0.5)
chapa = lim & (Y > -82) & (Y < -76)
pinta(im, posto | cor_t | meio_, NAVY[3]); pinta(im, posto & (X % 24 > 12.5), NAVY[5])
pinta(im, cor_t & (Y < -92.4), CIANO[2]); pinta(im, posto & borda(posto, 0, -1), CIANO[2])
pinta(im, chapa, dith(0.16 + (fbm(x / 5, y / 3, 511, 2) - 0.5) * 0.1 - (Y + 82) / 40, NAVY[1:8]))
pinta(im, chapa & borda(chapa, 0, -1), NAVY[7]); pinta(im, chapa & (np.abs(((X + 600) % 48)) < 0.8), NAVY[0])
GUARDA_IM = im.copy()
P.camada("guarda_corpo", im, GX0, GY0, 0.5, 1.0, -56)


# ================================================================ 6. a costela do hangar (pilares inclinados e viga do teto, mais perto)
FN = 0.66; BASE = -52                                                                # chão na linha y = -52 tem f = 0.66
W, H = 860, 288; NX0, NY0 = -430, -340
x, y = malha(W, H); X = x + NX0; Y = y + NY0; im = vazio(W, H)
AX = np.abs(X); S = np.sign(X)
INC = 0.22
xb = 244 + (Y - BASE) * INC                                                          # aresta de trás da face interna
xf = xb + 30                                                                         # quina entre a face interna e a frontal
face_i = (AX > xb) & (AX <= xf) & (Y < BASE)
face_f = (AX > xf) & (Y < BASE)
viga = (Y < -262)
sob = (Y >= -262) & (Y < -250) & (AX < xb + (Y + 262) * 0.0 + 2)                       # parte de baixo da viga (vista de baixo)
u = (AX - xb) / 30                                                                   # 0..1 na face interna
lum_i = 0.30 + 0.12 * np.exp(-np.abs(u - 0.33) * 6) + 0.12 * np.exp(-np.abs(u - 0.70) * 6)
v = np.where(face_i, lum_i - (BASE - Y) / 1400, 0.22 - np.clip((AX - xf) / 300, 0, 1) * 0.07)
v = np.where(viga, 0.27 - (Y + 262) / -400, v); v = np.where(sob, 0.30 - (Y + 262) / 50, v)
v += (fbm(x / 7, y / 7, 601, 3) - 0.5) * 0.05
luzes = []
# painéis: na face frontal e na viga (retângulos), na face interna faixas inclinadas
paineis(v, 0, 0, W, H, 603, 10, 7, 8, 1.0, luzes)
juntas_i = face_i & (np.abs(((Y + 400) % 19)) < 0.8)
v[juntas_i] -= 0.12; v[face_i & (np.abs(((Y + 400) % 19) - 1) < 0.6)] += 0.06
# nervuras horizontais grossas na face frontal
for yb_ in range(-300, BASE, 56):
    nb_ = face_f & (Y > yb_) & (Y < yb_ + 6)
    v[nb_] = 0.16 + (Y[nb_] - yb_) * -0.015; v[face_f & (np.abs(Y - yb_) < 0.7)] += 0.16
corpo = face_i | face_f | viga | sob
pinta(im, corpo, dith(v, NAVY))
pinta(im, corpo & (face_i & (u < 0.07)), NAVY[0])                                    # sombra no fundo da face interna
quina = (np.abs(AX - xf) < 1.0) & (Y < BASE) & (Y > -262)
pinta(im, quina, CIANO[3]); pinta(im, quina & (AX < xf - 0.2), NAVY[9])
pinta(im, (np.abs(Y + 262) < 1) & (AX < xb + 2), NAVY[8])                            # aresta da viga
pinta(im, viga & (np.abs(Y + 266) < 1.2) & (np.abs(((X + 430) % 22) - 11) < 1.2), CIANO[3])  # luzes de posição da viga
pinta(im, viga & (np.abs(Y + 266) < 1.2) & (np.abs(((X + 430) % 88) - 11) < 1.2), AMBAR[3])
# tubos de luz compridos nas faces internas (seguem a inclinação), em segmentos; um deles falha
TUB_N = []
seg_ = np.abs(((Y + 340) % 38) - 19) < 17
for k, uu in enumerate((0.33, 0.70)):
    dist = np.abs(AX - (xb + uu * 30)) / 1.024
    falha = (k == 1) & (X > 0) & (Y > -160) & (Y < -122)
    TUB_N.append(tubo_luz(im, face_i & (Y > -258) & (Y < BASE - 8) & ~falha, dist, 1.1, 2.8, seg_))
    tubo_luz(im, face_i & falha, dist, 1.1, 2.8, seg_, apagado=True)
# tubo na parte de baixo da viga e dois tubos verticais na face frontal
TUB_N.append(tubo_luz(im, sob & (AX < xb - 6), np.abs(Y + 256), 0.8, 2.2, np.abs(((X + 430) % 40) - 20) < 18))
for dx_ in (118,):
    TUB_N.append(tubo_luz(im, face_f & (Y > -250) & (Y < BASE - 14), np.abs(AX - (xf + dx_)), 0.9, 2.4, np.abs(((Y + 330) % 52) - 26) < 23))
# barras de luz inclinadas na face frontal (degraus que descem pra fora, como nervuras acesas)
for yk in range(-252, BASE - 24, 40):
    dxs = AX - (xf + 7)
    lin_ = Y - (yk + dxs * 0.34)
    m_ = face_f & (dxs > 0) & (dxs < 84)
    pinta(im, m_ & (np.abs(lin_ + 4) < 1.2), NAVY[7])                                 # aba de cima (pega a luz)
    TUB_N.append(tubo_luz(im, m_, np.abs(lin_) / 1.06, 0.9, 2.4, (dxs % 30) < 27))
# rodapé com filete de luz rente ao chão
rod = (Y > BASE - 5) & (Y < BASE) & (AX > xb)
pinta(im, rod, NAVY[2]); pinta(im, rod & (np.abs(Y - BASE + 4) < 0.7), CIANO[4])
for (lx_, ly_, amb) in luzes:
    if 0 <= ly_ < H and 0 <= lx_ < W and face_f[ly_, lx_]:
        im[ly_, lx_, :3] = AMBAR[4] if amb else CIANO[4]
# contêineres empilhados (direita) e a mesa de console com caixotes (esquerda), no pé dos pilares
def caixa(x0, x1, y0, y1, tom, tampa=True, marca=True):
    m = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
    nerv = (np.abs(((X - x0) % 5)) < 1.0)
    vv = tom + (fbm(x / 4, y / 4, 605, 2) - 0.5) * 0.1 - nerv * 0.08 + np.where(X < (x0 + x1) / 2, 0.03, -0.02) - (Y - y0) / 300
    pinta(im, m, dith(vv, NAVY[1:])); pinta(im, m & borda(m, 0, -1), CIANO[3]); pinta(im, m & borda(m, 0, 1), NAVY[0])
    pinta(im, m & (borda(m, -1, 0) | borda(m, 1, 0)), NAVY[8])
    if marca:   # faixas de marcação (blocos de cor, sem letras)
        mk = m & (np.abs(Y - (y0 + y1) / 2) < 2) & (X > x0 + 4) & (X < x0 + (x1 - x0) * 0.45)
        pinta(im, mk, AMBAR[2]); pinta(im, mk & ((X.astype(int) % 4) == 0), NAVY[1])
    return m
caixa(196, 246, BASE - 24, BASE, 0.30)
caixa(206, 240, BASE - 40, BASE - 24, 0.34, marca=False)
caixa(178, 197, BASE - 12, BASE, 0.26, marca=False)
mesa = (X > -244) & (X < -194) & (Y > BASE - 20) & (Y < BASE)
pinta(im, mesa, dith(0.26 - (Y - BASE + 20) / 60 + (fbm(x / 4, y / 4, 607, 2) - 0.5) * 0.1, NAVY[1:]))
tampo = (X > -246) & (X < -192) & (Y > BASE - 23) & (Y <= BASE - 19)
pinta(im, tampo, NAVY[6]); pinta(im, tampo & borda(tampo, 0, -1), CIANO[4])
pinta(im, (X > -240) & (X < -198) & (Y > BASE - 18) & (Y < BASE - 15) & ((X.astype(int) % 3) == 0), CIANO[3])   # teclas
caixa(-192, -172, BASE - 14, BASE, 0.28, marca=False)
# braço mecânico pendurado na viga, soldando a face interna do pilar esquerdo
def osso(a, b, larg, tom):
    (x0, y0), (x1, y1) = a, b
    dxs, dys = x1 - x0, y1 - y0; L2 = dxs * dxs + dys * dys
    t = np.clip(((X - x0) * dxs + (Y - y0) * dys) / L2, 0, 1)
    d = np.hypot(X - x0 - t * dxs, Y - y0 - t * dys)
    m = d < larg
    perp = ((X - x0 - t * dxs) * -dys + (Y - y0 - t * dys) * dxs) / np.sqrt(L2)       # lado (pra sombrear)
    pinta(im, m, dith(tom - perp / larg * 0.18 + (fbm(x / 3, y / 3, 609, 2) - 0.5) * 0.1, NAVY[1:]))
    pinta(im, m & (np.abs(d - larg) < 0.9), NAVY[1])
    return m
J = [(-118, -262), (-146, -224), (-190, -196), (-214, -180)]
osso(J[0], J[1], 5.2, 0.42); osso(J[1], J[2], 4.4, 0.40); osso(J[2], J[3], 2.6, 0.46)
osso((J[0][0] + 6, J[0][1]), (J[1][0] + 6, J[1][1] - 2), 1.2, 0.55)                  # pistão
for (jx, jy), r_ in zip(J[:3], (6, 5, 4)):
    jm = np.hypot(X - jx, Y - jy) < r_
    pinta(im, jm, dith(0.5 - (Y - jy) / 12 - (X - jx) / 20, NAVY[2:])); pinta(im, np.hypot(X - jx, Y - jy) < 1.3, CIANO[5])
base_b = (np.abs(X + 118) < 9) & (Y > -268) & (Y < -258)
pinta(im, base_b, NAVY[5]); pinta(im, base_b & borda(base_b, 0, 1), NAVY[1])
COSTELA_IM = im.copy()
P.camada("costela", im, NX0, NY0, FN, 1.0, -36)

# brilho dos tubos da costela (zumbido)
P.pulso("brilho_tubos_c", halo(W, H, np.logical_or.reduce(TUB_N) | quina, 6, GLOW[1:], 1.1), [(NX0, NY0)], FN, 1.0, -35, 0.6, 0.85, 0.37)

# ---- o tubo que falha (pisca, apaga, volta) na face interna do pilar direito
def tubo_falha(q):
    w, h = 16, 40; im_ = vazio(w, h); xx, yy = malha(w, h)
    Yw = yy - 160; xbw = 244 + (Yw - BASE) * INC; xt = xbw + 0.70 * 30 - (234 + 0)  # x local
    dist = np.abs(xx - xt) / 1.024
    padrao = [1, 1, 1, 1, 1, 1, 0, 1, 0, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 0, 1, 1]
    seg = (np.abs(((Yw + 340) % 38) - 19) < 17) & (Yw > -160) & (Yw < -122)
    if padrao[q]:
        pinta(im_, seg & (dist < 1.1), CIANO[6 if padrao[q - 1] else 7]); pinta(im_, seg & (dist < 0.55), CIANO[8])
        if not padrao[q - 1] or not padrao[(q + 1) % 32]:
            pinta(im_, seg & (dist >= 1.1) & (dist < 2.4) & (bayer(h, w) > 0.5), GLOW[4])
    return im_
P.anim("tubo_falha", [tubo_falha(q) for q in range(32)], 12, [(234, -160 - 0, 0)], FN, 1.0, -34)

# ---- giroflex âmbar nas quinas dos pilares (de vez em quando gira por uns 2 s)
def giroflex(q, n):
    w, h = 40, 30; im_ = vazio(w, h); xx, yy = malha(w, h); cx = 20
    base_ = (np.abs(xx - cx) < 4.5) & (yy > 22) & (yy < 26)
    pinta(im_, base_, NAVY[4]); pinta(im_, base_ & borda(base_, 0, -1), NAVY[8])
    cup = (np.hypot((xx - cx) / 3.6, (yy - 22) / 4.2) < 1) & (yy <= 22)
    ativo = q < 24
    rot = (q % 8) / 8.0
    if ativo:
        sx_ = np.cos(rot * 2 * np.pi)                                                # posição do refletor (-1..1)
        frente = np.sin(rot * 2 * np.pi) > 0
        pinta(im_, cup, AMBAR[3])
        pinta(im_, cup & (np.abs(xx - cx - sx_ * 2.4) < 1.4), AMBAR[6] if frente else AMBAR[4])
        if frente:   # feixe varrendo (cone pontilhado)
            dirx = sx_; ang_ = np.arctan2(yy - 20, (xx - cx) * np.sign(dirx + 1e-6))
            cone = (np.abs(ang_) < 0.35) & ((xx - cx) * np.sign(dirx + 1e-6) > 3) & (abs(dirx) > 0.25)
            d_ = np.hypot(xx - cx, yy - 20)
            pinta(im_, cone & (np.exp(-d_ / 9) > bayer(h, w) * 0.8 + 0.05), dith(np.exp(-d_ / 10) * 1.2, AMBAR[1:5]))
        else:
            gl = (np.hypot(xx - cx, yy - 20) < 7) & ~cup & (bayer(h, w) > 0.6)
            pinta(im_, gl, AMBAR[1])
    else:
        pinta(im_, cup, AMBAR[1]); pinta(im_, cup & (xx < cx - 1) & (yy < 21), AMBAR[2])
    return im_
GF = [giroflex(q, 72) for q in range(72)]
P.anim("giroflex", GF, 12, [(236 - 20, -212 - 26, 0), (-236 - 20, -212 - 26, 36)], FN, 1.0, -34)

# ---- telas de console com dados correndo
def tela(q, n, w, h, sd):
    im_ = vazio(w, h); xx, yy = malha(w, h); rs_ = np.random.RandomState(sd)
    mold = np.ones((h, w), bool)
    pinta(im_, mold, NAVY[2]); pinta(im_, borda(mold, 0, -1) | borda(mold, -1, 0), NAVY[6])
    vid = (xx > 1) & (xx < w - 1) & (yy > 1) & (yy < h - 1)
    pinta(im_, vid, GLOW[0])
    linhas = rs_.randint(2, w - 4, 64)
    for r_ in range(2, h - 2, 2):                                                     # linhas de texto que sobem
        k = (r_ // 2 + q) % 64
        L_ = linhas[k] if k % 7 else 0
        pinta(im_, vid & (yy == r_) & (xx > 2) & (xx < 2 + L_ * 0.55) & ((xx.astype(int) * 7 + k) % 5 != 0), CIANO[3 if k % 3 else 5])
    onda = (h - 4) - (np.sin(xx * 0.9 + q * 2 * np.pi / n) * 0.5 + 0.5) * 3
    pinta(im_, vid & (np.abs(yy - onda) < 0.6) & (xx > w * 0.55), CIANO[5])
    if q % 8 < 4: pinta(im_, vid & (xx > w - 5) & (yy > 2) & (yy < 4), AMBAR[4])
    return im_
P.anim("tela_a", [tela(q, 16, 18, 13, 3) for q in range(16)], 7, [(-241, BASE - 36, 0)], FN, 1.0, -34)
P.anim("tela_b", [tela(q, 16, 18, 13, 5) for q in range(16)], 5, [(-220, BASE - 36, 5)], FN, 1.0, -34)
P.anim("tela_c", [tela(q, 16, 30, 18, 9) for q in range(16)], 6, [(300, -158, 2), (-330, -158, 9)], FN, 1.0, -34)
P.anim("tela_d", [tela(q, 16, 24, 16, 13) for q in range(16)], 4, [(128, -240, 3), (-152, -240, 11)], 0.5, 1.0, -59)

# ---- vapor saindo de um respiro no pé do pilar direito
def vapor(q, n):
    w, h = 30, 60; im_ = vazio(w, h); xx, yy = malha(w, h)
    g = np.zeros((h, w))
    for k in range(4):
        t = ((q / n) + k / 4) % 1.0
        cy = h - 6 - t * (h - 14); cx = 13 + np.sin(t * 5 + k) * 3 + t * 4
        r = 3 + t * 9
        g = np.maximum(g, np.exp(-np.hypot(xx - cx, (yy - cy) * 1.2) / r * 1.6) * (1 - t) ** 0.8 * 1.3)
    g *= 0.7 + 0.5 * fbm(xx / 4, (yy + q * 2) / 4, 701, 2)
    pinta(im_, g > bayer(h, w) * 0.9 + 0.12, dith(g * 0.9, hexs("0e1628 18243a 26364e 3a4e68 52688a")))
    return im_
P.anim("vapor", [vapor(q, 20) for q in range(20)], 10, [(286, BASE - 66, 0), (-322, BASE - 66, 7)], FN, 1.0, -34)

# ---- faíscas da solda na ponta do braço mecânico
def solda(q, n):
    w, h = 34, 34; im_ = vazio(w, h); xx, yy = malha(w, h); cx, cy = 10, 10
    rs_ = np.random.RandomState(q * 13 + 1)
    if q < 20:
        clarao(im_, cx, cy, 4 + (q % 3 == 0) * 3, [CIANO[6], CIANO[8], hexs("ffffff")[0]])
        for _ in range(9):
            ang_ = rs_.uniform(-0.3, 1.4); vel = rs_.uniform(4, 16); tt = rs_.uniform(0.2, 1.0)
            px_ = cx + np.cos(ang_) * vel * tt; py_ = cy + np.sin(ang_) * vel * tt * 0.5 + 18 * tt * tt
            for k in range(3):   # rastro curto
                a_, b_ = int(px_ - np.cos(ang_) * k), int(py_ - k * 0.8)
                if 0 <= a_ < w and 0 <= b_ < h:
                    im_[b_, a_] = [*(AMBAR[6] if k == 0 else AMBAR[4 - (k > 1)]), 255]
    else:
        esf = 1 - (q - 20) / (n - 20)
        pinta(im_, np.hypot(xx - cx, yy - cy) < 1.5, AMBAR[int(2 + esf * 3)])
    return im_
P.anim("solda", [solda(q, 36) for q in range(36)], 12, [(-216 - 10, -180 - 10, 0)], FN, 1.0, -33)


# ================================================================ 7. o convés: chapas pretas espelhadas, marcas de pouso e o alvo que acende
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n = fbm(X / 120, Z / 90, 901); n2 = fbm(X / 10, Z / 30, 903, 3); n3 = fbm(X / 40, Z / 50, 905, 3)
LZ_ = 74.0; fz = np.floor(Z / LZ_); LX_ = 128.0
fx = np.floor(X / LX_ + (fz % 2) * 0.5)
tom = rs.rand(8192)[((fx * 53 + fz * 197).astype(int)) % 8192]
ju = linha(Z / LZ_ - np.round(Z / LZ_), 0.6) | linha(X / LX_ + (fz % 2) * 0.5 - np.round(X / LX_ + (fz % 2) * 0.5), 0.55)
# brilho especular largo: o fundo do convés (perto da janela) pega a luz; perto da câmera fica preto
espec = np.clip((Z - 60) / 640, 0, 1) ** 1.3 * 0.26 * np.exp(-np.abs(X) / 1100)
cz0 = Z / LZ_ - np.floor(Z / LZ_)
v = 0.13 + espec + (tom - 0.5) * 0.10 + (n - 0.5) * 0.08 + (n2 - 0.5) * 0.04 - np.clip(-Z, 0, 150) / 1500 + (cz0 - 0.5) * 0.05
base = dith(v, NAVY[:9])
base[np.roll(ju, 1, 0)] = dith(v + 0.11, NAVY[:9])[np.roll(ju, 1, 0)]; base[ju] = NAVY[0]
# rebites nos cantos das chapas
cz = (Z / LZ_ - np.floor(Z / LZ_)); cxp = (X / LX_ + (fz % 2) * 0.5) % 1
reb = ((np.abs(cz - 0.12) < 0.03) | (np.abs(cz - 0.88) < 0.03)) & ((np.abs(cxp - 0.06) < 0.012) | (np.abs(cxp - 0.94) < 0.012))
base[reb] = NAVY[6]
# grades de respiro com luz fria por baixo
for gx_, gz_ in [(-560, 130), (580, 90), (-300, 540), (330, 600), (-760, 420), (760, 380)]:
    gm = (np.abs(X - gx_) < 34) & (np.abs(Z - gz_) < 18)
    base[gm] = NAVY[1]; base[gm & (np.abs(((X - gx_) % 6)) < 2.2)] = GLOW[2]
    base[gm & (np.abs(((X - gx_) % 6)) < 1.0) & (n2 > 0.5)] = GLOW[3]
    base[gm & (np.abs(np.abs(Z - gz_) - 17) < 1.4)] = NAVY[5]
# tinta das marcas de pouso (gasta): faixas listradas nas pontas e os números da baia como blocos
gasto = n3 > 0.36
for s_ in (-1, 1):
    ch_ = (np.abs(X - s_ * 700) < 60) & (np.abs(Z - 200) < 260)
    lis = ((X * s_ * 0.8 + Z * 0.6) % 40) < 18
    base[ch_ & lis & gasto & ~ju] = AMBAR[1]
    base[ch_ & lis & gasto & ~ju & (n2 > 0.6)] = AMBAR[2]
for zl in (360, -118):
    tl = (np.abs(Z - zl) < 5) & gasto & ~ju
    base[tl] = TINTA[1 + (n2[tl] > 0.55).astype(int)]
# o alvo de pouso: anel externo e interno, oito setas apontando pro centro, cruz tracejada e as linhas de pista
R = np.hypot(X, Z * 1.0); A = np.arctan2(Z, X)
calha = (np.abs(R - 168) < 5) | (np.abs(R - 64) < 4)
base[calha] = dith(0.12 + (n2[calha] - 0.5) * 0.1 + 0 * R[calha], NAVY[:6]) if False else base[calha]
base[(np.abs(R - 168) < 5) | (np.abs(R - 64) < 4)] = NAVY[1]
k8 = (A / (2 * np.pi) * 8 + 0.5); fk = k8 - np.floor(k8) - 0.5                       # setores (setas entre as direções)
tang = fk * (2 * np.pi / 8) * R                                                      # distância tangencial ao meio do setor
seta = (R > 128) & (R < 160) & (np.abs(tang) < (R - 124) * 0.45) & (np.abs(tang) > (R - 124) * 0.45 - 3.2)
k4 = A / (2 * np.pi) * 4; f4 = (k4 - np.round(k4)) * (2 * np.pi / 4) * R
cruz = linha(f4, 0.6) & (R > 74) & (R < 120) & ((R % 12) < 7)
aneis = linha(R - 168, 0.6) | linha(R - 64, 0.5) | (linha(R - 172, 0.5) & (np.cos(A * 24) > 0.2))
pista = np.zeros_like(R, bool)
for zl in (290, -96):
    pista |= (np.abs(Z - zl) < 1.6 + (zl < 0) * 0.8) & ((np.abs(X) % 64) < 40) & (np.abs(X) > 70)
luzes_pista = np.zeros_like(R, bool)
for zl in (290, -96):
    luzes_pista |= (np.abs(Z - zl) < 3.5) & (np.abs((np.abs(X) % 64) - 52) < 3.5)
sulco = aneis | seta | cruz | pista | luzes_pista
qs = []
for nv, cor in enumerate(hexs("0a1c2a 18748a 3cbccc d8fcff")):
    b = base.copy(); b[sulco] = cor
    if nv == 0: b[luzes_pista] = GLOW[2]
    if nv >= 2:   # o metal em volta do sulco pega o brilho
        em_volta = (np.roll(sulco, 1, 0) | np.roll(sulco, -1, 0) | np.roll(sulco, 1, 1) | np.roll(sulco, -1, 1)) & ~sulco
        b[em_volta & (bayer(116, 1520) > (0.5 if nv == 2 else 0.2))] = CIANO[1 + nv - 2]
    qs.append(b)
P.chao(qs)

# ---- reflexos no convés espelhado (pulsos aditivos na mesma paralaxe do que refletem: a janela e os pilares)
def reflexo(fonte, x0, y_fonte0, y_espelho, W, Hr, rs_seed, queda=34.0, escorre=0.95):
    """fonte: imagem RGBA da camada; espelha a linha y_espelho (mundo) pra baixo, em faixas verticais esticadas.
    as luzes ciano viram reflexo ciano; as âmbar (viseiras, alertas) viram reflexo âmbar"""
    hf, wf = fonte.shape[:2]
    def peso(pal, ws):
        l = np.zeros((hf, wf))
        for c, w_ in zip(pal, ws):
            if w_ > 0: l[(fonte[..., 0] == c[0]) & (fonte[..., 1] == c[1]) & (fonte[..., 2] == c[2]) & (fonte[..., 3] > 0)] = w_
        return np.maximum(l, 0.55 * np.maximum(np.roll(l, 1, 1), np.roll(l, -1, 1)))   # borrão lateral (brilho)
    lc = peso(CIANO, (0, 0, 0.15, 0.3, 0.5, 0.7, 0.9, 1.0, 1.0)); la = peso(AMBAR, (0, 0, 0, 0.5, 0.8, 1.0, 1.0))
    rs_ = np.random.RandomState(rs_seed)
    ond = np.sin(np.arange(Hr) * 0.9) * 0.8 + rs_.uniform(-0.8, 0.8, Hr)
    def espelha(lumf):
        out = np.zeros((Hr, W))
        for r in range(Hr):
            d = r + 0.5
            ys = int(y_espelho - d - y_fonte0)                                       # linha espelhada na fonte
            lin = np.zeros(W)
            for k in range(0, 6):                                                    # esticado: junta umas linhas de cima
                yk = ys - k * 2
                if 0 <= yk < hf: lin = np.maximum(lin, lumf[yk, :W] * (1 - k * 0.12))
            out[r] = np.roll(lin, int(round(ond[r])))
        for r in range(1, Hr):                                                       # brilho escorre pra baixo (faixas)
            out[r] = np.maximum(out[r], out[r - 1] * escorre)
        return out * np.exp(-(np.arange(Hr)[:, None] + 0.5) / queda)
    xx, yy_ = malha(W, Hr)
    mod = 0.75 + 0.5 * fbm(xx / 2, yy_ / 9, 951, 2)
    oc = espelha(lc) * mod; oa = espelha(la) * mod * 1.3
    im_ = vazio(W, Hr); b = bayer(Hr, W)
    pinta(im_, oc > b * 0.5 + 0.03, dith(oc * 1.7, hexs("05121a 0a2230 103446 18485e 22607a 34869e")))
    pinta(im_, (oa > b * 0.5 + 0.05) & (oa > oc), dith(oa * 1.5, hexs("1a0c02 341804 52280a 74400e")))
    return im_


# a janela refletida já com a fileira de soldados e o guarda-corpo na frente (eles cortam o filete de luz)
comp = PAREDE_IM.copy()
def cola(dst, src, x_, y_):
    h_, w_ = src.shape[:2]; m_ = src[..., 3] > 0
    sub = dst[y_:y_ + h_, x_:x_ + w_]; sub[m_[:sub.shape[0], :sub.shape[1]]] = src[:sub.shape[0], :sub.shape[1]][m_[:sub.shape[0], :sub.shape[1]]]
for (sx_, sy_, spr) in SOLD_POS:
    cola(comp, spr, sx_ - PX0, sy_ - PY0)
cola(comp, GUARDA_IM, -260 - PX0, -106 - PY0)
P.pulso("reflexo_janela", reflexo(comp, 0, PY0, -76, 820, 116, 3, 40.0), [(PX0, -76)], 0.5, 1.0, -39, 0.55, 0.75, 3.2)
P.pulso("reflexo_costela", reflexo(COSTELA_IM, 0, NY0, BASE, 860, 92, 5, 30.0, 0.86), [(NX0, BASE)], FN, 1.0, -37, 0.62, 0.8, 0.37)

# ---- brilhos: reflexo cintilando nas luzinhas da moldura e no corrimão; vagalumes não há (é um hangar)
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)):
            br[yy_, q * 7 + xx_] = [*CIANO[7 if abs(d) < raio_ else 4], 255]
    br[3, q * 7 + 3] = [255, 255, 255, 255]
P.tex("brilho.png", br)
P.tex("vagalume.png", np.concatenate([np.dstack([np.full((3, 3, 3), CIANO[6], np.uint8), np.zeros((3, 3), np.uint8)])] * 4, 1))
pts = []
for a_ in np.linspace(0.12, np.pi - 0.12, 9):
    pts.append([round(np.cos(a_) * (JA + 1) - 3), round(JY - np.sin(a_) * (JB + 1) - 3)])
for gx_ in (-180, -84, 36, 132):
    pts.append([gx_ - 3, -102])
P.l["brilhos"] = pts
P.fim()

"""(20/12) Palco "O REINO INVERTIDO" da Ruína Arcana: um castelo de cabeça pra baixo pendurado na base das nuvens,
sobre o fundo de um abismo de basalto. Céu de nuvens pesadas que só clareia perto do horizonte, a névoa engolindo as
torres de baixo pra cima, cristas de pedra perdidas na neblina, rochas pretas, lanças de pedra quebrada e correntes
velhas pendendo nas laterais. No chão, basalto rachado com poças escuras e um círculo de pedra gasta. Clima natural e
sombrio. Tudo desenhado em código (original), no mesmo formato dos outros palcos (ver scripts/cenario_pixel.gd e
gerar_cidadela.py).
uso: python gerar_invertido.py <pasta assets/cenarios>"""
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


# ---------------------------------------------------------------- paletas (escuras, cinza-azuladas)
CEU = hexs("07090c 0a0d11 0d1116 10151b 141a21 181f27 1d252e 232c35 2a343d 323d46 3b4750 46535b 526067 607070")
NEVOA = hexs("1c262c 25313a 2f3d46 3a4a52 47575e 56666b 66767a")
PEDRA = hexs("050608 0a0c0f 101317 161a1f 1d2228 252b32 2e353c 384047 444c52 525a5f")
CASTELO = hexs("040506 08090b 0c0e11 111418 171b20 1e2329")
AGUA = hexs("0c1216 141c22 1e2a32 2a3a42 3c4e56 56686e")
LUZ = [150, 172, 184]
HZ = -118                                                                        # horizonte (onde a névoa clareia)

P = Palco("invertido", "O REINO INVERTIDO", 15, [16, 21, 27], LUZ)

# ================================================================ 1. céu de nuvens pesadas, claro só perto do horizonte
W, H = 520, 400; X0c, Y0c = -260, -340; x, y = malha(W, H)
hz = HZ - Y0c
t = np.clip(y / hz, 0, 1.3)
v = 0.08 + t ** 2.2 * 0.5 + np.exp(-((y - hz) / 30) ** 2) * 0.1
# camadas de nuvem deitadas: barrigas um pouco mais claras, topos escuros
n = fbm(x / 140, y / 14, 701, 5, W // 140) + fbm(x / 40, y / 6, 703, 3) * 0.35
fx = np.sin(y / 11 + n * 5)
v = v + np.where(fx > 0.55, 0.06, 0) - np.where(fx < -0.6, 0.05, 0) + (n - 0.6) * 0.08

# brilho frio no horizonte embaixo do castelo (como na foto, a luz vem de trás da névoa)
v = v + np.exp(-((x - 230) / 170) ** 2 - ((y - hz) / 46) ** 2) * 0.16
vceu = v.copy()
# ---- o castelo de cabeça pra baixo: um cone de rocha pendurado da nuvem, com torres apontando pro chão
CX, BASE, PONTA = 230, 118, 300                                                   # eixo, base da nuvem e ponta do cone (textura)
u = (y - BASE) / (PONTA - BASE)
raio = 78 * np.clip(1 - u, 0, 1) ** 1.1 + (fbm(x / 7, y / 9, 705, 3) - 0.5) * 16 * np.clip(1 - u, 0.2, 1)
cone = (np.abs(x - CX - np.sin(u * 3) * 6) < raio) & (y > BASE - 40) & (u < 1)
c = cone.copy()
gr = fbm(x / 4, y / 6, 707, 3)
vc = 0.20 + np.clip((x - CX) / 120, -0.6, 0.6) * 0.1 + (gr - 0.5) * 0.12 + linha(fbm(x / 5, y / 16, 709, 3) - 0.5, 0.5) * -0.08
rs_ = np.random.RandomState(713)
for i in range(11):                                                               # torres penduradas em várias alturas
    uu = rs_.uniform(0.02, 0.5); yb = BASE + uu * (PONTA - BASE)
    lado_ = rs_.choice([-1, 1]); rr = 78 * (1 - uu) ** 1.1
    tx = CX + lado_ * rs_.uniform(0.55, 1.0) * rr
    lg = rs_.uniform(2.5, 6) * (1.3 - uu * 0.8); comp = rs_.uniform(12, 44) * (1.2 - uu * 0.6)
    corpo = (np.abs(x - tx) < lg) & (y > yb) & (y < yb + comp)
    tel = (np.abs(x - tx) < (lg + 1.5) * np.clip((yb + comp + lg * 3 - y) / (lg * 3), 0, 1)) & (y >= yb + comp) & (y < yb + comp + lg * 3)
    beir = (np.abs(x - tx) < lg + 1.4) & (np.abs(y - yb - comp + 1) < 1.2)
    t_ = corpo | tel | beir
    c |= t_
    vc = np.where(t_, 0.26 + (x - tx) / lg * 0.05 + (gr - 0.5) * 0.08 + tel * 0.04, vc)
    for jy in np.arange(yb + 6, yb + comp - 4, 9):                                 # janelinhas apagadas
        jm = corpo & (np.abs(x - tx) < 0.8) & (np.abs(y - jy) < 1.5)
        vc = np.where(jm, 0.08, vc)
# torre de menagem: a mais comprida, saindo da ponta do cone
for (dx, lg, ini, comp) in [(0, 9, 0.55, 90), (-14, 4, 0.5, 60), (14, 4, 0.5, 66)]:
    yb = BASE + ini * (PONTA - BASE); tx = CX + dx
    corpo = (np.abs(x - tx) < lg) & (y > yb) & (y < yb + comp)
    tel = (np.abs(x - tx) < (lg + 2) * np.clip((yb + comp + lg * 3 - y) / (lg * 3), 0, 1)) & (y >= yb + comp) & (y < yb + comp + lg * 3)
    t_ = corpo | tel; c |= t_
    vc = np.where(t_, 0.27 + (x - tx) / lg * 0.05 + (gr - 0.5) * 0.08, vc)
    for jy in np.arange(yb + 6, yb + comp - 4, 10):
        vc = np.where(corpo & (np.abs(x - tx) < 0.8) & (np.abs(y - jy) < 1.5), 0.08, vc)
for k in range(5):                                                                # pontes ligando as torres por baixo do cone
    yy = BASE + (0.12 + k * 0.08) * (PONTA - BASE); rr = 78 * (1 - (yy - BASE) / (PONTA - BASE)) ** 1.1
    pt = (np.abs(y - yy - ((x - CX) / rr) ** 2 * 6) < 1.3) & (np.abs(x - CX) < rr + 10)
    c |= pt; vc = np.where(pt & ~cone, 0.24, vc)
# a névoa engole de baixo pra cima: o tom do castelo vai virando o tom do céu
some = np.clip((y - BASE - 20) / 200, 0, 1) ** 1.3 * (0.7 + 0.3 * fbm(x / 25, y / 12, 733, 3))
vf = vc * (1 - some) + vceu * some
im = np.dstack([dith(np.where(c, vf, v), CEU, 0.5), np.full((H, W), 255, np.uint8)])
pinta(im, c & borda(c, 0, 1) & (some < 0.5), CEU[5])                             # leve contorno de luz embaixo
# nuvens descendo em espiral em volta da base do cone (o funil da foto)
ang = np.arctan2(y - BASE, (x - CX) * 0.5)
nb = fbm(x / 50 + np.sin(y / 20) * 0.5, y / 7, 741, 4, W // 50)
faixa_n = np.exp(-((y - BASE + 14) / 26) ** 2) * 0.85 + np.exp(-((y - BASE - 22) / 12) ** 2) * 0.35 * np.exp(-((x - CX) / 110) ** 2)
fn = (nb + faixa_n > 1.0)
pinta(im, fn, dith(0.16 + (nb - 0.5) * 0.25 + np.clip((y - BASE + 30) / 200, 0, 0.2), CEU, 0.5))
P.camada("ceu", im, X0c, Y0c, 0.03, 0.25, -100)

# ================================================================ 2. planície do fundo e cristas de pedra perdidas na névoa
W, H = 640, 120; X0f, Y0f = -320, HZ - 14; x, y = malha(W, H); im = vazio(W, H)
X_ = np.arange(W) + 0.5
crista = 12 + 9 * fbm(X_ / 30, X_ * 0, 751, 4) + 10 * np.clip(1 - np.abs(X_ - 120) / 70, 0, 1) + 14 * np.clip(1 - np.abs(X_ - 520) / 60, 0, 1)
dm = y > (H - 100 - crista[None, :] + 100 - 60)
vv = 0.30 - (y / H) * 0.18 + (fbm(x / 10, y / 6, 753, 3) - 0.5) * 0.15
pinta(im, dm, dith(vv, NEVOA, 0.5))
pinta(im, dm & borda(dm, 0, -1), NEVOA[4])
P.camada("planicie", im, X0f, Y0f, 0.08, 0.3, -96, ext=80)

# ---- faixas de neblina rolando (duas alturas, velocidades diferentes)
for (nome, yy, h, vel, f, fy, z, sd, dens) in [("neblina_longe", -112, 22, 4.0, 0.12, 0.35, -94, 761, 0.5),
                                                ("neblina_meio", -98, 26, 9.0, 0.3, 0.6, -84, 763, 0.45)]:
    w = 306; x, y = malha(w, h); im = vazio(w, h)
    nn = fbm(x / 34, y / 6, sd, 4, w // 34)
    forma = nn - np.abs(y - h / 2) / h * 0.9
    m = (forma > 0.5) & ((forma - 0.5) * 5 > bayer(h, w) * 0.9)
    pinta(im, m, dith(0.12 + (forma - 0.5) * 0.9, NEVOA, 0.5))
    P.camada(nome, im, 0, yy, f, fy, z, vel)

# ================================================================ 3. rochas pretas no meio do caminho
W, H = 800, 150; X0r, Y0r = -400, -230; x, y = malha(W, H); im = vazio(W, H)
X = x + X0r
pk = np.zeros(W)
for (cx_, alt, lg) in [(-330, 84, 40), (-270, 50, 30), (-210, 30, 26), (180, 40, 30), (250, 96, 38), (330, 60, 34), (-60, 18, 40), (60, 14, 30)]:
    pk = np.maximum(pk, alt * np.clip(1 - np.abs(np.arange(W) + X0r - cx_) / lg, 0, 1) ** 0.8)
pk = pk + (fbm(np.arange(W) / 5, np.arange(W) * 0, 771, 3) - 0.5) * 10 + 4
base_r = H - 12
roc = (y > base_r - pk[None, :]) & (y < H)
gr = fbm(x / 5, y / 7, 773, 3)
face = np.gradient(pk)[None, :] * np.ones((H, 1))
vr = 0.30 + np.clip(-face * 0.2, -0.15, 0.15) + (gr - 0.5) * 0.3 - (y / H) * 0.1
pinta(im, roc, dith(vr, PEDRA, 0.55))
pinta(im, roc & (linha(fbm(x / 4, y / 14, 775, 3) - 0.5, 0.4)), PEDRA[0])
pinta(im, roc & borda(roc, 0, -1), PEDRA[6])
P.camada("rochas", im, X0r, Y0r, 0.32, 0.65, -86, ext=70)

# ================================================================ 4. frente: lanças de pedra quebrada nas laterais e correntes pendendo do alto
W, H = 900, 240; X0, Y0 = -450, -316; x, y = malha(W, H); X = x + X0; Y = y + Y0; im = vazio(W, H)
gr = fbm(x / 5, y / 6, 801, 3); gr2 = fbm(x / 18, y / 20, 803, 3)
pedra = np.zeros((H, W), bool)
for (bx, larg, topo, incl, sd) in [(-420, 46, -300, 0.1, 811), (-360, 26, -210, -0.18, 813), (-300, 14, -140, 0.12, 815),
                                   (400, 50, -310, -0.08, 817), (340, 28, -220, 0.2, 819), (290, 16, -150, -0.1, 821)]:
    eixo = bx + (Y + 76) * incl
    lg = larg * np.clip((Y - topo) / (-76 - topo), 0.05, 1) ** 0.6
    m = (np.abs(X - eixo + (fbm(y / 10, y * 0, sd, 2) - 0.5) * 6) < lg) & (Y > topo) & (Y < -72)
    m &= ~((Y < topo + 18) & ((X - eixo) > (Y - topo) * 0.7 - 3))                    # pontas quebradas
    pedra |= m
vp = 0.30 + (gr - 0.5) * 0.3 + (gr2 - 0.5) * 0.25 + np.clip((X - (-450)) / 2000, 0, 0) - np.clip((Y + 76) / -400, 0, 0.12)
pinta(im, pedra, dith(vp, PEDRA, 0.55))
pinta(im, pedra & linha(fbm(x / 6, y / 18, 805, 3) - 0.5, 0.45), PEDRA[0])
pinta(im, pedra & borda(pedra, -1, 0), PEDRA[7]); pinta(im, pedra & borda(pedra, 0, -1), PEDRA[8])
# correntes velhas pendendo de cima (cada elo alternando de lado)
for (cx_, fim_) in [(-200, -228), (-170, -260), (150, -244), (205, -214)]:
    elo = (Y > -316) & (Y < fim_)
    k = np.floor((Y + 316) / 6)
    aberto = (k % 2 == 0)
    e1 = elo & aberto & (np.abs(np.hypot((X - cx_) * 1.3, ((Y + 316) % 6) - 3) - 2.3) < 0.8)
    e2 = elo & ~aberto & (np.abs(X - cx_) < 0.8)
    pinta(im, e1 | e2, PEDRA[5]); pinta(im, (e1 | e2) & (X < cx_), PEDRA[7])
# névoa rasteira saindo do pé das pedras
dn = fbm(x / 16, y / 4, 831, 3) * np.clip((Y + 104) / 26, 0, 1) * np.clip((np.abs(X) - 230) / 60, 0, 1)
nv = (Y < -72) & (dn > 0.42) & ((dn - 0.42) * 6 > bayer(H, W))
pinta(im, nv, dith(0.15 + dn * 0.3, NEVOA, 0.5))
P.camada("frente", im, X0, Y0, 0.5, 1.0, -60)

# ================================================================ 5. chão: basalto rachado, poças escuras e um círculo de pedra gasta
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n = fbm(X / 80, Z / 80, 901); n2 = fbm(X / 12, Z / 18, 903, 3); n3 = fbm(X / 40, Z / 50, 905, 3)
v = 0.38 + (n - 0.5) * 0.25 + (n2 - 0.5) * 0.18 - np.clip(Z, 0, 700) / 2200
base = dith(v, PEDRA, 0.55)
rach = linha(fbm(X / 30, Z / 40, 907, 4) - 0.5, 0.5 + Z * 0.002) & (fbm(X / 60, Z / 60, 909, 2) > 0.4)
base[rach] = PEDRA[0]
poca = (n3 > 0.72)
base[poca] = dith(0.3 + (fbm(X / 30, Z / 4, 911, 2) - 0.5) * 0.4 + (n3 - 0.72) * 2, AGUA, 0.5)[poca]
for i in range(160):                                                              # pedregulhos
    cx_, cz = rs.uniform(-1500, 1500), rs.uniform(-40, 800)
    m = np.hypot(X - cx_, (Z - cz) * 0.5) < rs.uniform(3, 9)
    base[m] = dith(0.5 + n2 * 0.3, PEDRA[2:], 0.5)[m]; base[m & ~np.roll(m, 1, 0)] = PEDRA[8]
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X)
anel = (np.abs(R - 170) < 14) & (fbm(X / 40, Z / 40, 915, 3) < 0.72)
base[anel] = dith(0.5 + (n2 - 0.5) * 0.3, PEDRA[3:], 0.5)[anel]
k = A * 16 / (2 * np.pi)
sulco = anel & (linha((k - np.round(k)) * (2 * np.pi / 16) * R, 0.6) | linha(R - 170, 0.5))
qs = []
for cor in hexs("0a0c0f 3a4a52 5e7278 8ea2a8"):                                    # acende pouco: cinza-azulado frio
    b = base.copy(); b[sulco] = cor; qs.append(b)
P.chao(qs)
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 1, 0, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)): br[yy_, q * 7 + xx_] = [*NEVOA[6 if abs(d) < raio_ else 4], 255]
P.tex("brilho.png", br)
P.l["brilhos"] = []
P.fim()

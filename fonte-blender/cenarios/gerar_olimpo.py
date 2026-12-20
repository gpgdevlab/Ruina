"""(20/12) Palco "O MONTE OLIMPO" da Ruína Arcana: o topo da montanha dos deuses (mitologia grega, domínio público,
interpretação original) acima de um mar de nuvens, numa hora dourada eterna. Ao fundo, picos nevados furando as
nuvens, o grande templo de mármore no pico mais alto e templos menores em ilhas de pedra flutuantes ligadas por
pontes; de um lado o sol baixo atravessando as nuvens com raios, do outro uma tempestade distante com relâmpagos.
No meio, o mar de nuvens rolando, duas estátuas gigantes de figuras divinas inventadas (uma guerreira de lança e
escudo, um ancião erguendo um raio), oliveiras e braseiros de bronze. Na frente, o terraço de mármore com veios de
ouro, colunas jônicas e coríntias, balaustrada, estandartes de linho branco e púrpura (meandro e louro) e braseiros
de fogo dourado; no chão, um medalhão de mosaico com meandro em anel e um raio no centro que acendem em 4 níveis.
Tudo desenhado em código (original), no mesmo formato dos outros palcos (ver scripts/cenario_pixel.gd).
uso: python gerar_olimpo.py <pasta assets/cenarios>"""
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


def poligono(xx, yy, pts):
    """máscara de um polígono (regra par-ímpar)"""
    m = np.zeros(xx.shape, bool); n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        if y1 == y2: continue
        cond = (y1 > yy) != (y2 > yy)
        m ^= cond & (xx < (x2 - x1) * (yy - y1) / (y2 - y1) + x1)
    return m


def cil(m):
    """coordenada -1..1 de um lado a outro de cada linha da máscara (sombreamento de volume cilíndrico)"""
    H, W = m.shape; xs = np.arange(W)
    esq = np.where(m, xs, W * 10).min(1, keepdims=True); dir_ = np.where(m, xs, -1).max(1, keepdims=True)
    c = (esq + dir_) / 2; hw = np.maximum((dir_ - esq) / 2, 0.5)
    return np.clip((xs[None, :] + 0.5 - c - 0.5) / hw, -1, 1)


def nuvem(val, msk, grupos, ruid, wrap=False, amb=0.22, rim=0.0, ao=0.13, eros=1.0, grad=0.0):
    """pinta cúmulos: cada grupo é uma lista de bolhas (cx, cy, r, lx, ly, lz, extra) que viram uma massa só
    (borda recortada em gomos, roída pelo ruído); em volta de cada massa nova, a de trás ganha uma sombra de
    contato (o vinco entre os gomos grandes). Os grupos vão de trás pra frente."""
    H, W = val.shape
    for g in grupos:
        if not g: continue
        xa0 = int(min(p_[0] - p_[2] * 1.3 for p_ in g)) - 4; xa1 = int(max(p_[0] + p_[2] * 1.3 for p_ in g)) + 5
        y0 = int(max(0, min(p_[1] - p_[2] * 1.3 for p_ in g) - 4)); y1 = int(min(H, max(p_[1] + p_[2] * 1.3 for p_ in g) + 5))
        xa = np.arange(xa0, xa1)
        if wrap: xs = xa % W
        else:
            ok = (xa >= 0) & (xa < W); xa = xa[ok]; xs = xa
        if len(xs) == 0 or y1 <= y0: continue
        rows = np.arange(y0, y1)
        XX, YY = np.meshgrid(xa + 0.5, rows + 0.5)
        rr = ruid[np.ix_(rows, xs)]
        gv = np.zeros(XX.shape); gm = np.zeros(XX.shape, bool)
        for (cx, cy, r, lx, ly, lz, ex) in g:
            nx = (XX - cx) / r; ny = (YY - cy) / r; d2 = nx * nx + ny * ny
            dentro = d2 < 1.0 - (rr - 0.5) * eros * min(1.0, 5.0 / r + 0.35)
            nz = np.sqrt(np.clip(1 - d2, 0, 1))
            s_ = np.clip(nx * lx + ny * ly + nz * lz, 0, 1) * (1 - amb) + amb + ex + (rr - 0.5) * 0.14
            if rim: s_ = s_ + rim * ((d2 > 0.6) & (nx * lx + ny * ly > 0.3))
            gv[dentro] = s_[dentro]; gm |= dentro
        if grad and gm.any():
            ty = YY[gm].min(); by = YY[gm].max()
            gv -= grad * (np.clip((YY - ty) / max(by - ty, 1), 0, 1) - 0.35)
        anel = np.zeros_like(gm)
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (1, 1), (-1, 1)):
            anel |= np.roll(np.roll(gm, dy, 0), dx, 1)
        anel &= ~gm
        b_ = val[np.ix_(rows, xs)]; m0 = msk[np.ix_(rows, xs)]
        b_[anel & m0] -= ao
        b_[gm] = gv[gm]; val[np.ix_(rows, xs)] = b_
        m0 |= gm; msk[np.ix_(rows, xs)] = m0


def borrar(a, r, wrap=False):
    """borrão de caixa separável (r em pixels), opcionalmente circular em x"""
    for ax in (0, 1):
        k = 2 * r + 1
        if ax == 1 and wrap: p_ = np.concatenate([a[:, -r:], a, a[:, :r]], 1)
        else: p_ = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(2)], mode="edge")
        c = np.cumsum(p_, ax, dtype=float); c = np.insert(c, 0, 0, axis=ax)
        n_ = c.shape[ax]
        a = (np.take(c, np.arange(k, n_), ax) - np.take(c, np.arange(0, n_ - k), ax)) / k
    return a


def massa(val, msk, lx, ly, r=7, wrap=False, k_puff=0.4, topo=0.18):
    """sombreia a nuvem como um volume grande (a luz segue a forma geral) e mistura um pouco do sombreado
    de cada bolha (os gomos). lx, ly: direção da luz na tela (escalares ou campos)"""
    D = borrar(borrar(msk.astype(float), r, wrap), r, wrap)
    gy, gx = np.gradient(D)
    if wrap: gx = (np.roll(D, -1, 1) - np.roll(D, 1, 1)) / 2
    mag = np.hypot(gx, gy) + 1e-6
    lit = -(gx * lx + gy * ly) / mag * np.clip(mag * r * 2.2, 0, 1)
    D2 = borrar(msk.astype(float), 2, wrap)
    cima = np.clip((1 - np.roll(D2, 3, 0)) * 1.4, 0, 1) * msk                         # perto da borda de cima
    v = 0.6 + 0.36 * lit + topo * cima - 0.16 * np.clip(D - 0.6, 0, 1)
    return np.where(msk, v * (1 - k_puff) + val * k_puff, val)


def monte_nuvem(cx, cy, larg, alt, rs, rmin, rmax, luz, ex=0.0, base_plana=True):
    """um cúmulo: bolhas na casca de uma cúpula (maiores no meio), um miolo, e a base achatada"""
    pf = []
    n = int(np.pi * larg / ((rmin + rmax) * 0.5) * 1.1) + 3
    for k in range(n):                                     # casca
        a = np.pi + (k + rs.uniform(-0.4, 0.4)) / (n - 1) * np.pi
        px_ = cx + np.cos(a) * larg * rs.uniform(0.85, 1.0); py_ = cy + np.sin(a) * alt * rs.uniform(0.8, 1.0)
        r_ = rs.uniform(rmin, rmax) * (0.55 + 0.45 * abs(np.sin(a)))
        pf.append((px_, py_ + r_ * 0.5, r_) + luz(px_, py_) + (ex - 0.03 * (1 - abs(np.sin(a))),))
    for k in range(int(n * 0.6)):                          # miolo (aparece entre as bolhas da casca)
        px_ = cx + rs.uniform(-0.7, 0.7) * larg; py_ = cy - rs.uniform(0.1, 0.6) * alt
        r_ = rs.uniform(rmin, rmax) * 1.1
        pf.append((px_, py_ + r_ * 0.5, r_) + luz(px_, py_) + (ex - 0.04,))
    if base_plana:
        for k in range(int(larg / rmax) + 2):              # base: bolhas achatadas e mais escuras
            px_ = cx - larg + (k + 0.5) * 2 * larg / (int(larg / rmax) + 2)
            pf.append((px_, cy + rmax * 0.4, rmax * 1.05) + luz(px_, cy) + (ex - 0.12,))
    return pf


class Palco:
    def __init__(s, id_, nome, ordem, fundo, luz):
        s.d = f"{DEST}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        for arq in os.listdir(s.d):   # tira texturas velhas que não são mais geradas
            if arq.endswith((".png", ".png.import")): os.remove(s.d + arq)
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
            # só continua as colunas que chegam opacas no fim da textura (o resto fica transparente)
            add[:, im[-1, :, 3] == 0, 3] = 0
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
CEU = hexs("3b2c4a 4a3556 5c3f5e 704962 865364 9c5f64 b06b62 c27a60 d0895c dc9a5e e6ac66 eebe72 f4ce84 f8dc9c fbe8b8 fdf3d6")
NUV = hexs("4a3a58 5a4866 6c5672 80647a 96727e ac807e c0907c d2a07a e2b27e eec488 f6d69e fce6ba fff3da")
TEMP = hexs("1c1828 241f34 2c2640 362e4c 41385a 4e4468 5c5276 6c6284 7e7492")
RAIO = hexs("fbf8ff d8d0ff a89cf0 7464c0")
ROCHA = hexs("2a1f30 37283c 463246 563c50 684858 7c5460 916266 a6726c ba846f cc9878")
NEVE = hexs("8a7ea4 a294b8 bcaec8 d6c6d2 eedcd4 fbecd6 fff6e6")
MARM = hexs("3e3046 4e3e56 604e66 746076 8a7484 9f8a92 b49f9f c8b4ac d9c7b8 e8d8c6 f3e7d4 fbf3e4")
OURO = hexs("4a2a0c 6e4214 98621e c48a2e e2b048 f6d470 fff0b0")
BRONZE = hexs("24140c 3c2412 5a3618 7a4c20 9a662c ba8440 d4a65a ecca86")
FOGO = hexs("5a1c06 8a3608 bc5c0c e2861a f8b232 ffd660 fff0a8 fffde8")
PURP = hexs("230c2c 361244 4c1c5e 642a78 7c3a90 9650a8 b06cbe")
LINHO = hexs("6e6478 8a8090 a69ca8 c2b8be dcd2d0 eee6e0 fbf6ee")
FOLHA = hexs("1e2418 2c3420 3c4428 4e562e 626a38 7a8044 949a56 b0b06a d2c47c")
CLARAO = hexs("2a1606 46260a 643a10 86521a a86a24")     # luz aditiva (dourada)
LUZ = [255, 232, 196]
SOL = np.array([-0.62, -0.48, 0.62]); SOL = SOL / np.linalg.norm(SOL)   # luz do sol (vem da esquerda, de cima)

P = Palco("olimpo", "O MONTE OLIMPO", 12, [46, 32, 22], LUZ)

# ================================================================ 1. céu dourado, sol baixo, cúmulos e a tempestade
W, H = 520, 400; X0C, Y0C = -260, -330; x, y = malha(W, H)
SX, SY = 166, 150                                                                   # sol (textura)
ds = np.hypot(x - SX, (y - SY) * 1.15)
v = 0.16 + np.clip((y - 70) / 200, 0, 1) ** 1.25 * 0.56 + 0.34 * np.exp(-ds / 50) + 0.14 * np.exp(-ds / 140)
v += (fbm(x / 120, y / 14, 1101, 3) - 0.5) * 0.08
im = np.dstack([dith(v, CEU, 0.7), np.full((H, W), 255, np.uint8)])
# faixas finas de altostratos: escuras e lilases, acesas de ouro por baixo (sol baixo)
st = (fbm(x / 130, y / 7, 1103, 4) + (np.abs(y - 128) / 160)) < 0.42
st &= (y > 96) & (y < 168)
vs = v - 0.16 + (fbm(x / 20, y / 5, 1105, 2) - 0.5) * 0.08
pinta(im, st, dith(vs, CEU, 0.7))
baixo = borda(st, 0, 1) | borda(st, 0, 2)
pinta(im, baixo, dith(np.clip(0.80 + 0.2 * np.exp(-ds / 120), 0, 1) + 0 * v, CEU[10:]))
# sol: disco quente com halo em anéis de dither
dsol = np.hypot(x - SX, y - SY)
pinta(im, dsol < 9, CEU[15]); pinta(im, (dsol >= 9) & (dsol < 11) & (bayer(H, W) < 0.6), CEU[14])
# cúmulos enormes (bolhas sombreadas): banco no horizonte com torres; o lado que olha pro sol acende
rs = np.random.RandomState(11)
ruid = fbm(x / 6, y / 6, 1107, 3)
val = np.zeros((H, W)); msk = np.zeros((H, W), bool)
puffs = []


def luz_para_sol(cx, cy, lz=0.55):
    d = np.array([SX - cx, SY - cy], float); d = d / (np.linalg.norm(d) + 1e-6) * (1 - lz * lz) ** 0.5
    return d[0], d[1], lz


for k in range(2):                                 # banco do horizonte (duas fileiras)
    cx_ = -30.0 + k * 14
    while cx_ < 400:
        lg = rs.uniform(20, 38)
        puffs.append(monte_nuvem(cx_, 206 + k * 14 + rs.uniform(-5, 5) - 14 * np.exp(-((cx_ - 60) / 80) ** 2), lg, lg * 0.5, rs, 4, 9,
                             luz_para_sol, -0.03 - k * 0.05))
        cx_ += lg * rs.uniform(1.1, 1.6)
for (tx, tb, lg0, niveis) in [(26, 204, 44, 5), (96, 196, 30, 3), (196, 204, 20, 1), (322, 202, 34, 3), (360, 200, 22, 2)]:
    yy_, lg = tb, lg0                              # torres: cúmulos empilhados, cada vez mais estreitos
    for k in range(niveis):
        puffs.append(monte_nuvem(tx + rs.uniform(-5, 5) + k * 3, yy_, lg, lg * 0.55, rs, 3.5, 8, luz_para_sol, 0.02 * k))
        yy_ -= lg * 0.62; lg *= 0.8
puffs.sort(key=lambda g: max(p_[1] for p_ in g))
nuvem(val, msk, puffs, ruid, rim=0.2, ao=0.12, grad=0.15)
_l = np.array([SX - x, SY - y]); _l = _l / (np.hypot(*_l) + 1e-6)
val = massa(val, msk, _l[0], _l[1], 8, k_puff=0.22)
# nuvens mais perto do sol ficam mais claras (contraluz dourado)
val = val + 0.18 * np.exp(-ds / 90)
pinta(im, msk, dith(val, NUV, 0.8))
# tempestade distante (direita): bigorna escura, base com cortina de chuva, borda acesa pelo sol
val_t = np.zeros((H, W)); msk_t = np.zeros((H, W), bool); pt = []
luz_t = lambda cx, cy: luz_para_sol(cx, cy, 0.4)
yy_, lg = 196.0, 64.0
for k in range(5):                                  # torre da tempestade
    pt.append(monte_nuvem(452 + rs.uniform(-8, 8) - k * 4, yy_, lg, lg * 0.5, rs, 6, 13, luz_t, -0.04))
    yy_ -= lg * 0.42; lg *= 0.9
for k in range(9):                                  # bigorna espalhada no alto
    cx_ = 360 + k * 22 + rs.uniform(-6, 6)
    pt.append(monte_nuvem(cx_, 104 + abs(cx_ - 452) * 0.06, rs.uniform(16, 24), 7, rs, 3, 6, luz_t, 0.06, base_plana=True))
pt.sort(key=lambda g: max(p_[1] for p_ in g))
nuvem(val_t, msk_t, pt, ruid, amb=0.12, ao=0.12, grad=0.15)
val_t = massa(val_t, msk_t, _l[0], _l[1], 10, k_puff=0.22)
val_t = val_t - np.clip((y - 150) / 120, 0, 0.3)
pinta(im, msk_t, dith(val_t * 0.95, TEMP, 0.8))
aceso = msk_t & (borda(msk_t, -1, 0) | borda(msk_t, -2, 0) | borda(msk_t, -1, -1)) & (x < 470)
pinta(im, aceso, dith(0.45 + 0.4 * np.exp(-(x - 380) / 70) + 0 * y, NUV[5:11]))
chuva = (~msk_t) & (y > 170) & (y < 260) & (np.abs(x - 455 - (y - 170) * 0.25) < 58) & (((x + y * 0.4) % 3) < 1)
chuva &= (fbm(x / 14, y / 30, 1109, 3) > 0.42 + (y - 170) / 250)
pinta(im, chuva, TEMP[5])
P.camada("ceu", im, X0C, Y0C, 0.03, 0.25, -100)

# ---- relâmpagos dentro da tempestade: o bolo de nuvem acende por dentro e o raio desce (2-3 quadros por volta)
def relampago(x0, y0, w, h, sd, n):
    rs2 = np.random.RandomState(sd); Q = []
    sub_m = msk_t[y0:y0 + h, x0:x0 + w]; sub_v = val_t[y0:y0 + h, x0:x0 + w]
    xx, yy = malha(w, h)
    ox, oy = w / 2 + rs2.uniform(-12, 12), h * 0.32                         # foco do clarão
    caminho = []; px_, py_ = ox, oy
    while py_ < h - 2:
        caminho.append((px_, py_)); px_ += rs2.uniform(-5, 5); py_ += rs2.uniform(2, 5)
    galhos = []
    for _ in range(5):
        i = rs2.randint(1, len(caminho) - 3); gx, gy = caminho[i]; d = rs2.choice([-1, 1]); g = []
        for k in range(rs2.randint(5, 12)):
            g.append((gx, gy)); gx += d * rs2.uniform(1, 4); gy += rs2.uniform(0.5, 3)
        galhos.append(g)
    rasteiro = []; px_, py_ = ox, oy                                       # raio que corre dentro da nuvem
    for k in range(18):
        rasteiro.append((px_, py_)); px_ += rs2.choice([-1, 1]) * rs2.uniform(2, 5) - 1.5; py_ += rs2.uniform(-2, 2)
    dfoco = np.hypot(xx - ox, (yy - oy) * 1.3)
    for q in range(n):
        im = vazio(w, h)
        if q < 3:
            k = [1.0, 0.65, 0.35][q]
            acende = sub_m & (np.exp(-dfoco / (26 * k + 6)) * k > bayer(h, w) * 0.7 + 0.12)
            pinta(im, acende, dith(np.clip(sub_v * 0.5 + np.exp(-dfoco / 30) * k * 0.9, 0, 1), TEMP[3:]))
            cores = [RAIO[0], RAIO[1], RAIO[2]]
            linhas = ([(caminho, 0)] if q < 2 else []) + [(g, 1) for g in galhos[:4 - q]] + [(rasteiro, 1)]
            for (cam, nucleo) in linhas:
                for (a, b), (c_, d_) in zip(cam[:-1], cam[1:]):
                    for t in np.linspace(0, 1, 8):
                        xx_, yy_ = int(a + (c_ - a) * t), int(b + (d_ - b) * t)
                        if 0 <= xx_ < w and 0 <= yy_ < h:
                            if nucleo == 0 and q == 0:
                                for ox_ in (-1, 1):
                                    if 0 <= xx_ + ox_ < w: im[yy_, xx_ + ox_] = [*RAIO[3], 255]
                            im[yy_, xx_] = [*cores[min(2, q + nucleo)], 255]
        Q.append(im)
    return Q


P.anim("raio_a", relampago(380, 96, 110, 170, 31, 38), 8, [(X0C + 380, Y0C + 96, 0)], 0.03, 0.25, -99)
P.anim("raio_b", relampago(420, 100, 100, 160, 47, 52), 8, [(X0C + 420, Y0C + 100, 23)], 0.03, 0.25, -99)

# ---- raios de sol (god rays): leque saindo do sol, luz aditiva que respira devagar
W, H = 520, 330; x, y = malha(W, H)
ang = np.arctan2(y - SY, x - SX); dd = np.hypot(x - SX, y - SY)
leque = fbm(ang * 9 + 30, ang * 0 + 2, 1111, 3, 0)
feixe = np.clip((leque - 0.48) * 3.2, 0, 1) * np.clip((ang - 0.05) / 0.5, 0, 1) * np.clip((2.2 - ang) / 0.6, 0, 1)
feixe *= np.clip((dd - 14) / 30, 0, 1) * np.exp(-dd / 230)
im = vazio(W, H); pinta(im, feixe > bayer(H, W) * 0.8 + 0.04, dith(feixe * 1.3, CLARAO[:4]))
P.pulso("raios_sol", im, [(X0C, Y0C)], 0.03, 0.25, -89, 0.6, 1.0, 7.0)

# ================================================================ 2. picos nevados distantes saindo das nuvens
W, H = 660, 150; X0S, Y0S = -330, -236; x, y = malha(W, H); im = vazio(W, H)
XS = np.arange(W) + 0.5
pico = np.zeros(W)
for cx_, alt, larg in [(20, 74, 60), (88, 96, 70), (150, 62, 50), (236, 44, 50), (300, 50, 60), (372, 56, 60),
                       (450, 70, 60), (520, 52, 50), (590, 78, 70), (650, 60, 50)]:
    pico = np.maximum(pico, alt * np.clip(1 - np.abs(XS - cx_) / larg, 0, 1) ** 1.5)
pico = pico + 14 * (1 - np.abs(2 * fbm(XS / 10, XS * 0, 1201, 3) - 1)) + 5 * fbm(XS / 4, XS * 0, 1202, 2) - 8
alt_px = H - 30 - pico
dentro = y > alt_px[None, :] + (fbm(x / 5, y * 0, 1203) - 0.5) * 2
inc = np.gradient(pico)[None, :] * np.ones((H, 1))
ares = fbm(x / 16 + y / 26, y / 10, 1205, 4)
face = np.gradient(ares, axis=1) * 40 + inc * 0.7                         # >0: face voltada pra esquerda (sol)
prof = np.clip((y - alt_px[None, :]) / 70, 0, 1)
vr = 0.36 + np.clip(face, -1, 1) * 0.3 + (ares - 0.5) * 0.25 - prof * 0.12
pinta(im, dentro, dith(vr, ROCHA[2:9]))
neve_lin = alt_px[None, :] + 22 + 18 * fbm(x / 22, y * 0, 1207, 3) + np.where(face > 0, 10, -2)
neve = dentro & (y < neve_lin) & ((fbm(x / 7, y / 5, 1209, 3) > 0.42 - face * 0.4) | (y < alt_px[None, :] + 6))
vn = 0.42 + np.clip(face, -1, 1) * 0.5 + (ares - 0.5) * 0.25 - prof * 0.2
pinta(im, neve, dith(vn, NEVE))
pinta(im, borda(dentro, 0, -1) & (inc < 0.6), NEVE[5])
# templozinhos nos picos laterais (colunatas minúsculas acesas) e escadas em zigue-zague descendo as encostas
for (tx, larg_t) in [(88, 14), (450, 10), (590, 12)]:
    ty = int(alt_px[int(tx)]) + 3
    base_ = (np.abs(x - tx) < larg_t / 2 + 1) & (y > ty) & (y < ty + 2)
    pinta(im, base_, NEVE[5])
    for k in range(int(larg_t // 3) + 1):
        cxk = tx - larg_t / 2 + k * 3 + 0.5
        pinta(im, (np.abs(x - cxk) < 0.6) & (y > ty - 5) & (y <= ty), MARM[10 if k < larg_t / 5 else 8])
    pinta(im, (np.abs(x - tx) < larg_t / 2 + 1) & (y > ty - 7) & (y <= ty - 5), MARM[9])
    pinta(im, (y > ty - 10 + np.abs(x - tx) * 3 / (larg_t / 2 + 1)) & (y <= ty - 7) & (np.abs(x - tx) < larg_t / 2 + 1), MARM[10])
    for k in range(5):                                                          # escada
        yk = ty + 3 + k * 4; d = 1 if k % 2 == 0 else -1
        seg = (np.abs(y - yk - (x - tx) * 0.5 * d) < 0.6) & (np.abs(x - tx - d * 3) < 4)
        pinta(im, seg & dentro, NEVE[4])
# névoa dourada subindo do mar de nuvens entre os picos
nev = np.clip((y - (H - 60)) / 50, 0, 1) * (0.6 + 0.4 * fbm(x / 40, y / 10, 1211, 3))
pinta(im, dentro & (nev > bayer(H, W) * 0.9 + 0.12), dith(0.5 + nev * 0.4, NUV[5:12]))
alvo = CEU[11].astype(float); op = im[..., 3] > 0                                  # perspectiva aérea
im[op, :3] = (im[op, :3] * 0.8 + alvo * 0.2).astype(np.uint8)
P.camada("serra", im, X0S, Y0S, 0.07, 0.3, -96, ext=120)


# ---- faixas de mar de nuvens rolando (bolhas sombreadas, repetem sem emenda)
def faixa_nuvens(w, h, sd, ramp, rmin, rmax, topo, claro=0.0, larg=(16, 34), filas=3):
    rs2 = np.random.RandomState(sd); x, y = malha(w, h)
    val = np.zeros((h, w)); msk = np.zeros((h, w), bool)
    ruid = fbm(x / 4, y / 4, sd + 1, 3, w // 4)
    sol = lambda a, b: (SOL[0], SOL[1], SOL[2])
    pf = []
    for fila in range(filas):
        cx_ = rs2.uniform(0, 20); yb = topo + (fila + 1) * (h - topo) / (filas + 0.6)
        k_ = 1 + fila * 0.3
        while cx_ < w:
            lg = rs2.uniform(*larg) * k_
            pf.append(monte_nuvem(cx_, yb + rs2.uniform(-3, 3), lg, lg * rs2.uniform(0.22, 0.4), rs2, rmin * k_, rmax * k_, sol,
                              claro - fila * 0.07, base_plana=False))
            cx_ += lg * rs2.uniform(1.1, 1.7)
    pf.sort(key=lambda g: max(p_[1] for p_ in g))
    nuvem(val, msk, pf, ruid, wrap=True, amb=0.26, rim=0.14, ao=0.16, grad=0.34)
    val = massa(val, msk, SOL[0], SOL[1], 4, wrap=True, k_puff=0.55)
    fundo_ = y > h * 0.72
    val = np.where(msk, val, 0.26 + (y / h) * 0.05); msk |= fundo_
    im = vazio(w, h); pinta(im, msk, dith(val, ramp, 0.7))
    return im


P.camada("nuvens_longe", faixa_nuvens(1024, 48, 1301, NUV[3:12], 3, 6, 6, 0.05), 0, -146, 0.09, 0.35, -95, 3.0)

# ================================================================ 3. o pico mais alto com o grande templo, ilhas flutuantes e pontes
W, H = 600, 200; X0M, Y0M = -300, -240; x, y = malha(W, H); im = vazio(W, H)
CX = 300; X = x - CX; Y = y + Y0M                                                     # X, Y: mundo (paralaxe 0.14)
grao = fbm(x / 6, y / 6, 1401, 3)
# montanha: platô no alto (onde fica o templo) e encostas recortadas descendo até as nuvens
perfil = -140 + np.clip(np.abs(X) - 74, 0, None) * 0.75 + (fbm(X / 12, X * 0, 1403, 3) - 0.5) * 14 * np.clip((np.abs(X) - 70) / 30, 0, 1)
monte = Y > perfil
sl = np.sign(X) * 0.75                                                               # as arestas descem pela encosta
ares = fbm((x - (Y + 140) * sl) / 12, y / 30, 1405, 3) * 0.8 + fbm(x / 7, y / 7, 1408, 2) * 0.2
facem = np.gradient(ares, axis=1) * 30 - np.sign(X) * 0.35                         # >0: olha pro sol (esquerda)
prof = np.clip((Y - perfil) / 40, 0, 1)
vm = 0.40 + np.clip(facem, -1, 1) * 0.32 + (fbm(x / 5, y / 5, 1406, 2) - 0.5) * 0.12 - prof * 0.15
pinta(im, monte, dith(vm, ROCHA[1:10]))
dedos = fbm((x - (Y + 140) * sl) / 4, x * 0, 1407, 2) ** 2                          # neve escorrendo nos sulcos
neve_m = monte & (Y < perfil + 4 + 22 * dedos * np.clip(facem + 0.6, 0, 1.4))
pinta(im, neve_m, dith(0.40 + np.clip(facem, -1, 1) * 0.5 - prof * 0.25, NEVE, 0.6))
pinta(im, borda(monte, 0, -1), NEVE[5])
# grande escadaria descendo do templo pela frente da montanha (lances com patamares)
for (ya, yb, la, lb) in [(-140, -128, 13, 15), (-125, -114, 15, 18), (-111, -96, 18, 24)]:
    esc = (Y > ya) & (Y < yb) & (np.abs(X) < la + (Y - ya) / (yb - ya) * (lb - la))
    deg = ((Y - ya) % 2) < 1
    pinta(im, esc, np.where(deg[..., None], MARM[9], MARM[6])[esc] if False else MARM[8])
    pinta(im, esc & deg, MARM[6]); pinta(im, esc & (X > 6), MARM[5]); pinta(im, esc & deg & (X > 6), MARM[4])
    pinta(im, esc & (np.abs(np.abs(X) - (la + (Y - ya) / (yb - ya) * (lb - la))) < 1.5), MARM[3])   # muretas
    pinta(im, (Y > yb - 1) & (Y < yb + 2) & (np.abs(X) < lb + 4), MARM[7])                    # patamar
for (sx_, sy_) in [(-20, -126), (20, -126), (-25, -113), (25, -113)]:                       # estatuetas nos patamares
    pinta(im, (np.abs(X - sx_) < 1.6) & (Y > sy_ - 8) & (Y <= sy_ - 2), MARM[9 if sx_ < 0 else 6])
    pinta(im, (np.abs(X - sx_) < 2.5) & (Y > sy_ - 2) & (Y <= sy_), MARM[7])
    pinta(im, np.hypot(X - sx_, Y - sy_ + 9.5) < 1.6, MARM[10 if sx_ < 0 else 7])


def templo(cx, yb, ncol, esp, alt, lc=5, ped=14, nome_brilho=None, interior=True):
    """templo de colunata frontal: crepidoma, colunas, entablamento com tríglifos e frontão com relevo"""
    meia = (ncol - 1) * esp / 2 + lc / 2 + 4
    for k in range(3):                                                         # degraus
        dg = (np.abs(X - cx) < meia + 3 - k) & (Y > yb - (k + 1) * 2) & (Y <= yb - k * 2)
        pinta(im, dg, dith(0.78 - (X - cx) / meia * 0.12 + (grao - 0.5) * 0.1, MARM))
        pinta(im, dg & (Y > yb - k * 2 - 0.8), MARM[5])
    yt = yb - 6; ytop = yt - alt
    if interior:                                                               # cela escura com fogo sagrado lá dentro
        cela = (np.abs(X - cx) < meia - 2) & (Y > ytop) & (Y <= yt)
        dl = np.hypot((X - cx) / 1.6, Y - (yt - 4))
        pinta(im, cela, dith(0.10 + 0.55 * np.exp(-dl / 9) + (Y - ytop) / alt * 0.08, hexs("1e1218 34201e 5a3420 8a521e c47e28 f0b24a")))
    for k in range(ncol):
        ccx = cx - (ncol - 1) * esp / 2 + k * esp
        u = (X - ccx) / (lc / 2)
        col = (np.abs(u) < 1) & (Y > ytop + 2) & (Y <= yt)
        vc = 0.72 - u * 0.30 - u * u * 0.1 + (grao - 0.5) * 0.08 - (ccx - cx) / meia * 0.05
        vc = vc - (np.abs(((X - ccx) * 2) % 2 - 1) < 0.2) * 0.06                    # caneluras
        pinta(im, col, dith(vc, MARM))
        cap = (np.abs(X - ccx) < lc / 2 + 1) & (Y > ytop) & (Y <= ytop + 2)
        pinta(im, cap, dith(0.85 - (X - ccx) / lc * 0.3, MARM))
        bas = (np.abs(X - ccx) < lc / 2 + 1) & (Y > yt - 1) & (Y <= yt)
        pinta(im, bas, MARM[8])
    # entablamento: arquitrave, friso de tríglifos e métopas, cornija
    arq = (np.abs(X - cx) < meia) & (Y > ytop - 3) & (Y <= ytop)
    pinta(im, arq, dith(0.80 - (X - cx) / meia * 0.1, MARM)); pinta(im, arq & (Y > ytop - 0.8), MARM[6])
    fr = (np.abs(X - cx) < meia) & (Y > ytop - 7) & (Y <= ytop - 3)
    pinta(im, fr, MARM[8])
    pinta(im, fr & (((X - cx + 300) % 6) < 2) & (((X - cx + 300) % 2) < 1.2), MARM[5])        # tríglifos
    pinta(im, fr & (((X - cx + 300) % 6) >= 3) & (((X - cx + 300) % 6) < 5) & (Y < ytop - 4), OURO[3])  # métopas douradas
    cor = (np.abs(X - cx) < meia + 2) & (Y > ytop - 9) & (Y <= ytop - 7)
    pinta(im, cor, MARM[10]); pinta(im, cor & (Y > ytop - 7.8), MARM[6])
    # frontão: triângulo com tímpano em sombra e relevo de figuras, molduras acesas
    yp = ytop - 9
    fro = (Y <= yp) & (Y > yp - ped + np.abs(X - cx) * ped / (meia + 2))
    pinta(im, fro, MARM[10])
    timp = (Y <= yp - 1) & (Y > yp - ped + 2 + np.abs(X - cx) * (ped - 1) / (meia - 1))
    pinta(im, timp, dith(0.38 + (grao - 0.5) * 0.1, MARM))
    rel = timp & (fbm((X - cx) / 2.2, Y / 1.6, 1411 + ncol, 2) > 0.55) & (Y > yp - ped * 0.62 + np.abs(X - cx) * 0.25)
    pinta(im, rel, dith(0.62 - (X - cx) / meia * 0.2, MARM))
    pinta(im, borda(fro, 0, -1), MARM[11])
    for ax_ in (cx - meia - 1, cx, cx + meia + 1):                                    # acrotérios dourados
        ay = yp - ped + abs(ax_ - cx) * ped / (meia + 2)
        pinta(im, (np.abs(X - ax_) < 1.6) & (Y > ay - 3) & (Y <= ay + 0.5), OURO[4])
        pinta(im, (np.abs(X - ax_) < 0.6) & (Y > ay - 4) & (Y <= ay - 2), OURO[6])
    return meia


# grande templo no platô, ladeado por stoas baixas
for s in (-1, 1):
    st_ = (np.abs(X - s * 92) < 22) & (Y > -158) & (Y <= -140)
    pinta(im, st_, dith(0.32 + (grao - 0.5) * 0.1, hexs("2a1a22 3e2a2c 5a3e34")))
    for k in range(7):
        ccx = s * 92 - 18 + k * 6
        cm = (np.abs(X - ccx) < 1.6) & (Y > -154) & (Y <= -140)
        pinta(im, cm, MARM[10 if X[0, 0] * 0 + ccx < -60 or (s < 0) else 8]); pinta(im, cm & (X > ccx + 0.4), MARM[6])
    pinta(im, (np.abs(X - s * 92) < 23) & (Y > -158) & (Y <= -154), MARM[9])
    pinta(im, (np.abs(X - s * 92) < 23) & (Y > -159) & (Y <= -158), MARM[11])
templo(0, -140, 9, 12, 26, lc=6, ped=15)
# ilha flutuante da esquerda com um tolo (templo redondo) e ilha da direita com um templo pequeno; pontes de arco
for (icx, iy, ilarg, ialt, sd) in [(-205, -142, 46, 40, 1421), (212, -138, 40, 34, 1423)]:
    u_ = (X - icx) / ilarg
    fundo_i = iy + ialt * np.clip(1 - np.abs(u_) ** 1.3, 0, 1) * (0.75 + 0.5 * fbm(X / 5, X * 0, sd, 2))
    ilha = (np.abs(u_) < 1) & (Y > iy - 2 + (fbm(X / 8, X * 0, sd + 1) - 0.5) * 3) & (Y < fundo_i)
    vi = 0.48 - u_ * 0.3 + (grao - 0.5) * 0.3 - (Y - iy) / ialt * 0.35 + np.clip(facem, -1, 1) * 0.12
    pinta(im, ilha, dith(vi, ROCHA[1:10]))
    pinta(im, ilha & (Y < iy + 3) & (fbm(X / 4, Y / 3, sd + 2) > 0.35), dith(0.5 - u_ * 0.4, FOLHA[3:9]))   # relva
    pinta(im, borda(ilha, 0, -1), FOLHA[7])
    for k in range(5):                                                         # pedras soltas pairando embaixo
        rx_ = icx + (k - 2) * ilarg * 0.35 + np.sin(k * 7.1) * 4; ry_ = iy + ialt * (0.6 + 0.25 * np.cos(k * 3.3)) + 8
        pinta(im, np.hypot((X - rx_) / 2.6, (Y - ry_) / 2) < 1, ROCHA[5 if k % 2 else 3])
if True:   # tolo: anel de colunas com cúpula
    tcx, tyb = -205, -144
    for k in range(3):
        pinta(im, (np.abs(X - tcx) < 17 - k) & (Y > tyb - (k + 1) * 2) & (Y <= tyb - k * 2), MARM[9 - k])
    tyt = tyb - 6
    nucleo = (np.abs(X - tcx) < 12) & (Y > tyt - 18) & (Y <= tyt)
    pinta(im, nucleo, dith(0.12 + 0.5 * np.exp(-np.abs(X - tcx) / 5), hexs("1e1218 34201e 5a3420 8a521e c47e28")))
    for ang_ in np.linspace(-1.35, 1.35, 7):
        ccx = tcx + np.sin(ang_) * 13; frente = np.cos(ang_)
        cm = (np.abs(X - ccx) < 1.2 + 0.3 * frente) & (Y > tyt - 18) & (Y <= tyt)
        pinta(im, cm, MARM[int(np.clip(9 - (ccx - tcx) / 4, 3, 11))])
    pinta(im, (np.abs(X - tcx) < 15) & (Y > tyt - 21) & (Y <= tyt - 18), MARM[9])
    cup = np.hypot((X - tcx) / 15, (Y - (tyt - 21)) / 10) < 1
    cup &= Y <= tyt - 21
    pinta(im, cup, dith(0.62 - (X - tcx) / 15 * 0.35 + (np.abs(((X - tcx) * 0.7) % 3) < 0.6) * -0.08, MARM))
    pinta(im, (np.abs(X - tcx) < 0.8) & (Y > tyt - 35) & (Y <= tyt - 30), OURO[5])
templo(212, -140, 4, 7, 15, lc=4, ped=8)
for (xa, xb, yy_) in [(-161, -88, -143), (92 + 23, 194, -143)]:                       # pontes de arco ligando ao platô
    tab = (X > xa) & (X < xb) & (Y > yy_) & (Y < yy_ + 3)
    pinta(im, tab, dith(0.6 + (grao - 0.5) * 0.2, MARM)); pinta(im, borda(tab, 0, -1), MARM[11])
    meio_ = (xa + xb) / 2; semi = (xb - xa) / 2
    arco = (X > xa) & (X < xb) & (Y >= yy_ + 3) & (Y < yy_ + 12) & \
        ((((X - meio_) / semi) ** 2 + ((Y - yy_ - 16) / 13) ** 2) > 1)
    pinta(im, arco, dith(0.42 + (grao - 0.5) * 0.2, MARM))
    pinta(im, (X > xa) & (X < xb) & (Y > yy_ - 3) & (Y <= yy_) & (((X + 400) % 4) < 1.2), MARM[8])  # balaústres
    pinta(im, (X > xa) & (X < xb) & (Y > yy_ - 4) & (Y <= yy_ - 3), MARM[10])
# perspectiva aérea leve
alvo = CEU[11].astype(float); op = im[..., 3] > 0
im[op, :3] = (im[op, :3] * 0.88 + alvo * 0.12).astype(np.uint8)
P.camada("monte", im, X0M, Y0M, 0.14, 0.4, -92, ext=70)
# luz do fogo sagrado no templo (respira)
W2, H2 = 140, 50; x2, y2 = malha(W2, H2)
g = np.exp(-np.hypot((x2 - 70) / 2.6, (y2 - 34) * 1.5) / 9) * 1.1
im2 = vazio(W2, H2); pinta(im2, g > bayer(H2, W2) * 0.9 + 0.1, dith(g, CLARAO))
P.pulso("luz_templo", im2, [(-70, -190)], 0.14, 0.4, -91, 0.35, 0.9, 3.3)

P.camada("nuvens_meio", faixa_nuvens(1024, 56, 1501, NUV[2:11], 4, 8, 8, -0.04, (20, 40)), 0, -124, 0.2, 0.5, -90, 6.0)

# ================================================================ 4. plano do meio: estátuas gigantes, oliveiras, ruínas, banco de nuvens
W, H = 760, 210; X0E, Y0E = -380, -262; x, y = malha(W, H); im = vazio(W, H)
X = x + X0E; Y = y + Y0E
grao = fbm(x / 5, y / 5, 1601, 3)
EST = hexs("43354d 54445c 67566c 7c697c 917c8a a69096 b9a39f cbb6a8 dbc8b4 e8d8c2 f2e6d0")


def sombra_cil(m, v0=0.58, k=0.36):
    u = cil(m); return v0 - u * k - u * u * 0.12, u


def peca(m, v0=0.58, k=0.36, pal=EST, dobras=0.0, sd=0):
    v_, u = sombra_cil(m, v0 + 0.04, k * 1.2)
    if dobras:   # pregas em leque que seguem a forma (sulco escuro + crista acesa)
        f_ = np.sin(u * np.pi * 3.2 + (fbm(X / 5, Y / 14, 1603 + sd, 2) - 0.5) * 3.0 + sd)
        v_ = v_ - dobras * 1.3 * (f_ < -0.55) + dobras * 0.8 * (f_ > 0.7)
    pinta(im, m, dith(v_ + (grao - 0.5) * 0.08, pal))
    pinta(im, borda(m, 1, 0) & m, pal[1]); pinta(im, borda(m, 0, 1) & m, pal[2])


def pedestal(cx, ytopo, larg=40):
    m = (np.abs(X - cx) < larg / 2) & (Y > ytopo + 4) & (Y < ytopo + 30)
    peca(m, 0.5, 0.3)
    for (yy_, d) in [(ytopo, 3), (ytopo + 2, 2), (ytopo + 8, 0)]:
        mo = (np.abs(X - cx) < larg / 2 + d) & (Y > yy_) & (Y <= yy_ + 2)
        peca(mo, 0.66, 0.3)
    fri = (np.abs(X - cx) < larg / 2 - 3) & (Y > ytopo + 12) & (Y < ytopo + 17)       # friso de meandro dourado
    meandro = ((((X - cx) + 400) % 6 < 1) | (Y < ytopo + 13) | (Y > ytopo + 16)) | ((((X - cx) + 400) % 6 < 4) & (Y > ytopo + 14) & (Y < ytopo + 15))
    pinta(im, fri & meandro, OURO[3]); pinta(im, fri & ~meandro, EST[2])


ESC_K = 0.86                                                                       # escala das estátuas


class Escultura:
    """estátua desenhada em supersampling (ss x ss subpixels por pixel) e reduzida para pixel art: as formas
    (cápsulas para os membros, polígonos para os panos) ficam limpas e o sombreado vem das normais"""
    def __init__(s, w, h, ss=4, esc=1.0):
        s.esc = esc; w = int(np.ceil(w * esc)); h = int(np.ceil(h * esc))
        s.w, s.h, s.ss = w, h, ss
        s.x, s.y = np.meshgrid((np.arange(w * ss) + 0.5) / ss / esc, (np.arange(h * ss) + 0.5) / ss / esc)
        s.v = np.zeros(s.x.shape); s.m = np.zeros(s.x.shape, bool); s.mat = np.zeros(s.x.shape, int)

    def pol(s, pts): return poligono(s.x, s.y, pts)
    def eli(s, cx, cy, rx, ry): return ((s.x - cx) / rx) ** 2 + ((s.y - cy) / ry) ** 2 < 1

    def _pinta(s, m, v, mat, ao):
        if ao:   # sombra de contato no que já estava pintado em volta da peça nova
            d = np.zeros_like(m)
            for (dx, dy) in ((1, 0), (0, 1), (-1, 0), (0, -1), (2, 1), (1, 2)):
                d |= np.roll(np.roll(m, dy * s.ss // 2, 0), dx * s.ss // 2, 1)
            d &= ~m & s.m
            s.v[d] -= ao
        s.v[m] = v[m]; s.m |= m; s.mat[m] = mat

    def bloco(s, m, v0=0.62, k=0.42, mat=0, pregas=0.0, sd=0, vy=0.0, ao=0.1):
        """peça de volume 'cilíndrico' (a luz vem da esquerda): panos com pregas em leque"""
        u = cil(m)
        v = v0 - u * k - u * u * 0.14 + vy * (s.y - s.y[m].min() if m.any() else 0) / 20
        if pregas:
            f_ = np.sin(u * np.pi * pregas + (fbm(s.x / 3, s.y / 10, 1631 + sd, 2) - 0.5) * 2.4 + sd)
            v = v - 0.2 * np.clip(-f_ - 0.35, 0, 1) * 1.6 + 0.12 * np.clip(f_ - 0.6, 0, 1) * 2.5
        s._pinta(m, v, mat, ao)
        return m

    def capsula(s, x1, y1, x2, y2, r1, r2=None, v0=0.62, k=0.5, mat=0, ao=0.1):
        r2 = r1 if r2 is None else r2
        dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy + 1e-9
        t = np.clip(((s.x - x1) * dx + (s.y - y1) * dy) / L2, 0, 1)
        px_, py_ = x1 + t * dx, y1 + t * dy; r = r1 + (r2 - r1) * t
        nx = (s.x - px_) / r; ny = (s.y - py_) / r; d2 = nx * nx + ny * ny
        m = d2 < 1
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        lit = nx * SOL[0] + ny * SOL[1] + nz * SOL[2]
        v = v0 + (lit - 0.55) * k
        s._pinta(m, v, mat, ao)
        return m

    def esfera(s, cx, cy, rx, ry, v0=0.62, k=0.5, mat=0, ao=0.1, corte=None):
        nx = (s.x - cx) / rx; ny = (s.y - cy) / ry; d2 = nx * nx + ny * ny
        m = d2 < 1
        if corte is not None: m &= corte
        lit = nx * SOL[0] + ny * SOL[1] + np.sqrt(np.clip(1 - d2, 0, 1)) * SOL[2]
        s._pinta(m, v0 + (lit - 0.55) * k, mat, ao)
        return m

    def linha_(s, m, dv): s.v[m & s.m] += dv

    def para(s, im, ox, oy, pals, haze=None):
        """reduz e pinta na textura im com o canto superior esquerdo em (ox, oy) (pixels da textura)"""
        ss = s.ss; h, w = s.h, s.w
        mf = s.m.reshape(h, ss, w, ss).astype(float)
        cov = mf.mean((1, 3))
        val = (s.v.reshape(h, ss, w, ss) * mf).sum((1, 3)) / np.maximum(mf.sum((1, 3)), 1)
        mat = s.mat.reshape(h, ss, w, ss)[:, ss // 2, :, ss // 2]
        mask = cov >= 0.5
        # contorno: lado da sombra mais escuro, borda que olha pro sol acesa
        sh = borda(mask, 1, 0) | borda(mask, 0, 1)
        lt = borda(mask, -1, 0) & ~sh
        val = val - sh * 0.16 + lt * 0.1
        sub = im[oy:oy + h, ox:ox + w]
        for k_, pal in enumerate(pals):
            mk = mask & (mat == k_)
            pinta(sub, mk, dith(val, pal, 0.6))
        if haze is not None:
            op = mask
            sub[op, :3] = (sub[op, :3] * (1 - haze[1]) + haze[0] * haze[1]).astype(np.uint8)


def gancho(pts, n=12):
    """pontos ao longo de uma curva de Bézier quadrática (para cristas e panos caídos)"""
    (x0, y0), (x1, y1), (x2, y2) = pts
    t = np.linspace(0, 1, n)
    return list(zip((1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2))


def guerreira_esc():
    """figura divina guerreira (inventada, sem copiar estátua nenhuma): túnica longa com sobrepano e cinto,
    elmo de crista de crina, escudo redondo com meandro, lança erguida; olha para a direita"""
    E = Escultura(60, 120, esc=ESC_K); c = 30; pe = 119
    # túnica (quíton) até os pés, com o quadril jogado pra direita e a perna esquerda dobrada
    E.bloco(E.pol([(c - 9, pe - 74), (c + 9, pe - 74), (c + 12, pe - 50), (c + 13, pe - 2), (c + 6, pe), (c - 2, pe - 1),
                   (c - 10, pe), (c - 14, pe - 2), (c - 11, pe - 40)]), 0.6, 0.42, pregas=4.5, sd=1)
    for k_, fx in enumerate((c - 8, c + 4)):                                         # pés aparecendo na barra
        E.capsula(fx, pe - 2, fx + 3, pe - 1, 1.6, 1.8, 0.6, 0.4)
    # perna dobrada marcando o pano (joelho)
    E.capsula(c - 4, pe - 52, c - 6, pe - 30, 4.2, 3.4, 0.66, 0.5, ao=0.05)
    E.bloco(E.pol([(c - 13, pe - 52), (c - 2, pe - 52), (c - 1, pe - 12), (c - 13, pe - 4)]) & E.m, 0.6, 0.42, pregas=3.0, sd=2, ao=0.0)
    # sobrepano (apoptygma) do peito até o quadril, barra em curva
    E.bloco(E.pol([(c - 10, pe - 86), (c + 10, pe - 86), (c + 13, pe - 60), (c + 6, pe - 57), (c - 3, pe - 58), (c - 12, pe - 61)]),
            0.64, 0.42, pregas=3.5, sd=3)
    E.bloco(E.pol([(c - 11, pe - 70), (c + 12, pe - 70), (c + 12, pe - 68), (c - 11, pe - 68)]), 0.46, 0.3, mat=1)   # cinto de ouro
    # tronco / busto sob o pano
    E.esfera(c, pe - 81, 9, 7, 0.66, 0.5, ao=0.04)
    # pescoço e cabeça (de perfil três-quartos, olhando para a direita)
    E.capsula(c + 0.5, pe - 88, c + 1, pe - 92, 2.6, 2.4, 0.58, 0.4)
    E.esfera(c + 1.5, pe - 97, 4.6, 5.6, 0.66, 0.55)
    E.capsula(c + 5, pe - 97, c + 6.4, pe - 95.5, 0.9, 0.7, 0.7, 0.4, ao=0.0)          # nariz
    # elmo: calota, viseira levantada, protetor de nuca e a crista de crina em arco
    E.esfera(c + 0.5, pe - 99.5, 5.4, 5.2, 0.7, 0.55, corte=E.y < pe - 98.5)
    E.bloco(E.pol([(c - 5, pe - 99), (c - 2, pe - 99), (c - 3, pe - 92), (c - 6, pe - 93)]), 0.56, 0.4)
    E.capsula(c + 3, pe - 102, c + 7, pe - 99.5, 1.4, 1.0, 0.72, 0.4)
    for (x_, y_) in gancho([(c + 2, pe - 104), (c - 2, pe - 117), (c - 12, pe - 106)], 16):
        E.capsula(x_, y_, x_ - 0.5, y_ + 0.8, 2.2, 2.0, 0.6, 0.5, ao=0.03)
    for (x_, y_) in gancho([(c + 1, pe - 105), (c - 3, pe - 115), (c - 11, pe - 107)], 10):
        E.linha_(E.eli(x_, y_, 0.5, 0.5), 0.12)
    # braço da lança (o mais perto do centro): ombro, cotovelo, mão fechada no cabo
    E.esfera(c + 9, pe - 85, 3.6, 3.2, 0.64, 0.5)
    E.capsula(c + 10, pe - 84, c + 13, pe - 71, 2.6, 2.2, 0.62, 0.55)
    E.capsula(c + 13, pe - 71, c + 15, pe - 79, 2.2, 1.9, 0.64, 0.55)
    lx = c + 16
    E.capsula(lx, pe - 1, lx, pe - 106, 0.9, 0.8, 0.58, 0.5, mat=2, ao=0.0)               # haste de bronze
    E.bloco(E.pol([(lx, pe - 118), (lx + 2.6, pe - 110), (lx + 0.6, pe - 105), (lx - 0.6, pe - 105), (lx - 2.6, pe - 110)]),
            0.72, 0.5, mat=1, ao=0.0)
    E.esfera(lx, pe - 79, 2.4, 2.2, 0.66, 0.5)                                         # mão
    # escudo redondo no braço de trás, um pouco virado (elipse), com aro, meandro e umbo de ouro
    ex, ey = c - 12, pe - 56
    esc = E.eli(ex, ey, 11.5, 13)
    d_ = np.hypot((E.x - ex) / 11.5, (E.y - ey) / 13)
    lit = -((E.x - ex) / 11.5) * 0.5 - ((E.y - ey) / 13) * 0.25
    E._pinta(esc, 0.6 + lit * 0.5, 0, 0.12)
    aro = esc & (d_ > 0.86)
    E._pinta(aro, 0.55 + lit * 0.7, 1, 0)
    ang_ = np.arctan2(E.y - ey, E.x - ex)
    gre = esc & (np.abs(d_ - 0.68) < 0.1) & ((np.sin(ang_ * 12) > 0) | (np.abs(d_ - 0.68) > 0.05))
    E._pinta(gre, 0.5 + lit * 0.6, 1, 0)
    E.esfera(ex + 0.5, ey, 2.8, 3.2, 0.74, 0.6, mat=1, ao=0.06)
    E.capsula(ex + 8, pe - 82, ex + 10, pe - 66, 2.4, 2.0, 0.5, 0.4, ao=0.06)           # braço por trás do escudo
    return E


def anciao_esc():
    """figura divina anciã (inventada): manto enrolado na cintura com a ponta sobre o ombro, peito nu, barba e
    cabelos em cachos, coroa de louro de ouro, cetro e um raio de ouro erguido; olha para a esquerda"""
    E = Escultura(62, 120, esc=ESC_K); c = 30; pe = 119
    # manto (himátion) da cintura aos pés, pregas diagonais
    E.bloco(E.pol([(c - 11, pe - 64), (c + 11, pe - 66), (c + 14, pe - 30), (c + 14, pe - 2), (c + 5, pe), (c - 4, pe - 1),
                   (c - 12, pe), (c - 14, pe - 3), (c - 13, pe - 36)]), 0.6, 0.42, pregas=5.0, sd=4)
    E.capsula(c + 3, pe - 50, c + 5, pe - 26, 4.4, 3.6, 0.66, 0.5, ao=0.05)              # joelho avançado
    E.bloco(E.pol([(c - 1, pe - 50), (c + 12, pe - 50), (c + 13, pe - 4), (c + 1, pe - 10)]) & E.m, 0.62, 0.42, pregas=3.0, sd=5, ao=0.0)
    for fx in (c - 9, c + 5):
        E.capsula(fx, pe - 2, fx - 3, pe - 1, 1.6, 1.8, 0.6, 0.4)
    # rolo do manto na cintura
    E.capsula(c - 12, pe - 63, c + 12, pe - 67, 3.4, 3.4, 0.6, 0.5)
    # tronco nu: peitorais e abdome
    E.bloco(E.pol([(c - 10, pe - 90), (c + 10, pe - 90), (c + 9, pe - 66), (c - 9, pe - 64)]), 0.64, 0.46, ao=0.05)
    E.esfera(c - 4.5, pe - 84, 5, 4, 0.66, 0.5, ao=0.04); E.esfera(c + 4.5, pe - 84, 5, 4, 0.62, 0.5, ao=0.04)
    for yk in (pe - 77, pe - 72):
        E.linha_(E.eli(c, yk, 4.5, 0.5), -0.1)
    E.linha_(E.eli(c, pe - 74, 0.5, 5), -0.08)
    # ponta do manto sobre o ombro de trás (esquerda) caindo pelas costas
    E.bloco(E.pol([(c - 12, pe - 91), (c - 6, pe - 92), (c - 2, pe - 80), (c - 8, pe - 64), (c - 15, pe - 60), (c - 15, pe - 80)]),
            0.6, 0.42, pregas=3.0, sd=6)
    # cabeça: pescoço, rosto, cabelos em cachos, barba longa, coroa de louro
    E.capsula(c - 0.5, pe - 90, c - 1, pe - 94, 2.8, 2.6, 0.58, 0.4)
    E.esfera(c - 1.5, pe - 99, 4.8, 5.6, 0.66, 0.55)
    E.capsula(c - 5.2, pe - 99, c - 6.6, pe - 97.5, 0.9, 0.7, 0.7, 0.4, ao=0.0)
    rs2 = np.random.RandomState(5)
    for k_ in range(12):                                                                # cachos
        a_ = np.pi * (0.95 + k_ / 11 * 1.15)
        E.esfera(c - 0.5 + np.cos(a_) * 5.6, pe - 100 + np.sin(a_) * 5.6, 2.0, 2.0, 0.56 + rs2.uniform(-0.04, 0.04), 0.5, ao=0.04)
    for k_ in range(9):                                                                 # barba em mechas
        bx_ = c - 3 + (k_ % 3) * 2.4 - 1; by_ = pe - 95 + (k_ // 3) * 2.6
        E.esfera(bx_, by_, 2.0, 1.8, 0.58, 0.5, ao=0.05)
    E.esfera(c - 2, pe - 87.5, 2.2, 1.6, 0.56, 0.5, ao=0.05)
    for (x_, y_) in gancho([(c - 6, pe - 101), (c, pe - 106.5), (c + 5.5, pe - 102)], 9):     # louro
        E.esfera(x_, y_, 1.3, 0.9, 0.7, 0.5, mat=1, ao=0.0)
    # braço erguido (perto do centro, à esquerda da figura na tela) segurando o raio
    E.esfera(c - 9, pe - 87, 3.6, 3.2, 0.64, 0.5)
    E.capsula(c - 10, pe - 88, c - 15, pe - 99, 2.7, 2.3, 0.64, 0.55)
    E.capsula(c - 15, pe - 99, c - 17, pe - 110, 2.3, 2.0, 0.66, 0.55)
    rx, ry = c - 18, pe - 113
    raio_pts = [(rx + 10, ry - 7), (rx + 1, ry - 1.5), (rx + 3.5, ry + 0.5), (rx - 10, ry + 8), (rx - 1, ry + 1.5), (rx - 3.5, ry - 0.5)]
    rm = E.pol(raio_pts)
    E._pinta(rm, 0.62 - (E.x - rx) * 0.02 - (E.y - ry) * 0.02, 1, 0.0)
    for (ax_, ay_, bx_, by_) in [(rx + 2, ry - 4, rx + 8, ry - 9), (rx - 2, ry + 4, rx - 8, ry + 9)]:     # pontas extras
        E.capsula(ax_, ay_, bx_, by_, 0.8, 0.5, 0.7, 0.4, mat=1, ao=0.0)
    E.esfera(rx, ry, 2.4, 2.4, 0.66, 0.5)                                               # punho
    # braço de baixo (mais longe do centro) segurando o cetro
    E.esfera(c + 9, pe - 87, 3.4, 3.0, 0.6, 0.5)
    E.capsula(c + 10, pe - 87, c + 13, pe - 74, 2.6, 2.2, 0.6, 0.55)
    E.capsula(c + 13, pe - 74, c + 15, pe - 66, 2.2, 2.0, 0.6, 0.55)
    sx = c + 16
    E.capsula(sx, pe - 1, sx, pe - 104, 0.9, 0.8, 0.58, 0.5, mat=2, ao=0.0)
    E.esfera(sx, pe - 106, 2.4, 2.4, 0.72, 0.55, mat=1, ao=0.0)
    E.capsula(sx - 3.5, pe - 108, sx + 3.5, pe - 108, 0.7, 0.7, 0.7, 0.4, mat=1, ao=0.0)
    E.esfera(sx, pe - 66, 2.4, 2.2, 0.64, 0.5)
    return E


ESC_A = guerreira_esc(); ESC_B = anciao_esc()


def guerreira(cx, yp):
    pedestal(cx, yp)
    ESC_A.para(im, int(cx - X0E) - int(round(30 * ESC_K)), int(yp - Y0E) - ESC_A.h, [EST, OURO, BRONZE])


def anciao(cx, yp):
    pedestal(cx, yp)
    ESC_B.para(im, int(cx - X0E) - int(round(30 * ESC_K)), int(yp - Y0E) - ESC_B.h, [EST, OURO, BRONZE])


EST_X = 118; EST_Y = -116                                                             # pés das estátuas (mundo da camada)
# ruínas: colunas partidas em ilhotas de pedra nas pontas
for (cx_, alt_, sd) in [(-312, 40, 1611), (-268, 22, 1613), (300, 34, 1615), (346, 18, 1617)]:
    ilh = poligono(X, Y, [(cx_ - 16, EST_Y - 2), (cx_ + 16, EST_Y - 2), (cx_ + 10, EST_Y + 8), (cx_ + 2, EST_Y + 20), (cx_ - 8, EST_Y + 10)])
    pinta(im, ilh, dith(0.45 - (X - cx_) / 30 + (grao - 0.5) * 0.3 - (Y - EST_Y) / 40, ROCHA[1:10]))
    pinta(im, borda(ilh, 0, -1), FOLHA[6])
    topo_q = EST_Y - 2 - alt_ + (fbm(X / 2, X * 0, sd, 2) - 0.5) * 8 + (X - cx_) * 0.4
    col = (np.abs(X - cx_) < 7) & (Y > topo_q) & (Y < EST_Y - 2)
    v_, u = sombra_cil(col, 0.62, 0.36)
    v_ = v_ - (np.abs(((X - cx_ + 40) * 0.9) % 2.4 - 1.2) < 0.3) * 0.08
    pinta(im, col, dith(v_ + (grao - 0.5) * 0.1, EST))
    pinta(im, col & borda(col, 0, -1), EST[9])
    pinta(im, (np.abs(X - cx_) < 9) & (Y > EST_Y - 5) & (Y < EST_Y - 2), EST[6])
for (cx_, iy_) in [(-236, -110), (240, -108)]:                                    # ilhotas das oliveiras
    ilh = poligono(X, Y, [(cx_ - 26, iy_), (cx_ + 24, iy_ - 1), (cx_ + 16, iy_ + 9), (cx_ + 3, iy_ + 22), (cx_ - 12, iy_ + 10)])
    pinta(im, ilh, dith(0.5 - (X - cx_) / 40 + (grao - 0.5) * 0.3 - (Y - iy_) / 34, ROCHA[1:10]))
    pinta(im, ilh & (Y < iy_ + 3), dith(0.55 - (X - cx_) / 40 + (grao - 0.5) * 0.3, FOLHA[3:9])); pinta(im, borda(ilh, 0, -1), FOLHA[7])
guerreira(-EST_X, EST_Y)
anciao(EST_X, EST_Y)
# banco de nuvens engolindo a base das estátuas (no próprio plano, valor médio)
ruid = fbm(x / 4, y / 4, 1621, 3)
val = np.zeros((H, W)); msk = np.zeros((H, W), bool); rs = np.random.RandomState(16)
pf = []
sol = lambda a, b: (SOL[0], SOL[1], SOL[2])
for fila, (yb, l0, l1, ex) in enumerate([(-102, 16, 30, 0.0), (-92, 22, 38, -0.06), (-80, 26, 44, -0.12)]):
    cx_ = -10.0 + fila * 9
    while cx_ < W + 10:
        lg = rs.uniform(l0, l1); perto = min(abs(cx_ + X0E + EST_X), abs(cx_ + X0E - EST_X))
        cy_ = yb - Y0E + rs.uniform(-3, 3) - 6 * np.exp(-(perto / 34) ** 2)
        pf.append(monte_nuvem(cx_, cy_, lg, lg * rs.uniform(0.25, 0.4), rs, 3 + fila, 7 + fila * 1.5, sol, ex, base_plana=False))
        cx_ += lg * rs.uniform(1.1, 1.6)
pf.sort(key=lambda g: max(p_[1] for p_ in g))
nuvem(val, msk, pf, ruid, amb=0.26, rim=0.12, ao=0.16, grad=0.34)
val = massa(val, msk, SOL[0], SOL[1], 4, k_puff=0.55)
val = np.where(msk, val, 0.24); msk |= Y > -86
msk &= Y > -112
pinta(im, msk, dith(val, NUV[2:10], 0.8))
# perspectiva aérea do plano do meio
alvo = NUV[6].astype(float); op = (im[..., 3] > 0) & ~msk
im[op, :3] = (im[op, :3] * 0.9 + alvo * 0.1).astype(np.uint8)
P.camada("meio", im, X0E, Y0E, 0.3, 0.6, -88, ext=90)


# ---- oliveiras no plano do meio (folhas que balançam)
def oliveira(q, n, w=56, h=64, sd=1701):
    x, y = malha(w, h); im = vazio(w, h); rs2 = np.random.RandomState(sd)
    ph = q * 2 * np.pi / n
    # tronco retorcido (dois fios entrelaçados)
    for k, (a, f_) in enumerate([(2.5, 0.0), (2.0, 2.2)]):
        cxl = w / 2 + np.sin(y / 9 + f_) * a + (h - y) * 0.05 * (k * 2 - 1)
        tr = (np.abs(x - cxl) < 2.2 + (y / h) * 1.6) & (y > h * 0.42)
        u = (x - cxl) / 3
        pinta(im, tr, dith(0.5 - u * 0.4 + (fbm(x / 2, y / 4, sd + k, 2) - 0.5) * 0.4, hexs("2a1c18 3c2a22 52392c 6a4c38 86644a")))
    for (bx, by, ex_, ey_) in [(w / 2, h * 0.5, w * 0.2, h * 0.3), (w / 2, h * 0.5, w * 0.8, h * 0.28), (w / 2, h * 0.55, w * 0.5, h * 0.2)]:
        for t in np.linspace(0, 1, 30):
            px_ = bx + (ex_ - bx) * t; py_ = by + (ey_ - by) * t - np.sin(t * np.pi) * 3
            yy_, xx_ = int(py_), int(px_)
            if 0 <= yy_ < h and 0 <= xx_ < w: im[yy_, xx_] = [*hexs("3c2a22")[0], 255]
    # copa: tufos de folhas prateadas, a borda que olha pro sol fica dourada
    val = np.zeros((h, w)); msk = np.zeros((h, w), bool)
    ruid = fbm(x / 2.2, y / 2.2, sd + 5, 2)
    pf = []
    for k in range(16):
        a = rs2.uniform(0, 2 * np.pi); rr = rs2.uniform(0, 1) ** 0.6
        cx_ = w / 2 + np.cos(a) * rr * w * 0.36; cy_ = h * 0.3 + np.sin(a) * rr * h * 0.18
        sway = np.sin(ph + cx_ * 0.08) * (1.4 * (1 - cy_ / h))
        pf.append((cx_ + sway, cy_, rs2.uniform(5, 9), SOL[0], SOL[1], SOL[2], 0))
    pf.sort(key=lambda p: p[1])
    nuvem(val, msk, [[p_] for p_ in pf], ruid, amb=0.2, rim=0.2, ao=0.1)
    fol = msk & (fbm(x / 1.6 + np.sin(ph) * 0.6, y / 1.4, sd + 9, 2) > 0.34)          # vazados entre as folhas
    pinta(im, fol, dith(val, FOLHA))
    pinta(im, fol & (val > 0.85) & (((x + y + q) % 3) < 1), OURO[4])
    return im


N_O = 8
P.anim("oliveira", [oliveira(q, N_O) for q in range(N_O)], 5, [(-236 - 28, -110 - 63, 0), (240 - 28, -108 - 63, 3)], 0.3, 0.6, -87)


# ---- braseiros de bronze pequenos aos pés das estátuas
def fogo(w, h, base_y, larg, q, n, ramp=FOGO, sd=0, alt0=None):
    x, y = malha(w, h); c_ = np.abs(x - w / 2); ph = q * 2 * np.pi / n
    alt0 = alt0 or base_y * 0.85
    alt_f = alt0 * (0.8 + 0.14 * np.sin(ph + x * 0.5) + 0.1 * np.sin(2 * ph - x * 0.9 + sd)) - c_ * c_ * (alt0 / larg ** 2) * 0.9
    hh = base_y - y; mf = (hh > 0) & (hh < alt_f) & (c_ < larg)
    mf &= ~((hh > alt_f * 0.45) & (np.sin(x * 1.3 + y * 0.5 + 2 * ph + sd) > 0.6))
    v = 0.16 + 0.9 * (1 - hh / np.maximum(alt_f, 1)) * (1 - (c_ / larg) ** 2) + 0.1 * np.sin(y * 0.5 + 2 * ph + x * 0.4)
    return mf, v


def braseiro_p(q, n):
    w, h = 20, 34; x, y = malha(w, h); im = vazio(w, h); c_ = np.abs(x - 10)
    pinta(im, (c_ < 1) & (y > 22), BRONZE[3]); pinta(im, (np.abs(c_ - 4 + (y - 22) * 0.25) < 0.8) & (y > 22), BRONZE[4])
    cuba = (y > 18) & (y < 23) & (c_ < 7 - (y - 18) * 0.7)
    pinta(im, cuba, dith(0.6 - (x - 10) / 16, BRONZE)); pinta(im, cuba & (y < 19), BRONZE[7])
    mf, v = fogo(w, h, 19, 6.5, q, n, sd=1)
    pinta(im, mf, dith(v, FOGO[2:]))
    return im


P.anim("braseiro_p", [braseiro_p(q, 8) for q in range(8)], 10,
       [(-EST_X - 15 - 10, EST_Y - 34, 0), (-EST_X + 15 - 10, EST_Y - 34, 3), (EST_X - 15 - 10, EST_Y - 34, 5), (EST_X + 15 - 10, EST_Y - 34, 2)],
       0.3, 0.6, -86)
W2, H2 = 60, 50; x2, y2 = malha(W2, H2)
g = np.exp(-np.hypot(x2 - 30, (y2 - 26) * 1.1) / 11) * 1.1
im2 = vazio(W2, H2); pinta(im2, g > bayer(H2, W2) * 0.9 + 0.1, dith(g, CLARAO))
P.pulso("clarao_p", im2, [(px_ - 30, EST_Y - 34 + 19 - 26) for px_ in (-EST_X - 15, -EST_X + 15, EST_X - 15, EST_X + 15)], 0.3, 0.6, -87, 0.4, 0.9, 1.1)
# brilho do raio na mão do ancião (pulsa)
W2, H2 = 40, 40; x2, y2 = malha(W2, H2)
g = np.exp(-np.hypot(x2 - 20, y2 - 20) / 7) * 1.2
im2 = vazio(W2, H2); pinta(im2, g > bayer(H2, W2) * 0.9 + 0.1, dith(g, CLARAO))
P.pulso("clarao_raio", im2, [(EST_X + int(-18 * ESC_K) - 20, EST_Y - int(113 * ESC_K) - 20)], 0.3, 0.6, -87, 0.2, 1.0, 2.7)

# ================================================================ 5. terraço: balaustrada, escadaria, colunas jônicas e coríntias
W, H = 900, 240; X0, Y0 = -450, -316
x, y = malha(W, H); X = x + X0; Y = y + Y0; im = vazio(W, H)
grao = fbm(x / 6, y / 6, 1801, 3); veio_n = fbm(x / 30 + y / 60, y / 14, 1803, 4)
veio = linha(veio_n - 0.5, 0.4) & (fbm(x / 18, y / 18, 1805, 2) > 0.6)              # veios de ouro no mármore
BAL_T = -100                                                                        # topo do corrimão
# vão central com a escadaria descendo para as nuvens
VAO = 38
# balaústres (vaso torneado), em sombra suave; corrimão aceso em cima
fase_b = (np.abs(X) + 400) % 9
ub = (fase_b - 4.5) / 3.0
yy_b = (Y - (BAL_T + 5)) / 13.0                                                     # 0 no alto, 1 embaixo
perf = 0.55 + 0.45 * np.sin(np.clip(yy_b, 0, 1) * np.pi * 1.1 + 0.3) ** 2 - 0.25 * (np.abs(yy_b - 0.5) < 0.08)
bals = (np.abs(ub) < perf) & (Y > BAL_T + 5) & (Y < -82) & (np.abs(X) > VAO + 8)
vb = 0.44 - ub * 0.22 + (grao - 0.5) * 0.08
pinta(im, bals, dith(vb, MARM[1:10]))
pinta(im, bals & borda(bals, -1, 0), MARM[8])
cor_ = (Y > BAL_T) & (Y <= BAL_T + 5) & (np.abs(X) > VAO + 6)
vco = 0.62 + (Y < BAL_T + 1.5) * 0.24 - (Y > BAL_T + 3.5) * 0.18 + (grao - 0.5) * 0.08
pinta(im, cor_, dith(vco, MARM)); pinta(im, cor_ & veio & (Y < BAL_T + 3), OURO[3])
pli = (Y > -82) & (Y <= -76) & (np.abs(X) > VAO + 6)
pinta(im, pli, dith(0.46 + (Y < -80.5) * 0.18 - (Y > -78) * 0.12 + (grao - 0.5) * 0.08, MARM))
pinta(im, pli & (((X + 400) % 12) < 1) & (Y > -80), MARM[3])
for px_ in (-420, -290, -150, 150, 290, 420):                                         # pilaretes da balaustrada
    pm = (np.abs(X - px_) < 5) & (Y > BAL_T - 2) & (Y <= -76)
    u = (X - px_) / 5
    pinta(im, pm, dith(0.58 - u * 0.25 + (grao - 0.5) * 0.08 + (Y < BAL_T) * 0.2, MARM))
    pinta(im, pm & (np.abs(Y - (BAL_T + 12)) < 3) & (np.abs(X - px_) < 3), MARM[4])
# escadaria descendo atrás (no vão): degraus que se afastam e somem nas nuvens
for k in range(7):
    yk = -79 - k * 2.3; lk = VAO - 2 - k * 1.2
    dg = (np.abs(X) < lk) & (Y > yk - 1.3) & (Y <= yk)
    pinta(im, dg, dith(0.66 - k * 0.05 - X / 120 + (grao - 0.5) * 0.08, MARM))
    pinta(im, (np.abs(X) < lk) & (Y > yk) & (Y <= yk + 1), MARM[max(2, 6 - k)])
for s in (-1, 1):                                                                   # pilares de cabeceira + corrimãos descendo
    pm = (np.abs(X - s * (VAO + 4)) < 6) & (Y > BAL_T - 10) & (Y <= -76)
    u = (X - s * (VAO + 4)) / 6
    pinta(im, pm, dith(0.62 - u * 0.25 + (grao - 0.5) * 0.08 + (Y < BAL_T - 7) * 0.2 - (Y > -80) * 0.1, MARM))
    pinta(im, pm & veio, OURO[3])
    pinta(im, (np.abs(X - s * (VAO + 4)) < 7.5) & (Y > BAL_T - 12) & (Y <= BAL_T - 9), MARM[10])
    rail = (np.abs(Y - (BAL_T - 2 + (VAO - np.abs(X)) * 0.9)) < 1.1) & (np.abs(X) < VAO - 2) & (np.abs(X) > VAO - 20) & (X * s > 0)
    pinta(im, rail, MARM[7])
# nuvens subindo pelo vão (engolem a escada)
W_ = W; rr_ = fbm(x / 6, y / 4, 1807, 3)
nv = (np.abs(X) < VAO) & (Y > -100) & (Y < -76) & ((rr_ + (Y + 100) / 40 - np.abs(X) / 120) > 0.95)
pinta(im, nv & (Y < -86), dith(0.55 + (rr_ - 0.5) * 0.6, NUV[3:10]))


def coluna(cx, r, ytopo, tipo):
    """coluna de mármore canelada com base ática e capitel jônico (volutas) ou coríntio (acantos)"""
    ent = 1 + 0.04 * np.sin(np.clip((Y - ytopo) / (-76 - ytopo), 0, 1) * np.pi)       # êntase
    rr = r * ent
    u = (X - cx) / rr
    fus = (np.abs(u) < 1) & (Y > ytopo) & (Y < -86)
    can = np.cos(np.arcsin(np.clip(u, -0.999, 0.999)) * 0 + u * np.pi * 6.5)             # caneluras
    vf = 0.58 - u * 0.36 - u * u * 0.16 + can * 0.07 + (grao - 0.5) * 0.08
    pinta(im, fus, dith(vf, MARM))
    pinta(im, fus & veio & (u < 0.6), OURO[2]); pinta(im, fus & veio & (u < -0.4), OURO[3])
    pinta(im, fus & (u < -0.88), MARM[11])                                          # aro do sol
    # base: plinto e toros
    for (ya, yb, d) in [(-86, -83, 2), (-83, -81, 1), (-81, -76, 4)]:
        bm = (np.abs(X - cx) < r + d) & (Y > ya) & (Y <= yb)
        uu = (X - cx) / (r + d)
        pinta(im, bm, dith(0.64 - uu * 0.34 + (Y < ya + 1) * 0.12 + (grao - 0.5) * 0.06, MARM))
    if tipo == "jonico":
        ab = (np.abs(X - cx) < r + 6) & (Y > ytopo - 13) & (Y <= ytopo - 10)             # ábaco
        pinta(im, ab, dith(0.72 - (X - cx) / (r + 6) * 0.3, MARM))
        eq = (np.abs(X - cx) < r + 9) & (Y > ytopo - 10) & (Y <= ytopo - 4)              # equino com óvalos
        pinta(im, eq, dith(0.66 - (X - cx) / (r + 9) * 0.3, MARM))
        pinta(im, eq & (np.abs(Y - (ytopo - 6.5)) < 1.6) & (((X + 400) % 4) < 2.2), MARM[4])
        pinta(im, eq & (np.abs(Y - (ytopo - 6.5)) < 0.7) & (((X + 400) % 4) < 1.2), OURO[4])
        for s in (-1, 1):                                                             # volutas em espiral
            vx, vy = cx + s * (r + 6), ytopo - 3
            dv = np.hypot(X - vx, Y - vy); av = np.arctan2(Y - vy, (X - vx) * s)
            esp = (dv < 6.5) & (np.abs(((dv - av * 6.5 / (2 * np.pi) * 0.9) % 2.6)) < 1.0)
            disco = dv < 6.5
            pinta(im, disco, dith(0.6 - (X - vx) / 7 * 0.3 * s * 0 - (X - cx) / (r + 12) * 0.3 + 0.05, MARM))
            pinta(im, disco & esp, MARM[3]); pinta(im, np.hypot(X - vx, Y - vy) < 1.4, OURO[4])
            pinta(im, disco & borda(disco, 0, -1), MARM[10])
        topo_ = ytopo - 13
    else:
        # coríntio: sino coberto de duas fileiras de folhas de acanto, volutinhas nos cantos, ábaco côncavo
        hc = 22; yc0 = ytopo
        for fila in range(3):
            yf = yc0 - fila * 7; larg = r + 1 + fila * 2.2
            for k in range(-3, 4):
                fx_ = cx + k * (larg * 2 / 6.5) + (fila % 2) * 2
                fol = (np.abs(X - fx_) < 3.2 * np.clip((Y - (yf - 9)) / 9, 0, 1) ** 0.5) & (Y > yf - 9) & (Y <= yf)
                fol &= np.abs(X - cx) < larg + 1
                vv = 0.62 - (X - cx) / (larg + 2) * 0.32 - (Y - (yf - 9)) / 9 * 0.18 + (fila == 2) * 0.05
                pinta(im, fol, dith(vv, MARM))
                pinta(im, fol & (np.abs(X - fx_) < 0.5), MARM[4])
                pinta(im, fol & (Y < yf - 7.5), OURO[4] if fila == 2 else MARM[10])
        for s in (-1, 1):
            vx, vy = cx + s * (r + 7), yc0 - hc + 3
            pinta(im, np.hypot(X - vx, Y - vy) < 3.2, MARM[8]); pinta(im, np.abs(np.hypot(X - vx, Y - vy) - 1.8) < 0.6, MARM[4])
        ab = (np.abs(X - cx) < r + 10 - 2 * np.exp(-((X - cx) / 4) ** 2)) & (Y > yc0 - hc - 3) & (Y <= yc0 - hc + 1)
        pinta(im, ab, dith(0.74 - (X - cx) / (r + 10) * 0.3, MARM)); pinta(im, ab & (Y > yc0 - hc), MARM[5])
        pinta(im, (np.abs(X - cx) < 2) & (Y > yc0 - hc - 2) & (Y <= yc0 - hc + 1), OURO[5])
        topo_ = yc0 - hc - 3
    return topo_


def entablamento(xa, xb, ytopo, quebrado_em=None):
    """bloco de arquitrave + friso de meandro dourado + cornija, com a ponta quebrada"""
    corte = ytopo - 22 + (fbm(Y / 3, Y * 0, 1809, 2) - 0.5) * 10
    m = (X > xa) & (X < xb) & (Y > ytopo - 22) & (Y <= ytopo)
    if quebrado_em is not None:
        s, xq = quebrado_em
        m &= ~((X - xq) * s > (fbm(Y / 2.5, X * 0, 1811, 2) - 0.5) * 12 + (Y - ytopo + 22) * 0.25)
    arq = m & (Y > ytopo - 8)
    pinta(im, arq, dith(0.62 + (Y < ytopo - 5) * 0.08 - (Y > ytopo - 2) * 0.12 + (grao - 0.5) * 0.08, MARM))
    pinta(im, arq & (np.abs(Y - (ytopo - 4.5)) < 0.5), MARM[4])
    fri = m & (Y > ytopo - 16) & (Y <= ytopo - 8)
    pinta(im, fri, dith(0.36 + (grao - 0.5) * 0.08, PURP[1:6]))
    # meandro (grega) em ouro sobre fundo púrpura
    mx = ((X + 600) % 8); my = Y - (ytopo - 16)
    gre = ((my < 1.2) | (my > 6.8)) | ((mx < 1.2) & (my < 6)) | ((np.abs(mx - 4.5) < 0.7) & (my > 2.5)) | \
          ((np.abs(my - 2.8) < 0.7) & (mx > 2) & (mx < 5.2)) | ((np.abs(my - 4.6) < 0.7) & (mx < 3.4))
    pinta(im, fri & gre, OURO[4]); pinta(im, fri & gre & (my < 1.2), OURO[5])
    cn = m & (Y <= ytopo - 16)
    pinta(im, cn, dith(0.76 + (Y < ytopo - 20) * 0.12 - (Y > ytopo - 18) * 0.2 + (grao - 0.5) * 0.06, MARM))
    pinta(im, cn & (Y > ytopo - 19) & (Y < ytopo - 17) & (((X + 400) % 4) < 1.5), MARM[3])     # dentículos
    pinta(im, borda(m, 0, -1), MARM[11])


for s in (-1, 1):
    tc = coluna(s * 226, 15, -184, "jonico")
    entablamento(s * 226 - 40 if s > 0 else -300, s * 226 + 40 if s < 0 else 300, tc, quebrado_em=(-s, s * 226 - s * 34))
    tc2 = coluna(s * 362, 13, -176, "corintio")
    entablamento(s * 362 - 30 if s > 0 else -450, 450 if s > 0 else s * 362 + 30, tc2, quebrado_em=(-s, s * 362 - s * 28))
    # suporte de bronze do estandarte, preso na face de dentro da coluna jônica
    bx = s * (226 - 15)
    pinta(im, (np.abs(Y + 172) < 1) & ((X - bx) * -s > -1) & ((X - bx) * -s < 24), BRONZE[5])
    pinta(im, (np.abs(Y + 172) < 0.5) & ((X - bx) * -s > -1) & ((X - bx) * -s < 24), BRONZE[7])
    pinta(im, np.hypot(X - (bx - s * 24), Y + 172) < 1.8, OURO[5])
    pinta(im, (np.abs(X - bx + s * 1) < 1.5) & (np.abs(Y + 172) < 3), BRONZE[3])
# urnas em cima dos pilaretes da balaustrada (perto das colunas)
for px_ in (-290, 290):
    if True:
        uy = BAL_T - 2
        urn = (np.hypot((X - px_) / 5.5, (Y - (uy - 6)) / 5) < 1) | ((np.abs(X - px_) < 2.2) & (Y > uy - 2) & (Y <= uy)) | \
              ((np.abs(X - px_) < 6) & (Y > uy - 12) & (Y <= uy - 10))
        pinta(im, urn, dith(0.6 - (X - px_) / 12 + (grao - 0.5) * 0.1, BRONZE))
        pinta(im, urn & (np.abs(Y - (uy - 6)) < 0.8), OURO[4])
P.camada("terraco", im, X0, Y0, 0.5, 1.0, -60)
TERRACO_VEIOS = [(X0 + int(xx_), Y0 + int(yy_)) for yy_, xx_ in zip(*np.where(veio & (im[..., 3] > 0)))]


# ---- estandartes de linho branco e púrpura com meandro e coroa de louro em ouro (balançam ao vento)
def estandarte(q, n):
    w, h = 30, 78; x, y = malha(w, h); im = vazio(w, h); ph = q * 2 * np.pi / n
    onda = np.sin(y / 15 - ph) * (y / h) * 2.8 + np.sin(y / 6 - 2 * ph) * (y / h) * 0.8
    xc = 15 + onda; u = (x - xc) / 12
    ponta = y < h - 8 + 7 * (1 - np.abs(u))                                       # ponta em V embaixo
    m = (np.abs(u) < 1) & (y > 1) & ponta
    dobra = np.sin(u * 4.0 + y / 22 - ph)
    pinta(im, m, dith(0.62 + 0.24 * dobra - y / h * 0.15 + np.where(u < 0, 0.06, -0.06), LINHO))
    faixa = m & (np.abs(u) > 0.62) & (np.abs(u) < 0.86)
    pinta(im, faixa, dith(0.5 + 0.25 * dobra, PURP))
    # meandro dourado embaixo, numa faixa púrpura
    yf0 = 52
    fx_ = (x - onda + 40) % 6; fy_ = y - yf0
    bandm = m & (fy_ >= 0) & (fy_ < 7)
    pinta(im, bandm, dith(0.42 + 0.2 * dobra, PURP))
    gre = ((fy_ < 1) | (fy_ >= 6)) | ((fx_ < 1) & (fy_ < 5)) | ((np.abs(fx_ - 3.5) < 0.6) & (fy_ > 2)) | ((np.abs(fy_ - 2.5) < 0.6) & (fx_ > 1.5) & (fx_ < 4))
    pinta(im, bandm & gre, OURO[4])
    # coroa de louro dourada (anel de folhinhas) com um raio estilizado no meio
    lx, ly = 15 + np.sin(30 / 15 - ph) * (30 / h) * 2.8, 30
    dl = np.hypot((x - lx) / 7.5, (y - ly) / 8.5); al = np.arctan2(y - ly, x - lx)
    coroa = m & (np.abs(dl - 1) < 0.2) & (np.sin(al * 9) > -0.4) & (al < 1.2) | m & (np.abs(dl - 1) < 0.2) & (al > 1.9)
    pinta(im, coroa, dith(0.6 + 0.3 * dobra, OURO[1:])); pinta(im, coroa & (np.sin(al * 9) > 0.6), OURO[6])
    rpts = [(lx - 2, ly - 6), (lx + 3, ly - 6), (lx, ly - 1), (lx + 3, ly - 1), (lx - 2, ly + 6), (lx - 0.5, ly + 1), (lx - 3, ly + 1)]
    rm = m & poligono(x, y, rpts)
    pinta(im, rm, OURO[5]); pinta(im, rm & (x < lx), OURO[6])
    pinta(im, m & (np.abs(u) > 0.94), LINHO[1])
    pinta(im, (y <= 3) & (np.abs(x - 15) < 14), BRONZE[5]); pinta(im, (y <= 1) & (np.abs(x - 15) < 14), BRONZE[7])   # vara
    for k in range(-3, 4):                                                      # franja dourada na ponta
        fxk = 15 + onda[h - 2, 15] + k * 3.4
        yk = h - 8 + 7 * (1 - abs(k * 3.4 / 12))
        fr = (np.abs(x - fxk) < 0.6) & (y > yk - 1) & (y < yk + 3)
        pinta(im, fr, OURO[3 + (k % 2)])
    return im


N_E = 8
P.anim("estandarte", [estandarte(q, N_E) for q in range(N_E)], 7, [(-200 - 15, -173, 0), (200 - 15, -173, 4)], 0.5, 1.0, -58)


# ---- braseiros de bronze grandes (trípode) com fogo dourado
def braseiro(q, n):
    w, h = 44, 84; x, y = malha(w, h); im = vazio(w, h); c_ = np.abs(x - 22); g = fbm(x / 3, y / 3, 1901, 2)
    # trípode: duas pernas de lado e uma no meio, com pés de garra
    for (dx, k) in ((-1, 0), (1, 0), (0, 1)):
        lx = 22 + dx * (5 + (y - 46) * 0.32)
        perna = (np.abs(x - lx) < 1.4 - 0.4 * k) & (y > 46) & (y < h - 2)
        pinta(im, perna, BRONZE[4 if dx <= 0 else 2] if k == 0 else BRONZE[3])
        pinta(im, perna & (x < lx), BRONZE[6] if dx <= 0 else BRONZE[3])
        if k == 0:
            pe = np.hypot(x - (lx + dx * 1.5), (y - (h - 3)) * 1.4) < 2.6
            pinta(im, pe, BRONZE[3]); pinta(im, pe & (x < lx), BRONZE[5])
    anel = (np.abs(y - 62) < 1) & (c_ < 9)
    pinta(im, anel, BRONZE[5])
    # cuba funda com faixa de meandro e alças
    cuba = (y > 32) & (y < 47) & (c_ < 16 - (np.clip(y - 32, 0, 15) / 15) ** 1.6 * 10)
    vc = 0.62 - (x - 22) / 34 + (g - 0.5) * 0.12
    pinta(im, cuba, dith(vc, BRONZE))
    band = cuba & (y > 36) & (y < 41)
    pinta(im, band, dith(vc - 0.25, BRONZE))
    gx = (x + 40) % 5
    pinta(im, band & (((y > 39.6) | (y < 37)) | ((gx < 1) & (y < 39.5)) | ((np.abs(gx - 2.8) < 0.6) & (y > 37.6))), OURO[4])
    pinta(im, cuba & (y < 34), BRONZE[7]); pinta(im, cuba & (y > 45.5), BRONZE[1])
    for s in (-1, 1):
        al = np.abs(np.hypot(x - 22 - s * 17, y - 36) - 3) < 0.9
        pinta(im, al & (y < 38), BRONZE[5])
    ph = q * 2 * np.pi / n
    mf, v = fogo(w, h, 33, 15, q, n, sd=2, alt0=30)
    pinta(im, mf, dith(v, FOGO[1:]))
    rs2 = np.random.RandomState(q * 7 + 3)
    for _ in range(5):
        fx_, fy_ = rs2.randint(8, 36), rs2.randint(0, 10)
        im[fy_, fx_] = [*FOGO[rs2.randint(5, 8)], 255]
    return im


N_B = 8
BRAS_X = 162
P.anim("braseiro", [braseiro(q, N_B) for q in range(N_B)], 11, [(-BRAS_X - 22, -76 - 84 + 2, 0), (BRAS_X - 22, -76 - 84 + 2, 4)], 0.5, 1.0, -56)
W2, H2 = 140, 120; x2, y2 = malha(W2, H2)
g = np.exp(-np.hypot(x2 - 70, (y2 - 62) * 1.15) / 30) * 1.15
im2 = vazio(W2, H2); pinta(im2, g > bayer(H2, W2) * 0.9 + 0.08, dith(g, CLARAO))
P.pulso("clarao_braseiro", im2, [(-BRAS_X - 70, -76 - 50 - 62), (BRAS_X - 70, -76 - 50 - 62)], 0.5, 1.0, -59, 0.45, 0.95, 1.3)

# ================================================================ 6. chão: terraço de mármore com veios de ouro e o medalhão de mosaico
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n = fbm(X / 90, Z / 90, 2001); n2 = fbm(X / 14, Z / 20, 2003, 3); n3 = fbm(X / 40, Z / 50, 2005, 3)
LZ_ = 96.0; fz = np.floor(Z / LZ_); LX_ = 128.0
fx = np.floor(X / LX_ + (fz % 2) * 0.5)
tom = rs.rand(8192)[((fx * 53 + fz * 197).astype(int)) % 8192]
ju = linha(Z / LZ_ - np.round(Z / LZ_), 0.55) | linha(X / LX_ + (fz % 2) * 0.5 - np.round(X / LX_ + (fz % 2) * 0.5), 0.55)
PISO_S = MARM                                                                         # mármore na sombra (lilás)
PISO_L = hexs("4c3c46 5e4a50 72585a 886a64 9c7c6e b08e7a c2a088 d2b296 e0c4a6 ecd6ba f6e6cc")   # no sol (pêssego)
v = 0.50 + (tom - 0.5) * 0.10 + (n - 0.5) * 0.16 + (n2 - 0.5) * 0.08
v = v + np.clip(0.4 - X / 1500, 0, 1) * 0.06                                        # o sol vem da esquerda
sombra = np.clip((Z - 520) / 140, 0, 1)                                             # sombra da balaustrada no fundo
# sombras compridas das colunas atravessando o terraço (o sol baixo vem do fundo à esquerda)
for cxs, lg in ((-226, 24), (226, 24), (-362, 21), (362, 21)):
    xc_ = cxs + (700 - Z) * 0.62
    sombra = np.maximum(sombra, np.clip((lg - np.abs(X - xc_)) / 6, 0, 1) * np.clip(Z / 260 + 0.35, 0, 1))
for bxs in (-BRAS_X, BRAS_X):                                                       # sombras curtas dos braseiros
    xc_ = bxs + (700 - Z) * 0.62
    sombra = np.maximum(sombra, np.clip((8 - np.abs(X - xc_)) / 4, 0, 1) * np.clip((Z - 520) / 140, 0, 1))
for bxs in (-BRAS_X, BRAS_X):                                                       # luz dos braseiros
    v = v + 0.10 * np.exp(-np.hypot((X - bxs) * 0.9, (Z - 690) * 0.5) / 200)
for cxs in (-226, 226, -362, 362):                                                  # reflexo das colunas no mármore polido
    v = v + 0.09 * np.exp(-np.abs(X - cxs) / 12) * np.clip((Z - 420) / 260, 0, 1)
na_sombra = sombra > bayer(116, 1520) * 0.6 + 0.2


def piso(v_):
    return np.where(na_sombra[..., None], dith(v_ - 0.12, PISO_S), dith(v_, PISO_L))


base = piso(v)
# veios de ouro serpenteando
vn = fbm(X / 150 + Z / 260, Z / 110, 2007, 4)
vg = linha(vn - 0.5, 0.42) & (fbm(X / 80, Z / 80, 2009, 2) > 0.56)
base[vg] = dith(0.45 + (n2 - 0.5) * 0.5 - na_sombra * 0.25, OURO[1:5])[vg]
vl = linha(fbm(X / 45 + Z / 70, Z / 30, 2011, 3) - 0.5, 0.5) & ~vg                  # veios lilases do mármore
base[vl] = piso(v - 0.1)[vl]
base[np.roll(ju, 1, 0)] = piso(v + 0.12)[np.roll(ju, 1, 0)]; base[ju] = np.where(na_sombra[..., None], PISO_S[3], PISO_L[3])[ju]
# faixa de mosaico no fundo: banda púrpura com filetes de ouro e quadradinhos dourados
fb = (Z > 470) & (Z < 512)
base[fb] = dith(0.42 + (n2 - 0.5) * 0.3 - na_sombra * 0.15, PURP[1:6])[fb]
fil = fb & (linha(Z - 473, 0.6) | linha(Z - 509, 0.6))
qd = fb & (np.abs(((X + 3000) % 36) - 18) < 5) & (np.abs(Z - 491) < 8)
base[fil | qd] = dith(0.55 + (n2 - 0.5) * 0.3 - na_sombra * 0.2, OURO[2:6])[fil | qd]
# medalhão de mosaico em volta dos lutadores
R = np.hypot(X, Z); A = np.arctan2(Z, X)
cel = rs.rand(4096)[((np.floor(X / 6) * 31 + np.floor(Z / 6) * 67).astype(int)) % 4096]    # tesselas
med = R < 184
raios16 = (np.cos(A * 16) > 0) & (R < 146) & (R > 66)
vm = 0.52 + (cel - 0.5) * 0.10 + raios16 * 0.06 - (R > 146) * 0.18 + (n - 0.5) * 0.1
base[med] = piso(vm)[med]
banda_m = (R > 148) & (R < 178)                                                      # anel do meandro: fundo púrpura
base[banda_m] = dith(0.40 + (cel - 0.5) * 0.12 - na_sombra * 0.12, PURP[1:6])[banda_m]
s_ = A * 163.0; t_ = R - 148
mx = (s_ + 4000) % 30; mz = t_ / 30 * 7
gre_r = (((mz < 1) | (mz >= 6)) | ((mx < 4) & (mz < 5)) | ((np.abs(mx - 20) < 3) & (mz > 2)) |
         ((np.abs(mz - 2.5) < 0.8) & (mx > 9) & (mx < 23)) | ((np.abs(mz - 4.2) < 0.8) & (mx < 14))) & banda_m
# raio estilizado no centro (zigue-zague deitado)
rpts = [(-118, 8), (-14, 44), (-24, 12), (118, -8), (14, -44), (24, -12)]
rmask = poligono(X, Z, rpts)
borda_r = rmask & ~(np.roll(rmask, 1, 0) & np.roll(rmask, -1, 0) & np.roll(rmask, 2, 1) & np.roll(rmask, -2, 1))
base[rmask & ~borda_r] = dith(0.5 + (cel - 0.5) * 0.3 - na_sombra * 0.2, OURO[1:5])[rmask & ~borda_r]
estrelas = np.zeros_like(rmask)
for k in range(8):                                                                    # oito pontos de ouro no campo
    a_ = k * np.pi / 4 + np.pi / 8
    estrelas |= np.hypot(X - np.cos(a_) * 112, (Z - np.sin(a_) * 112) * 0.8) < 5
# folhas de louro douradas caídas, mais perto das bordas e do fundo (longe do meio da arena)
rs3 = np.random.RandomState(31)
fo = np.zeros_like(med)
for _ in range(220):
    fx_, fz_ = rs3.uniform(-1400, 1400), rs3.uniform(-120, 680)
    if np.hypot(fx_, fz_) < 260 and rs3.rand() < 0.85: continue
    fo |= np.hypot((X - fx_) / 4.5, (Z - fz_) / 9) < 1
base[fo] = np.where((n2[..., None] > 0.5), OURO[4], np.where(n[..., None] > 0.5, FOLHA[6], OURO[3]))[fo]
sulco = gre_r | borda_r | linha(R - 66, 0.6) | linha(R - 146, 0.55) | linha(R - 181, 0.55) | estrelas
qs = []
for cor in hexs("7a5224 c08a2c f6cc54 fff6c8"):
    b = base.copy(); b[sulco] = cor; qs.append(b)
P.chao(qs)

# luz dourada dos braseiros espalhada no chão do fundo (pulso aditivo achatado)
W2, H2 = 900, 40; x2, y2 = malha(W2, H2)
g = np.maximum(np.exp(-((x2 - 450 + BRAS_X) / 100) ** 2), np.exp(-((x2 - 450 - BRAS_X) / 100) ** 2)) * np.clip(1 - y2 / H2, 0, 1) ** 1.3
im2 = vazio(W2, H2); pinta(im2, g > bayer(H2, W2) * 0.9 + 0.05, dith(g, CLARAO[:3]))
P.pulso("luz_chao", im2, [(-450, -76)], 0.5, 1.0, -39, 0.3, 0.8, 1.3)

# ---- vagalumes = brasas douradas subindo dos braseiros; brilhos = cintilar do ouro no mármore
P.tex("vagalume.png", np.concatenate([np.dstack([np.full((3, 3, 3), c, np.uint8), a]) for c, a in [
    (FOGO[6], np.array([[0, 255, 0], [255, 255, 255], [0, 255, 0]], np.uint8)),
    (FOGO[5], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (FOGO[4], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (FOGO[3], np.zeros((3, 3), np.uint8))]], 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)):
            br[yy_, q * 7 + xx_] = [*OURO[6 if abs(d) < raio_ else 4], 255]
    br[3, q * 7 + 3] = [255, 255, 240, 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-BRAS_X - 26, -170, 52, 46], "qtd": 4, "f": 0.5, "fy": 1.0, "z": -55},
                    {"area": [BRAS_X - 26, -170, 52, 46], "qtd": 4, "f": 0.5, "fy": 1.0, "z": -55}]
rs = np.random.RandomState(77)
pts_b = [(-226 - 6, -150), (226 - 8, -120), (-362 - 5, -130), (362 - 6, -110), (-BRAS_X - 10, -114), (BRAS_X + 8, -116),
         (-200, -100), (200, -100), (-60, -100), (64, -100), (-300, -101), (300, -101)]
if TERRACO_VEIOS:
    for k in rs.choice(len(TERRACO_VEIOS), 8, replace=False):
        pts_b.append(TERRACO_VEIOS[k])
P.l["brilhos"] = [[int(a) - 3, int(b) - 3] for (a, b) in pts_b]
P.fim()

"""(20/12) Palco "O PLANALTO DAS CASCATAS" da Ruína Arcana: o topo de pedra de uma montanha num dia nublado, na
boca de uma fenda funda. Paredões de granito quase verticais dos dois lados, em três camadas que vão se fechando pro meio
(os de trás mais apagados pela névoa), com cachoeiras finas; no vão, lá no fundo, o pico nevado, o fio verde do vale com
o rio e a névoa subindo. Na frente, a beirada do cume, a árvore torta saindo dos pedregulhos à esquerda e o arco de
pedra natural com cipós à direita. No chão, lajes de pedra com líquen, capim ralo, restos de neve e o anel entalhado na
rocha com sulcos que acendem dourado. Tudo desenhado em código (original), no mesmo formato dos outros palcos (ver
scripts/cenario_pixel.gd e gerar_cidadela.py).
uso: python gerar_planalto.py <pasta assets/cenarios>"""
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


# ---------------------------------------------------------------- paletas (fim de tarde dourado)
CEU = hexs("5e7084 687a8e 728498 7e8ea2 8a9aac 96a6b6 a2b0be aebac6 bac4ce c6ced6 d0d6dc dadee2 e4e6e8 eeeeee f8f8f6")
NUVEM = hexs("6e7884 7e8894 8e98a2 a0a8b0 b2b8be c4c8cc d4d6d8 e2e4e4 eeeeee fafaf8")
SERRA = hexs("22262c 2a2f36 343a41 3f454c 4b5158 585e64 666b70 75797d 86898b 989a9b acadac")
NEVE = hexs("8e98a4 a6aeb8 bec4cc d6dade eceef0 fafbfc")
VERDE = hexs("14241a 1a2e1e 223a22 2c4826 365628 42642a 50722c 60802e 728e34 869c3c 9aaa48 aeb858 c2c66e")
ROCHA = hexs("1c1f24 262a30 30353c 3b4148 474d54 545a60 62676c 72767a 85888a 9a9c9c b0b1b0")
MUSGO = hexs("223a1e 2e4c22 3c6026 4c7428 5e8a2c 74a032 8eb43e aac650")
TERRA = hexs("2a1c18 3c281e 523626 6a4630 82583a 9a6e48 b4865a")
AGUA = hexs("4a5e8a 5e74a0 7a8eb4 9aaac8 bec6da e2e2ea fff8f0")
LA = hexs("4e4448 6e6266 948682 b8aa9e d8ccbc f2ecdf")
OURO = hexs("6a3e16 9a6222 cc8c34 eeb450 fad47a fff0b8")
FLOR = hexs("e2506a f0a03a f2dc62 b47ee0 fafafa")
QUENTE = hexs("c8ccc4 e6e8e0")
LUZ = [236, 240, 244]
SOLX = 150                                                                      # o sol está baixo, à direita

P = Palco("planalto", "O PLANALTO DAS CASCATAS", 16, [150, 160, 172], LUZ)


def nuvens_fofas(w, h, sd, dens, escala=1.0):
    """cúmulos acesos pela direita (sol baixo), sombra lilás embaixo à esquerda"""
    x, y = malha(w, h); im = vazio(w, h)
    n = fbm(x / (34 * escala), y / (16 * escala), sd, 5, int(w // (34 * escala)))
    forma = n + (fbm(x / (9 * escala), y / (7 * escala), sd + 1, 3) - 0.5) * 0.25 - np.abs(y - h * 0.55) / h * 0.9
    m = forma > 1 - dens
    gx = np.gradient(forma, axis=1)
    fs = fbm(x / (40 * escala), y / (20 * escala), sd + 7, 2, int(w // (40 * escala)))
    luz_ = np.clip((1 - y / h) * 0.7 + (fs - 0.5) * 0.6 + gx * 20, 0, 1)
    pinta(im, m, dith(0.2 + luz_ * 0.7, NUVEM, 0.35))
    return im


def rocha(x, y, sd, esc=1.0, alonga=1.0):
    """pedra em facetas grandes; luz baixa vinda da direita (fim de tarde)"""
    cel = 15 * esc
    gx_, gy_ = x / cel, y / (cel * alonga)
    ix, iy = np.floor(gx_).astype(int), np.floor(gy_).astype(int)
    rs = np.random.RandomState(sd); TAM = 97
    jx, jy = rs.rand(TAM, TAM), rs.rand(TAM, TAM); ang, inc_ = rs.rand(TAM, TAM) * 2 * np.pi, rs.rand(TAM, TAM)
    d1 = np.full(x.shape, 9.0); d2 = np.full(x.shape, 9.0); ga = np.zeros(x.shape); gi = np.zeros(x.shape)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            cx_, cy_ = (ix + ox) % TAM, (iy + oy) % TAM
            d = np.hypot(gx_ - (ix + ox + jx[cy_, cx_]), gy_ - (iy + oy + jy[cy_, cx_]))
            novo = d < d1
            d2 = np.where(novo, d1, np.minimum(d2, d)); ga = np.where(novo, ang[cy_, cx_], ga); gi = np.where(novo, inc_[cy_, cx_], gi)
            d1 = np.where(novo, d, d1)
    luz = np.cos(ga - np.radians(340)) * (0.08 + gi * 0.17)                          # luz vindo da direita, um pouco de cima
    v = 0.48 + luz + (fbm(x / 3, y / 3, sd + 2, 2) - 0.5) * 0.12 + (fbm(x / 40, y / 40, sd + 4, 3) - 0.5) * 0.3
    fenda = ((d2 - d1) < 0.05) & (fbm(x / 10, y / 10, sd + 3, 2) > 0.38)
    cima = (np.sin(ga) < -0.45) & (gi > 0.35)
    acesa = luz > 0.18                                                              # faces que pegam o sol de frente
    return v, fenda, cima, acesa


def arvore(im, x, y, cx, base, alt, r, sd, incl=0.0):
    """árvore de copa em cachos; luz pela direita"""
    tr = (np.abs(x - cx - (base - y) * incl) < 1.5 + np.clip((y - (base - alt)) / alt, 0, 1) * 2) & (y > base - alt) & (y < base)
    pinta(im, tr, dith(0.35 + (x - cx - (base - y) * incl) * 0.1, TERRA))
    rs = np.random.RandomState(sd); copa = np.zeros(x.shape, bool); v = np.zeros(x.shape)
    cxt = cx + alt * incl
    for i in range(9):
        bx = cxt + rs.uniform(-r, r) * 0.9; by = base - alt - rs.uniform(-r * 0.3, r * 0.6); br = r * rs.uniform(0.45, 0.7)
        d = np.hypot(x - bx, (y - by) * 1.1) / br
        m = d < 1 + (fbm(x / 2.2, y / 2.2, sd + i, 2) - 0.5) * 0.5
        vi = 0.45 + (x - bx) / br * 0.25 - (y - by) / br * 0.2 + (fbm(x / 2, y / 2, sd + 20, 2) - 0.5) * 0.35
        v = np.where(m, vi, v); copa |= m
    pinta(im, copa, dith(v, VERDE[1:], 0.55))
    pinta(im, copa & borda(copa, 0, 1), VERDE[0])
    pinta(im, copa & borda(copa, 1, 0) & (v > 0.5), QUENTE[0])
    return copa | tr


# ================================================================ 1. céu de fim de tarde
W, H = 520, 400; X0c, Y0c = -260, -340; x, y = malha(W, H)
sx, sy = SOLX - X0c, 214
ds = np.hypot(x - sx, (y - sy) * 1.2)
v = 0.35 + (y / H) ** 1.2 * 0.55 + 0.12 * np.exp(-ds / 120)
im = np.dstack([dith(v, CEU, 0.55), np.full((H, W), 255, np.uint8)])
for (sd, y0, y1, dens, esc) in [(501, 10, 130, 0.62, 2.4), (505, 100, 220, 0.5, 1.8)]:
    nv = nuvens_fofas(W, y1 - y0, sd, dens, esc)
    sub = im[y0:y1]; m = (nv[..., 3] > 0); sub[m] = nv[m]
P.camada("ceu", im, X0c, Y0c, 0.03, 0.25, -100)

# ================================================================ 2. cadeias de montanha em camadas (do mais longe pro mais perto)
FLORESTA = hexs("1e2c26 263a2a 30482e 3c5832 4a6836")


def serra(nome, W, H, X0, Y0, f, fy, z, sd, picos, vale, neve_h, nevoa, ext, floresta=0.0, ruga=10, fenda=0, alt_f=0):
    """uma cadeia de montanhas: picos somados, encostas subindo nas laterais (o vale), sol pela direita,
    neve no alto, mata no pé e névoa misturando com o céu conforme a distância. Com fenda: dois paredões de granito
    quase verticais, um de cada lado de um vão de largura 2*fenda no meio"""
    x, y = malha(W, H); im = vazio(W, H)
    X = x + X0; X_ = np.arange(W) + 0.5 + X0
    pk = np.zeros(W)
    for cx_, alt, larg in picos:
        pk = np.maximum(pk, alt * np.clip(1 - np.abs(X_ - cx_) / larg, 0, 1) ** 1.15)
    pk = pk + vale * (np.abs(X_) / 300) ** 1.6
    if fenda:
        borda_f = fenda + (fbm(X_ / 7, X_ * 0, sd + 9, 3) - 0.5) * 8
        dd = np.abs(X_) - borda_f
        pk = np.maximum(pk, alt_f * np.clip(dd / 5, 0, 1) ** 0.5 * (0.78 + 0.22 * np.clip(dd / 200, 0, 1)))
    pk = pk + ruga * (1 - np.abs(2 * fbm(X_ / 9, X_ * 0, sd, 3) - 1)) + 4 * fbm(X_ / 3, X_ * 0, sd + 1, 2) - ruga * 0.6
    alt_px = H - pk
    dentro = y > alt_px[None, :]
    if fenda:
        vr_, fd_, ci_, ac_ = rocha(x, y, sd + 11, 1.2, 2.8)
        ddx = (np.abs(X) - (fenda + (fbm(X / 7, X * 0, sd + 9, 3) - 0.5) * 8))
        face_in = (ddx < 26) & (ddx > 0)                                             # a face de dentro do paredão
        lado = np.where(X < 0, 0.16, -0.2)                                           # esquerda pega o sol (vem da direita), direita na sombra
        v = vr_ - 0.08 + np.where(face_in, lado, 0) - np.clip((y - alt_px[None, :]) / 300, 0, 0.15)
        pinta(im, dentro, dith(v, SERRA, 0.5))
        pinta(im, dentro & fd_, SERRA[1])
        pinta(im, dentro & face_in & (np.abs(ddx - 1) < 1.2), SERRA[8] if True else None)
        if neve_h:
            cap = dentro & (y < alt_px[None, :] + neve_h * (0.5 + fbm(x / 8, y * 0, sd + 4, 2))) & ci_
            pinta(im, cap | (dentro & (y < alt_px[None, :] + 2)), dith(0.6 + (vr_ - 0.5) * 0.6, NEVE, 0.5))
    else:
        ares = fbm(x / 12 + y / 24, y / 9, sd + 2, 4)
        inc = np.gradient(pk)[None, :] * np.ones((H, 1))
        face = np.gradient(ares, axis=1) * 40 - inc * 0.6
        prof = np.clip((y - alt_px[None, :]) / 90, 0, 1)
        pinta(im, dentro, dith(0.36 + np.clip(face, -1, 1) * 0.34 + (ares - 0.5) * 0.2 - prof * 0.15, SERRA, 0.5))
        nl = alt_px[None, :] + neve_h + 10 * fbm(x / 18, y * 0, sd + 3, 3) + np.where(face > 0, 5, -5)
        neve = dentro & (y < nl) & ((fbm(x / 6, y / 4, sd + 4, 3) > 0.5 - face * 0.3) | (y < alt_px[None, :] + 3)) & (neve_h > 0)
        pinta(im, neve, dith(0.35 + np.clip(face, -1, 1) * 0.55 + (ares - 0.5) * 0.25, NEVE, 0.5))
        pinta(im, borda(dentro, 0, -1) & (face > -0.1), NEVE[5] if neve_h >= 20 else SERRA[8])
    if floresta:
        fl = H - floresta - 14 * fbm(x / 30, y * 0, sd + 5, 3)
        mt = dentro & (y > fl) & (fbm(x / 3, y / 3, sd + 6, 2) > 0.32 - (y - fl) / 20)
        pinta(im, mt, dith(0.45 + (fbm(x / 3, y / 3, sd + 7, 2) - 0.5) * 0.6, FLORESTA, 0.5))
    alvo = CEU[11].astype(float); op = im[..., 3] > 0
    nv = nevoa + np.clip((y - (H - 40)) / 40, 0, 1)[op] * 0.3                      # mais névoa no pé
    im[op, :3] = (im[op, :3] * (1 - nv[..., None]) + alvo * nv[..., None]).astype(np.uint8)
    P.camada(nome, im, X0, Y0, f, fy, z, ext=ext)
    return alt_px


serra("serra_4", 600, 180, -300, -250, 0.04, 0.26, -98, 511, [(-80, 120, 90), (10, 150, 90), (100, 124, 90)],
      40, 26, 0.5, 80, ruga=8)
serra("serra_3", 640, 190, -320, -262, 0.07, 0.3, -96, 521, [(-220, 130, 80), (220, 136, 80)],
      20, 10, 0.4, 80, ruga=8, fenda=46, alt_f=120)
# névoa entre as camadas
w, h = 306, 26; x, y = malha(w, h); im = vazio(w, h)
nn = fbm(x / 34, y / 6, 541, 4, w // 34); forma = nn - np.abs(y - h / 2) / h * 0.9
m = (forma > 0.46) & ((forma - 0.46) * 5 > bayer(h, w) * 0.9)
pinta(im, m, dith(0.6 + (forma - 0.5) * 0.8, NUVEM, 0.5))
P.camada("nevoa_alta", im, 0, -158, 0.08, 0.32, -95, 1.2)
# ---- o fundo do vale lá embaixo: campos, o rio e a estrada (visto de cima)
W, H = 520, 30; X0v, Y0v = -260, -122; x, y = malha(W, H); im = vazio(W, H)
X = x + X0v
rio_x = 0 + np.sin(y / 9) * 10 + (y - 30) * 0.8
rio_x = np.sin(y / 7) * 4
fundo_v = (np.abs(X - rio_x) < 6 + y * 1.1 + (fbm(x / 20, y / 6, 581, 2) - 0.5) * 6)
campo = fbm(x / 14, y / 5, 583, 3)
talhao = (np.floor(x / 22 + fbm(x / 40, y / 10, 585, 2) * 3) + np.floor(y / 7)) % 3
pinta(im, fundo_v, dith(0.45 + (campo - 0.5) * 0.35 + talhao * 0.08 + y / 260, VERDE[3:], 0.5))
rio = fundo_v & (np.abs(X - rio_x) < 0.8 + y / 40)
pinta(im, rio, dith(0.55 + (fbm(x / 3, y, 587, 2) - 0.5) * 0.4, AGUA[2:6], 0.5))
estr = fundo_v & (np.abs(X - (rio_x + 5 + y * 0.6)) < 0.5)
pinta(im, estr, NEVE[2])
for i in range(30):                                                               # casinhas e árvores espalhadas
    hx, hy = np.random.RandomState(589 + i).uniform(40, W - 40), np.random.RandomState(591 + i).uniform(10, H - 4)
    pinta(im, (np.abs(x - hx) < 1) & (np.abs(y - hy) < 0.8) & fundo_v, NEVE[4] if i % 3 == 0 else VERDE[1])
alvo = CEU[10].astype(float); op = im[..., 3] > 0; nvv = np.clip(0.6 - y / H * 0.3, 0.3, 0.6)[op][..., None]
im[op, :3] = (im[op, :3] * (1 - nvv) + alvo * nvv).astype(np.uint8)
P.camada("vale_fundo", im, X0v, Y0v, 0.1, 0.36, -94)
serra("serra_2", 700, 210, -350, -270, 0.13, 0.42, -93, 531, [(-300, 200, 120), (300, 206, 120)],
      30, 8, 0.24, 80, ruga=10, fenda=98, alt_f=160)
# ---- encostas de mata mais perto, subindo dos dois lados, com cachoeiras finas
alt1 = serra("serra_1", 720, 200, -360, -250, 0.18, 0.48, -91, 551, [(-330, 190, 120), (330, 196, 120)],
             30, 6, 0.08, 70, floresta=20, ruga=10, fenda=164, alt_f=180)
CASC = [-200, 206]
Q = []; w, h = 8, 90; x2, y2 = malha(w, h)
for q in range(6):
    imq = vazio(w, h); fio = np.abs(x2 - 4 - np.sin(y2 / 12) * 0.6) < 0.9 + y2 / 80
    pinta(imq, fio & (((y2 + q * 3) % 8) < 5), AGUA[5]); pinta(imq, fio & (((y2 + q * 3) % 8) >= 5), AGUA[4])
    pinta(imq, fio & (y2 > 76), AGUA[6])
    Q.append(imq)
P.anim("cascatas", Q, 10, [(cx_ - 4, -216 + int(alt1[int(cx_ + 360)]) + 10, k % 6) for k, cx_ in enumerate(CASC)], 0.18, 0.48, -90)

# ---- mar de nuvens lá embaixo, engolindo o pé das montanhas (duas faixas rolando)
for (nome, yy, h, vel, f, fy, z, sd, dens) in [("veu_vale", -128, 26, 2.0, 0.12, 0.38, -92, 551, 0.42)]:
    im = nuvens_fofas(512, h, sd, dens, 1.1)
    P.camada(nome, im, 0, yy, f, fy, z, vel)

# ================================================================ 4. beirada do cume: o fim da pedra antes do abismo
W, H = 800, 60; X0r, Y0r = -400, -110; x, y = malha(W, H); im = vazio(W, H)
X = x + X0r
bord = 16 + (fbm(x / 20, y * 0, 561, 3) - 0.5) * 12 + 8 * np.exp(-((X + 300) / 80) ** 2) + 10 * np.exp(-((X - 320) / 70) ** 2)
dm = y > bord
vr, fd, ci, ac = rocha(x, y, 563, 1.0, 0.7)
pinta(im, dm, dith(vr - 0.04, ROCHA[1:], 0.55)); pinta(im, dm & fd, ROCHA[0]); pinta(im, dm & ac & ~fd, ROCHA[9])
cap = dm & (y < bord + 4 + fbm(x / 3, y * 0, 565, 2) * 5) & (fbm(x / 4, y / 3, 567, 2) > 0.4)
pinta(im, cap, dith(0.6 + (fbm(x / 2, y / 2, 569, 2) - 0.5) * 0.5, VERDE[4:], 0.5))
pinta(im, dm & borda(dm, 0, -1) & ~cap, QUENTE[0])
neve_b = dm & (fbm(x / 10, y / 4, 571, 3) > 0.68) & ci
pinta(im, neve_b, dith(0.6 + (fbm(x / 3, y / 3, 573, 2) - 0.5) * 0.4, NEVE, 0.5))
P.camada("beirada", im, X0r, Y0r, 0.4, 0.8, -82, ext=60)

# ================================================================ 5. frente: árvore torta à esquerda, arco de pedra à direita
W, H = 900, 240; X0, Y0 = -450, -316
x, y = malha(W, H); X = x + X0; Y = y + Y0; im = vazio(W, H)


def arbusto(cx_, by, larg, alt, sd, dens=1.0):
    rs_ = np.random.RandomState(sd); m_ = np.zeros(X.shape, bool); v_ = np.zeros(X.shape)
    for i in range(int(larg * alt / 40 * dens) + 4):
        bx = cx_ + rs_.uniform(-larg / 2, larg / 2); by_ = by - rs_.uniform(0, alt) * (1 - abs(bx - cx_) / larg)
        br = rs_.uniform(3, 6.5)
        d = np.hypot(X - bx, (Y - by_) * 1.15) / br
        mm = d < 1 + (fbm(x / 1.8, y / 1.8, sd + i, 2) - 0.5) * 0.6
        vi = 0.45 + (X - bx) / br * 0.22 - (Y - by_) / br * 0.25
        v_ = np.where(mm, vi + (fbm(x / 1.5, y / 1.5, sd + 40, 2) - 0.5) * 0.3, v_); m_ |= mm
    m_ &= Y < by + 1
    pinta(im, m_, dith(v_, VERDE[1:], 0.5)); pinta(im, m_ & borda(m_, 0, 1), VERDE[0])
    pinta(im, m_ & borda(m_, 1, 0) & (v_ > 0.55), QUENTE[0])
    return m_


# ---- pedregulhos com musgo à esquerda, onde a árvore torta nasce
pedras_e = np.zeros((H, W), bool)
for (px_, py_, rx, ry, sd) in [(-420, -100, 60, 40, 701), (-340, -86, 44, 24, 703), (-270, -80, 26, 12, 705), (-440, -170, 30, 50, 707)]:
    pedras_e |= (np.hypot((X - px_) / rx, (Y - py_) / ry) < 1 + (fbm(x / 6, y / 6, sd, 3) - 0.5) * 0.35) & (Y < -72)
vr, fd, ci, ac = rocha(x, y, 709, 1.6, 1.0)
pinta(im, pedras_e, dith(vr, ROCHA[1:], 0.55)); pinta(im, pedras_e & fd, ROCHA[0]); pinta(im, pedras_e & ac & ~fd, ROCHA[9])
pinta(im, pedras_e & ci & (fbm(x / 4, y / 3, 711, 3) > 0.5), dith(fbm(x / 3, y / 3, 713, 2) + 0.15, MUSGO, 0.5))
pinta(im, pedras_e & borda(pedras_e, 1, 0), QUENTE[0])
# ---- a árvore torta: tronco que sai das pedras e se inclina sobre a arena, copa no canto de cima
t_ = np.clip((-110 - Y) / 140, 0, 1)                                                # 0 no pé, 1 lá em cima
eixo = -390 + t_ * 130 + np.sin(t_ * 4) * 12
lg = 13 - t_ * 6
tronco = (np.abs(X - eixo) < lg) & (Y < -110) & (Y > -260)
for (gy0, d, comp) in [(-232, 1, 70), (-246, -1, 50), (-206, 1, 46)]:               # galhos
    ex0 = -390 + np.clip((-110 - gy0) / 140, 0, 1) * 130
    tt = np.clip((X - ex0) * d / comp, 0, 1)
    tronco |= (np.abs(Y - gy0 + tt * comp * 0.5 + tt ** 2 * 6) < 3 - tt * 1.5) & ((X - ex0) * d > 0) & ((X - ex0) * d < comp)
vtr = 0.38 + np.clip((X - eixo) / lg, -1, 1) * 0.18 + (fbm(x / 2, y / 6, 715, 2) - 0.5) * 0.3
pinta(im, tronco, dith(vtr, TERRA, 0.5))
pinta(im, tronco & borda(tronco, 1, 0), QUENTE[0])
pinta(im, tronco & (fbm(x / 4, y / 4, 716, 2) > 0.62) & (X < eixo), MUSGO[3])
rs = np.random.RandomState(717); copa = np.zeros(X.shape, bool); vcp = np.zeros(X.shape)
for i in range(120):
    bx = rs.uniform(-450, -150); by_ = rs.uniform(-280, -206) + max(0, bx + 240) * 0.15
    br = rs.uniform(8, 15)
    d = np.hypot(X - bx, (Y - by_) * 1.15) / br
    mm = d < 1 + (fbm(x / 2.5, y / 2.5, 720 + i % 7, 2) - 0.5) * 0.55
    vi = 0.5 + (X - bx) / br * 0.22 - (Y - by_) / br * 0.25 - np.clip((Y + 260) / 70, 0, 1) * 0.25
    vcp = np.where(mm, vi + (fbm(x / 1.6, y / 1.6, 740, 2) - 0.5) * 0.3, vcp); copa |= mm
copa &= ~((fbm(x / 9, y / 7, 741, 3) > 0.76) & (Y > -290))
pinta(im, copa, dith(vcp, VERDE, 0.5)); pinta(im, copa & borda(copa, 0, 1), VERDE[0])
pinta(im, copa & borda(copa, 1, 0) & (vcp > 0.45), QUENTE[0])
# ---- arco de pedra natural à direita: dois pés e a ponte de rocha lá em cima
arco = np.zeros((H, W), bool)
pe1 = (np.abs(X - 236 - (Y + 76) * -0.1) < 12 + np.clip((Y + 130) / 4, 0, 10)) & (Y < -72)
pe2 = (X > 380 + (fbm(y / 14, y * 0, 751, 2) - 0.5) * 20 - np.clip((Y + 110) / 2, 0, 20)) & (Y < -72)
ponte = (Y < -214 + 12 * np.cos((X - 320) / 110 * np.pi) + (fbm(x / 10, y * 0, 753, 2) - 0.5) * 10) & (X > 200)
arco = (pe1 | pe2 | ponte) & ~((((X - 314) / 78) ** 2 + ((Y + 72) / 136) ** 2) < 1)
arco |= pe1 | pe2
vr, fd, ci, ac = rocha(x, y, 755, 2.4, 1.8)
pinta(im, arco, dith(vr - 0.06, ROCHA[1:], 0.55)); pinta(im, arco & fd, ROCHA[0])
pinta(im, arco & ac & ~fd, ROCHA[9]); pinta(im, arco & ac & ~fd & (vr > 0.7), ROCHA[10])
pinta(im, arco & ci & (fbm(x / 4, y / 3, 757, 3) > 0.5), dith(fbm(x / 3, y / 3, 759, 2) + 0.1, MUSGO, 0.5))
pinta(im, arco & borda(arco, -1, 0) & (Y > -240), QUENTE[0])                       # contorno aceso do lado de dentro
for k in range(10):                                                                 # cipós pendurados da ponte
    vx = 250 + k * 14 + (k * 7 % 5)
    fundo_c = np.where(arco[:, int(vx - X0)] & (Y[:, 0] < -170))[0]
    if len(fundo_c) == 0: continue
    y0c = fundo_c.max() + Y0; comp = 14 + (k * 23 % 40)
    cip = (np.abs(X - vx - np.sin((Y - y0c) / 8 + k) * 1.5) < 0.8) & (Y > y0c - 1) & (Y < y0c + comp) & ~arco
    pinta(im, cip, VERDE[5 + k % 4])
for (cx_, by, lg_, al, sd) in [(270, -226, 60, 16, 761), (370, -222, 50, 14, 763), (200, -72, 50, 22, 765), (420, -72, 50, 26, 767),
                               (-250, -74, 40, 16, 769), (-180, -72, 30, 12, 771)]:
    arbusto(cx_, by, lg_, al, sd)
# flores e capim alto no pé de tudo
rs = np.random.RandomState(7)
cap = (Y > -88 - fbm(x / 2, y * 0, 781, 2) * 12) & (Y < -72) & (fbm(x / 1.4, y / 6, 783, 2) > 0.5) & (np.abs(X) > 120) & (im[..., 3] == 0)
pinta(im, cap, dith(fbm(x / 2, y / 3, 785, 2) + 0.15, VERDE[4:], 0.5))
for i in range(25):
    fx_, fy_ = rs.uniform(-450, 450), rs.uniform(-90, -74)
    if abs(fx_) < 120: continue
    pinta(im, (np.abs(X - fx_) < 1) & (np.abs(Y - fy_) < 1), FLOR[rs.randint(0, 5)])
P.camada("frente", im, X0, Y0, 0.5, 1.0, -60)
# ================================================================ 6. chão: o topo da montanha (laje de pedra, capim ralo, restos de neve)
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n = fbm(X / 90, Z / 90, 901); n2 = fbm(X / 14, Z / 20, 903, 3); n3 = fbm(X / 60, Z / 60, 905, 3)
# lajes grandes (células) com tom próprio e juntas escuras
NC = 420; cx_ = rs.uniform(-1600, 1600, NC); cz_ = rs.uniform(-80, 900, NC)
d1 = np.full(X.shape, 1e9); d2 = np.full(X.shape, 1e9); idx = np.zeros(X.shape, int)
for i in range(NC):
    d = np.hypot(X - cx_[i], (Z - cz_[i]) * 1.4)
    novo = d < d1
    d2 = np.where(novo, d1, np.minimum(d2, d)); idx = np.where(novo, i, idx); d1 = np.where(novo, d, d1)
tom = rs.rand(NC)[idx]
junta = (d2 - d1) < 3 + Z * 0.004
v = 0.5 + (tom - 0.5) * 0.2 + (n - 0.5) * 0.2 + (n2 - 0.5) * 0.15 - np.clip(Z, 0, 700) / 2600
base = dith(v, ROCHA[2:], 0.55)
base[junta] = ROCHA[1]
luz_ = ((d2 - d1) < 6 + Z * 0.005) & ~junta & (np.roll(junta, 2, 1))              # beirada das lajes pegando sol
base[luz_] = ROCHA[9]
liq = (fbm(X / 8, Z / 10, 907, 3) > 0.76)                                         # líquen dourado
base[liq] = dith(0.5 + n2 * 0.4, hexs("6e7448 8a8e58 a6a86c"), 0.5)[liq]
cap = ((junta & (n3 > 0.5)) | (n3 > 0.68)) & (fbm(X / 5, Z / 12, 909, 2) > 0.5)                 # capim ralo nas juntas e nos cantos
base[cap] = dith(0.55 + (n2 - 0.5) * 0.5, VERDE[4:], 0.5)[cap]
neve = (fbm(X / 70, Z / 50, 911, 3) > 0.66) & (np.abs(X) > 300)                    # restos de neve longe do centro
base[neve] = dith(0.55 + (n2 - 0.5) * 0.4 + (fbm(X / 70, Z / 50, 911, 3) - 0.66) * 2, NEVE, 0.5)[neve]
for i in range(140):                                                              # cascalho
    fx_, fz = rs.uniform(-1500, 1500), rs.uniform(-40, 800)
    m = np.hypot(X - fx_, (Z - fz) * 0.55) < rs.uniform(2, 5)
    base[m] = ROCHA[rs.randint(3, 8)]
# o anel entalhado na própria rocha, com os sulcos que acendem dourado
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X)
anel = (np.abs(R - 172) < 16)
base[anel] = dith(0.58 + (n2 - 0.5) * 0.25, ROCHA[3:], 0.5)[anel]
base[anel & (linha(R - 188, 0.8) | linha(R - 156, 0.8))] = ROCHA[2]
k = A * 12 / (2 * np.pi); kc = np.round(k); setor = (k - kc) * (2 * np.pi / 12) * R
sulco = anel & (linha(setor, 0.6) | linha(R - 172, 0.5) | (linha(np.abs(setor) - 8, 0.5) & (np.abs(R - 172) < 10)))
qs = []
for cor in hexs("362f3c cc8c34 fad47a fff6dc"):
    b = base.copy(); b[sulco] = cor; qs.append(b)
P.chao(qs)

# ---- vagalumes = pólen dourado no ar; brilhos = respingos e o sol nas pedras
pol = []
for c1 in (QUENTE[1], QUENTE[0], OURO[4], OURO[3]):
    q = vazio(3, 3); q[1, 1] = [*c1, 255]
    if c1 is QUENTE[1]: q[0, 1] = q[1, 0] = q[1, 2] = q[2, 1] = [*OURO[3], 255]
    pol.append(q)
P.tex("vagalume.png", np.concatenate(pol, 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)): br[yy_, q * 7 + xx_] = [*QUENTE[1 if abs(d) < raio_ else 0], 255]
    br[3, q * 7 + 3] = [255, 255, 255, 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-200, -160, 400, 80], "qtd": 8, "f": 0.5, "fy": 1.0, "z": -55}]
P.l["brilhos"] = [[200, -150], [380, -120], [-330, -110], [-420, -150]]
P.fim()

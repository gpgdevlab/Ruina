"""(20/12) Palco "O ORBE REMENDADO" da Ruína Arcana: um céu claro de névoa onde flutua uma esfera gigante de mármore
com a casca rachada em placas e três fendas grandes cheias de ouro (o brilho corre pelas fendas), com pedaços da casca
orbitando em volta e raios de luz saindo de trás. Ao fundo, ruínas de mármore com arcadas, escadarias e friso dourado
sumindo na névoa; lascas grandes girando à deriva; na frente, colunas com capitel e tambores caídos emendados com ouro
(as emendas brilham) e pó de ouro escorrido. No chão, mármore polido e espelhado, refletindo o orbe e as colunas, com
rachaduras de ouro e uma estrela gravada que acende. Poeira de ouro flutuando no ar.
Tudo desenhado em código (original), no mesmo formato dos outros palcos (ver scripts/cenario_pixel.gd e
gerar_cidadela.py).
uso: python gerar_orbe.py <pasta assets/cenarios>"""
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


# ---------------------------------------------------------------- paletas (mármore branco frio e ouro)
CEU = hexs("7e8288 8a8e94 979aa0 a3a6ab afb2b6 babdc0 c5c7c9 cfd0d2 d8d9da e0e1e1 e8e8e7 efefed f5f4f1 faf9f6")
MARM = hexs("4e5058 60636a 74767c 888a8f 9c9ea2 afb0b3 c0c1c3 cfcfd0 dcdcdb e7e6e3 f0efeb f8f7f2 fffefa")
OURO = hexs("4a2e0a 6a4410 8e5e16 b27a20 d0982c e6b440 f4cc5c fce088 fff2c0 fffbe8")
LUZ = [255, 250, 240]
OX = -40                                                                          # x do orbe no mundo

P = Palco("orbe", "O ORBE REMENDADO", 17, [206, 208, 210], LUZ)


def marmore(x, y, sd, esc=1.0):
    """veios cinza: um ondulado longo e um fino ramificado"""
    w_ = fbm(x / (40 * esc), y / (40 * esc), sd, 3) * 6
    v1 = linha(np.sin((x + y * 0.6) / (18 * esc) + w_), 0.45) & (fbm(x / (30 * esc), y / (30 * esc), sd + 2, 2) > 0.45)
    v2 = linha(fbm(x / (22 * esc), y / (22 * esc), sd + 1, 4) - 0.5, 0.5)
    return v1, v2


def rachas_ouro(x, y, sd, esc=1.0, grossura=1.0, dens=0.5):
    a = fbm(x / (50 * esc), y / (50 * esc), sd, 4); b = fbm(x / (20 * esc), y / (20 * esc), sd + 1, 3)
    largo = linha(a - 0.5, (0.9 + 1.2 * b) * grossura) & (fbm(x / (60 * esc), y / (60 * esc), sd + 2, 2) > 1 - dens)
    fino = linha(b - 0.5, 0.5) & (fbm(x / (30 * esc), y / (30 * esc), sd + 3, 2) > 0.45)
    return largo, fino


def pinta_ouro(im, m, x, y, sd, luz=0.0):
    """ouro com volume: borda de cima escura (sombra da racha), miolo facetado e pontos de brilho"""
    og = fbm(x / 2.2, y / 2.2, sd, 2)
    sombra = m & ~np.roll(m, 1, 0)                                                # primeira linha de cima da racha
    pinta(im, m, dith(0.45 + luz * 0.3 + (og - 0.5) * 0.7, OURO, 0.4))
    pinta(im, sombra, OURO[1])
    pinta(im, m & (og > 0.74) & ~sombra, OURO[8]); pinta(im, m & (og > 0.84) & ~sombra, OURO[9])


# ================================================================ 1. céu claro com névoa e luz vindo de trás do orbe
W, H = 520, 400; X0c, Y0c = -260, -340; x, y = malha(W, H)
cxo, cyo = OX - X0c, 160
dso = np.hypot(x - cxo, (y - cyo) * 1.1)
v = 0.62 - (1 - y / H) ** 1.3 * 0.32 + np.exp(-((y - 230) / 80) ** 2) * 0.14 + np.exp(-dso / 120) * 0.22 \
    + (fbm(x / 80, y / 30, 701, 4, W // 80) - 0.5) * 0.07
ang = np.arctan2(y - cyo, x - cxo)
raios = (np.sin(ang * 13 + fbm(ang * 3, dso * 0, 703, 2) * 4) > 0.55) * np.exp(-dso / 210) * (dso > 80)
v = v + raios * 0.08                                                              # raios de luz bem sutis
im = np.dstack([dith(v, CEU, 0.45), np.full((H, W), 255, np.uint8)])
P.camada("ceu", im, X0c, Y0c, 0.03, 0.25, -100)
# véus de névoa passando no céu (faixa que rola)
w, h = 306, 60; x, y = malha(w, h); im = vazio(w, h)
nn = fbm(x / 50, y / 7, 705, 4, w // 50); forma = nn - np.abs(y - h / 2) / h * 0.8
m = (forma > 0.5) & ((forma - 0.5) * 6 > bayer(h, w) * 0.9)
pinta(im, m, dith(0.82 + (forma - 0.5), CEU, 0.4))
P.camada("veus", im, 0, -230, 0.04, 0.26, -98, 2.0)

# ================================================================ 2. o orbe: esfera de mármore rachada, emendada com ouro
R = 76; W = H = 2 * R + 60; x, y = malha(W, H); im = vazio(W, H)
cx_, cy_ = W / 2, H / 2
dx, dy = (x - cx_) / R, (y - cy_) / R
d2 = dx * dx + dy * dy; esf = d2 < 1
nz = np.sqrt(np.clip(1 - d2, 0, 1))
lum = np.clip(-dx * 0.45 - dy * 0.55 + nz * 0.75, 0, 1.25)
rim = np.clip((np.sqrt(np.clip(d2, 0, 1)) - 0.82) / 0.18, 0, 1) * np.clip(dx * 0.6 + dy * 0.5 + 0.4, 0, 1)   # luz de borda (rebatida)
u = np.arctan2(dx, nz) * R * 1.3; vv = np.arcsin(np.clip(dy, -1, 1)) * R * 1.3
# placas da casca: cada uma levemente inclinada (tom próprio), com degrau aceso e sombreado
pl = fbm(u / 26, vv / 26, 715, 4); pq = np.floor(pl * 4)
incl = (np.sin(pq * 12.9898) * 43758.5453 % 1) - 0.5
v1, v2 = marmore(u, vv, 713, 1.4)
ruido_b = (fbm(u / 4, vv / 4, 731, 3) - 0.5) * 7
f1 = vv - (0.85 * u + 18 * np.sin(u / 34)) - 6 + ruido_b
f2 = vv - (-0.35 * u + 12 * np.sin(u / 26)) - 58 + ruido_b
f3 = u - (0.25 * vv + 12 * np.sin(vv / 20)) - 62 + ruido_b
w1 = 4 + 4 * fbm(u / 30, vv / 30, 733, 2); w2 = 3 + 5 * fbm(u / 30, vv / 30, 735, 2); w3 = 2 + 3 * fbm(u / 30, vv / 30, 737, 2)
largo = ((np.abs(f1) < w1) & (u > -110) & (u < 90)) | ((np.abs(f2) < w2) & (u > -30)) | ((np.abs(f3) < w3) & (vv < 10) & (vv > -90))
perto = (((np.abs(f1) < w1 + 5) & (u > -114) & (u < 94)) | ((np.abs(f2) < w2 + 5) & (u > -34)) | ((np.abs(f3) < w3 + 4) & (vv < 14) & (vv > -94))) & ~largo
v = 0.16 + lum * 0.72 + incl * 0.08 + rim * 0.12 + (fbm(u / 8, vv / 8, 711, 3) - 0.5) * 0.07 - v1 * 0.1 - v2 * 0.07 - perto * 0.1
pinta(im, esf, dith(v, MARM, 0.4))
placa = linha(pl * 4 - np.round(pl * 4), 0.6) & (fbm(u / 12, vv / 12, 717, 2) > 0.25)
pinta(im, esf & placa & ~largo, MARM[3])
pinta(im, esf & placa & ~largo & ~np.roll(placa, 1, 0) & (lum > 0.5), MARM[11])  # degrau aceso embaixo da fenda fina
_, fino = rachas_ouro(u, vv, 719, 1.6, 1.0, 0.5)
pinta(im, esf & fino & ~largo & ~placa, MARM[5])
pinta(im, esf & largo, dith(0.42 + lum * 0.35 + (fbm(u / 2.2, vv / 2.2, 721, 2) - 0.5) * 0.7, OURO, 0.4))
pinta(im, esf & largo & (fbm(u / 2.2, vv / 2.2, 721, 2) > 0.76), OURO[8])
pinta(im, esf & largo & (lum > 0.9) & (fbm(u / 2, vv / 2, 723, 2) > 0.66), OURO[9])
pinta(im, esf & borda(esf, 0, 1) | (esf & borda(esf, 1, 1)), MARM[3]); pinta(im, esf & borda(esf, -1, -1), MARM[12])
P.camada("orbe", im, OX - int(cx_), -262, 0.05, 0.27, -96)
# brilho que corre pelas fendas (aditivo)
gl = np.zeros((H, W), bool)
for k in range(1, 4):
    gl |= np.roll(largo, k, 0) | np.roll(largo, -k, 0) | np.roll(largo, k, 1) | np.roll(largo, -k, 1)
gl &= esf
imf = vazio(W, H); pinta(imf, gl & ((x + y) % 2 == 0), OURO[6])
P.pulso("fendas_orbe", imf, [(OX - int(cx_), -262)], 0.05, 0.27, -95, 0.05, 0.4, 3.2)
W2 = 2 * R + 90; x2, y2 = malha(W2, W2); dd_ = np.hypot(x2 - W2 / 2, y2 - W2 / 2)
g = np.exp(-np.maximum(dd_ - R, 0) / 12) * (dd_ > R - 2)
im = vazio(W2, W2); pinta(im, g > bayer(W2, W2) * 0.9 + 0.15, dith(g, OURO[5:], 0.4))
P.pulso("aura_orbe", im, [(OX - W2 // 2, -262 + int(cy_) - W2 // 2)], 0.05, 0.27, -97, 0.15, 0.45, 4.0)

# ---- pedaços da casca orbitando (andam devagar em volta, passando na frente)
Q = []; w, h = 14, 12
for q in range(4):
    imq = vazio(w, h); x2, y2 = malha(w, h)
    a_ = q * np.pi / 2
    c_, s_ = np.cos(a_), np.sin(a_)
    xr, yr = (x2 - 7) * c_ - (y2 - 6) * s_, (x2 - 7) * s_ + (y2 - 6) * c_
    lasca = (np.abs(xr) * 1.0 + np.abs(yr) * 1.6) < 5
    pinta(imq, lasca, dith(0.75 - yr / 10 - xr / 14, MARM, 0.4)); pinta(imq, lasca & (xr + yr > 1.5), OURO[6])
    Q.append(imq)
P.tex("casca.png", np.concatenate(Q, 1))
for (bx, by, vx, fase) in [(-160, -230, 5.0, 0), (60, -170, -4.0, 1), (-20, -250, 3.0, 2), (-110, -150, -6.0, 3)]:
    P.l["animados"].append(dict(tex="casca.png", quadros=4, fps=2.5, pos=[bx, by], f=0.05, fy=0.27, z=-94, fase=fase, anda=[vx, -200, 120]))

# ================================================================ 3. ruínas de mármore ao longe: arcadas e escadarias sumindo na névoa
W, H = 700, 130; X0t, Y0t = -350, -180; x, y = malha(W, H); im = vazio(W, H)
X = x + X0t
obj = np.zeros((H, W), bool); vt = np.zeros((H, W))
for k, (yb, gap, sd) in enumerate([(50, 80, 731), (74, 120, 733), (98, 160, 735)]):
    topo = yb + (fbm(x / 70, y * 0, sd, 3) - 0.5) * 10
    deg = (y > topo) & (np.abs(X) > gap + (fbm(x / 22, y * 0, sd + 1, 2) - 0.5) * 30)
    esc_ = deg & (((y - topo) % 4) < 1)                                             # degraus da escadaria
    vi = 0.72 - k * 0.07 + (y - topo < 1.5) * 0.12 - esc_ * 0.08 + np.sign(-X) * 0.03
    vt = np.where(deg & ~obj, vi, vt); obj |= deg
# arcadas: muros com arcos redondos no alto dos terraços
for (x0a, x1a, yb, alt) in [(-330, -170, 50, 34), (170, 330, 50, 30), (-300, -230, 74, 20), (230, 300, 74, 22)]:
    mur = (X > x0a) & (X < x1a) & (y > yb - alt) & (y < yb + 1)
    passo = 22
    cxa = x0a + (np.floor((X - x0a) / passo) + 0.5) * passo
    arco = (np.abs(X - cxa) < 7) & (y > yb - alt + 8) & ((y > yb - alt + 15) | (np.hypot(X - cxa, y - (yb - alt + 15)) < 7))
    mur &= ~arco
    vi = 0.74 + ((np.abs(X - cxa) > 7) & (np.abs(X - cxa) < 9)) * -0.08 + (y < yb - alt + 2) * 0.1
    vt = np.where(mur, vi, vt); obj |= mur
    inl = mur & (np.abs(y - (yb - alt + 4)) < 0.8)
    vt = np.where(inl, -1, vt)
pinta(im, obj, dith(np.where(vt < 0, 0.5, vt) + (fbm(x / 6, y / 4, 737, 2) - 0.5) * 0.06, MARM, 0.4))
pinta(im, obj & (vt < 0), OURO[5])                                                 # friso dourado nas arcadas
col = np.zeros((H, W), bool)
for cx2 in (-150, -120, 120, 150):                                                # colunas partidas soltas
    ht = 26 + (cx2 * 7 % 13)
    col |= (np.abs(X - cx2) < 3) & (y > 50 - ht) & (y < 52)
pinta(im, col, dith(0.74 + ((X % 6) < 1.5) * -0.08, MARM, 0.4))
alvo = CEU[9].astype(float); op = im[..., 3] > 0
nvv = np.clip(0.34 - (y / H) * 0.12, 0.2, 0.34)[op][..., None]
im[op, :3] = (im[op, :3] * (1 - nvv) + alvo * nvv).astype(np.uint8)
P.camada("ruinas", im, X0t, Y0t, 0.12, 0.4, -92, ext=60)

# ---- lascas grandes de mármore à deriva (giram devagar: 6 quadros)
Q = []; w, h = 36, 32
for q in range(6):
    imq = vazio(w, h); x2, y2 = malha(w, h)
    a_ = np.sin(q / 6 * 2 * np.pi) * 0.25; yb_ = np.sin(q / 6 * 2 * np.pi) * 1.5
    c_, s_ = np.cos(a_), np.sin(a_)
    xr, yr = (x2 - 18) * c_ - (y2 - 16 - yb_) * s_, (x2 - 18) * s_ + (y2 - 16 - yb_) * c_
    lasca = (np.abs(xr) * 0.85 + np.abs(yr) * 1.4 + (fbm(xr / 3 + 9, yr / 3 + 9, 741, 2) - 0.5) * 6) < 12
    topo_ = lasca & (yr < -2)
    pinta(imq, lasca, dith(0.55 - yr / 26 - xr / 60, MARM, 0.4))
    pinta(imq, topo_, dith(0.85 - xr / 60, MARM, 0.4))
    pinta(imq, lasca & (np.abs(yr - xr * 0.35 - 1) < 0.9), OURO[6]); pinta(imq, lasca & (np.abs(yr - xr * 0.35 - 1) < 0.9) & (xr < -4), OURO[8])
    pinta(imq, lasca & borda(lasca, 0, 1), MARM[2])
    Q.append(imq)
P.anim("lascas", Q, 2, [(-216, -204, 0), (170, -218, 2), (66, -238, 4), (-130, -248, 1)], 0.16, 0.45, -90)

# ================================================================ 4. frente: colunas com capitel, lascas caídas e pó de ouro
W, H = 900, 240; X0, Y0 = -450, -316; x, y = malha(W, H); X = x + X0; Y = y + Y0; im = vazio(W, H)
pec = np.zeros((H, W), bool); vf = np.zeros((H, W)); fr = np.zeros((H, W), bool)
for (cx2, lg, topo, incl, sd, cap) in [(-400, 26, -300, 0.0, 751, True), (-330, 20, -196, 0.06, 753, False),
                                       (390, 28, -310, 0.0, 755, True), (320, 18, -186, -0.08, 757, False)]:
    eixo = cx2 + (Y + 76) * incl
    m = (np.abs(X - eixo) < lg) & (Y > topo) & (Y < -84)
    if not cap:
        m &= ~((Y < topo + 20) & ((X - eixo) * np.sign(cx2) < (topo + 20 - Y) * 1.2 - lg))
    uu = np.clip((X - eixo) / lg, -1, 1)
    canel = np.cos(uu * np.pi * 4)
    vi = 0.58 + (-uu * 0.22) + canel * 0.05 - (np.abs(uu) > 0.86) * 0.12
    vf = np.where(m, vi, vf); pec |= m
    for k in range(1, 4):                                                          # anéis entre os tambores
        fr |= m & (np.abs(Y - (topo + (-84 - topo) * k / 4)) < 0.7)
    if cap:                                                                        # capitel e ábaco
        cp = (np.abs(X - eixo) < lg + 8 - np.clip((Y - topo) * 0.8, 0, 8)) & (Y > topo - 6) & (Y < topo + 4)
        ab = (np.abs(X - eixo) < lg + 10) & (Y > topo - 12) & (Y < topo - 6)
        vf = np.where(cp | ab, 0.7 - np.clip((X - eixo) / (lg + 10), -1, 1) * 0.18 + ab * 0.05, vf); pec |= cp | ab
        fr |= cp & (np.abs(Y - topo + 1) < 0.7)
    base_ = (np.abs(X - eixo) < lg + 7) & (Y >= -84) & (Y < -72)
    vf = np.where(base_, 0.7 - np.clip((X - eixo) / (lg + 7), -1, 1) * 0.15 - ((Y + 78) % 6 < 1) * 0.08, vf); pec |= base_
for (cx2, cy2, tam, sd) in [(-250, -80, 22, 761), (-210, -76, 10, 763), (240, -80, 18, 765), (200, -76, 8, 767), (-160, -75, 6, 769)]:
    m = ((np.abs(X - cx2) * 0.8 + np.abs(Y - cy2) * 1.6 + (fbm(x / 3, y / 3, sd, 2) - 0.5) * 8) < tam) & (Y < -72)
    vf = np.where(m, 0.68 - (Y - cy2) / tam * 0.32 + (X - cx2) / -tam * 0.12, vf); pec |= m
# tambor caído deitado no chão (à direita)
td = (np.abs(Y + 84) < 10) & (np.abs(X - 280) < 26)
vf = np.where(td, 0.62 - (Y + 84) / 20 * 0.3 + (np.abs(X - 280) > 22) * -0.1, vf); pec |= td
v1, v2 = marmore(X, Y, 771, 1.0)
pinta(im, pec, dith(vf - v1 * 0.08 - v2 * 0.06, MARM, 0.4))
pinta(im, pec & fr, MARM[4])
largo, fino = rachas_ouro(X, Y, 773, 0.9, 1.8, 0.6)
largo &= (Y < -92)
pinta_ouro(im, pec & largo, X, Y, 775, 0.2)
pinta(im, pec & fino & ~largo, MARM[5])
pinta(im, pec & borda(pec, -1, 0), MARM[12]); pinta(im, pec & borda(pec, 1, 0), MARM[3])
# pó de ouro escorrido no pé das colunas
po = (Y > -78) & (Y < -72) & (fbm(x / 5, y / 2, 777, 2) > 0.66) & (np.abs(np.abs(X) - 385) < 40)
pinta(im, po & ~pec, dith(fbm(x / 2, y / 2, 779, 2), OURO[2:6], 0.4))
P.camada("frente", im, X0, Y0, 0.5, 1.0, -60)
# brilho das emendas das colunas (aditivo)
imf = vazio(W, H); gl = np.zeros((H, W), bool)
for k in (1, 2):
    gl |= np.roll(largo & pec, k, 1) | np.roll(largo & pec, -k, 1)
pinta(imf, gl & ((x + y) % 2 == 0), OURO[7]); pinta(imf, largo & pec, OURO[8])
P.pulso("emendas", imf, [(X0, Y0)], 0.5, 1.0, -59, 0.0, 0.35, 2.6)

# ================================================================ 5. chão: mármore polido espelhado, emendado com ouro
X, Z, f, yy = plano(); rs = np.random.RandomState(9)
n2 = fbm(X / 14, Z / 20, 903, 3)
pq = (np.floor(X / 120) + np.floor(Z / 90)); placa = pq % 2
tom = (np.sin(pq * 12.9898) * 43758.5453 % 1) - 0.5
v = 0.76 + placa * 0.04 + tom * 0.04 + (n2 - 0.5) * 0.05 - np.clip(Z, 0, 700) / 2600
v1, v2 = marmore(X, Z * 1.4, 905, 2.0)
v = v - v1 * 0.12 - v2 * 0.08
gx_ = ((X + 60) % 120) - 60; gz_ = ((Z + 45) % 90) - 45
junta = linha(gx_, 0.5) | linha(gz_, 0.5)
bisel = (linha(gx_ - 1.5, 0.5) | linha(gz_ - 1.5, 0.5)) & ~junta                     # chanfro aceso ao lado da junta
base = dith(v, MARM, 0.35)
base[junta] = MARM[5]; base[bisel] = MARM[11]
# reflexo do orbe e das colunas no piso polido
refl = (np.abs(X - OX * 1.6) < 150 - Z * 0.1) & (Z > 260) & (fbm(X / 40, Z / 6, 907, 2) > 0.48)
base[refl] = dith(0.95 + n2 * 0.08, MARM, 0.35)[refl]
refo = (np.abs(X - OX * 1.6) < 40 - Z * 0.02) & (Z > 360) & (fbm(X / 30, Z / 5, 908, 2) > 0.58)
base[refo] = OURO[7]
for cx2 in (-780, -660, 760, 640):                                                # reflexo das colunas
    rc = (np.abs(X - cx2) < 30) & (Z > 100) & (fbm(X / 20, Z / 4, 910, 2) > 0.52)
    base[rc] = dith(0.9 + n2 * 0.1, MARM, 0.35)[rc]
largo, fino = rachas_ouro(X, Z * 1.5, 909, 2.6, 0.95, 0.45)
base[fino & ~largo] = MARM[5]
R_ = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X)
k = A * 8 / (2 * np.pi); setor = (k - np.round(k)) * (2 * np.pi / 8) * R_
estrela = (linha(setor, 0.7) & (R_ < 150) & (R_ > 20)) | linha(R_ - 160, 0.6) | linha(R_ - 20, 0.6)
disco = (R_ < 170) & (R_ > 150)
base[disco & ~estrela] = dith(0.86 + n2 * 0.05, MARM, 0.35)[disco & ~estrela]
qs = []
for nv_ in range(4):
    b = base.copy()
    b[largo] = dith(0.35 + nv_ * 0.15 + (fbm(X / 4, Z / 4, 911, 2) - 0.5) * 0.6, OURO, 0.4)[largo]
    b[largo & ~np.roll(largo, 1, 0)] = OURO[1 + nv_]
    b[estrela] = [MARM[6], OURO[4], OURO[7], OURO[9]][nv_]
    if nv_ >= 2:                                                                   # halo em volta da estrela acesa
        halo = (np.roll(estrela, 1, 0) | np.roll(estrela, -1, 0) | np.roll(estrela, 1, 1) | np.roll(estrela, -1, 1)) & ~estrela
        b[halo & ((X.astype(int) + np.arange(116)[:, None]) % 2 == 0)] = OURO[5 + nv_ - 2]
    qs.append(b)
P.chao(qs)

# ---- poeira de ouro flutuando (vagalumes) e faíscas nas emendas (brilhos)
pol = []
for (c1, c2) in [(OURO[9], OURO[7]), (OURO[8], OURO[6]), (OURO[7], OURO[5]), (OURO[6], OURO[4])]:
    q = vazio(3, 3); q[1, 1] = [*c1, 255]
    if c1 is OURO[9]: q[0, 1] = q[1, 0] = q[1, 2] = q[2, 1] = [*c2, 255]
    pol.append(q)
P.tex("vagalume.png", np.concatenate(pol, 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)): br[yy_, q * 7 + xx_] = [*OURO[9 if abs(d) < raio_ else 7], 255]
    br[3, q * 7 + 3] = [255, 255, 255, 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-300, -220, 600, 130], "qtd": 12, "f": 0.5, "fy": 1.0, "z": -55}]
P.l["brilhos"] = [[-400, -200], [-330, -150], [390, -230], [320, -140], [-250, -84], [240, -84], [-400, -260], [390, -270], [280, -88]]
P.fim()

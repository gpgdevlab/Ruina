"""(19/12) Palco "O FEIXE CAÍDO" da Ruína Arcana: deserto rochoso sob um céu de poeira vermelha, com uma coluna
de luz dourada caindo no meio da planície. Tudo desenhado em código (original), no mesmo formato dos outros palcos
(ver scripts/cenario_pixel.gd e gerar_desertos.py). A chegada (algo vem do céu e vira a coluna) é scripts/chegada.gd.
uso: python gerar_feixe.py <pasta assets/cenarios>"""
import sys, os, json
import numpy as np
from PIL import Image

DEST = sys.argv[1]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

# posição da coluna na camada da planície (f 0.3, fy 0.85): x do eixo e y do ponto onde ela toca o chão
FX, FY = 0, -94
F_PLAN, FY_PLAN = 0.3, 0.85
FEIXE_TOPO = -300
N_Q = 24          # quadros do pulso (12 fps = 2 s por pulso; os "pulsos" do layout usam o mesmo período)


def hexs(s): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)


def bayer(h, w): return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def dith(v, ramp, forca=0.8):
    h, w = v.shape; b = bayer(h, w); n = len(ramp) - 1
    i = np.clip(np.floor(np.clip(v, 0, 1) * n + 0.5 + (b - 0.5) * forca), 0, n).astype(int)
    return ramp[i]


def ruido(x, y, seed, px=0):
    r = np.random.RandomState(seed).rand(257, 257)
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


class Palco:
    def __init__(s, id_, nome, ordem, fundo, luz):
        s.d = f"{DEST}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        json.dump({"nome": nome, "ordem": ordem}, open(s.d + "info.json", "w", encoding="utf-8"), ensure_ascii=False)
        s.l = {"cam0": [0, -101], "fundo_rgb": fundo, "luz": luz, "camadas": [], "animados": [], "ruinas_f": 0.5,
               "brilhos": [], "vagalumes": [], "pulsos": []}

    def tex(s, nome, im): Image.fromarray(im).save(s.d + nome, optimize=True)

    def camada(s, nome, im, x, y, f, fy, z, vel=None, ext=0):
        if ext:   # continua a camada pra baixo (na descida da câmera as camadas se separam: nenhuma borda pode aparecer)
            fim = im[-8:][im[-8:, :, 3] > 0][:, :3]                                # cores do pé da camada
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

    def anim(s, nome, quadros, fps, x, y, f, fy, z):
        s.tex(nome + ".png", np.concatenate(quadros, 1))
        s.l["animados"].append(dict(tex=nome + ".png", quadros=len(quadros), fps=fps, pos=[x, y], f=f, fy=fy, z=z, fase=0))

    def pulso(s, nome, im, x, y, f, fy, z, a0, a1, periodo):
        s.tex(nome + ".png", im)
        s.l["pulsos"].append(dict(tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z, a0=a0, a1=a1, periodo=periodo))

    def chao(s, quadros):
        s.tex("chao.png", np.concatenate(quadros, 0))
        s.l["chao"] = dict(tex="chao.png", x0=-760, y0=-76, h=116, quadros=4, E=152.0, D=700.0, z=-40)

    def fim(s): json.dump(s.l, open(s.d + "layout.json", "w"), indent=1); print("OK", s.d)


def plano():
    c, r = malha(1520, 116); y = -76 + r; f = (y + 152) / 152
    return (c - 760) / f, (1 / f - 1) * 700, f, y


def runas(X, Z):
    R = np.hypot(X, Z); A = np.arctan2(Z, X)
    m = linha(R - 178, 0.75) | linha(R - 150, 0.6) | linha(R - 60, 0.6)
    k = A * 12 / (2 * np.pi); setor = (k - np.round(k)) * (2 * np.pi / 12) * R
    m |= linha(setor, 0.6) & (R > 150) & (R < 178) & (np.round(k).astype(int) % 2 == 0)
    k2 = A * 4 / (2 * np.pi) + 0.5; s2 = (k2 - np.round(k2)) * (2 * np.pi / 4) * R
    m |= linha(np.abs(s2) * 1.2 + np.abs(R - 105) - 34, 0.6)
    return m


def faixa_nuvens(w, h, cores, sd, luz_baixo=0.45):
    """nuvens de poeira em bolhas que se repetem em x; iluminadas por baixo (o brilho do horizonte)"""
    x, y = malha(w, h); im = vazio(w, h)
    n = fbm(x / 64, y / 40, sd, 5, w // 64)
    bol = 1 - np.abs(2 * fbm(x / 32, y / 22, sd + 3, 4, w // 32) - 1) * 2.2
    topo = 40 * fbm(x / 128, y * 0 + 3, sd + 9, 2, w // 128)
    alt = y - topo - bol * 14 - (n - 0.5) * 30; b = bayer(h, w)
    m = alt > (b - 0.5) * 7
    v = 0.05 + bol * 0.30 + (n - 0.5) * 0.45 + (y / h) ** 1.6 * luz_baixo + np.exp(-np.maximum(alt, 0) / 10) * 0.16
    pinta(im, m, dith(v, hexs(cores)))
    return im


def penhasco(W, H, lista, rocha, aro, sd, lado_luz):
    """rochas facetadas com aro de luz no lado da coluna (lado_luz +1 = direita)"""
    im = vazio(W, H); x, y = malha(W, H); g = fbm(x / 12, y / 26, sd, 4)
    for (c, alt, b, inc, topo_reto) in lista:
        u = np.clip((H - y) / alt, 0, 1)
        ei = c + inc * u + (fbm(y / 18, y * 0 + c, sd + 3) - 0.5) * 10 * u
        la = b * (1 - u * (0.55 if topo_reto else 0.9)) ** 0.7 + 2 + (g - 0.5) * 16 + (fbm(y / 5, y * 0 + c, sd + 5, 2) - 0.5) * 6
        k = (x - ei) / np.maximum(la, 1)
        tampa = H - y < alt - np.clip(np.abs(x - ei) * (0.15 if topo_reto else 0.6), 0, 14) + (g - 0.5) * 6
        m = (np.abs(k) < 1) & tampa
        fac = np.floor((k * lado_luz + g * 1.2) * 3) / 3                       # faces chapadas
        estr = np.sin((H - y) / 5.5 + g * 6) > 0.82                            # estratos da rocha
        v = 0.30 + fac * 0.30 + (g - 0.5) * 0.5 - (1 - u) * 0.10 - estr * 0.14
        pinta(im, m, dith(v, rocha))
        fenda = linha(fbm(x / 7, y / 38, sd + 11, 3) - 0.5, 0.5) & m & (u > 0.08) & (fbm(x / 30, y / 30, sd + 13, 2) > 0.55)  # rachaduras verticais
        pinta(im, fenda, rocha[0]); pinta(im, np.roll(fenda, 1, 1) & m & ~fenda & (lado_luz > 0), rocha[5])
        pinta(im, fenda & np.roll(fenda, 1, 1) & (lado_luz < 0), rocha[5])
        borda = m & (k * lado_luz > 0.80) & (u > 0.05)
        pinta(im, borda, dith(0.35 + u * 0.6 + (g - 0.5) * 0.6, aro))           # aro aceso pela coluna
        pinta(im, m & ~np.roll(m, 1, 0) & (u > 0.2), aro[0])                    # topo pega luz
        pinta(im, m & (k * lado_luz < -0.92), rocha[0])
    return im


# ================================================================ O FEIXE CAÍDO
P = Palco("feixe", "O FEIXE CAÍDO", 9, [20, 10, 9], [255, 214, 176])

# ---- céu: estrelas no alto (visto só na chegada), nuvens escuras de fumaça com a barriga acesa de vermelho,
#      névoa vermelha brilhando no horizonte e um rasgo claro onde a coluna atravessa as nuvens
ceu_r = hexs("070405 0c0606 140a08 1c0e0a 26120c 34180e 461e10 5c2614 763018 923c1c b04c22 cc6028 e27a34 f09848 fbb866")
W, H = 520, 400; x, y = malha(W, H)
bx = FX + 260
v = np.clip((y - 95) / 165, 0, 1) ** 1.5 * 0.78 + (fbm(x / 120, y / 18, 12, 4) - 0.5) * 0.12 * np.clip((y - 120) / 60, 0, 1)
d = np.hypot((x - bx) / 2.2, (y - 250) / 1.0)
v = v + 0.20 * np.exp(-d / 40) + 0.10 * np.exp(-np.abs(x - bx) / 8) * np.clip((y - 120) / 130, 0, 1)
# nuvens: massas que pendem do alto, mais grossas nos cantos, abertas em cima da coluna
c = fbm(x / 74, y / 30, 11, 5) + (165 - y) / 190 + np.abs(x - bx) / 900 - np.exp(-np.abs(x - bx) / 30) * 0.18
m = c > 0.56 + np.clip((110 - y) / 60, 0, 1) * 0.6
abaixo = np.roll(m, -3, 0); barriga = m & ~abaixo                               # borda de baixo (pega a luz)
det = fbm(x / 16, y / 9, 15, 3)
vn = 0.07 + (det - 0.5) * 0.16 + np.clip(y - 150, 0, 90) / 900 + np.exp(-np.abs(x - bx) / 60) * 0.10
v = np.where(m, vn, v)
v = np.where(barriga, 0.42 + (det - 0.5) * 0.3 + np.exp(-np.abs(x - bx) / 70) * 0.25, v)
v = np.where(m & ~np.roll(m, -6, 0) & ~barriga, vn + 0.14, v)                   # meia-luz logo acima da barriga
im = dith(v, ceu_r, 0.7)
rs = np.random.RandomState(4)
for i in range(170):
    ex, ey = rs.randint(2, W - 2), int(rs.rand() ** 1.6 * 110) + 2
    if m[ey, ex]: continue
    im[ey, ex] = hexs("a08a80 d8c8bc fff2e0")[rs.randint(0, 3)]
    if rs.rand() < 0.07 and ey < 80: im[ey - 1, ex] = im[ey + 1, ex] = im[ey, ex - 1] = im[ey, ex + 1] = hexs("8a7068")[0]
im = np.dstack([im, np.full((H, W), 255, np.uint8)])
P.camada("ceu", im, -260, -330, 0.03, 0.25, -100)

# ---- banco de poeira baixo, rolando devagar sobre o horizonte
P.camada("nuvens_longe", faixa_nuvens(1024, 64, "4a1c12 5e2416 762e18 8e3a1c a84a20 c25c28 d87032 ea8a40", 31, 0.65), 0, -154, 0.06, 0.4, -97, 3.0, ext=140)

# ---- serra baixa no horizonte: mesas chatas comidas pela poeira
W, H = 600, 52; x, y = malha(W, H); im = vazio(W, H)
perf = 30 + 10 * fbm(x / 70, x * 0, 41, 3) - 14 * np.clip(np.sin(x / 95 + 1.2) * 1.6 - 0.8, 0, 1)
perf = np.where((x % 190 > 120) & (x % 190 < 165), perf - 7, perf)            # degraus das mesas
perf = perf - 18 * np.clip(fbm(x / 16, x * 0 + 9, 45, 2) - 0.55, 0, 1)        # topo roído pela erosão
m = y > H - perf + (fbm(x / 9, y * 0, 43) - 0.5) * 2
t = np.clip((y - (H - perf)) / np.maximum(perf, 1), 0, 1)
luzm = np.exp(-np.abs(x - (FX * 0.4 + 300)) / 120)                             # o lado de frente pra coluna clareia
pinta(im, m, dith(0.15 + t * 0.55 + luzm * 0.25 + (fbm(x / 20, y / 6, 44) - 0.5) * 0.3, hexs("3a1812 4a2016 5c2a1a 70341e 863f22 9c4a26 b05a2c")))
pinta(im, m & ~np.roll(m, 1, 0), hexs("c46a34")[0])
P.camada("serra", im, -300, -140, 0.12, 0.5, -92, ext=160)

# ---- planície onde a coluna cai: chão plano e vermelho, poça de luz e riscos de luz saindo do impacto
W, H = 680, 56; x, y = malha(W, H); im = vazio(W, H)
X0 = FX + 340; Y0 = FY + 112                                                   # impacto na textura
pl = hexs("2e140e 3c1a12 4c2216 5e2a1a 72341e 884024 a04e2a b85e30 d07438 e69048 f6b464 ffdc96")
dx, dy = x - X0, (y - Y0) * 5.0; r = np.hypot(dx, dy); ang = np.arctan2(dy, dx)
n = fbm(x / 30, y / 4, 51, 4); n2 = fbm(x / 6, y / 2, 53, 3)
vv = 0.25 + (y / H) * 0.12 + (n - 0.5) * 0.25 + 0.55 * np.exp(-r / 70) + 0.18 * np.exp(-r / 200)
risco = (fbm(ang * 18 + 40, r / 90, 57, 3) > 0.66) & (r < 240) & (r > 14)
vv = vv + risco * 0.22 * np.exp(-r / 160)
im[..., :3] = dith(vv, pl); im[..., 3] = 255
seixo = (n2 > 0.72) & (r > 20)                                                  # pedrinhas escuras
pinta(im, seixo, pl[1]); pinta(im, seixo & ~np.roll(seixo, -1, 1) & (x < X0), pl[7])
pinta(im, np.roll(seixo, -1, 0) & ~seixo & (r < 130), pl[8])                    # brilho na face que olha pra luz
perfil = 8 + 7 * fbm(x / 40, x * 0 + 1, 59, 3) + 4 * np.sin(x / 23)                # colinas baixas no fundo
bordo = (y < perfil) | ((y < perfil + 4) & (bayer(H, W) * 4 > y - perfil))
im[bordo, 3] = 0
P.camada("planicie", im, -340, -112, F_PLAN, FY_PLAN, -86, ext=200)

# ---- clarão (pulso aditivo) atrás da coluna: banha céu, serra e planície ao redor
W, H = 300, 320; x, y = malha(W, H)
d = np.hypot((x - 150) / 1.0, (y - 276) / 1.5); g = np.exp(-d / 70) * 1.15
dot = g > bayer(H, W) * 0.9 + 0.08
im = vazio(W, H); pinta(im, dot, dith(g, hexs("50200c 70300e 8c4012 a85018")))
P.pulso("clarao", im, FX - 150, FY - 276 + 18, F_PLAN, FY_PLAN, -87, 0.40, 0.95, 2.0)

# ---- a coluna de luz (24 quadros, um pulso a cada 2 s)
W = 160; H = FY + 26 - FEIXE_TOPO; CX, CY = 80, FY - FEIXE_TOPO                 # CY = linha do impacto
cor = hexs("6c2410 9a3a14 c85a1c ec8a2c ffbe58 ffe7a0 fffbe8")
x, y = malha(W, H); Q = []
rs = np.random.RandomState(77); gotas = rs.rand(14, 3); faisc = rs.rand(40, 4); hastes = rs.rand(7, 3)
for q in range(N_Q):
    p = 0.5 - 0.5 * np.cos(2 * np.pi * q / N_Q)
    im = vazio(W, H); u = np.clip(y / CY, 0, 1.2)
    eixo = CX + np.round(np.sin(y * 0.045 + q * 0.26) * 0.7 * (1 - u))
    # o feixe chega em gotas no alto e vira um fio contínuo embaixo
    sn = fbm(x * 0 + 3, (y - q * 9.0) / 5, 61, 3) + 0.25 * np.sin((y - q * 9.0) / 3.1)
    seg = sn > 0.60 - 0.62 * u ** 1.4
    dx = np.abs(x - eixo)
    rg = (1.5 + 4.5 * u ** 2.2 + p * 1.6) * (0.55 + 0.45 * seg)
    gl = np.clip(1 - dx / np.maximum(rg, 0.6), 0, 1) * (0.40 + 0.60 * u) * (seg * 0.45 + 0.55)
    halo = gl > bayer(H, W) * 0.8 + 0.06
    pinta(im, halo & (y < CY + 2), dith(0.15 + gl * 0.55 + p * 0.1, cor[:5]))
    nucleo = (dx < 0.6 + (u > 0.62) * (0.5 + p * 0.6)) & seg & (y < CY)
    pinta(im, (dx < 1.6 + p) & seg & (u > 0.62) & (y < CY), cor[5]); pinta(im, nucleo, cor[6])
    for gx, gy, gv in gotas:                                                    # gotas de luz descendo pelo feixe
        yy = (gy * CY + q * (6 + gv * 6)) % (CY * 0.9)
        gm = (np.abs(x - CX - (gx - 0.5) * 2) < 1.0) & (np.abs(y - yy) < 2 + gv * 3)
        pinta(im, gm, cor[6]); pinta(im, (np.abs(x - CX) < 2) & (np.abs(y - yy) < 4 + gv * 4) & ~gm & (rs.rand(H, W) < 0.5), cor[4])
    for hx, hh, hf in hastes:                                                   # colunas finas menores em volta
        ox = CX + (hx - 0.5) * 70; al = (8 + hh * 34) * (0.6 + 0.4 * np.sin(q * 2 * np.pi / N_Q * (1 + int(hf * 3)) + hf * 6) ** 2)
        hm = (np.abs(x - ox) < 0.6) & (y > CY - al) & (y < CY - 2)
        pinta(im, hm & (y > CY - al * 0.5), cor[5]); pinta(im, hm & (y <= CY - al * 0.5), cor[3])
    # brasa do impacto: bola que pulsa, aneis em perspectiva e fitas girando em espiral
    rr = np.hypot((x - CX) / (11 + 3 * p), (y - CY + 8) / (15 + 4 * p))
    pinta(im, (rr < 1.0) & (rr > bayer(H, W) * 0.5 + 0.5), cor[4])
    pinta(im, rr < 0.62, cor[5]); pinta(im, rr < 0.34, cor[6])
    for k, (ry, raio) in enumerate([(CY - 3, 18 + 4 * p), (CY - 13, 12 + 2 * p)]):
        e = np.hypot((x - CX) / raio, (y - ry) / (raio * 0.22))
        pinta(im, (np.abs(e - 1) < 0.07) & ((np.arctan2(y - ry, x - CX) + q * 0.3 + k) % (2 * np.pi) < 4.6), cor[5 - k])
    for k in range(3):                                                          # fitas em espiral subindo
        tt = np.linspace(0, 1, 160); th = tt * 5.5 + q * 2 * np.pi / N_Q * (1 + k % 2) + k * 2.1
        px_ = CX + np.cos(th) * (7 + 5 * tt) ; py_ = CY - 6 - tt * (34 + 10 * p) + np.sin(th) * 2.5
        ok = (np.sin(th) > -0.2)
        im[np.clip(py_[ok].astype(int), 0, H - 1), np.clip(px_[ok].astype(int), 0, W - 1)] = [*cor[5], 255]
    # chão: poça achatada de luz e riscos curtos irradiando
    ch = np.hypot((x - CX) / (62 + 10 * p), (y - CY - 3) / (6 + p))
    pinta(im, (ch < 1) & (ch > bayer(H, W) * 0.7 + 0.3) & (y > CY - 3), cor[3])
    pinta(im, (ch < 0.55) & (y > CY - 2), cor[4]); pinta(im, (ch < 0.25) & (y > CY - 2), cor[6])
    ar = np.arctan2((y - CY - 3) * 8, x - CX); rr2 = np.hypot(x - CX, (y - CY - 3) * 8)
    raio = (np.abs(((ar * 9 / np.pi + q * 0.15) % 1) - 0.5) < 0.05) & (rr2 < 50 + 30 * p) & (rr2 > 14) & (y > CY - 1)
    pinta(im, raio, cor[5])
    for fx_, fy_, fv, ff in faisc:                                              # faíscas subindo e caindo
        tt = ((q / N_Q) + ff) % 1
        sx = CX + (fx_ - 0.5) * 60 * tt; sy = CY - 4 - (40 + fv * 70) * tt + 90 * tt * tt * (0.4 + fv * 0.4)
        if 0 <= sy < H and 0 <= sx < W and tt < 0.85:
            im[int(sy), int(sx)] = [*cor[6 if tt < 0.3 else 4], 255]
    Q.append(im)
P.anim("feixe", Q, 12, FX - CX, FEIXE_TOPO, F_PLAN, FY_PLAN, -85)

# ---- penhascos dos lados, com o aro aceso pela coluna
rocha = hexs("0e0808 1a0f0c 281610 361d13 462617 583019 6c3c1f 84492a")
aro = hexs("8a3c18 b45a24 de8236 f6b45a")
W, H = 800, 160
esq = penhasco(W, H, [(150, 150, 50, 16, False), (214, 96, 36, 8, True), (96, 118, 40, -6, False), (40, 70, 34, 0, True), (270, 44, 26, 2, True)], rocha, aro, 71, 1)
dir_ = penhasco(W, H, [(586, 116, 40, -10, True), (650, 156, 50, -8, False), (716, 92, 38, -2, True), (530, 40, 24, 0, True), (770, 62, 30, 0, True)], rocha, aro, 73, -1)
im = np.where(esq[..., 3:4] > 0, esq, dir_)
P.camada("penhascos", im, -400, -220, 0.5, 1.0, -62)

# ---- pedras soltas flutuando perto da coluna (a luz levanta o que está em volta)
Q = []; w, h = 120, 90; x, y = malha(w, h); rs = np.random.RandomState(88); pedr = rs.rand(9, 4)
for q in range(N_Q):
    im = vazio(w, h)
    for k, (a, b, c, e) in enumerate(pedr):
        cx = 8 + a * (w - 16); cy = 20 + b * 60 + np.sin(q * 2 * np.pi / N_Q + k * 1.7) * (1.5 + c * 1.5)
        rr = 0.8 + e * 1.4; m = np.hypot((x - cx) / (rr * 1.3), (y - cy) / rr) < 1
        pinta(im, m, rocha[3]); pinta(im, m & ~np.roll(m, 1 if cx > w / 2 else -1, 1), aro[2])
        pinta(im, m & ~np.roll(m, 1, 0), aro[1])
    Q.append(im)
P.anim("pedras", Q, 12, FX - 60, FY - 92, F_PLAN, FY_PLAN, -84)

P.camada("poeira_meio", (lambda w, h: (lambda x, y: (lambda im, v, b: (pinta(im, v > 0.40 + b * 0.5, hexs("6a2e1a")[0]), pinta(im, v > 0.66 + b * 0.5, hexs("a44e26")[0]), im)[-1])(
    vazio(w, h), (fbm(x / 64, y / 5, 22, 3, w // 64) - 0.5) * 2.4 * np.sin(np.pi * y / h), bayer(h, w)))(*malha(w, h)))(512, 26), 0, -98, 0.55, 1.0, -55, 26.0)

# ---- chão: crosta de rocha rachada, seixos com o lado da coluna aceso e riscos de luz vindos do impacto
X, Z, f, yy = plano(); R = np.hypot(X, Z); rs = np.random.RandomState(9)
LX, LZ = 70.0, 1150.0                                                          # de onde vem a luz (a coluna, ao fundo)
n = fbm(X / 90, Z / 90, 96); n2 = fbm(X / 16, Z / 22, 97, 3)
C = 96.0; gx = np.floor(X / C); gz = np.floor(Z / C); J = rs.rand(64, 64, 2); d1 = np.full(X.shape, 1e9); d2 = d1.copy(); idc = np.zeros(X.shape, int)
for i in (-1, 0, 1):
    for k in (-1, 0, 1):
        a_, b_ = (gx + i).astype(int), (gz + k).astype(int); j_ = J[a_ % 64, b_ % 64]
        dd = np.hypot((a_ + j_[..., 0]) * C - X, (b_ + j_[..., 1]) * C - Z)
        novo = dd < d1; d2 = np.where(novo, d1, np.minimum(d2, dd)); idc = np.where(novo, (a_ * 71 + b_ * 13) % 4096, idc); d1 = np.where(novo, dd, d1)
tom = rs.rand(4096)[idc]; racha = linha(d2 - d1 + (n2 - 0.5) * 6, 0.85) & (n2 > 0.36)
piso = hexs("120a09 1c100c 281610 361e14 462618 58301c 6c3a20 844626 a05630 bc6a3a d8884a f2ac64")
dl = np.hypot(X - LX * Z / LZ, (LZ - Z) * 0.25)
luzc = np.exp(-((X - LX * Z / LZ) / (130 + Z * 0.45)) ** 2) * np.clip(Z / 700, 0, 1) ** 1.3
ang = np.arctan2(X - LX, LZ - Z)
risco = (fbm(ang * 60 + 9, Z / 260, 101, 3) > 0.64) & (luzc > 0.18)
v = 0.30 + (tom - 0.5) * 0.18 + (n - 0.5) * 0.38 + (n2 - 0.5) * 0.25 + luzc * 0.42 + np.clip(Z - 520, 0, 200) / 1300
base = dith(v, piso)
base[np.roll(racha, 1, 0)] = dith(v + 0.12, piso)[np.roll(racha, 1, 0)]; base[racha] = piso[0]
base[risco] = dith(v + 0.28, piso)[risco]
# seixos: discos no plano (viram elipses na tela), sombra do lado de cá, aro do lado da coluna
for i in range(260):
    sx = rs.uniform(-1500, 1500); sz = rs.uniform(-60, 690) ** 1.0; sr = rs.uniform(3, 11) * (1.6 if rs.rand() < 0.15 else 1)
    if np.hypot(sx, sz) < 190 and rs.rand() < 0.85: continue                    # o miolo da arena fica mais limpo
    e = np.hypot((X - sx) / sr, (Z - sz) / (sr * 0.8))
    if not (e < 1.4).any(): continue
    pinta_ = (e < 1)
    lado = ((Z - sz) * 0.8 + (X - sx) * (LX - sx) / 900) / sr
    base[(e < 1.35) & (e >= 1) & (Z < sz)] = piso[1]                             # sombra no chão
    base[pinta_] = dith(0.22 + lado * 0.28 + luzc * 0.3, piso)[pinta_]
    base[pinta_ & (lado > 0.55)] = piso[9 + (luzc[pinta_ & (lado > 0.55)] > 0.35).astype(int)] if (pinta_ & (lado > 0.55)).any() else base[pinta_ & (lado > 0.55)]
sulco = runas(X, Z) & ~racha; qs = []
for c in hexs("0c0606 7a3018 e07830 ffe0a0"):
    b = base.copy(); b[sulco] = c; qs.append(b)
P.chao(qs)

# ---- luz da coluna espalhada no fundo do chão (pulso aditivo, achatado em perspectiva)
W, H = 900, 60; x, y = malha(W, H)
g = np.exp(-((x - 450 - FX) / 260) ** 2) * np.clip(1 - y / H, 0, 1) ** 1.4
im = vazio(W, H); pinta(im, g > bayer(H, W) * 0.9 + 0.05, dith(g, hexs("381608 50200c 6a2c10")))
P.pulso("luz_chao", im, -450, -76, 0.42, 1.0, -39, 0.35, 0.85, 2.0)

P.l["brilhos"] = [[-310, -120], [-268, -160], [292, -110], [330, -150], [60, -120], [-30, -96]]
P.l["chegada"] = {"feixe": "feixe.png", "esconder": ["feixe.png", "clarao.png", "pedras.png", "luz_chao.png"],
                  "x": FX, "y": FY, "f": F_PLAN, "fy": FY_PLAN}
P.fim()

"""Palco "NIMBARA, A FEIRA NAS NUVENS" (AUREON): o mercado de um planeta de mármore quebrado e emendado com ouro. Ilhas soltas acima das
nuvens, com templos pequenos e pontes em arco por onde o povo anda; no lugar da lua, o Orbe Remendado visto de longe; balões de seda
branca, anil e ouro passam devagar. Na frente, barracas de colunas estriadas com frutas, panos, ânforas e lamparinas, e colunas de
lanterna ligadas por cordões de luz. O chão é mármore em xadrez, emendado a ouro, com um tapete redondo cujo bordado acende.
Tudo desenhado em código (original). Formato: scripts/cenario_pixel.gd.      uso: python gerar_feira.py <pasta assets/cenarios>"""
import sys
from ferramentas import *

NOITE = hexs("141a40 1c2858 283a74 3a5090 5468a8 7a80bc a698c8 d0aecc f0c4c4 ffdcbc fff0d4")
NUVEM = hexs("2c3468 414a84 5e639c 8480b2 ac9cc2 d0b8cc ecd2d2 ffeadc")
MADEIRA = hexs("2a2348 443c66 645c86 8a82a4 afa8bf d0cad4 ebe5e2 fffaf0")          # aqui a "madeira" do planeta é o mármore
VIME = hexs("2c1a2c 4c2e34 74483c a06c48 c8985c ecc888")
PEDRA = hexs("342e58 504a78 746d98 9a93b4 bcb5c8 d8d2da eee8e6 fffaf0")
FOLHA = hexs("2c2c48 40465a 5a6660 7c8864 a2a86c c8c880 e8e0a4")                     # oliveira
OURO = hexs("3a2030 6e4030 a86c34 dc9c40 f8c85c ffe898 fffbe0")
LUZ = hexs("8a3c28 d87030 ffac48 ffd878 fff4c0 fffff0")
VERM = hexs("38102c 641a40 943050 c04c60 e07c74 fcb494")
AZUL = hexs("141c4c 203c7c 3468ac 5498cc 8cc4e0 ccecf0")
VERDE = hexs("2c3450 445468 647c78 8ca488 b8c89c e4e8bc")
ROXO = hexs("24103c 3c1a60 5c2c88 8048ac a878cc d4b0e8")
CREME = hexs("5c4860 86707c b09a98 d6c2b0 f2e4cc fffaea")
TRACO = (22, 16, 38)
P = Palco(sys.argv[1], "feira", "NIMBARA, A FEIRA NAS NUVENS", 21, [58, 70, 130], [242, 232, 250])
MATS = {"madeira": (MADEIRA, .82, .10, .25), "vime": (VIME, .74, .08, .4), "tabua": (VIME, .70, .26, .4), "pedra": (PEDRA, .74, .08, .4), "folha": (FOLHA, .74, .06, .6), "ouro": (OURO, .72, .10, .2), "luz": (LUZ, .30, .62, .1), "corda": (CREME, .60, .10, .5),
        "verm": (VERM, .78, .06, .2), "azul": (AZUL, .78, .06, .2), "verde": (VERDE, .78, .06, .2), "roxo": (ROXO, .78, .06, .2), "creme": (CREME, .74, .12, .2), "amar": (OURO, .72, .16, .2), "barro": (VERM, .66, .12, .4), "escuro": (MADEIRA, .52, .0, .2)}
kw = dict(prof=60, passos=48, traco=TRACO)

# ================================================================ 1. céu do anoitecer, com a primeira estrela e uma lua grande
W, H = 520, 400; o = Tela(W, H, -260, -340, 11); X, Y = o.X, o.Y
v = 0.10 + np.clip((Y + 330) / 236, 0, 1.05) ** 1.35 * 0.86 + (fbm(X / 80, Y / 12, 13, 4) - 0.5) * 0.10; o.im[...] = np.dstack([dith(v, NOITE, 0.8), np.full((H, W), 255, np.uint8)])
rs = np.random.RandomState(4); est = (rs.rand(H, W) > 0.9972) & (Y < -190 - rs.rand(H, W) * 40); pinta(o.im, est, NOITE[8]); pinta(o.im, est & (rs.rand(H, W) > .7), NOITE[10])
for (cx, cy) in ((-150, -224), (92, -238), (188, -206)): pinta(o.im, (np.abs(X - cx - .5) + np.abs(Y - cy - .5)) < 1.5, NOITE[9]); pinta(o.im, (np.abs(X - cx - .5) < .6) & (np.abs(Y - cy - .5) < .6), NOITE[10])
r = np.hypot(X - 112, Y + 190); lua = r < 36; ux, uy = (X - 112) / 36, (Y + 190) / 36; cr = fbm(X / 9, Y / 9, 17, 3); placa = linha(fbm(X / 11, Y / 11, 19, 3) - .5, .8)
pinta(o.im, (r > 36) & (r < 47) & (bayer(H, W) < .42 * (47 - r) / 11), NOITE[8]); pinta(o.im, lua, dith(.80 - ux * .26 + uy * -.24 + (cr - .5) * .34 - (r / 36) ** 4 * .16, PEDRA[1:])); pinta(o.im, lua & placa, PEDRA[3])
for (a, b, c, d, e) in ((-.72, -.68, .34, .62, 1.5), (.34, .62, .86, -.30, 1.3), (.20, -.96, .52, -.16, 1.1), (-.52, .34, .28, .30, 1.1)):      # as três fendas de ouro do Orbe
    q_, _ = segmento(ux * 36 + (cr - .5) * 7, uy * 36 + (np.roll(cr, 9, 1) - .5) * 7, (a * 36, b * 36), (c * 36, d * 36), e, e); pinta(o.im, lua & (q_ < 1), dith(.62 + (cr - .5) * .9, OURO))
for (cx, cy, ex, sd) in ((-120, -150, 120, 21), (60, -166, 90, 23), (190, -142, 110, 25), (-20, -132, 160, 27)):       # tiras de nuvem fina
    m = fbm(X / 34, Y / 5, sd, 4) - .34 - np.hypot((X - cx) / ex, (Y - cy) / 13) * .30; pinta(o.im, m > 0, dith(v + .10 + np.clip(m, 0, .3), NOITE, .8))
P.camada("ceu", o.im, o.X0, o.Y0, 0.03, 0.2, -100)


def mar_de_nuvens(h, sd, esc, base, claro, topo):
    """faixa que emenda nas pontas: rolos de nuvem com a crista acesa pelo resto do sol"""
    W = 640; x, y = malha(W, h); alt = np.zeros((h, W)) + 1e3; v = np.zeros((h, W)); rs = np.random.RandomState(sd); im = vazio(W, h)
    L = sorted([(rs.uniform(0, W), topo + rs.uniform(0, 1) ** 1.3 * (h - topo), rs.uniform(9, 24) * esc) for _ in range(150)], key=lambda q: q[1])
    for (cx, cy, r) in L:
        dx = (x - cx + W / 2) % W - W / 2; d = np.hypot(dx / 1.35, y - cy) + (ruido(x / 5 % 128, y / 5, sd + 1, 128) - .5) * 3.5; m = d < r; k = claro - (y - cy) / r * .24 + dx / r * .05 - (cy / h) * .10; v = np.where(m, k, v); pinta(im, m, dith(v, NUVEM, .8)); b = m & (d > r - 1.3) & (y < cy); pinta(im, b, NUVEM[min(7, base)])
    im[y > h - 6] = [*NUVEM[2], 255]; return im


# ================================================================ 2. ilhas ao longe com casinhas de luz acesa
def templo(o, cx, by, w, h, cupula, sd, porta=False):
    """templinho de colunas: frontão ou cúpula dourada, vão aceso por dentro"""
    X, Y = o.X, o.Y; w = round(w); u = X - cx; dg = 2 if w > 9 else 1; corpo = (np.abs(u) < w) & (Y < by - dg) & (Y > by - h); pinta(o.im, corpo, dith(.30 + (Y - by + h) / h * .5 + o.gr * .4, LUZ[:4]))
    n = max(3, int(w / (3.0 if w > 9 else 2.2))); lg = 1.7 if w > 9 else 1.0
    for k in range(n + 1): c = -w + 2 * w * k / n; m = (np.abs(u - c) < lg) & (Y < by - dg) & (Y > by - h); pinta(o.im, m, dith(.74 - (u - c) / lg * .22, PEDRA)); pinta(o.im, m & (Y < by - h + 2), OURO[4])
    if porta: m = np.abs(u) < 2.8; pinta(o.im, m & corpo & (Y > by - h * .62), LUZ[4])
    for k in range(dg + 1): m = (np.abs(u) < w + 2 + k * 1.6) & (np.abs(Y - by + dg - k) < .6); pinta(o.im, m, PEDRA[6 - k])
    ar = (np.abs(u) < w + 1.6) & (Y <= by - h) & (Y > by - h - 2.4); pinta(o.im, ar, PEDRA[6]); pinta(o.im, borda(ar, 0, 1), PEDRA[3])
    if cupula: r = np.hypot(u / (w * .92), (Y - by + h + 2) / (w * .86)); m = (r < 1) & (Y <= by - h - 2); pinta(o.im, m, dith(.66 - u / w * .26 - (r > .8) * .06 - (np.floor(np.arcsin(np.clip(u / (w * np.sqrt(np.clip(1 - ((Y - by + h + 2) / (w * .86)) ** 2, .02, 1))), -1, 1)) * 3) % 2 == 0) * .10, OURO)); pinta(o.im, (np.abs(u) < .8) & (Y <= by - h - w * .86) & (Y > by - h - w * .86 - 4), OURO[5])
    else: alt = w * .52; m = (Y <= by - h - 2) & (Y > by - h - 2 - alt) & (np.abs(u) < (Y - (by - h - 2 - alt)) / alt * (w + 1.6)); pinta(o.im, m, dith(.80 - u / w * .16, PEDRA)); pinta(o.im, borda(m, -1, 0) | borda(m, 1, 0), OURO[4]); pinta(o.im, m & (np.hypot(u, (Y - by + h + 2 + alt * .38)) < alt * .2), ROXO[3])
def ilha(o, cx, ty, w, alt, sd, casas, ramp=PEDRA):
    X, Y = o.X, o.Y; u = (X - cx) / w; fundo = ty + alt * (1 - np.abs(u) ** 1.4) * (.7 + .6 * fbm(X / 7, X * 0, sd, 3)); m = (np.abs(u) < 1) & (Y > ty + (fbm(X / 9, X * 0, sd + 1, 2) - .5) * 3) & (Y < fundo)
    pinta(o.im, m, dith(.56 - (Y - ty) / alt * .42 + u * .10 + np.gradient(fbm(X / 6 + Y / 10, Y / 8, sd + 2, 3), axis=1) * 3, ramp)); g = m & (Y < ty + 3 + 3 * ruido(X / 3, X * 0, sd + 3)); pinta(o.im, g, dith(.62 + (fbm(X / 3, Y / 3, sd + 4, 2) - .5) * .7, FOLHA)); pinta(o.im, borda(m, 0, -1), FOLHA[5])
    veio = m & linha(fbm(X / 26 + sd, Y / 20, sd + 6, 3) - .5, .8) & (fbm(X / 24, Y / 20, sd + 7, 2) > .47) & (Y > ty + 5); pinta(o.im, veio, dith(.72 + o.gr, OURO))
    rs = np.random.RandomState(sd + 5)
    for i in range(casas): templo(o, cx + w * (-.62 + 1.24 * (i + .5) / casas) + rs.uniform(-2, 2), ty + 1, rs.uniform(5.5, 8.5), rs.uniform(9, 15), i % 3 == 1, sd + i)
for (nome, f, fy, z, kn, ls) in [("ilhas_longe", .05, .24, -98, .52, [(-214, -150, 34, 26, 101, 4), (-96, -168, 22, 18, 103, 3), (20, -146, 40, 26, 105, 5), (150, -160, 24, 20, 107, 2), (236, -140, 36, 28, 109, 4)]),
                                 ("ilhas", .10, .32, -95, .30, [(-256, -132, 44, 40, 121, 4), (-52, -140, 34, 34, 123, 3), (196, -134, 52, 44, 127, 5), (300, -160, 26, 26, 129, 2)])]:
    o = Tela(680, 220, -340, -260, 111)
    for q in ls: ilha(o, *q)
    nevoa(o.im, kn + np.clip((o.Y + 128) / 50, 0, 1) * .3, NUVEM[4]); P.camada(nome, o.im, o.X0, o.Y0, f, fy, z)
P.camada("nuvens_longe", mar_de_nuvens(74, 131, .62, 6, .74, 20), 0, -142, 0.07, 0.28, -97, vel=2)
P.camada("nuvens", mar_de_nuvens(86, 137, 1.0, 7, .66, 24), 0, -128, 0.13, 0.36, -93, vel=4)


# ================================================================ 3. balões de seda
def balao(P0, c1, c2, R, gomos=10):
    x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; a = np.arctan2(x, z) + .35; rr = np.hypot(x, z); yy = y / R; meia = np.interp(yy, [-1.45, -1.3, -.9, -.4, .1, .5, .8, .95, 1.0], [.20, .22, .50, .83, 1.0, .90, .62, .33, .0]) * R
    env = np.maximum(rr - meia * (1 + .035 * np.abs(np.sin(a * gomos / 2))), np.abs(y + R * .22) - R * 1.24) * .72; g = np.floor(a / (2 * np.pi) * gomos) % 2 == 0; fx = (np.abs(yy - .05) < .16); k_ = (a / (2 * np.pi) * gomos * 2) % 1; zz = ((np.abs(yy - .05) > .07) & (np.abs(yy - .05) < .115)) | ((np.abs(k_ - .5) < .18) & (np.abs(yy - .05) < .09))
    ces = caixa(P0, (0, -R * 2.05, 0), EX, EY, EZ, (R * .26, R * .17, R * .24), R * .05); bor = caixa(P0, (0, -R * 1.89, 0), EX, EY, EZ, (R * .30, R * .04, R * .28), .5); cs = np.min([capsula(P0, (sx * R * .24, -R * 1.9, sz * R * .2), (sx * R * .17, -R * 1.42, sz * R * .14), .5) for sx in (-1, 1) for sz in (-1, 1)], 0); fogo = ovo(P0, (0, -R * 1.62, 0), (R * .08, R * .13, R * .08))
    return [(env, c1), (F.pinta(env - .03, g & ~fx), c2), (F.pinta(env - .05, fx), "creme"), (F.pinta(env - .07, zz), "ouro"), (np.minimum(ces, cs), "vime"), (bor, "ouro"), (fogo, "luz"), (F.pinta(env - .06, (yy < -.95) & (z > 0)), "luz")]
def baloes(nome, R, cores, f, fy, z, kn, lugares, anda):
    for i, (c1, c2) in enumerate(cores):
        w, h = int(R * 2.5) // 2 * 2, int(R * 3.7); im = volume(lambda q: balao(q, c1, c2, R), w, h, w // 2, int(R * 1.15), MATS, prof=R * 1.4, passos=44, traco=TRACO, sd=141 + i); Q = []
        for q in range(8):                                                                          # sobe e desce 2 px, com a chama piscando
            b = np.roll(im, int(round(1.4 + 1.4 * np.sin(q / 8 * 2 * np.pi))), 0).copy(); b[:3] = 0 if R < 12 else b[:3]; Q.append(b)
        for b in Q: nevoa(b, kn, NUVEM[5])
        P.anim(f"{nome}_{i}", Q, 3, lugares[i], f, fy, z, anda)
baloes("balao_p", 11, [("roxo", "creme"), ("creme", "amar")], .08, .28, -96, .34, [[(-190, -236, 0), (30, -226, 4)], [(-90, -218, 2), (232, -240, 6)]], [2.2, -330, 330])
baloes("balao_m", 24, [("creme", "azul"), ("roxo", "amar")], .17, .44, -91, .14, [[(-250, -262, 0)], [(170, -240, 3)]], [4.5, -420, 420])

# ================================================================ 4. o cais do meio: ilhas com barraquinhas, pontes de corda e o povo
o = Tela(780, 230, -390, -260, 151); X, Y = o.X, o.Y; FM, FYM, YC = .28, .62, -122
ILH = [(-318, 66), (-136, 60), (66, 74), (276, 72)]
for i, (cx, w) in enumerate(ILH): ilha(o, cx, YC + 1, w, 52, 161 + i * 7, 0)
CAM = []
def ponte(xa, xb, cai):
    t = np.clip((X - xa) / (xb - xa), 0, 1); y0 = YC + cai * 4 * t * (1 - t); m = (X > xa) & (X < xb); vao = 1 - np.hypot((((X - xa) / (xb - xa) * 3) % 1 - .5) / .40, (Y - y0 - 20) / 15); cp = m & (Y > y0 - .5) & (Y < y0 + 20) & (vao < 0)
    pinta(o.im, cp, dith(.62 - (Y - y0) / 24 * .34 + (np.floor((Y - y0) / 4) % 2 == 0) * .05 + o.gr * .6, PEDRA)); pinta(o.im, borda(cp, 0, 1), PEDRA[1]); pinta(o.im, m & (np.abs(Y - y0) < .7), PEDRA[7]); pinta(o.im, cp & (np.abs(vao) < .13), OURO[3])
    pinta(o.im, m & (np.abs(Y - y0 + 7) < .8), PEDRA[6]); pinta(o.im, m & (Y < y0) & (Y > y0 - 7) & (np.floor(X) % 4 == 0), PEDRA[4]); cr_ = cp & (np.abs(X - xa - (xb - xa) * .62 - 5 * np.sin(Y / 3.1)) < .9); pinta(o.im, cr_, OURO[4])
    for s in np.linspace(0, 1, 9)[:-1]: CAM.append([round(xa + (xb - xa) * s), round(YC + cai * 4 * s * (1 - s))])
CAM.append([-384, YC]); CAM.append([-262, YC])
for (a, wa), (b, wb), cai in zip(ILH[:-1], ILH[1:], (7, 8, 7)): ponte(a + wa - 6, b - wb + 6, cai); CAM.append([b + wb - 8, YC])
def toldinho(o, cx, by, cor, larg=17):
    X, Y = o.X, o.Y; m = (np.abs(X - cx) < larg - 2) & (Y > by - 9) & (Y < by); pinta(o.im, m, dith(.5 + o.gr, MADEIRA)); pinta(o.im, m & (Y < by - 7), dith(.5 + ruido(X / 1.6, Y / 1.6, 7) * .6, [VERM, OURO, ROXO][int(cx) % 3])); pinta(o.im, (np.abs(np.abs(X - cx) - larg + 2) < .7) & (Y > by - 24) & (Y < by), MADEIRA[4])
    t = (np.abs(X - cx) < larg + (Y - by + 30) * .5 - 3) & (Y > by - 30) & (Y < by - 20 + 2 * np.abs(np.sin(X * .7))); l = np.floor((X - cx + 60) / 5) % 2 == 0; pinta(o.im, t, dith(.70 - (Y - by + 30) / 14 * .3, cor)); pinta(o.im, t & l, dith(.78 - (Y - by + 30) / 14 * .3, CREME)); pinta(o.im, borda(t, 0, 1), TRACO); pinta(o.im, np.hypot(X - cx, Y - by + 17) < 2.2, LUZ[4])
for (cx, w, h, cor, sd) in [(-350, 17, 26, 0, 1), (-316, 10, 20, 1, 2), (-162, 13, 24, 1, 3), (-106, 14, 20, 0, 4), (32, 11, 20, 0, 5), (102, 19, 28, 0, 6), (250, 12, 24, 1, 7), (314, 18, 26, 0, 8)]: templo(o, cx, YC + 1, w, h, cor, sd, True)
for (cx, cor) in [(-290, ROXO), (-134, AZUL), (66, OURO), (282, ROXO)]: toldinho(o, cx, YC + 1, cor, 13)
for (cx, sd) in [(-380, 1), (-82, 2), (136, 3), (218, 4), (344, 5)]:                                 # copas redondas
    pinta(o.im, (np.abs(X - cx) < 1.6) & (Y > YC - 22) & (Y < YC), MADEIRA[2])
    for (dx, dy, r) in [(-6, -22, 7), (6, -23, 7.5), (0, -30, 8)]: d = np.hypot(X - cx - dx, Y - YC - dy) + (fbm(X / 3, Y / 3, sd, 2) - .5) * 5; m = d < r; pinta(o.im, m, dith(.52 - (Y - YC - dy) / r * .25 - (X - cx - dx) / r * .12 + o.gr, FOLHA))
nevoa(o.im, .20 + np.clip((Y + 112) / 40, 0, 1) * .5, NUVEM[4]); P.camada("cais", o.im, o.X0, o.Y0, FM, FYM, -84)


def gente(sd):
    """um passante de 24x30 (pé em 12, 28), 12 quadros por 4 linhas: anda, parado, olhando a luta, vibrando. Mesmo formato do povo do Bosque"""
    rs = np.random.RandomState(sd); W, H = 24, 32; x, y = malha(W, H); pele = [hexs("7a4a3c b87c5c e0a880"), hexs("4a2c2c 7a4c3c a87452"), hexs("8c5c58 d09c84 f4ccac")][sd % 3]; roupa = [CREME, AZUL, CREME, ROXO, CREME, OURO][rs.randint(0, 6)]; ch = [CREME, AZUL, OURO, ROXO, OURO, VIME][rs.randint(0, 6)]; tipo = sd % 4; saia = sd % 2; cab = [VIME[0], VIME[2], CREME[1], OURO[2]][rs.randint(0, 4)]; mult = []
    for linha_ in range(4):
        L = []
        for q in range(12):
            im = vazio(W, H); fa = q / 12 * 2 * np.pi; sob = 0; anda = linha_ == 0; costas = linha_ >= 2
            if anda: sob = abs(np.sin(fa)) * .8
            elif linha_ == 3: sob = 2.2 * abs(np.sin(fa * 2))
            else: sob = .35 * np.sin(fa) + .35
            b = 28 - (sob if linha_ == 3 else 0); cy = 28 - sob
            for s in (-1, 1):
                dx = 3.4 * np.sin(fa) * s if anda else 1.6 * s; d, _ = segmento(x, y, (12, b - 9), (12 + dx, b - max(0, np.cos(fa) * s) * (1.6 if anda else 0)), 1.4, 1.2); pinta(im, d < 1, VIME[1] if s < 0 else VIME[2])
            lar = np.interp(y, [cy - 19, cy - 15, cy - 9, cy - (3 if saia else 7)], [1.8, 3.2, 2.8, 4.2 if saia else 3.0]); m = (np.abs(x - 12) < lar) & (y > cy - 19) & (y < cy - (3 if saia else 7)); pinta(im, m, dith(.62 - (x - 12) / 4 * .22 - (y - cy + 19) / 20 * .15, roupa)); pinta(im, m & (np.abs(y - cy + 10) < .6), OURO[3])
            for s in (-1, 1):
                if linha_ == 3: mao = (12 + s * 5, cy - 24 + 1.5 * np.sin(fa * 2))
                elif anda: mao = (12 - 3.6 * np.sin(fa) * s, cy - 9.5)
                else: mao = (12 + s * 3.6, cy - 9.5)
                d, _ = segmento(x, y, (12 + s * (1 if anda else 2.6), cy - 17), mao, 1.2, 1.0); pinta(im, d < 1, roupa[2 if s < 0 else 3]); pinta(im, np.hypot(x - mao[0], y - mao[1]) < 1.1, pele[1])
            hx = 12 + (.6 if anda else 0); m = np.hypot((x - hx) / 2.7, (y - cy + 21.5) / 3.0) < 1; pinta(im, m, cab if costas else pele[2]); pinta(im, m & (y < cy - 22.4), cab); pinta(im, m & (x < hx - .8), cab)
            if tipo == 0: k = (np.abs(x - hx) < 5.2) & (np.abs(y - cy + 23.6) < .9) | ((np.abs(x - hx) < 2.6) & (y > cy - 27) & (y < cy - 23)); pinta(im, k, ch[3]); pinta(im, k & (np.abs(y - cy + 23.6) < .9), ch[2])          # chapéu de aba
            elif tipo == 1: k = (np.hypot((x - hx) / 3.3, (y - cy + 22.4) / 3.2) < 1) & ((y < cy - 21.6) | (x < hx - 1)); pinta(im, k, ch[3])                              # lenço
            elif tipo == 2: pinta(im, np.hypot((x - 12 + (5 if anda else 0)) / 3.6, (y - cy + 14) / 4.4) < 1, dith(.5 - (y - cy + 14) / 9, VIME)) if anda or costas else None      # cesto nas costas
            if tipo == 3 and anda: k = np.hypot((x - hx) / 4.6, (y - cy + 27) / 2.3) < 1; pinta(im, k, dith(.6 - (y - cy + 27) / 5, VIME)); pinta(im, k & (y < cy - 27.4), OURO[4])                          # tabuleiro na cabeça
            im = F.contorna(im, TRACO); nevoa(im, .12, NUVEM[4]); L.append(im)
        mult.append(np.concatenate(L, 1))
    return np.concatenate(mult, 0)
N = 14; nomes = []
for i in range(N): P.tex(f"povo_{i:02d}.png", gente(i + 40)); nomes.append(f"povo_{i:02d}.png")
P.l["povo"] = [{"tex": nomes, "id": list(range(N)), "quadros": 12, "f": FM, "fy": FYM, "z": -83, "pe": [12, 29], "passo": 13, "vel": [6.5, 12], "qtd": [7, 9], "caminho": sorted(CAM), "ver": [[-250, 0], [-60, 0], [20, 0], [150, 0], [200, 0]]}]

# ================================================================ 5. frente: barracas, postes de lanterna e cordões de luz
def caixote(p, c, m): return caixa(p, c, EX, EY, EZ, m, .6)
def barraca(P0, listra, lista, kind):
    p = F.gira(F.gira(P0, 0, 10), 1, -16); x, y, z = p[..., 0], p[..., 1], p[..., 2]
    def col(cx, cz, al, r0): r = np.hypot(x - cx, z - cz); a = np.arctan2(x - cx, z - cz); return np.maximum(r - r0 - .45 * np.abs(np.sin(a * 5)) + y / al * .5, np.maximum(-y, y - al)) * .8
    def cap(cx, cz, al, r0): return np.minimum(caixa(p, (cx, al - 1.5, cz), EX, EY, EZ, (r0 + 1.6, 1.8, r0 + 1.6), .4), caixa(p, (cx, al - 5, cz), EX, EY, EZ, (r0 + .7, 1.2, r0 + .7), .4))
    post = np.minimum(np.min([col(s_ * 39, -15, 66, 2.4) for s_ in (-1, 1)], 0), np.min([col(s_ * 40, 15, 57, 3.3) for s_ in (-1, 1)], 0)); caps = np.min([cap(s_ * 40, 15, 57, 3.3) for s_ in (-1, 1)], 0)
    balc = np.minimum(caixote(p, (0, 13, 8), (37, 13, 9)), np.minimum(caixote(p, (0, 27, 9), (40, 1.8, 12)), caixote(p, (0, 1.5, 9), (39, 1.8, 11)))); rip = (np.abs(np.abs((x + 37) % 24.7 - 12.35) - 9.6) < .6) & (y > 5) & (y < 23) | ((np.abs(np.abs(y - 14) - 8.6) < .6) & (np.abs((x + 37) % 24.7 - 12.35) < 9.6))
    sd_ = len(kind) * 3.0; racha = (np.abs(x - 14 + sd_ - 6 * np.sin(y * .21 + sd_) - 2 * np.sin(y * .7)) < .9) | ((np.abs(y - 9 - (x + 12) * .35 - 1.6 * np.sin(x * .6)) < .8) & (x < 14 - sd_) & (x > -30))
    yt = 74 - (z + 20) * .42 - 2.2 * np.cos(x * .247) * 0; tol = np.maximum(np.maximum(np.abs(y - yt + 1.2 * np.cos(x / 83 * np.pi)) - 1.1, np.abs(x) - 45), np.abs(z - 1) - 22) * .8; bab = np.maximum(np.maximum(np.abs(z - 23) - 1, np.abs(x) - 45), np.maximum(y - 57, 48.5 + 3 * np.abs(np.sin(x * np.pi / 18)) * -1 + 1.5 - y)) * .7; pano_ = np.minimum(tol, bab); fa = np.floor((x + 180) / 9) % 2 == 0
    M = [(post, "madeira"), (caps, "ouro"), (balc, "madeira"), (F.pinta(balc - .04, rip & (y < 25)), "escuro"), (F.pinta(balc - .06, racha & (y < 25) & (z > 0)), "ouro"), (pano_, listra), (F.pinta(pano_ - .04, fa), lista)]; rs = np.random.RandomState(len(kind)); L = {}
    if kind == "frutas":
        for i in range(4):
            cx = -28 + i * 18.6; cor = ("verm", "amar", "roxo", "amar")[i]; ces = np.maximum(caixote(p, (cx, 32, 9), (8.2, 3.6, 9)), -caixote(p, (cx, 35, 9), (7, 4, 8))); L.setdefault("corda", []).append(ces); L.setdefault(cor, []).extend([bola(p, (cx + a * 4.4, 35.5 + (2.6 if b == 0 and abs(a) < 1 else 0), 9 + b * 5), 2.9) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    elif kind == "panos":
        for i, cor in enumerate(("roxo", "ouro", "azul", "creme", "verm")): cx = -30 + i * 15; L.setdefault(cor, []).append(np.maximum(np.maximum(np.abs(x - cx) - 5.6, np.abs(z - 15 - 1.3 * np.sin(x * 1.1 + i)) - .8), np.maximum(y - 57, 34 + 3 * (i % 2) - y)) * .7); L.setdefault(cor, []).append(capsula(p, (cx - 5, 31, 6 + (i % 2) * 6), (cx + 5, 31, 6 + (i % 2) * 6), 2.8))
    elif kind == "vasos":
        for i, (cx, h_, r_, cor) in enumerate([(-30, 15, 5, "azul"), (-15, 10, 5.5, "barro"), (0, 18, 4.6, "creme"), (15, 11, 6, "roxo"), (30, 16, 4.8, "barro")]): u = np.clip((y - 28.6) / h_, 0, 1); rr = r_ * np.interp(u, [0, .15, .45, .8, .92, 1], [.55, .85, 1.1, .55, .5, .8]); L.setdefault(cor, []).append(np.maximum(np.hypot(x - cx, z - 10) - rr, np.maximum(28.6 - y, y - 28.6 - h_)) * .75); L.setdefault("ouro", []).append(np.maximum(np.abs(np.hypot(x - cx, z - 10) - rr) - .8, np.abs(y - 28.6 - h_ * .5) - .8))
    else:
        for i, cx in enumerate((-30, -15, 0, 15, 30)): yy = 44 - (i % 2) * 6; L.setdefault("luz", []).append(ovo(p, (cx, yy, 14), (4.2, 5.2, 4.2))); L.setdefault("ouro", []).extend([capsula(p, (cx, yy + 5, 14), (cx, 56, 14), .6), ovo(p, (cx, yy + 5, 14), (2.8, 1.3, 2.8)), ovo(p, (cx, yy - 5, 14), (2.4, 1.2, 2.4))]); L.setdefault("luz", []).append(ovo(p, (cx + 6, 31.5, 8), (3, 3.4, 3)))
    return M + [(np.min(q, 0), k) for k, q in L.items()]
def poste(P0):
    x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; r = np.hypot(x, z); a = np.arctan2(x, z); fu = np.maximum(r - 4.3 - .5 * np.abs(np.sin(a * 5)) + y / 84 * 1.0, np.maximum(y - 80, 6 - y)) * .8; ba = np.min([caixa(P0, (0, 1.6, 0), EX, EY, EZ, (8, 1.8, 7), .3), caixa(P0, (0, 5, 0), EX, EY, EZ, (6.4, 1.8, 6), .5), caixa(P0, (0, 81, 0), EX, EY, EZ, (6.4, 1.8, 6), .4)], 0)
    vol = np.min([aro(P0, (s * 5, 78, 2), 2.0, 1.1, 2) for s in (-1, 1)] + [capsula(P0, (0, 86, 0), (s * 14, 89, 0), 1.2) for s in (-1, 1)] + [capsula(P0, (0, 82, 0), (0, 91, 0), 1.7), bola(P0, (0, 94, 0), 2.8)], 0); em = np.maximum(np.abs(r - 4.2) - 1.0, np.abs(y - 34 - 5 * np.sin(a * 1.0 + 1) - 1.6 * np.sin(a * 5)) - 1.0) * .8
    return [(np.minimum(fu, ba), "madeira"), (np.min([ovo(P0, (s * 14, 78, 0), (4.8, 6.2, 4.8)) for s in (-1, 1)], 0), "luz"), (np.min([vol, em] + [ovo(P0, (s * 14, 78 + t * 6.0, 0), (3, 1.4, 3)) for s in (-1, 1) for t in (-1, 1)] + [capsula(P0, (s * 14, 85, 0), (s * 14, 89, 0), .6) for s in (-1, 1)], 0), "ouro")]
def anfora(p, cx, cz, h_, r_, tomb=0):
    q = p - V(cx, 0, cz); q = F.gira(q - V(0, r_, 0), 2, 84) + V(0, h_ * .45, 0) if tomb else q; y = q[..., 1]; u = np.clip(y / h_, 0, 1); rr = r_ * np.interp(u, [0, .06, .30, .62, .78, .90, .95, 1], [.45, .40, .82, 1.0, .72, .34, .36, .52]); c = np.maximum(np.hypot(q[..., 0], q[..., 2]) - rr, np.maximum(-y, y - h_)) * .75
    al = np.min([capsula(q, (s * r_ * .32, h_ * .93, 0), (s * r_ * .92, h_ * .88, 0), .9) for s in (-1, 1)] + [capsula(q, (s * r_ * .92, h_ * .88, 0), (s * r_ * .80, h_ * .70, 0), .9) for s in (-1, 1)], 0); return c, al, (np.abs(u - .60) < .045) | (np.abs(u - .44) < .02)
def carga(P0):
    """tambor de coluna caído, emendado com ouro, e três ânforas"""
    p = F.gira(F.gira(P0, 0, 10), 1, 14); x, y, z = p[..., 0], p[..., 1], p[..., 2]; r = np.hypot(x + 12, z); a = np.arctan2(x + 12, z); tb = np.maximum(r - 12 - .8 * np.abs(np.sin(a * 7)), np.maximum(y - 17, -y)) * .8; ra = np.abs(y - 8 - 5 * np.sin(a * 1.4) - 1.4 * np.sin(a * 6)) < .9
    A, al1, f1 = anfora(p, 9, 4, 27, 7.5); B, al2, f2 = anfora(p, 22, -2, 21, 6.2); C, al3, f3 = anfora(p - V(0, 17, 0), -13, 0, 16, 4.8)
    return [(tb, "madeira"), (F.pinta(tb - .04, ra), "ouro"), (np.minimum(A, al1), "barro"), (F.pinta(A - .04, f1), "ouro"), (np.minimum(B, al2), "creme"), (F.pinta(B - .04, f2), "azul"), (np.minimum(C, al3), "azul"), (F.pinta(C - .04, f3), "ouro")]
o = Tela(940, 270, -470, -330, 201); X, Y = o.X, o.Y
B = [(-360, "roxo", "creme", "frutas"), (-206, "amar", "creme", "panos"), (228, "azul", "creme", "luzes"), (378, "roxo", "amar", "vasos")]
for i, (cx, a, b, k) in enumerate(B): o.cola(volume(lambda q: barraca(q, a, b, k), 124, 106, 62, 94, MATS, sd=211 + i, **kw), cx, -75, 62, 94)
cg = volume(carga, 64, 50, 32, 42, MATS, sd=221, **kw); o.cola(cg, -128, -74, 32, 42); o.cola(cg[:, ::-1], 148, -74, 32, 42); o.cola(cg, 460, -74, 32, 42)
pt = volume(poste, 46, 106, 23, 100, MATS, sd=223, **kw); PO = [-440, -286, -100, 112, 300, 446]
m = np.zeros(X.shape, bool)
k_ = (X + 470) % 88 - 44; fd = vazio(o.W, o.H); cai = Y + 93 - 8 * (1 - (((X + 426) % 88 - 44) / 44) ** 2); pinta(fd, np.abs(cai) < 1.5, dith(np.where(np.floor((X + Y) / 2) % 2 == 0, .72, .42), OURO))
pd = (np.abs(k_) < 5.2) & (Y > -92) & (Y < -72) | (np.abs(k_) < 7) & ((np.abs(Y + 94) < 2.2) | (np.abs(Y + 74) < 2.4)); pinta(fd, pd, dith(.70 - k_ / 7 * .24 + o.gr, MADEIRA)); pinta(fd, pd & (np.abs(k_ - 2 * np.sin(Y / 2.3) - (Y + 82) * .5) < .8), OURO[4]); pinta(fd, np.hypot(k_, Y + 100) < 3.6, dith(.66 - k_ / 8 - (Y + 100) / 9, OURO)); fd = F.contorna(fd, TRACO); q = o.im[..., 3] == 0; o.im[q] = fd[q]
for cx in PO: o.cola(pt, cx, -73, 23, 100)
LAMP = []
for a, b in zip(PO[:-1], PO[1:]):                                                                    # cordões de luz de poste a poste
    n = int((b - a) / 17); 
    t = np.clip((X - a) / (b - a), 0, 1); yy = -167 + 26 * 4 * t * (1 - t); fio = (X > a) & (X < b) & (np.abs(Y - yy) < .75); pinta(o.im, fio, OURO[1])
    for i in range(1, n):
        t0 = i / n; lx, ly = a + (b - a) * t0, -167 + 26 * 4 * t0 * (1 - t0) + 4; cor = [LUZ, LUZ, ROXO, LUZ, LUZ, AZUL][i % 6]; m = np.hypot((X - lx) / 2.7, (Y - ly) / 3.3) < 1; pinta(o.im, m, dith(.86 - (Y - ly) / 9, cor)); pinta(o.im, m & (np.hypot(X - lx + .8, Y - ly + 1) < 1), LUZ[5]); pinta(o.im, borda(m, 0, 1), cor[1]); LAMP.append((int(lx), int(ly)))
bd = (Y > -76) & (Y < -70); pinta(o.im, bd, dith(.46 + o.gr, MADEIRA)); pinta(o.im, borda(bd, 0, -1), MADEIRA[6]); pinta(o.im, bd & (Y > -71.5), MADEIRA[0])
P.camada("frente", o.im, o.X0, o.Y0, 0.5, 1.0, -60)
P.pulso("halo_poste", halo(64, (110, 66, 26)), [(cx + s * 14 - 32, -73 - 78 - 32) for cx in PO for s in (-1, 1)], 0.5, 1.0, -59, .55, .9, 3.4); P.pulso("halo_lamp", halo(26, (90, 56, 26), 1.3, 5), [(x_ - 13, y_ - 13) for (x_, y_) in LAMP[::2]], 0.5, 1.0, -59, .25, .85, 2.3); P.pulso("halo_lamp_b", halo(26, (90, 56, 26), 1.3, 5), [(x_ - 13, y_ - 13) for (x_, y_) in LAMP[1::2]], 0.5, 1.0, -59, .85, .25, 2.3); P.pulso("halo_barraca", halo(110, (84, 48, 18)), [(228 - 55, -118 - 55)], 0.5, 1.0, -59, .6, 1.0, 2.9)
Q = []; w, h = 30, 30; x, y = malha(w, h); r, a = np.hypot(x - 15, y - 15), np.arctan2(y - 15, x - 15)       # cata-ventos em cima dos toldos
for q in range(6):
    im = vazio(w, h); u = (a + r * .10 - q / 6 * np.pi / 3) / (np.pi / 3); g = u - np.floor(u); m = (r < 12) & (r > 1.2) & (g < .62 - r * .012); pinta(im, m, dith(.82 - g * .7, ROXO)); pinta(im, m & (np.floor(u) % 2 == 0), dith(.90 - g * .7, OURO)); pinta(im, r < 2, OURO[5]); Q.append(F.contorna(im, TRACO))
P.anim("catavento", Q, 9, [(-360 - 52, -168, 0), (-206 + 22, -166, 3), (378 + 24, -168, 2)], 0.5, 1.0, -58)
Q = []; w, h = 16, 40; x, y = malha(w, h)                                                              # bandeirolas nos postes
for q in range(8):
    im = vazio(w, h); t = y / h; on = 2.4 * np.sin(t * 5 - q / 8 * 2 * np.pi) * t; m = (np.abs(x - 8 - on) < 5.4) & (y > 1) & (y < h - 2 - 5 * (1 - np.abs(x - 8 - on) / 5.4)); pinta(im, m, dith(.60 + np.cos(t * 5 - q / 8 * 2 * np.pi) * .22, CREME)); pinta(im, m & (np.abs(np.abs(x - 8 - on) - 4.4) < 1.1), ROXO[2]); pinta(im, m & (np.abs(y - 27) < 1.6), ROXO[2]); pinta(im, m & (np.abs(y - 27) < .7) & (np.floor(x) % 3 != 0), OURO[4]); pinta(im, m & (np.hypot(x - 8 - on, y - 17) < 3), OURO[4]); pinta(im, m & (np.hypot(x - 8 - on, y - 17) < 1.4), CREME[4]); Q.append(F.contorna(im, TRACO))
P.anim("bandeira", Q, 7, [(cx - 8, -73 - 62, i * 3 % 8) for i, cx in enumerate(PO)], 0.5, 1.0, -58)

# ================================================================ 6. chão: tablado com o tapete redondo
X, Z = chao3d(); rs = np.random.RandomState(9); n2 = fbm(X / 12, Z / 18, 903, 3); n3 = fbm(X / 60, Z / 60, 905, 3)
L_ = 96.0; gx, gz = np.floor((X + 48) / L_).astype(int), np.floor((Z + 34) / L_).astype(int); ux, uz = ((X + 48) / L_) % 1 - .5, ((Z + 34) / L_) % 1 - .5; tom = rs.rand(97, 97)[gx % 97, gz % 97]; esc = (gx + gz) % 2 == 0; bd = .5 - np.maximum(np.abs(ux), np.abs(uz))
veia = fbm(X / 70 + tom * 60, Z / 60 + tom * 30, 907, 4); v = np.where(esc, .84, .58) + (tom - .5) * .12 + (n3 - .5) * .16 + (n2 - .5) * .08 - np.clip(Z, 0, 700) / 2600 - np.clip(.05 - np.abs(veia - .5), 0, 1) * 1.6; base = dith(v, MADEIRA, .6); base[bd * L_ < 1.8] = MADEIRA[2]; q = (bd * L_ >= 1.8) & (bd * L_ < 4.4) & ((ux < -.45) | (uz > .45)); base[q] = dith(v + .14, MADEIRA, .6)[q]
los = (np.abs(ux) + np.abs(uz) > .84); base[los] = dith(v * 0 + .50 + (n2 - .5) * .3, ROXO, .5)[los]                        # losangos roxos nos cantos
kin = linha(fbm(X / 150, Z / 170, 911, 4) - .5, 1.5) & (fbm(X / 190, Z / 190, 913, 2) > .47); base[kin] = dith(.62 + (n2 - .5) * 1.0, OURO, .5)[kin]; b_ = np.roll(kin, 1, 0) & ~kin; base[b_] = MADEIRA[2]      # emendas de ouro
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X); lum = (rs.rand(*X.shape) - .5) * .14 + (n2 - .5) * .22 + .03 * np.sin(X * 1.2) - np.clip(Z - 250, -250, 300) / 1700
def pano(m, ramp, c=.5): base[m] = dith(c + lum, ramp, .5)[m]
tp = R < 212; base[(R >= 212) & (R < 218)] = MADEIRA[0]; pano(tp, AZUL, .24); pano((R > 196) & (R < 212) & (np.floor(A / (2 * np.pi) * 120) % 2 == 0), OURO, .6)                                            # franja
pano((R > 150) & (R < 194), CREME, .66); pano((np.abs(R - 194) < 3.4) | (np.abs(R - 150) < 3.4), OURO, .66)
k = (A / (2 * np.pi) * 24) % 1; h_ = (R - 156) / 32; greca = ((h_ > 0) & (h_ < 1)) & ((h_ < .17) | (k < .12) | ((h_ > .83) & (k < .78)) | ((k > .66) & (k < .78) & (h_ > .34)) | ((h_ > .34) & (h_ < .51) & (k > .34) & (k < .78))); pano(greca, ROXO, .42); losa = np.full(R.shape, 9.0)      # grega roxa
pet = np.abs(np.cos(A * 4)) ** .8; flor = R < 58 + 74 * pet; pano(flor & (R > 34), OURO, .46); f2 = R < 50 + 60 * pet; pano(f2 & (R > 34) , CREME, .60); f3 = R < 42 + 42 * pet; pano(f3, ROXO, .46); pano(R < 40, OURO, .62); pano(R < 30, AZUL, .40); pano(R < 13, CREME, .8)
sulco = (np.abs(R - 58 - 74 * pet) < 3.2) & (R < 145) | (np.abs(losa - 1) < .13) | (np.abs(R - 188) < 1.9) | (np.abs(R - 156) < 1.9) | (np.abs(R - 35) < 2.4); qs = []
for cor in hexs("b07838 f0b850 ffe498 fffbe8"): q = base.copy(); q[sulco] = cor; qs.append(np.dstack([q, np.full(q.shape[:2], 255, np.uint8)]))
P.chao(qs)
W, H = 1100, 34; x, y = malha(W, H); k = np.clip(1 - y / H, 0, 1) ** 1.3 * (.35 + .9 * np.clip(fbm(x / 70, x * 0, 131, 3) - .3, 0, 1)); P.pulso("clarao", degraus(k, (84, 50, 22)), [(-550, -76)], 0.9, 1.0, -39, .6, .95, 3.4)

miudos(P, (LUZ[5], LUZ[4], LUZ[2], LUZ[1]), (LUZ[5], LUZ[3]))
P.l["vagalumes"] = [{"area": [-300, -200, 600, 110], "qtd": 12, "f": 0.4, "fy": 0.9, "z": -56}, {"area": [-260, -190, 520, 80], "qtd": 10, "f": 0.2, "fy": 0.6, "z": -86}]
P.l["brilhos"] = [[228, -120], [-206, -118], [198, -126], [258, -122], [-360, -110]]; P.fim()

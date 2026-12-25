"""Palco "O LAGO DOS REFLEXOS" (NOCTHERA): um lago que congelou tão depressa que o gelo guardou o que refletia. Placas de gelo em pé
fazem de espelho e mostram a luta de instantes atrás (scripts/espelho_palco.gd). Ao longe, a serra repetida no gelo e a torre dos vigias,
com a ampulheta parada. No chão, as rachaduras acendem nos golpes fortes. Tudo desenhado em código (original).
Formato: scripts/cenario_pixel.gd.      uso: python gerar_lago.py <pasta assets/cenarios>"""
import sys
from ferramentas import *

CEU = hexs("0a0c24 0e1432 141e44 1c2c58 26406e 345a84 4a7c9a 6ea2b2 9cc6c8")
ROCHA = hexs("0e1430 161e40 202c54 2c3e6a 3e5682 56749c 7698b6 a2c0d2")
NEVE = hexs("3a4c7c 5870a0 7c98c0 a4bed8 cadeec e8f4f8 ffffff")
GELO = hexs("0a1234 101c44 182a56 223c6a 305280 447098 6498b4 94c4d0 cceaea f4ffff")
FUNDO = hexs("080e2a 0c1636 122044 1a2c54 243c66 325078 46698c")          # dentro dos espelhos: escuro, para o reflexo aparecer
LUZ = hexs("1c4a78 2c80a4 4cc0cc 9cf0e4 f0fffa")                          # rachadura acesa
BRONZE = hexs("1a1630 2e2440 4c3a50 745860 a08470 ccb48c f0e0b8")
AREIA = hexs("5c4a70 94749c d0a8b0 f4dcc8")
TRACO = (10, 12, 34)
def quebrada(x, passo, sd):
    """linha de picos retos: pontos sorteados ligados por retas"""
    r = np.random.RandomState(sd); n = int(x.max() / passo) + 4; px = (np.arange(n) - 1) * passo + r.uniform(-.32, .32, n) * passo; py = r.uniform(0, 1, n) * .45 + (np.arange(n) % 2) * .55; return np.interp(x, px, py)


P = Palco(sys.argv[1], "lago", "O LAGO DOS REFLEXOS", 23, [20, 30, 68], [226, 238, 255])


def ceu():
    W, H = 640, 200; x, y = malha(W, H); v = np.clip(y / 168, 0, 1) ** 1.7 * 0.92 + (fbm(x / 90, y / 26, 3) - 0.5) * 0.16
    im = vazio(W, H); im[..., 3] = 255; im[..., :3] = dith(v, CEU, 0.9)
    r = np.random.RandomState(8)
    for i in range(170):      # estrelas: quase todas de 1 pixel, poucas em cruz
        a, b = r.randint(2, W - 2), int(r.rand() ** 1.5 * 140) + 2; c = CEU[8] if r.rand() < 0.3 else CEU[6]; im[b, a, :3] = c
        if i % 24 == 0: im[b, a, :3] = (244, 255, 255); im[b - 1, a, :3] = im[b + 1, a, :3] = im[b, a - 1, :3] = im[b, a + 1, :3] = CEU[6]
    # duas luas iguais, uma mais apagada: a segunda é a primeira de instantes atrás
    for cx, cy, R, k in ((488, 86, 20, 0), (437, 100, 20, 1)):
        d = np.hypot(x - cx, y - cy); m = d < R; s = 0.86 - 0.34 * np.clip(((x - cx) * .7 + (y - cy) * .6) / R, -1, 1) - (fbm(x / 7 - cx, y / 7 - cy, 21, 3) > 0.56) * 0.2
        h = np.clip(1 - (d - R) / 26, 0, 1) * (d >= R); q = h * (0.5 - 0.28 * k) > bayer(H, W); im[q & ~m, :3] = np.minimum(255, im[q & ~m, :3].astype(int) + (12, 20, 26))
        cor = dith(s, hexs("6c94b0 94bccc c0dce0 e4f4f0 ffffff") if k == 0 else hexs("1c2c58 26406e 345a84 44709a"), 0.6); pinta(im, m, cor)
    P.camada("ceu", im, -320, -262, 0.05, 0.15, -100)


def serra():
    """a serra e, abaixo da linha do gelo, a mesma serra de ponta-cabeça"""
    W, H = 640, 150; L = 116; x, y = malha(W, H); im = vazio(W, H)
    for sd, alt, base, ramp, k in ((5, 62, 30, ROCHA[1:6], 0.42), (17, 46, 10, ROCHA, 0.12)):
        c = np.arange(W) + 0.5; pico = quebrada(c, 47, sd) * 0.70 + quebrada(c, 15, sd + 1) * 0.22 + quebrada(c, 5, sd + 2) * 0.08
        topo = L - base - pico * alt; prof = y - topo[None, :]; m = (prof > 0) & (y < L)
        g = np.gradient(topo)[None, :]; g = np.roll(np.convolve(np.r_[g[0][-6:], g[0], g[0][:6]], np.ones(5) / 5, 'same')[6:-6][None, :], 0); torto = x + 9 * (fbm(x / 20, y / 12, sd + 9, 2) - .5) * np.clip(prof / 12, 0, 1); g = g[0][np.clip(torto.astype(int), 0, W - 1)]; lado_ = np.clip(-g * 0.30, -0.36, 0.36); veio = (fbm((x + prof * np.sign(g) * .9) / 16, prof / 30, sd + 4, 3) - 0.5) * 0.7
        v = 0.40 + lado_ * 0.85 + veio * 0.8 - prof / 260; v = np.where(m & (np.mod(torto * .5 + prof * np.sign(-g) * .35, 11) < 1.2), v - .10, v); pinta(im, m, dith(v, ramp, 0.6))
        neve = m & (prof < alt * .16 + pico[None, :] * alt * .22 + quebrada(c, 7, sd + 7)[None, :] * 9 + lado_ * 26); pinta(im, neve, dith(0.52 + lado_ * 0.9 + veio * 0.5, NEVE[:6] if k < 0.3 else NEVE[:4], 0.6))
        i2 = im.copy(); i2[~m, 3] = 0; nevoa(i2, k, CEU[5]); im[m] = i2[m]
    b = m = (y < L) & (y > L - 15); q = b & (im[..., 3] > 0) & ((y - (L - 15)) / 15 * 0.8 > bayer(H, W)); im[q, :3] = CEU[6]    # bruma no pé
    esp = im[:L][::-1][::2][:H - L]; n = esp.shape[0]; gy = np.arange(n)[:, None]                          # achatada: o gelo está quase de lado
    des = np.round(np.sin(gy * 1.1) * (gy / 14.0)).astype(int); xs = (np.arange(W)[None, :] + des) % W; esp = np.take_along_axis(esp, xs[..., None].repeat(4, 2), 1)
    f = im[L:L + n]; f[..., 3] = 255; f[..., :3] = dith(0.70 - gy / n * 0.45 + np.zeros((n, W)), CEU, 0.9); mm = esp[..., 3] > 0; f[mm, :3] = (esp[mm, :3] * 0.55 + CEU[2] * 0.45).astype(np.uint8)
    ris = (fbm(x[L:L + n] / 40, y[L:L + n] / 1.6, 31, 2) > 0.66); f[ris, :3] = CEU[7]; im[L - 1, :, :3] = CEU[8]; im[L - 1, :, 3] = 255
    P.camada("serra", im, -320, -110 - L, 0.16, 0.4, -92)


def torre():
    """a torre dos vigias: duas colunas de pedra com a ampulheta gigante no meio, a areia parada no ar"""
    T = Tela(120, 170, 0, 0, 40); x, y = T.x, T.y; cx = 60; im = T.im
    def peca(m, v, ramp): pinta(im, m, dith(v + T.gr, ramp, 0.5))
    base = (np.abs(x - cx) < 38 + (y - 146) * 0.5) & (y > 134); peca(base, 0.42 - (x - cx) / 130 - (np.mod(y, 7) < 1) * 0.22 - (np.mod(x + (y // 7) * 6, 13) < 1) * 0.16, ROCHA)
    for s in (-1, 1):
        c = cx + s * 29; m = (np.abs(x - c) < 6) & (y > 44) & (y < 136); peca(m, 0.46 - (x - c) / 17 - (np.mod(y, 11) < 1) * 0.25, ROCHA)
        for yy in (48, 88, 130): m = (np.abs(x - c) < 8) & (np.abs(y - yy) < 3); peca(m, 0.62 - (x - c) / 22 - (y - yy) / 12, BRONZE)
    for yy in (42, 132): m = (np.abs(x - cx) < 38) & (np.abs(y - yy) < 5); peca(m, 0.6 - (x - cx) / 110 - (y - yy) / 14, BRONZE)
    t = (y - 87) / 39; vid = np.abs(t) < 1; r = np.where(vid, 2.6 + 17 * np.sqrt(np.clip(1 - (np.abs(t) - 0.62) ** 2 / 0.40, 0, 1)) * np.clip(np.abs(t) * 2.2, 0, 1), 0); u = (x - cx) / np.maximum(r, 1)
    m = vid & (np.abs(u) < 1); peca(m, 0.30 + np.abs(u) ** 3 * 0.5 - u * 0.1, GELO[2:8])
    a = m & (np.abs(u) < 0.86) & (((t < 0) & (t > -0.52 + np.abs(u) * 0.10)) | ((t > 0.66 + np.abs(u) ** 1.6 * 0.24))); pinta(im, a, dith(0.62 - u * 0.4 + T.gr, AREIA, 0.6))
    pinta(im, m & (u > -0.74) & (u < -0.56) & (np.abs(t) > 0.25), GELO[9]); pinta(im, (np.abs(x - cx) < 1) & (np.abs(y - 100) < 1), AREIA[3])          # o grão que não cai
    tel = (y < 38) & (y > 10) & (np.abs(x - cx) < (y - 10) * 1.25 + 1); peca(tel, 0.40 - (x - cx) / 60 - (np.mod(y - np.abs(x - cx) * 0.3, 6) < 1) * 0.2, ROCHA); pinta(im, tel & (y < 15 + 9 * fbm(x / 5, y * 0, 9, 2) + np.abs(x - cx) * 0.62), dith(0.75 - (x - cx) / 90, NEVE, 0.6))
    for bx in range(24, 98, 5):      # pingentes de gelo
        c = 5 + int(9 * ruido(np.array([bx * .7]), np.array([2.]), 4)[0]); m = (np.abs(x - bx) < (1 - (y - 47) / c) * 1.6) & (y > 46) & (y < 47 + c); pinta(im, m, GELO[8])
    im2 = F.contorna(im, TRACO); nevoa(im2, 0.20, CEU[4]); P.camada("torre", im2, -222, -228, 0.30, 0.65, -86)
    P.pulso("grao", halo(26, (120, 200, 200), 1.5, 5), [(-175, -141)], 0.30, 0.65, -85, 0.25, 0.8, 4.2)


PLACAS = [(-398, 78, 104, 7), (-306, 50, 52, -6), (-106, 214, 130, 8), (126, 74, 62, -6), (222, 58, 88, 5), (300, 96, 112, -7)]       # x, largura, altura, inclinação


def espelhos():
    W, H = 800, 152; T = Tela(W, H, -400, -76 - 146, 60); x, y, X, Y = T.x, T.y, T.X, T.Y; CH = -73; im = T.im; masc = np.zeros((H, W), bool)
    for i, (px, lar, alt, inc) in enumerate(PLACAS):
        h = CH - Y; k = h / alt; esq = px + inc * k + (quebrada(y, 17, 70 + i) - 0.5) * 3; dir_ = px + lar + inc * 0.4 * k + (quebrada(y, 21, 90 + i) - 0.5) * 3
        u = (X - esq) / np.maximum(dir_ - esq, 1); r = np.random.RandomState(80 + i); n = max(4, lar // 26); pu = np.sort(np.r_[0, (np.arange(1, n) + r.uniform(-.38, .38, n - 1)) / n, 1]); pa = r.uniform(.84, .95, n + 1); pa[r.randint(1, n)] = 1.0; pa[0] = r.uniform(.60, .72); pa[-1] = r.uniform(.66, .78); topo = alt * np.interp(u, pu, pa)
        m = (u > 0) & (u < 1) & (h > -2) & (h < topo); dl = np.minimum((X - esq), (dir_ - X)); dt = topo - h; b = np.minimum(dl, dt)
        fund = 0.26 + 0.30 * k + (fbm(x / 34, y / 20, 100 + i, 3) - .5) * 0.5; dia = np.mod(X * 0.8 + Y * 1.0 + i * 37, 150); fund = fund + ((dia < 13) | ((dia > 19) & (dia < 23))) * 0.20       # luz da lua em diagonal, como em vidro
        pinta(im, m, dith(fund, FUNDO, 0.7))
        bisel = m & ((X - esq < 4 + 7 * quebrada(y, 19, 110 + i)) | (dir_ - X < 2 + 3 * quebrada(y, 23, 114 + i)) | (dt < 2 + 5 * quebrada(x, 14, 118 + i))); v = np.where(X - esq < 11, 0.62, np.where(dir_ - X < 5, 0.24, 0.48)) + (k - .5) * .16 + T.gr * 1.6; pinta(im, bisel, dith(v, GELO, 0.6)); pinta(im, m & ((X - esq < 1.3) | (dt < 1.3)), GELO[8]); pinta(im, m & (dir_ - X < 1.3), GELO[5])
        dentro = m & ~bisel; masc |= dentro
        r = np.random.RandomState(120 + i)
        for q in range(2):      # rachaduras que saem da beira
            a = np.array([px + lar * (0.08 if q else 0.9), CH - alt * r.uniform(.25, .7)]); ang = r.uniform(-.5, .5) + (0 if q else np.pi)
            for s in range(6):
                c = a + np.array([np.cos(ang), np.sin(ang)]) * r.uniform(5, 11); d, _ = segmento(X, Y, a, c, 0.8, 0.6); pinta(im, m & (d < 1), GELO[6 if s < 3 else 5]); a = c; ang += r.uniform(-.8, .8)
        cap = (u > -0.02) & (u < 1.02) & (h < topo + 2.5) & (h > topo - 4.5 * fbm(X / 9, X * 0 + i, 130 + i, 2) + 1) & (fbm(X / 26, X * 0 + 3 * i, 134 + i, 2) > .42); pinta(im, cap, dith(0.86 - (topo + 3 - h) / 16, NEVE, 0.6)); masc &= ~cap
    # neve amontoada e lascas no pé dos espelhos
    mont = 5 + 11 * fbm(X / 46, X * 0 + 2, 140, 3) ** 1.5 * 1.6; m = (CH + 3 - Y < mont) & (Y < CH + 4); pinta(im, m, dith(0.80 - (Y - (CH + 3 - mont)) / 17 + T.gr, NEVE, 0.6)); masc &= ~m
    r = np.random.RandomState(150)
    for i in range(26):
        a = r.uniform(-396, 396); hh = r.uniform(6, 20); la = r.uniform(2.5, 5); t = r.uniform(-.5, .5); h = CH + 3 - Y; k = h / hh; c = a + t * h; m = (k > 0) & (k < 1) & (np.abs(X - c) < la * (1 - k ** 1.6)); pinta(im, m, dith(np.where(X < c, 0.80, 0.46) + T.gr, GELO, 0.4)); masc &= ~m
    im2 = F.contorna(im, TRACO); P.camada("espelhos", im2, -400, -222, 0.5, 1.0, -60)
    q = vazio(W, H); q[masc] = 255; P.tex("espelhos_dentro.png", q)
    op = Y > -400; sup = im2[..., 3] > 0; pts = [(int(a) - 400, int(b) - 222) for b, a in zip(*np.nonzero(sup & ~masc & (T.Y < -100)))]; r.shuffle(pts); P.l["brilhos"] = [list(map(int, p)) for p in pts[:14]]
    P.l["espelho"] = {"atraso": 1.0, "dentro": "espelhos_dentro.png", "pos": [-400, -222], "f": 0.5, "z": -59, "pe": -75, "escala": 0.75}


def chao():
    X, Z = chao3d(); w, h = 1520, 116; r = np.random.RandomState(5); f = (-76 + np.arange(h) + .5 + 152) / 152; f = f[:, None]
    pts = np.stack([r.uniform(-1500, 1500, 210), r.uniform(-180, 720, 210)], 1); d1 = np.full((h, w), 1e9); d2 = d1.copy()
    A = X + 16 * (fbm(X / 40, Z / 40, 6, 2) - .5); B = Z + 16 * (fbm(X / 40 + 9, Z / 40, 7, 2) - .5)
    for a, b in pts: d = np.hypot(A - a, B - b); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    rac = d2 - d1; nuv = fbm(X / 170, Z / 120, 9, 4); fio = fbm(X / 260, Z / 9, 12, 3)
    v = 0.30 + (nuv - .5) * 0.75 + (1 - f) * 0.36 + (fio > 0.60) * 0.10; im = vazio(w, h); im[..., 3] = 255; im[..., :3] = dith(v, GELO[:8], 0.7)
    larg = 1.5 / np.maximum(f, .5) * (0.5 + 1.6 * fbm(X / 60, Z / 60, 14, 2)); gros = rac < larg * 2.4; pinta(im, gros, dith(v + 0.24, GELO[:9], 0.6)); fina = rac < larg; pinta(im, fina, GELO[7])
    bol = (ruido(X / 5, Z / 5, 18) > 0.93) & (nuv > .56) & (f[:, :1] > .7); pinta(im, bol, GELO[6])                                         # bolhas de ar presas
    neve = (fbm(X / 95 + 3, Z / 50, 22, 4) + (Z > 560) * (Z - 560) / 420) > 0.635; ant = np.roll(neve, 1, 0); pinta(im, neve, dith(0.62 + (nuv - .5) * 0.6, NEVE, 0.6)); pinta(im, neve & ~ant, NEVE[6]); pinta(im, ~neve & ant, GELO[1])
    # a ampulheta riscada no gelo, dentro de um anel: o sinal do lugar
    ZC = 150.0; u, t = X / 150, (Z - ZC) / 150; R = np.hypot(u, t); esp = 0.018 / np.sqrt(np.maximum(f, .5))
    sinal = (np.abs(R - 1) < esp) | (np.abs(R - 0.90) < esp * .6) | ((np.abs(np.abs(u) - np.abs(t)) < esp * 1.3) & (np.abs(t) < 0.62)) | ((np.abs(np.abs(t) - 0.62) < esp * 1.6) & (np.abs(u) < 0.64)); sinal &= fbm(X / 22, Z / 22, 25, 2) > 0.34
    pinta(im, sinal & ~neve, GELO[7]); qs = []
    perto = np.clip(1.25 - np.hypot(X / 620, (Z - 120) / 460), 0, 1)
    for n in range(4):      # 0 apagado; 1 a 3: a luz corre pelo sinal e depois pelas rachaduras
        q = im.copy()
        if n:
            k = n / 3; pinta(q, sinal & ~neve, LUZ[min(4, n + 1)]); ac = (rac < np.minimum(larg, 3.2) * (0.6 + 0.6 * k)) & ~neve & (perto * (0.35 + 0.75 * k) > bayer(h, w)); pinta(q, ac, LUZ[n]); pinta(q, ac & (rac < np.minimum(larg, 3.2) * .4), LUZ[n + 1])
            ha = (rac < np.minimum(larg, 3.2) * 6 * k) & ~ac & ~sinal & ~neve & (perto * k * .5 > bayer(h, w)); q[ha, :3] = np.minimum(255, q[ha, :3].astype(int) + (8, 34, 40))
        qs.append(q)
    P.chao(qs)


ceu(); serra(); torre(); espelhos(); chao()
W, H = 520, 26; x, y = malha(W, H); n = fbm(x * 8 / 520, y / 8, 200, 3, 8) * (1 - np.abs(y / H * 2 - 1)); im = vazio(W, H); pinta(im, n * 1.25 > bayer(H, W) * .55 + .33, CEU[6]); P.camada("bruma", im, 0, -122, 0.25, 0.6, -88, 5.0)
P.l["vitrine"] = -300; P.l["vagalumes"] = [{"area": [-300, -170, 600, 80], "qtd": 9, "f": 0.5, "fy": 1.0, "z": -57}]
miudos(P, [(244, 255, 255), (148, 196, 208), (68, 112, 152), (34, 60, 106)], [(255, 255, 255), (148, 220, 224)]); P.fim()

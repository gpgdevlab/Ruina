"""Palco "SALMARA, A PRAIA DAS CONCHAS" (SELVARA): a costa do reino afogado, de dia. Quando a maré baixa, as cúpulas de Valmaris aparecem
no horizonte e as ruínas dela ficam presas na areia. Em volta, as agulhas de pedra com musgo da serra e os mangues de folha dourada, parentes
do Bosque; no raso, ondas que quebram e recuam. O povo da praia mora em conchas gigantes. No chão, a areia marcada pelo vento cobre metade de um
mosaico antigo, e os sinais dele ainda acendem. Tudo desenhado em código (original).
Formato: scripts/cenario_pixel.gd.      uso: python gerar_praia.py <pasta assets/cenarios>"""
import sys
from ferramentas import *

CEU = hexs("2c5c94 3c74aa 508cbc 6aa4c8 88bad2 a6ccda c2dce0 dae8e4 f0f4ec")
NUVEM = hexs("7894b0 94acc2 b0c4d2 cad8de e0e8e8 f0f4ee fffefa")
MAR = hexs("10385c 164c70 1e6482 287c90 3a969c 56aea6 7cc6b4 a8dcc6 d6f0e0 ffffff")
PEDRA = hexs("282c38 3a404c 525a64 6e767c 8c9494 aab0aa c8ccc0 e8e8d8")
FOLHAO = hexs("4a2c1c 744818 a06c1c c89428 e4b840 f4d86c fff0a8")          # folha dourada do Bosque
MARM = hexs("1e3448 30505e 4a7078 6a9090 90b0a8 b8ccbc dce4d0 f8f6e6")      # mármore de Valmaris
MATO = hexs("16302c 224634 34603c 507c44 74984c 9cb45c c4cc7c e8e4a8")
AREIA = hexs("645a58 867668 a6927a c0aa8c d4c09e e4d4b4 f0e6cc fbf6e4")
MADEIRA = hexs("242028 3c343a 584a48 78645a 988470 b8a48c d4c6ac ece4d0")
CONCHA = hexs("5c3450 8a4c5e b86c6a dc9478 f2b88e fcd8b0 fff0d6 ffffff")
CONCHA2 = hexs("34386c 505c94 7486b8 9cb0d2 c0d2e2 dceaec f2faf2 ffffff")
ROSA = hexs("4c1c44 802c5c b8486c e07480 f4a496 ffd4bc")
OURO = hexs("4a2c1c 845020 c08434 e8b44c fcdc78 fff4b4")
VERM = hexs("4a1428 80202e b83434 dc5440 f48860 ffc494")
AZUL = hexs("14285c 20488c 306cb4 5098d4 88c8ec d0f0f8")
CREME = hexs("6c5c70 9c8c90 c4b4a8 e2d6c0 f8f0dc ffffff")
LUZ = hexs("a05828 e09038 ffc458 ffe690 fffad0")
TRACO = (34, 24, 44)
P = Palco(sys.argv[1], "praia", "SALMARA, A PRAIA DAS CONCHAS", 22, [84, 164, 232], [255, 252, 240])
MATS = {"concha": (CONCHA, .80, .10, .22), "concha2": (CONCHA2, .80, .10, .22), "tronco": (hexs("302e3c 484858 686a78 8a8e98 aeb2b4 d0d4cc eef0e4"), .74, .08, .5), "copa": (hexs("7c5220 946820 b0842a c89c38 dcb44c ecca68 f6e08c"), .92, .02, .35), "marm": (MARM, .80, .08, .4), "musgo": (MATO, .7, .08, .5), "madeira": (MADEIRA, .74, .08, .4), "pedra": (PEDRA, .78, .06, .4), "ouro": (OURO, .74, .12, .2), "luz": (LUZ, .3, .6, .1), "vela": (FOLHAO, .74, .12, .2), "creme": (CREME, .74, .14, .2), "azul": (MATO, .74, .1, .2),
        "corda": (MADEIRA, .5, .34, .4), "escuro": (hexs("2a1c34 3c2840 543a50 70505e"), .8, .1, .2), "folha": (MATO, .72, .14, .3), "rosa": (ROSA, .74, .12, .2), "casca": (PEDRA, .60, .14, .6)}
SOLL = (-.50, .74, .46); kw = dict(prof=60, passos=48, traco=TRACO, luz=SOLL)

# ================================================================ 1. céu de meio-dia com torres de nuvem, e o mar em faixas
W, H = 520, 400; o = Tela(W, H, -260, -340, 11); X, Y = o.X, o.Y; HOR = -128
v = .10 + np.clip((Y + 320) / 192, 0, 1.02) ** 1.25 * .86; o.im[...] = np.dstack([dith(v, CEU, .8), np.full((H, W), 255, np.uint8)])
for (cx, larg, alt, n, sd) in [(-176, 74, 82, 46, 21), (56, 52, 44, 26, 23), (196, 66, 104, 48, 25), (-40, 60, 22, 18, 27)]:      # cúmulos: bolas de baixo para cima, com a barriga azulada
    r_ = np.random.RandomState(sd); L = []
    for i in range(n): t = r_.rand() ** 1.3; L.append((cx + r_.normal(0, 1) * larg * .42 * (1 - t * .72), HOR - 6 - t * alt, (8 + r_.rand() * 13) * (1 - t * .35)))
    for (a, b, r) in sorted(L, key=lambda q: q[1]):
        d = np.hypot((X - a) / 1.15, Y - b) + (fbm(X / 5, Y / 5, sd + 1, 3) - .5) * 8; m = (d < r) & (Y < HOR + 2); pinta(o.im, m, dith(.72 - (Y - b) / r * .22 - (X - a) / r * .14 + (HOR - b) / alt * .14 + (fbm(X / 6, Y / 6, sd + 2, 2) - .5) * .2, NUVEM, .8))
m = (Y > HOR - 22) & (Y < HOR); nb = bayer(H, W) < np.clip((Y - HOR + 22) / 22, 0, 1) * .62; pinta(o.im, m & nb, CEU[7])
mar = Y >= HOR; p = np.clip((Y - HOR) / 62, 0, 1); esc = 1 / (p * 5 + .28); on = fbm(X * esc / 9 + 40, np.clip(Y - HOR, 0, 999) ** .62 * 2.1, 31, 3)
pinta(o.im, mar, dith(.14 + p ** .8 * .62 + (on - .5) * .30, MAR, .8)); pinta(o.im, mar & (Y < HOR + 1), MAR[5])
P.camada("ceu", o.im, o.X0, o.Y0, 0.03, 0.2, -100)
Q = []; w, h = 520, 30                                                                              # o sol faiscando no mar ao longe
for q in range(6):
    r_ = np.random.RandomState(40 + q); im = vazio(w, h)
    for i in range(80): a, b = int(np.clip(r_.normal(200, 105), 4, w - 10)), int(r_.rand() ** 1.4 * (h - 2)); L_ = 1 + int(b / 7 + r_.rand() * 2); im[b, a:a + L_] = [*MAR[9 if i % 3 else 8], 255]
    Q.append(im)
P.anim("faisca", Q, 5, [(-260, HOR + 2, 0)], 0.03, 0.2, -99)

# ================================================================ 2. as cúpulas de Valmaris fora d'água e as velas no horizonte
def cupulas(P0):
    x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; L, O, J = [], [], []
    for (cx, r, h_) in [(0, 22, 14), (-40, 10, 16), (39, 11, 13), (66, 6, 24), (-66, 6, 21), (-22, 5, 27), (22, 5, 26), (88, 8, 5), (-90, 9, 6)]:
        c = np.maximum(np.hypot(x - cx, z) - r * .90, np.maximum(y - h_, -y)); a = np.arctan2(x - cx, z); d = np.where(y > h_ - 1, (np.sqrt(((x - cx) / r) ** 2 + ((y - h_) / (r * 1.1)) ** 2 + (z / r) ** 2) - 1) * r, 60); L.append(np.minimum(c, d)); n_ = 5 if r > 9 else 3; O += [F.pinta(L[-1] - .04, (np.abs(np.sin(a * n_)) < .17) & (y > h_)), capsula(P0, (cx, h_ + r, 0), (cx, h_ + r * 1.4 + 3, 0), 1.2, .3), np.maximum(np.abs(np.hypot(x - cx, z) - r * .94) - 1, np.abs(y - h_) - 1)]; J.append(F.pinta(c - .05, (np.abs(((a * n_ * 2 / np.pi) % 1) - .5) < .2) & (np.abs((y - h_ + 5) % 8 - 2) < 1.8) & (y < h_ - 2) & (y > 3)))
    return [(np.min(L, 0), "cobre"), (np.min(O, 0), "ouro"), (np.min(J, 0), "luz")]
MATS["cobre"] = (hexs("143c4c 20586a 34787e 54988e 80b69c b0d0ac"), .74, .10, .3)
im = volume(cupulas, 206, 58, 103, 54, MATS, prof=30, passos=44, luz=SOLL, sd=45); nevoa(im, .30, CEU[6]); o = Tela(620, 90, -310, HOR - 60, 47); o.cola(im, -60, HOR + 3, 103, 54)
for (cx, yy, h_, cor) in [(86, HOR + 1, 12, FOLHAO), (100, HOR + 2, 8, CREME), (176, HOR + 1, 9, FOLHAO)]:      # velinhas
    X, Y = o.X, o.Y; m = (X > cx) & (X < cx + (Y - yy + h_) * .62) & (Y > yy - h_) & (Y < yy - 1); pinta(o.im, m, dith(.62 - (X - cx) / 10, cor)); pinta(o.im, (np.abs(X - cx - .5) < .6) & (Y > yy - h_ - 1) & (Y < yy), MADEIRA[1]); pinta(o.im, (np.abs(X - cx - 2) < 5) & (np.abs(Y - yy) < 1.1), MADEIRA[2])
P.camada("horizonte", o.im, o.X0, o.Y0, 0.05, 0.24, -98)
Q = []; w, h = 206, 8
for q in range(6):                                                                                  # espuma no pé das cúpulas
    x, y = malha(w, h); im = vazio(w, h); n_ = ruido(x / 5, y * 0 + q, 49, 0) + .3 * np.sin(q / 6 * 6.28 + x / 9); pinta(im, (np.abs(y - 3 - n_) < 1.1) & (n_ > .35), MAR[9]); pinta(im, (np.abs(y - 5.5 - n_) < .7) & (n_ < .55), MAR[7]); Q.append(im)
P.anim("espuma_longe", Q, 4, [(-60 - 103, HOR, 0)], 0.05, 0.24, -97)

# ================================================================ 3. arco de pedra com mata e cachoeira, e as pontas da enseada
o = Tela(760, 230, -380, -260, 61); X, Y = o.X, o.Y; BA = -96
def rocha(o, dentro, ramp=PEDRA, mato=.0):
    """preenche a máscara com falésia: fendas em pé, degraus e mata em cima. dentro: campo (> 0 é pedra)"""
    X, Y = o.X, o.Y; m = dentro > 0; fe = fbm(X / 9 + (fbm(X / 30, Y / 30, o.sd + 8, 2) - .5) * 4, Y / 34, o.sd + 5, 4); de = fbm(X / 40, Y / 8, o.sd + 6, 3); gx = np.gradient(fe, axis=1)
    pinta(o.im, m, dith(.56 + gx * -4.4 + (de - .5) * .5 + o.gr * .7 - np.clip((Y + 150) / 90, -.4, 1) * .14, ramp)); pinta(o.im, borda(m, 0, 1), ramp[0])
    topo = np.zeros(m.shape); b = borda(m, 0, -1); [topo.__setitem__(slice(None), np.maximum(topo, np.roll(b, k, 0) * (1 - k / 16))) for k in range(16)]; g = m & (topo * 1.1 + (fbm(X / 6, Y / 9, o.sd + 7, 3) - .5) * 1.5 > .50 - mato); pinta(o.im, g, dith(.40 + topo * .34 + (fbm(X / 3, Y / 3, o.sd + 9, 2) - .5) * .8, MATO)); return m
bd = (fbm(X / 15, Y / 15, 63, 4) - .5)
def agulha(cx, w, topo, incl=0.0): return np.where(Y < BA + 5, 1 - np.abs((X - cx - (Y + 100) * incl) / (w * (1 + (Y - topo) / 170))) - np.clip(topo + 9 - Y, 0, 99) / 11 + bd * .85, -1)
for (cx, w, topo, inc) in [(-300, 30, -236, .04), (-128, 15, -206, -.06), (-104, 9, -176, 0), (66, 11, -184, .05), (318, 34, -226, 0)]: rocha(o, agulha(cx, w, topo, inc), mato=.10)
nevoa(o.im, .46, CEU[6]); arco = np.minimum(1 - np.hypot((X - 176) / 84, (Y + 92) / 104) + bd * .34, np.maximum(np.hypot((X - 182) / 40, (Y + 84) / 66) - 1 - bd * .3, 0) - .01); rocha(o, np.where(Y < BA + 6, arco, -1), mato=.14)
for (cx, w, topo, inc) in [(-226, 33, -222, .05), (-180, 14, -168, -.05), (262, 20, -190, .04)]: rocha(o, agulha(cx, w, topo, inc), mato=.14)
nevoa(o.im, .14 + np.clip((Y + 126) / 34, 0, 1) * .30, CEU[7]); P.camada("falesia", o.im, o.X0, o.Y0, 0.13, 0.36, -92)
def cascata(w, h, sd, n=8):
    Q = []; x, y = malha(w, h)
    for q in range(n):
        y2 = y - q / n * 64; u = (x - w / 2) / (w / 2 - 2) / (.7 + .3 * y / h); f = ruido(y2 / 8, x / 1.7, sd, 8); im = vazio(w, h); m = (np.abs(u) < 1 - .2 * f) & ((f > .22) | (np.abs(u) < .5)); pinta(im, m, dith(.72 + (f - .5) * .8 - np.abs(u) * .12, MAR[4:])); pe = np.hypot((x - w / 2) / (w * .5), (y - h + 3) / 4) + (ruido(x / 3 + q * 3, y / 3, sd + 3) - .5) < 1; pinta(im, pe, MAR[9]); Q.append(im)
    return Q
P.anim("cascata", cascata(18, 74, 71), 10, [(226, -170, 0)], 0.13, 0.36, -91); P.anim("cascata_p", cascata(10, 58, 73), 10, [(-240, -156, 3)], 0.13, 0.36, -91)

# ---- jangadas de vela listrada passando na enseada
def jangada(P0, cor):
    x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; casco = np.min([capsula(P0, (-20, 3 + abs(k) * .4, k * 4), (17, 3 + abs(k) * .4, k * 4), 2.2) for k in (-1, 0, 1)] + [capsula(P0, (17, 3, 0), (24, 7, 0), 2.2, 1.0)], 0); mst = np.minimum(capsula(P0, (-2, 4, 0), (-4, 50, 0), 1.2, .8), capsula(P0, (-6, 9, 1), (20, 13, 3), .9)); t = np.clip((y - 9) / 41, 0, 1); fr = 20 * (1 - t) * (1 - .25 * np.sin(t * np.pi)) + 1; vz = 5 * np.sin(np.clip((x + 3) / 24, 0, 1) * np.pi) * (1 - t); vela = np.maximum(np.maximum(np.abs(z - vz) - .9, np.maximum(-3 - x, x + 3 - fr)), np.maximum(9 + x * .16 - y, y - 48)) * .7
    return [(casco, "madeira"), (mst, "corda"), (vela, cor), (F.pinta(vela - .03, (np.abs((y - 9 - (x + 3) * .9) % 9 - 4.5) < .7) | (x < -1.8)), "madeira")]
for i, (cor, lugares, an) in enumerate([("vela", [(-170, -166, 0)], [6.0, -430, 430]), ("creme", [(110, -158, 2)], [-4.5, -430, 430])]):
    im = volume(lambda q: jangada(q, cor), 64, 62, 28, 54, MATS, prof=20, passos=44, traco=TRACO, luz=SOLL, sd=81 + i); im = im if an[0] > 0 else im[:, ::-1].copy(); Q = []
    for q in range(8):
        b = np.zeros_like(im); s_ = int(round(1 + np.sin(q / 8 * 6.283))); b[s_:] = im[:62 - s_]; x, y = malha(64, 62); esp = (y > 54 + .8 * np.sin(x / 4 + q / 8 * 6.283)); b[esp] = 0; pinta(b, (np.abs(y - 54.5 - .8 * np.sin(x / 4 + q / 8 * 6.283)) < .8) & (np.abs(x - 32) < 24), MAR[9]); nevoa(b, .10, CEU[6]); Q.append(b)
    P.anim(f"jangada_{i}", Q, 5, lugares, 0.16, 0.42, -90, an)

# ================================================================ 4. as ondas: três fileiras que andam até a areia, quebram e recuam
def onda(h, sd, n, avan, forte):
    """emenda nas pontas (320 px). avan: quantas linhas ela anda para baixo na volta inteira"""
    W = 320; x, y = malha(W, h); Q = []; cr = (ruido(x / 20, y * 0, sd, 16) - .5) * 5 + (ruido(x / 8, y * 0, sd + 1, 40) - .5) * 2.4
    for q in range(n):
        t = q / n; pos = 3 + avan * t + cr; forca = np.sin(np.pi * min(1, t * 1.15)) if t < .87 else max(0, (1 - t) / .13) * .35; im = vazio(W, h); d = y - pos; alt = 2 + 5.5 * forca * forte
        par = (d > 0) & (d < alt); pinta(im, par, dith(.30 + d / alt * .32 + (ruido(x / 6, y / 2 + q, sd + 2, 53) - .5) * .2, MAR[1:8]))
        nn = ruido(x / 4, (y + q * 1.3) / 2.2, sd + 3, 80); esp = (d > -1.6 - forca * 1.3) & (d < .8 + 3.4 * max(0, t - .35) * forte) & (nn > .30 - .25 * forca); pinta(im, esp & (forca > .12), MAR[9]); ras = (d < 0) & (d > -9 * max(0, t - .3)) & (nn > .70); pinta(im, ras, MAR[8]); pinta(im, par & (d > alt - 1.1), MAR[8 if t > .5 else 6]); Q.append(im)
    return Q
TIL = [(-640, 0), (-320, 0), (0, 0), (320, 0)]
def trecho(nome, h, sd, n, avan, forte, fps, y0, f, fy, z, fase): P.anim(nome, onda(h, sd, n, avan, forte), fps, [(x_, y0, fase) for x_, _ in TIL], f, fy, z)
trecho("onda_a", 16, 91, 12, 5, .5, 5, -112, .20, .50, -88, 0); trecho("onda_b", 20, 95, 12, 8, .8, 5, -105, .30, .64, -86, 5)
# a beira: areia molhada com a lâmina de espuma que sobe e desce
W, H = 320, 34; x, y = malha(W, H); Q = []; cr = (ruido(x / 26.667, y * 0, 101, 12) - .5) * 9 + (ruido(x / 10, y * 0, 103, 32) - .5) * 3
for q in range(16):
    t = q / 16; al = 8 + 13 * (.5 - .5 * np.cos(2 * np.pi * t)) ** .8 + cr; im = vazio(W, H); im[...] = np.dstack([dith(.50 + (ruido(x / 5, y / 2, 105, 64) - .5) * .25 + y / H * .24, AREIA), np.full((H, W), 255, np.uint8)]); mol = y < 24 + cr; pinta(im, mol, dith(.20 + (ruido(x / 6, y / 2, 107, 53) - .5) * .22 + y / H * .28, AREIA)); refl = mol & (np.abs(y - al - 4) < 2.5) & (ruido(x / 9, y, 109, 36) > .55); pinta(im, refl, MAR[7])
    ag = y < al; pinta(im, ag, dith(.62 + y / 30 * .30 + (ruido(x / 7, (y + q) / 2, 111, 46) - .5) * .4, MAR[2:9])); nn = ruido(x / 4, y / 2 + q * .6, 113, 80); esp = (d := al - y) ; m = (esp > -.2) & (esp < 1.6 + 2.6 * nn); pinta(im, m, MAR[9]); teia = ag & (np.abs(nn - .5) < .055) & (esp < 13); pinta(im, teia, MAR[8]); Q.append(im)
P.anim("beira", Q, 5, [(x_, -98, 0) for x_ in (-640, -320, 0, 320)], .42, .86, -84)

# ================================================================ 5. frente: conchas-casa, árvores-leque, jangada na areia, redes
def caracol(P0, cor, R=34, voltas=3.6):
    """concha em espiral deitada de lado: casa com porta na boca, janelas acesas e chaminé"""
    p = F.gira(F.gira(P0, 1, -30), 0, 6); q = p - V(0, R * .92, 0); r = np.hypot(q[..., 0], q[..., 1]) + 1e-3; a = np.arctan2(q[..., 1], q[..., 0]); d = np.full(r.shape, 1e3); fx = np.zeros(r.shape); b = np.log(2.35) / (2 * np.pi)
    for k in range(-1, 5):                                                                         # espiral logarítmica: o tubo mais próximo entre as voltas
        th = -a + 2 * np.pi * k; ok = (th > -.55) & (th < voltas * 2 * np.pi); c = R * .70 * np.exp(-b * th); tubo = c * .505; zc = th * R * .030; e = np.hypot((r - c) , (q[..., 2] - zc) * .80) - tubo - .9 * np.sin(th * 13) * np.exp(-b * th); e = np.where(ok, e, 1e3); m = e < d; d = np.where(m, e, d); fx = np.where(m, th, fx)
    boca = V(R * .70 * np.exp(b * .55) * np.cos(.55), R * .92 + R * .70 * np.exp(b * .55) * np.sin(.55), 0)
    return p, d * .72, fx, boca
def casa(P0, cor):
    p, d, th, boca = caracol(P0, cor); x, y, z = p[..., 0], p[..., 1], p[..., 2]; corpo = np.maximum(d, -y); faixa = (np.sin(th * 13) > .55); po = np.maximum(np.where(y > 17, np.hypot(x - 14, y - 17) - 9, np.abs(x - 14) - 9), np.maximum(-y, np.abs(z - 19) - 5)); batente = np.maximum(np.abs(np.where(y > 17, np.hypot(x - 14, y - 17) - 9.5, np.abs(x - 14) - 9.5)) - 2, np.maximum(-y, np.abs(z - 20) - 6)); jan = [(-15, 24, 5), (-2, 45, 4), (-22, 44, 3)]
    return [(corpo, cor), (F.pinta(corpo - .04, faixa), "ouro" if cor == "concha2" else "rosa"), (po, "madeira"), (F.pinta(po - .04, (np.abs(np.abs(x - 14) - 4.4) < .6)), "escuro"), (batente, "creme"), (F.pinta(corpo - .07, np.min([np.hypot(x - a, y - b) - r for a, b, r in jan], 0) < 0), "luz"), (F.pinta(corpo - .06, np.min([np.abs(np.hypot(x - a, y - b) - r - .8) for a, b, r in jan], 0) < 1.0), "madeira"), (capsula(p, (-6, 52, -4), (-8, 72, -4), 3.0, 3.4), "casca"), (np.maximum(caixa(p, (16, 1.5, 28), EX, EY, EZ, (13, 1.6, 6), .5), -y - 1), "madeira")]
def turbante(P0, cor, h_=72, r0=19):
    """concha em torre (búzio comprido) de pé"""
    p = F.gira(P0, 1, 20); x, y, z = p[..., 0], p[..., 1], p[..., 2]; t = np.clip(y / h_, 0, 1); x = x - 9 * t ** 2.2 - 2; a = np.arctan2(x, z); f = (y / 15.0 * (1 + t * .9) + a / (2 * np.pi)) % 1; r = r0 * (1 - t) ** .74 * (.80 + .26 * np.sin(f * 3.1415) ** .7) + .4; d = np.maximum(np.maximum(np.hypot(x, z) - r, -y), y - h_) * .62; po = (np.where(y > 13, np.hypot(x - 1, y - 13) - 6, np.abs(x - 1) - 6) < 0) & (z > 0); ba = (np.abs(np.where(y > 13, np.hypot(x - 1, y - 13) - 7.4, np.abs(x - 1) - 7.4)) < 1.4) & (z > 0) & ~po; ja = np.hypot(x + 2, y - 36) < 3.4
    return [(d, cor), (F.pinta(d - .03, f > .86), "rosa" if cor == "concha" else "ouro"), (F.pinta(d - .06, po), "escuro"), (F.pinta(d - .06, ba), "madeira"), (F.pinta(d - .06, ja & (z > 0)), "luz")]
def arvore(P0, sd=1, incl=10):
    """mangue gigante: raízes em arco fincadas na areia, tronco claro retorcido e a copa de folha dourada em andares"""
    r_ = np.random.RandomState(sd); p = P0 + V(1.6, 0, 1.6) * np.sin(P0[..., 1:2] * .11 + sd) * np.array([1, 0, .6], np.float32); C = [capsula(p, (0, 34, 0), (incl * .4, 74, 0), 6.5, 4.6), capsula(p, (incl * .4, 74, 0), (incl, 108, 0), 4.6, 3.0)]
    for i in range(7): a = i / 7 * 6.283 + .4; R = 21 + r_.rand() * 8; C += [capsula(p, (0, 40 - i % 3 * 5, 0), (np.cos(a) * R * .62, 25, np.sin(a) * R * .62), 3.0, 2.3), capsula(p, (np.cos(a) * R * .62, 25, np.sin(a) * R * .62), (np.cos(a) * R, -2, np.sin(a) * R), 2.3, 1.7)]
    L = [(incl, 118, 0, 27, 14)]
    for i in range(7): a = i / 7 * 6.283 + sd; R = 25 + r_.rand() * 11; h_ = 84 + r_.rand() * 26; f = (np.cos(a) * R + incl, h_, np.sin(a) * R * .7); C.append(capsula(p, (incl * .6, h_ - 17, 0), f, 2.6, 1.4)); L.append((*f[:1], h_ + 5, f[2], 17 + r_.rand() * 7, 8.5 + r_.rand() * 3))
    tr = np.min(C, 0) - .6 * F.ruido(P0[..., 0] * .5 + P0[..., 2] * .5, P0[..., 1] * .16, 3); ru = F.ruido(P0[..., 0] * .34 + P0[..., 2] * .2, P0[..., 1] * .42, 5) * 4.6 + F.ruido(P0[..., 0] * .8, P0[..., 1] * .8 + P0[..., 2] * .5, 7) * 2.2; co = np.min([ovo(P0, (a, b, c), (r, h, r * .8)) for a, b, c, r, h in L], 0) - ru + 2.6; co = np.maximum(co, 78 - P0[..., 1] - 3 * np.sin(P0[..., 0] * .5)) * .6
    return [(np.maximum(tr, -P0[..., 1] - 3) * .85, "tronco"), (co, "copa"), (F.pinta(tr * .85 - .04, (P0[..., 1] < 17 + 5 * np.sin(P0[..., 0] * .4))), "musgo")]
def barco(P0):
    """jangada puxada para a areia, com a vela enrolada e o remo"""
    p = F.gira(F.gira(P0, 0, 16), 1, -14); p = F.gira(p, 2, 4); x, y, z = p[..., 0], p[..., 1], p[..., 2]; u = np.clip(np.abs(x) / 46, 0, 1); lar = 11.5 * np.sqrt(np.clip(1 - u ** 2.4, 0, 1)); fu = 1 + 11 * u ** 3; b = np.maximum(np.maximum(np.abs(z) - lar * np.clip((y - fu + 6) / 12, .2, 1), fu - y), y - 15 - 9 * u ** 3) * .6; oco = np.maximum(np.maximum(np.abs(z) - lar * np.clip((y - fu + 6) / 12, .2, 1) + 1.8, fu + 2.4 - y), np.abs(x) - 43) * .6; b = np.maximum(b, -oco); fr = np.abs(y - 11 - 9 * u ** 3) < 1.0
    return [(b, "tronco"), (np.min([aro(p, (s * 48, 29, 0), 4.2, 1.7, 2) for s in (-1, 1)], 0), "ouro"), (F.pinta(b - .04, fr), "ouro"), (F.pinta(b - .05, np.abs(y - 15 - 9 * u ** 3) < 1.2), "madeira"), (np.min([caixa(p, (c, 11, 0), EX, EY, EZ, (2.6, 1, 10), .4) for c in (-20, 6, 26)], 0), "madeira"), (capsula(p, (-34, 18, 3), (30, 21, 5), 1.4), "corda"), (capsula(p, (-26, 21, 4), (22, 23, 6), 3.6, 3.0), "vela"), (np.minimum(capsula(p, (8, 14, 12), (52, 30, 12), 1.1), ovo(p, (55, 31, 12), (6, 3.2, 1.2))), "madeira")]
def secador(P0):
    """varal de rede com boias e lampião de búzio"""
    p = F.gira(P0, 1, 16); x, y, z = p[..., 0], p[..., 1], p[..., 2]; po = np.min([capsula(p, (-30, 0, 0), (-28, 52, 0), 1.9), capsula(p, (30, 0, 0), (28, 52, 0), 1.9), capsula(p, (-30, 48, 0), (30, 48, 0), 1.3)], 0); yy = 47 - 5 * np.cos(x / 28 * np.pi / 2) * 0; ca = 16 + 7 * np.cos(x / 9.0); g = np.minimum(np.abs((x + y) % 6 - 3), np.abs((x - y) % 6 - 3)); rede = np.maximum(np.maximum(np.maximum(g - .55, np.abs(z - 1.5 * np.sin(x / 6)) - .7), np.abs(x) - 27), np.maximum(y - 48, ca - y)) * .6
    return [(po, "madeira"), (rede, "corda"), (np.min([bola(p, (a, 48 - 5, 3), 3.4) for a in (-20, 6)], 0), "vela"), (np.min([bola(p, (a, 47 - 6, 3), 3.4) for a in (-6, 20)], 0), "creme")]
def ruina(P0):
    """pedaço de Valmaris encalhado: duas colunas, um arco pela metade e cracas"""
    p = F.gira(F.gira(P0, 1, 18), 2, 4); x, y, z = p[..., 0], p[..., 1], p[..., 2]
    def col(cx, al): r = np.hypot(x - cx, z); a = np.arctan2(x - cx, z); return np.minimum(np.maximum(r - 6 - .6 * np.abs(np.sin(a * 6)), np.maximum(y - al - 2.5 * np.sin(x * .9 + z), -y - 4)) * .8, caixa(p, (cx, 2, 0), EX, EY, EZ, (9, 3, 9), .6))
    c = np.minimum(col(-24, 58), col(24, 37)); ca = caixa(p, (-24, 60, 0), EX, EY, EZ, (9, 3, 9), .6); r = np.hypot(x, y - 60); arc = np.maximum(np.maximum(np.abs(r - 25) - 5, np.abs(z) - 6), np.maximum(58 - y, x - 9 + 3 * np.sin(y * .7))) * .8; ou = np.maximum(np.maximum(np.abs(r - 25) - 1.2, np.abs(z) - 6.8), np.maximum(60 - y, x - 6)) * .8; mu = F.ruido(x * .16, y * .13 + z * .1, 5) + np.clip(1 - y / 26, 0, 1) * .5
    t = np.min([c, ca, arc], 0) - .5 * F.ruido(x * .5, y * .5 + z * .4, 3); return [(t, "marm"), (ou, "ouro"), (F.pinta(t - .05, mu > .86), "musgo"), (np.min([ovo(p, (a, b, 6), (2.2, 2.2, 2)) for a, b in [(-27, 9), (-22, 13), (-26, 17), (22, 8), (27, 12), (23, 15), (-20, 7)]], 0), "creme")]
def lampiao(P0):
    x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; t = np.clip((y - 40) / 17, 0, 1); a = np.arctan2(x, z); bz = np.maximum(np.maximum(np.hypot(x, z) - 7.6 * np.sin(np.clip(t * .86 + .14, 0, 1) * 3.1415) ** .7 - .8 * np.abs(np.sin(a * 4)), 40 - y), y - 57) * .7; return [(np.min([capsula(P0, (0, 0, 0), (0, 38, 0), 2.2, 1.7), capsula(P0, (-5, 38, 0), (5, 38, 0), 1.4)], 0), "madeira"), (bz, "luz"), (np.min([ovo(P0, (0, 40, 0), (4.6, 1.4, 4.6)), ovo(P0, (0, 57, 0), (3.2, 1.6, 3.2)), bola(P0, (0, 60, 0), 1.7)], 0), "ouro"), (F.pinta(bz - .03, np.abs(np.sin(a * 4)) < .16), "rosa")]
def tufos(P0): return [(np.min([ovo(F.gira(P0 - V(a, 0, b), 2, r_), (0, 8, 0), (2.6, 11, 1.6)) for a, b, r_ in [(-9, 0, 38), (-5, 3, 20), (0, 1, 2), (4, 4, -16), (9, 0, -36), (-2, 5, 8)]], 0), "folha")]
o = Tela(940, 270, -470, -330, 201); X, Y = o.X, o.Y
def dunas(o, sd, base, amp, claro, corta):
    per = base - amp * (fbm(o.X / 64, o.X * 0, sd, 4) - .30) - 13 * np.clip((np.abs(o.X) - 230) / 200, 0, 1); m = (o.Y > per) & (o.Y < -70); pinta(o.im, m, dith(claro - (o.Y - per) / 40 * .30 + np.sin((o.Y - per) * 1.1 + fbm(o.X / 20, o.Y / 9, sd + 3, 2) * 9) * .05 + o.gr * .5, AREIA)); pinta(o.im, borda(m, 0, -1), AREIA[7]); return per
def folhas(im, sd):
    h, w = im.shape[:2]; x, y = malha(w, h); c = im[..., :3].astype(int); copa = (im[..., 3] > 0) & (c[..., 0] - c[..., 2] > 70) & (c[..., 0] > 100); lu = np.zeros((h, w))
    ramp = MATS["copa"][0].astype(int); lu[copa] = np.argmin(((c[copa][:, None] - ramp[None]) ** 2).sum(-1), 1) / (len(ramp) - 1); k = np.ones((5, 5)) / 25
    m = copa.astype(float); f = lambda a: sum(np.roll(np.roll(a, i, 0), j, 1) for i in range(-2, 3) for j in range(-2, 3)) / 25; lu = f(lu) / np.maximum(f(m), .05); fo = ruido((x + y * .5) / 2.6, (y - x * .2) / 1.7, sd); tu = fbm(x / 7, y / 5, sd + 1, 2)
    pinta(im, copa, dith(lu * .85 + (fo - .5) * .62 + (tu - .5) * .55 + .08, ramp.astype(np.uint8), .5)); vz = copa & (fo < .20) & (tu < .46); im[vz] = 0; sombra_ = copa & (fo < .16) & ~vz; pinta(im, sombra_, FOLHAO[1]); return im
ar1 = volume(arvore, 150, 156, 70, 142, MATS, sd=211, **kw); ar2 = volume(lambda q: arvore(q * 1.10, 4, -8), 140, 142, 72, 129, MATS, sd=213, **kw)
ar1, ar2 = folhas(ar1, 71), folhas(ar2, 73)
o.cola(ar1, -402, -76, 70, 142); o.cola(ar2, -118, -80, 72, 129); o.cola(ar2[:, ::-1], 410, -76, 68, 129); o.cola(ar1[:, ::-1], 262, -78, 80, 142)
dunas(o, 215, -80, 22, .72, 0)
cs = lambda cor, sd, k: volume(lambda q: casa(q * k, cor), 140, 112, 68, 100, MATS, sd=sd, **kw)
o.cola(volume(ruina, 78, 104, 39, 96, MATS, sd=237, **kw), -318, -75, 39, 96); o.cola(cs("concha", 221, .88), -208, -76, 68, 100); o.cola(cs("concha2", 225, .90)[:, ::-1], 212, -76, 72, 100); o.cola(volume(lambda q: turbante(q, "concha", 82, 22), 76, 104, 35, 94, MATS, sd=227, **kw), 322, -75, 35, 94); o.cola(volume(lambda q: turbante(q, "concha2"), 70, 92, 32, 84, MATS, sd=223, **kw), -432, -75, 32, 84)
o.cola(volume(barco, 122, 58, 56, 46, MATS, sd=229, **kw), 92, -74, 56, 46); o.cola(volume(secador, 78, 66, 39, 58, MATS, sd=231, **kw), 410, -74, 39, 58)
lp = volume(lampiao, 26, 72, 13, 66, MATS, sd=233, **kw); LP = [-272, -140, 26, 152, 284]; [o.cola(lp, c, -73, 13, 66) for c in LP]
tf = volume(tufos, 48, 30, 24, 24, MATS, sd=235, **kw); [o.cola(tf, c, -73, 24, 24) for c in (-376, -58, 168, 366, 452, -150)]
for (cx, r, ramp, sd) in [(-70, 9, PEDRA, 1), (-268, 13, PEDRA, 2), (4, 6, MARM, 3), (278, 14, PEDRA, 4), (-36, 5, MARM, 5), (-96, 6, PEDRA, 6)]: d = np.hypot((X - cx) / r, (Y + 73) / (r * .72)) + (fbm(X / 6, Y / 6, 240 + sd, 3) - .5) * .6; m = (d < 1) & (Y < -71); pinta(o.im, m, dith(.60 - (Y + 73) / r * .30 - (X - cx) / r * .18 + o.gr, ramp)); pinta(o.im, borda(m, 0, -1), ramp[7]); pinta(o.im, borda(m, 1, 0), ramp[0])
m = (Y > -76 - (fbm(X / 22, X * 0, 251, 3) - .5) * 5) & (Y < -70); pinta(o.im, m, dith(.70 + o.gr, AREIA)); pinta(o.im, borda(m, 0, -1), AREIA[7])
P.camada("frente", o.im, o.X0, o.Y0, 0.5, 1.0, -60); P.pulso("halo_lampiao", halo(54, (64, 50, 26)), [(c - 27, -73 - 49 - 27) for c in LP], 0.5, 1.0, -59, .3, .75, 2.9)
# ================================================================ 6. chão: areia com ondinhas do vento, pegadas e a roda de búzios
X, Z = chao3d(); rs = np.random.RandomState(9); n1 = fbm(X / 110, Z / 90, 901); n2 = fbm(X / 10, Z / 14, 903, 3); n3 = fbm(X / 60, Z / 60, 905, 3)
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X); lisa = np.clip((R - 226) / 40, 0, 1); rip = np.sin(Z / 7.5 + X / 60 + fbm(X / 70, Z / 60, 907, 3) * 9)
v = .70 + (n1 - .5) * .26 + (n2 - .5) * .10 + rip * .10 * (.30 + .70 * lisa) * np.clip(1.2 - Z / 900, .3, 1) - np.clip(Z - 330, 0, 400) / 1500; mol = np.clip((Z - 470 + (n3 - .5) * 160) / 90, 0, 1); v -= mol * .12; base = dith(v, AREIA, .7)
for i in range(130):                                                                               # conchinhas, pedrinhas e raminhos
    a, b = rs.uniform(-1500, 1500), rs.uniform(-40, 560); k = rs.randint(0, 6); t = rs.uniform(2.2, 5)
    if np.hypot(a, b - 250) < 214: continue
    d = np.hypot(X - a, (Z - b) * .6); base[np.hypot(X - a - 1.5, (Z - b + 3) * .6) < t] = AREIA[1]; m = d < t; cor = [CONCHA[5], CONCHA2[5], PEDRA[4], ROSA[4], CREME[4], PEDRA[2]][k]; base[m] = cor; base[m & (X < a - .2 * t) & (Z > b)] = np.minimum(255, cor.astype(int) + 26).astype(np.uint8)
for (x0, z0, an, n) in [(-620, 60, .25, 13), (430, 420, -2.7, 12), (700, 40, 2.2, 9)]:              # pegadas
    for i in range(n):
        s = 1 if i % 2 else -1; a, b = x0 + np.cos(an) * i * 46 - np.sin(an) * s * 13, z0 + np.sin(an) * i * 46 + np.cos(an) * s * 13
        if np.hypot(a, b - 250) < 230: continue
        u = (X - a) * np.cos(an) + (Z - b) * np.sin(an); w_ = -(X - a) * np.sin(an) + (Z - b) * np.cos(an); m = np.hypot(u / 13, w_ / 5.5) < 1; base[m] = dith(v - .24, AREIA, .6)[m]; e = m & ~np.roll(m, 1, 0); base[e] = AREIA[1]
cob = np.clip((fbm(X / 46, Z / 60, 921, 4) - .47) * 7 + np.clip((R - 196) / 22, 0, 9), 0, 1)                                   # onde a areia ainda cobre o mosaico
mz = np.where(R < 208, 1 - cob, 0) > bayer(*X.shape) * .5 + .3; pz = 11.0; tq = (np.floor(R / pz) + np.floor(A * np.maximum(1, np.round(np.floor(R / pz) * 6.283)) / 6.283)) % 2; fr_ = np.minimum((R / pz) % 1, 1 - (R / pz) % 1) < .10
def lad(m, ramp, c): m = m & mz; base[m] = dith(c + (tq - .5) * .16 + (n2 - .5) * .34 - np.clip(Z - 250, -250, 300) / 1700, ramp, .5)[m]
lad(R < 208, MARM, .62); lad((R > 146) & (R < 196), MARM, .26); lad((np.abs(R - 199) < 4) | (np.abs(R - 143) < 4), OURO, .62); on_ = R - 171 - 11 * np.sin(A * 12); lad((np.abs(on_) < 5.5) & (R > 148) & (R < 194), MARM, .86)
esp_ = (A / 6.283 * 5 - R / 150.0) % 1; br_ = (np.abs(esp_ - .5) * R * 6.283 / 5 < 9) & (R > 30) & (R < 134); lad(br_, OURO, .56); lad(R < 30, MARM, .30); lad(R < 18, OURO, .70); base[mz & fr_ & (n2 > .42)] = MARM[1]
bz = (np.roll(mz, -1, 0) & ~mz) & (R < 214); base[bz] = dith(v + .2, AREIA, .6)[bz]; bz = np.roll(mz, 1, 0) & ~mz & (R < 214); base[bz] = AREIA[2]
des = ((np.abs(on_) < 2.4) & (R > 148) & (R < 194) | (np.abs(esp_ - .5) * R * 6.283 / 5 < 3) & (R > 30) & (R < 134) | (np.abs(R - 24) < 2.4)) & mz
for i in range(150):                                                                               # folhas douradas trazidas pelo vento
    a, b = rs.uniform(-1500, 1500), rs.uniform(-40, 520); t = rs.uniform(1.6, 3.2); m = np.hypot((X - a) / 1.6, (Z - b) * .7) < t; base[m] = FOLHAO[rs.randint(2, 6)]
qs = []
for k, cor in enumerate(hexs("a87c2c 4cb4a8 98ecd0 f4fff0")):
    q = base.copy(); q[des] = cor; qs.append(np.dstack([q, np.full(q.shape[:2], 255, np.uint8)]))
P.chao(qs)

miudos(P, (MAR[9], MAR[8], CEU[7], CEU[6]), (MAR[9], OURO[4]))
P.l["mare"] = {"primeira": 2.5, "curta": [-54, -36], "forte": [10, 22]}      # ondas que sobem pela areia: scripts/mare_palco.gd
P.l["vagalumes"] = [{"area": [-300, -190, 600, 90], "qtd": 8, "f": 0.4, "fy": 0.9, "z": -56}]
P.l["brilhos"] = [[-208, -128], [212, -126], [322, -150], [92, -98], [-318, -138]]; P.fim()

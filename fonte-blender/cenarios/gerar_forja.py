"""Palco "BRASUME, A FORJA DO VULCÃO" (KARVAN): luta-se numa ponte de basalto dentro da cratera. Pela boca lá em cima se vê o
fim da tarde; a lava desce pelas paredes até o lago, e no meio dele um martelo colossal preso em correntes sobe devagar e cai
sobre uma bigorna do tamanho de uma casa. Dos lados, a fornalha acesa e o cadinho que derrama metal; na frente, a amurada de
correntes com braseiros, engrenagens e lingotes. No chão, lajes com brasa nas juntas e o selo do ferreiro que acende.
Tudo desenhado em código (original). Formato: scripts/cenario_pixel.gd.      uso: python gerar_forja.py <pasta assets/cenarios>"""
import sys
from ferramentas import *

ROCHA = hexs("120c16 1e1622 2c2230 3e3142 534356 6c5a6c 8a7686 a8949c c8b6b4")
PAREDE = hexs("1a0e1a 281420 3a1c28 522a30 703a38 945044 ba6c50 dc9264 f4bc86")
LAVA = hexs("3a0c10 6e1a10 a83212 dc5a18 f88c28 ffc048 ffe888 fffbdc")
FERRO = hexs("10121c 1a1e2c 282e40 3a4256 525c72 727e92 9aa4b2 c4cad0 eef0ee")
BRONZE = hexs("24140e 422414 6a3c1e 98602c c48a44 e8b86c fce4a8")
TARDE = hexs("241638 3c2050 642e60 963f64 c85a5e ea8058 fab06a ffdc98")
CARVAO = hexs("0a070c 140e14 20171e 2e222a 403038")
P = Palco(sys.argv[1], "forja", "BRASUME, A FORJA DO VULCÃO", 20, [58, 28, 40], [255, 226, 206])


def quente(im, n_y, forca, ramp=LAVA[1:6]):
    """o clarão da lava por baixo: onde a face olha para o chão, a rampa vira brasa"""
    h, w = n_y.shape; k = np.clip(-n_y, 0, 1) * forca; m = (im[..., 3] > 0) & (k > 0.30 + bayer(h, w) * 0.40); pinta(im, m, dith(k * 0.9, ramp)); return im


def peca(cena, W, H, ox, oy, mats, forca=0.0, **k):
    """volume() com o clarão de baixo"""
    guarda = {}
    def ex(ok, lu, n, X, Y): guarda["n"] = n[..., 1]; return 0 * lu
    im = volume(cena, W, H, ox, oy, mats, extra=ex, **k); return quente(im, guarda["n"], forca) if forca else im


# ================================================================ 1. a cratera por dentro, com a boca aberta para o fim da tarde
W, H = 520, 400; o = Tela(W, H, -260, -340, 11); X, Y = o.X, o.Y
warp = (fbm(X / 40 + 9, Y / 60, 13, 3) - 0.5) * 26; cl = np.floor((X + warp) / 9); sorte = np.random.RandomState(4).rand(200); tom = sorte[cl.astype(int) % 200]
quebra = np.floor((Y + tom * 90 + warp) / (26 + tom * 22)); tom2 = np.random.RandomState(5).rand(97, 97)[cl.astype(int) % 97, quebra.astype(int) % 97]
clar = np.exp(-np.clip(-86 - Y, 0, 999) / 74); fresta = np.abs((X + warp) / 9 - cl - 0.5) > 0.43
v = 0.10 + clar * 0.62 + (tom2 - 0.5) * 0.20 + o.gr * 0.7 - fresta * 0.12
o.im[...] = np.dstack([dith(v, PAREDE), np.full((H, W), 255, np.uint8)])
R = np.hypot((X - 26) / 150, (Y + 250) / 62) + (fbm(X / 22, Y / 16, 17, 4) - 0.5) * 0.42; ceu_ = R < 0.86
nuv = fbm(X / 60 + 3, Y / 13, 21, 4); vt = 0.98 - (np.clip(-196 - Y, 0, 120) / 120) * 0.95 + np.clip(nuv - 0.52, 0, 1) * 1.1
pinta(o.im, ceu_, dith(vt, TARDE, 0.7)); est = ceu_ & (np.random.RandomState(8).rand(H, W) > 0.9965) & (Y < -262); pinta(o.im, est, TARDE[7])
beira = (R >= 0.86) & (R < 1.16); pinta(o.im, beira, dith(0.95 - (R - 0.86) * 2.0 + o.gr, PAREDE)); pinta(o.im, (R >= 0.86) & (R < 0.885), TARDE[5])
P.camada("ceu", o.im, o.X0, o.Y0, 0.03, 0.2, -100)


# ================================================================ 2. quedas de lava na parede e o lago
def queda(w, h, sd, n=8):
    Q = []; x, y = malha(w, h); c = w / 2
    for q in range(n):
        y2 = y - q / n * 64; meia = (w / 2 - 3) * (0.62 + 0.38 * (y / h) ** 0.7) + (ruido(y2 / 8, x * 0, sd, 8) - 0.5) * 4; u = (x - c) / meia
        f1 = ruido(y2 / 8, x / 2.6, sd + 1, 8); f2 = ruido(y2 / 16, x / 5, sd + 2, 4); im = vazio(w, h); m = np.abs(u) < 1
        pinta(im, m, dith(0.92 - np.abs(u) ** 2 * 0.42 + (f1 - 0.5) * 0.55 + (f2 - 0.5) * 0.35, LAVA)); pinta(im, borda(m, 1, 0) | borda(m, -1, 0), LAVA[2]); Q.append(im)
    return Q
P.anim("queda_g", queda(30, 150, 31), 9, [(-150, -232, 0)], 0.05, 0.24, -98)
P.anim("queda_p", queda(16, 116, 35), 9, [(118, -196, 3), (196, -200, 6), (-236, -190, 5), (-62, -186, 1)], 0.05, 0.24, -98)
P.pulso("halo_queda", halo(120, (120, 52, 18)), [(-195, -158), (66, -150), (144, -154)], 0.05, 0.24, -97, 0.45, 0.95, 5.0)
W, H = 640, 56; x, y = malha(W, H); d = 3.4 - y / H * 2.6                                       # o lago: placas de crosta e a brasa entre elas, apertadas no fundo
n1 = fbm(x / 20, y * d / 9, 41, 3, 32); n2 = fbm(x / 10, y * d / 5, 45, 3, 64); fr = 1 - np.abs(2 * n1 - 1); fr2 = 1 - np.abs(2 * n2 - 1)
v = 0.28 + np.clip(fr - 0.72, 0, 1) * 2.3 + np.clip(fr2 - 0.80, 0, 1) * 1.6 + (n2 - 0.5) * 0.35 + (1 - y / H) * 0.24
im = np.dstack([dith(v, LAVA), np.full((H, W), 255, np.uint8)]); im[:2] = [*LAVA[6], 255]; P.camada("lago", im, 0, -118, 0.09, 0.32, -95, vel=4)

# ---- pedras do lago e as passarelas ao longe
o = Tela(640, 200, -320, -250, 51); X, Y = o.X, o.Y
perfil = -104 - np.clip(fbm(X / 34, X * 0, 53, 4) - 0.47, 0, 1) * 190 * np.clip((np.abs(X) - 60) / 90, 0, 1); m = (Y > perfil) & (Y < -92 + (fbm(X / 12, X * 0, 55, 3) - 0.5) * 8)
pinta(o.im, m, dith(0.26 + o.gr + np.clip((Y + 130) / 60, 0, 1) * 0.22, PAREDE)); pinta(o.im, borda(m, 0, 1), LAVA[4]); pinta(o.im, borda(m, 0, -1), PAREDE[5])
for (xa, xb, yy) in [(-300, -96, -138), (104, 300, -146)]:                                        # ponte de ferro com escoras
    t = (X - xa) / (xb - xa); arc = yy + 5 * np.sin(np.clip(t, 0, 1) * np.pi) * -1; m = (t > 0) & (t < 1)
    pinta(o.im, m & (np.abs(Y - arc) < 2.2), FERRO[2]); pinta(o.im, m & (np.abs(Y - arc + 1.5) < 0.6), FERRO[5]); pinta(o.im, m & (Y > arc - 8) & (Y < arc) & (np.floor(X) % 8 == 0), FERRO[3]); pinta(o.im, m & (np.abs(Y - arc + 8) < 0.6), FERRO[4])
    pinta(o.im, m & (Y > arc) & (Y < -100) & (np.abs((X - xa) % 52 - 26) < 2.0 + (Y - arc) * 0.03), FERRO[2])
nevoa(o.im, 0.22, PAREDE[4]); P.camada("margens", o.im, o.X0, o.Y0, 0.12, 0.38, -94)

# ================================================================ 3. a bigorna colossal e o martelo de correntes
def bigorna(P0):
    p = F.gira(F.gira(P0, 0, 9), 1, -24); x, y, z = p[..., 0], p[..., 1], p[..., 2]; rug = .8 * F.ruido(x * .30 + z * .2, y * .34, 2) + .3 * F.ruido(x, y + z, 5)
    pe = np.maximum(caixa(p, (0, 9, 0), EX, EY, EZ, (62, 10, 30), 3), -(np.hypot(x / 1.6, y + 5) - 13)); cin = np.interp(y, [12, 24, 40, 52, 62], [44, 27, 21, 30, 48])
    corpo = np.maximum(np.maximum(np.abs(x) - cin, np.abs(z) - np.interp(y, [12, 28, 48, 62], [25, 18, 18, 26])) * .72, np.maximum(12 - y, y - 63)); mesa = caixa(p, (-6, 73, 0), EX, EY, EZ, (62, 13, 27), 2.5)
    chif = funde(capsula(p, (66, 74, 0), (92, 77, 0), 13, 9.5), capsula(p, (92, 77, 0), (122, 85, 0), 9.5, 1.5), 4); d = np.minimum(np.minimum(funde(pe, corpo, 7), funde(mesa, corpo, 4)), np.minimum(chif, caixa(p, (58, 75, 0), EX, EY, EZ, (9, 8, 22), 2))) - rug
    fr = (np.abs(y - 61.5) < 1.3) | (np.abs(y - 18) < .9); racha = np.abs(x + 9 * np.sin(y * .13) + 4 * np.sin(y * .36)) < 1.1; racha &= (y > 20) & (y < 58) & (z > 0); topo = (y > 84.4) & (np.abs(x + 4) < 34)
    selo = np.abs(np.abs(np.hypot(x + 6, y - 73) - 7)) < 1.0; selo |= (np.abs(x + 6) < 1.0) & (np.abs(y - 73) < 7); selo &= z > 0
    return [(d * .8, "ferro"), (F.pinta(d * .8 - .04, fr & (z > 0)), "bronze"), (F.pinta(d * .8 - .06, racha | selo), "lava"), (F.pinta(d * .8 - .06, topo), "face")]
def martelo(P0):
    p = F.gira(F.gira(P0, 0, -6), 1, -24); x, y, z = p[..., 0], p[..., 1], p[..., 2]; c = caixa(p, (0, 20, 0), EX, EY, EZ, (31, 20, 21), 4) - .7 * F.ruido(x * .3, y * .3 + z * .3, 3); faixa = np.min([caixa(p, (s * 20, 20, 0), EX, EY, EZ, (3.5, 21.4, 22.4), 1.5) for s in (-1, 1)], 0); face = caixa(p, (0, 1, 0), EX, EY, EZ, (27, 3, 18), 1.5)
    ol = np.min([aro(p, (s * 20, 45, 0), 5, 2, 2) for s in (-1, 1)], 0); reb = np.min([bola(p, (s * 20, 20 + q * 13, 22.6), 2.2) for s in (-1, 1) for q in (-1, 0, 1)], 0); run = (np.abs(np.abs(x) + np.abs(y - 21) * .9 - 9) < 1.1) & (z > 0)
    return [(c * .85, "ferro"), (np.min([faixa, ol, reb], 0), "bronze"), (face, "face"), (F.pinta(c * .85 - .05, run), "lava")]
MATS = {"ferro": (FERRO, .74, .04, .30), "bronze": (BRONZE, .72, .10, .25), "lava": (LAVA, .20, .62, .2), "face": (LAVA, .30, .40, .3), "rocha": (ROCHA, .62, .06, .5), "tijolo": (PAREDE, .58, .08, .4), "carvao": (CARVAO, .6, .1, .4)}
CX, BASE = 4, -96
im = peca(bigorna, 260, 132, 120, 122, MATS, 0.85, prof=70, passos=52, traco=(16, 10, 18), sd=61); o = Tela(330, 190, -160, -250, 63)
X, Y = o.X, o.Y; ilha = (np.abs(X - CX) < 104 + (Y + 96) * 1.6 + (fbm(X / 10, Y / 10, 65, 3) - 0.5) * 26) & (Y > -102) & (Y < -74); pinta(o.im, ilha, dith(0.34 + o.gr * 1.4 - (Y + 100) / 80, ROCHA)); pinta(o.im, borda(ilha, 0, -1), ROCHA[6])
o.cola(im, CX, BASE, 120, 122); nevoa(o.im, 0.16, PAREDE[4]); P.camada("bigorna", o.im, o.X0, o.Y0, 0.17, 0.44, -91)
mt = peca(martelo, 90, 72, 45, 62, MATS, 0.7, prof=50, passos=46, traco=(16, 10, 18), sd=67); nevoa(mt, 0.12, PAREDE[4])
W, H, n = 124, 150, 24; ALT = [min(40, 40 * ((k / 15) ** 0.8)) for k in range(16)] + [40, 40, 22, 0, 3, 0, 0, 0]; Q = []; x, y = malha(W, H); rs = np.random.RandomState(69); fag = [(rs.uniform(-1, 1), rs.uniform(0.4, 1)) for _ in range(26)]
for k, a in enumerate(ALT):
    im = vazio(W, H); yb = 134 - a                                                                 # yb: a base do martelo dentro do quadro (a face da bigorna fica em 134)
    for s in (-1, 1):                                                                              # correntes até sair pelo alto
        cx = W / 2 + s * 18.3 + 0.5; yy = yb - 46 - y; m = (yy > 0); e = np.floor(yy / 5) % 2 == 0; dx = np.abs(x - cx); el = m & np.where(e, (dx < 3) & ~((dx < 1) & (yy % 5 > 1) & (yy % 5 < 4)), dx < 1.2)
        pinta(im, el, dith(0.42 - (x - cx) * 0.09, FERRO)); 
    h_, w_ = mt.shape[:2]; y0 = int(yb - 62); x0 = W // 2 - 45; a0 = max(0, -y0); p = mt[a0:min(h_, H - y0)]; q = p[..., 3] > 0; im[y0 + a0:y0 + a0 + p.shape[0], x0:x0 + w_][q] = p[q]
    j = k - 19                                                                                     # a batida: clarão e fagulhas
    if 0 <= j < 5:
        if j < 2: pinta(im, np.hypot((x - W / 2) / (34 + j * 8), (y - 135) / (5 - j * 2)) < 1, LAVA[7 - j])
        for (vx, vy) in fag:
            t = (j + 0.6) / 5; px_, py_ = W / 2 + vx * 92 * t, 134 - vy * 74 * t + 92 * t * t; pinta(im, (np.abs(x - px_) < (1.2 if j < 3 else 0.7)) & (np.abs(y - py_) < 0.9), LAVA[max(3, 7 - j)])
    Q.append(im)
TOPO = BASE - 85
P.anim("martelo", Q, 5, [(CX - 8 - W // 2, TOPO - 134 + 2, 0)], 0.17, 0.44, -90)
P.pulso("halo_bigorna", halo(170, (110, 48, 18)), [(CX - 90, TOPO - 80)], 0.17, 0.44, -92, 0.35, 0.8, 4.8)

# ================================================================ 4. a oficina: fornalha à esquerda, cadinho à direita
def fornalha(P0):
    p = F.gira(P0, 1, 14); x, y, z = p[..., 0], p[..., 1], p[..., 2]; r = np.interp(y, [0, 8, 14, 70, 82, 96, 128], [52, 52, 46, 40, 31, 17, 15]); a = np.arctan2(x, z); rad = np.hypot(x, z)
    fiada = np.floor(y / 6); junta = (y % 6 < .9) | (np.abs(((a * 40 / 11 + (fiada % 2) * .5) % 1) - .5) > .46); corpo = np.maximum(np.maximum(rad - r + .7 * junta, y - 128), -y) * .8
    boca = np.maximum(np.where(y > 30, np.hypot(x, y - 30) - 17, np.abs(x) - 17), 9 - y); corpo = np.maximum(corpo, -np.maximum(boca, 20 - z)); fundo = np.maximum(np.abs(z - 24) - 4, boca - 1)
    arco = np.maximum(np.abs(np.where(y > 30, np.hypot(x, y - 30) - 19.5, np.abs(x) - 19.5)) - 3.4, np.maximum(6 - y, np.maximum(np.abs(rad - r) - 4, -z))); cin = np.min([np.maximum(np.abs(y - q) - 1.8, np.abs(rad - r - 1) - 2) for q in (58, 80, 118)], 0)
    vig = np.abs(np.hypot(x, y - 66) - 4.5) < 9; olho = np.maximum(np.hypot(x, y - 68) - 5, np.abs(rad - r) - 1.5); olho = np.where(z > 0, olho, 50)
    return [(corpo, "tijolo"), (np.minimum(arco, cin) * .85, "ferro"), (np.minimum(fundo, olho), "lava")]
def cadinho(P0):
    p = P0; pivo = V(0, 78, 0); q = F.gira(p - pivo, 2, 34); r2 = np.hypot(q[..., 0], q[..., 2]); y = q[..., 1]; fora = np.maximum(np.maximum(r2 - np.interp(y, [-26, -20, 16, 22], [13, 20, 25, 27]), np.abs(y + 2) - 24) , -np.maximum(r2 - 20, 4 - y)) * .8; met = np.maximum(r2 - 20.5, np.abs(y - 13) - 1.5)
    cin = np.min([np.maximum(np.abs(y - k) - 1.7, np.abs(r2 - np.interp(k, [-26, -20, 16, 22], [13, 20, 25, 27])) - 2.4) for k in (-14, 2, 18)], 0); x, y0, z = p[..., 0], p[..., 1], p[..., 2]
    port = [caixa(p, (s * 37, 48, 0), EX, EY, EZ, (5, 50, 7), 1) for s in (-1, 1)] + [caixa(p, (0, 101, 0), EX, EY, EZ, (45, 5, 8), 1)] + [capsula(p, (-36, 78, 0), (-24, 78, 0), 4), capsula(p, (36, 78, 0), (24, 78, 0), 4)] + [capsula(p, (s * 36, 12, 0), (s * 56, 0, 0), 3) for s in (-1, 1)]; roda = np.minimum(np.abs(np.hypot(x - 37, y0 - 78) - 13) - 2.2, np.where(np.abs(np.sin(np.arctan2(y0 - 78, x - 37) * 3)) < .25, np.hypot(x - 37, y0 - 78) - 13, 20)); roda = np.maximum(roda, np.abs(z - 11) - 2)
    molde = np.maximum(caixa(p, (-30, 6, 6), EX, EY, EZ, (20, 7, 14), 1.5), -caixa(p, (-30, 14, 6), EX, EY, EZ, (15, 7, 10), .5)); mm = caixa(p, (-30, 9, 6), EX, EY, EZ, (15.5, 1.5, 10.5), .3)
    return [(np.minimum(fora, np.min(port, 0)), "ferro"), (np.minimum(cin, roda * .8), "bronze"), (molde, "rocha"), (np.minimum(met, mm), "lava")]
o = Tela(820, 260, -410, -270, 71); X, Y = o.X, o.Y
per = -86 - 26 * np.clip((np.abs(X) - 150) / 160, 0, 1) - (fbm(X / 30, X * 0, 73, 4) - 0.5) * 18; plat = Y > per
o.cola(peca(fornalha, 128, 146, 64, 136, MATS, 0.5, prof=70, passos=50, traco=(20, 10, 16), sd=75), -262, -98, 64, 136); cad = peca(cadinho, 130, 122, 62, 112, MATS, 0.5, prof=50, passos=50, traco=(20, 10, 16), sd=77); o.cola(cad, 246, -100, 62, 112)
for (cx, h, w, by) in [(-352, 92, 20, -98), (-196, 54, 13, -92), (158, 46, 12, -90), (352, 104, 22, -100)]:       # feixes de basalto em pé
    for i, dx in enumerate(np.arange(-w, w, 8.0)):
        hh = h * (0.62 + 0.38 * np.random.RandomState(int(cx) % 991 + i).rand()); u = (X - cx - dx) / 4.4; m = (np.abs(u) < 1) & (Y > by - hh + np.abs(u) * 1.5) & (Y < by + 14); pinta(o.im, m, dith(0.40 - np.sign(u) * (np.abs(u) > .3) * 0.12 + o.gr, ROCHA)); pinta(o.im, borda(m, 0, -1), ROCHA[7]); pinta(o.im, borda(m, 1, 0), ROCHA[0])
pinta(o.im, plat, dith(0.40 + o.gr * 1.5 - (Y - per) / 60, ROCHA)); pinta(o.im, borda(plat, 0, -1), ROCHA[6])
fio = plat & linha(fbm(X / 34, Y / 16, 79, 4) - 0.5, 0.7) & (fbm(X / 40, Y / 20, 83, 2) > 0.5); pinta(o.im, fio, LAVA[4])
nevoa(o.im, 0.10, PAREDE[3]); P.camada("oficina", o.im, o.X0, o.Y0, 0.31, 0.66, -80)
P.pulso("halo_boca", halo(110, (150, 70, 26)), [(-262 - 55, -98 - 28 - 55), (246 - 30 - 55, -110 - 55)], 0.31, 0.66, -79, 0.5, 1.0, 1.7)
Q = []; w, h = 26, 74; x, y = malha(w, h)                                                          # o fio de metal que cai do cadinho no molde
for q in range(6):
    im = vazio(w, h); t = y / h; cx = 18 - 8 * np.clip(t * 3, 0, 1) ** 1.6 + (ruido(y / 6 - q, x * 0, 85) - .5) * .8; m = np.abs(x - cx) < 2.4 - t * .8; pinta(im, m, dith(0.80 + (ruido((y - q * 74 / 6 * 2) / 5, x / 2, 87) - .5) * .5, LAVA)); pinta(im, (np.hypot((x - 10) / 8, (y - 71) / 2.5) < 1) & (rs.rand(h, w) > .4), LAVA[6]); Q.append(im)
P.anim("fio", Q, 10, [(246 - 40, -100 - 80, 0)], 0.31, 0.66, -79)
Q = []; w, h = 46, 60; x, y = malha(w, h)                                                          # fumaça da chaminé
for q in range(12):
    im = vazio(w, h)
    for i in range(5):
        t = ((i + q / 12) / 5) % 1; r = 3 + 11 * t; cx, cy = 14 + 18 * t + 3 * np.sin(t * 7 + i), h - 4 - t * 52; g = np.hypot(x - cx, y - cy) + (fbm(x / 5, (y + t * 40) / 5, 91 + i, 2) - .5) * 9; m = (g < r) & (bayer(h, w) > t * 1.05 - .1); pinta(im, m, dith(0.62 - (y - cy) / r * .22 - t * .15, PAREDE[1:6]))
    Q.append(im)
P.anim("fumo", Q, 6, [(-262 - 14, -98 - 128 - 56, 0)], 0.31, 0.66, -81)

# ================================================================ 5. frente: amurada de correntes, braseiros, engrenagens e lingotes
def poste(P0):
    p = F.gira(P0, 1, 28); x, y, z = p[..., 0], p[..., 1], p[..., 2]; m = np.interp(y, [0, 5, 7, 30, 33, 38], [9, 9, 6.5, 6, 8.5, 8.5]); c = np.maximum(np.maximum(np.abs(x), np.abs(z)) - m, np.maximum(y - 38, -y)) * .8 - .5 * F.ruido(x * .7, y * .7, 3)
    tig = np.maximum(np.maximum(np.hypot(x, z) - np.interp(y, [38, 42, 48], [3, 6, 10]), np.maximum(37 - y, y - 48)), -np.maximum(np.hypot(x, z) - 8, 45 - y)) * .75; br = np.maximum(np.hypot(x, z) - 8, np.abs(y - 45.5) - 1); run = (np.abs(np.abs(x) + np.abs(y - 19) * .7 - 3.4) < .8) & (z > 0)
    return [(c, "rocha"), (tig, "ferro"), (br, "lava"), (F.pinta(c - .05, run), "lava")]
def engrenagem(P0, dentes=12):
    p = F.gira(F.gira(P0, 1, 24), 0, -6); x, y, z = p[..., 0], p[..., 1], p[..., 2]; r, a = np.hypot(x, y), np.arctan2(y, x); d = np.maximum(r - 27 - 5 * np.clip(np.sin(a * dentes) * 3, -1, 1) * .8, np.abs(z) - 5); raio_ = np.abs(np.sin(a * 2.5)) * r; furo = np.maximum(np.maximum(r - 20, 8.5 - r), 3.2 - raio_); d = np.maximum(d, -furo) * .7; return [(d, "ferro"), (np.maximum(np.abs(r - 23) - 1.6, np.abs(z) - 6) * .9, "bronze"), (np.maximum(r - 5.5, np.abs(z) - 8), "bronze")]
def lingotes(P0):
    p = F.gira(F.gira(P0, 0, 14), 1, 26); L = []
    for (x0, y0) in [(-15, 4), (0, 4), (15, 4), (-7.5, 11.5), (7.5, 11.5), (0, 19)]: q = p - V(x0, y0, 0); L.append(np.maximum(np.maximum(np.abs(q[..., 0]) - 6.4 + q[..., 1] * .42, np.abs(q[..., 1]) - 3.2), np.abs(q[..., 2]) - 13 + q[..., 1] * .3) * .85)
    return [(np.min(L[1:], 0), "ferro"), (L[0], "bronze")]
def suporte(P0):
    """cavalete com armas por terminar"""
    p = F.gira(P0, 1, 18); x, y, z = p[..., 0], p[..., 1], p[..., 2]; md = [capsula(p, (s * 26, 0, 6), (s * 26, 40, -3), 2) for s in (-1, 1)] + [capsula(p, (-29, 34, -1), (29, 34, -1), 1.8), capsula(p, (-29, 12, 4), (29, 12, 4), 1.8)]
    es = [np.maximum(np.maximum(np.abs(x + 15) - np.clip((60 - y) * .5, 0, 2.8), np.abs(z - 3) - 1.1), 12 - y) * .8, caixa(p, (-15, 12, 3), EX, EY, EZ, (6.5, 1.4, 1.8), .5), capsula(p, (0, 4, 4), (0, 50, 1), 1.4), capsula(p, (15, 2, 4), (15, 54, 0), 1.4)]; mc = np.maximum(np.maximum(np.hypot(x - 2, y - 48) - 12, -(np.hypot(x + 9, y - 48) - 9)), np.abs(z - 1) - 1.6) * .8; pt = np.maximum(np.abs(x - 15) - np.clip((66 - y) * .42, 0, 4), np.maximum(np.abs(z) - 1.6, 52 - y)) * .8
    return [(np.min(md, 0), "bronze"), (np.min(es + [mc, pt], 0), "ferro"), (F.pinta(es[0] - .04, y > 44), "lava")]
o = Tela(940, 270, -470, -330, 101); X, Y = o.X, o.Y; kw = dict(prof=40, passos=46, traco=(14, 9, 14))
def elos(ax, ay, bx, by, cai, passo=4.6, r=3.0):
    """corrente de um ponto ao outro, elo sim, elo não de perfil"""
    t = np.linspace(0, 1, 90); px_ = ax + (bx - ax) * t; py_ = ay + (by - ay) * t + cai * 4 * t * (1 - t); L = np.r_[0, np.cumsum(np.hypot(np.diff(px_), np.diff(py_)))]; n = max(2, int(L[-1] / passo))
    for i, l in enumerate(np.linspace(0, L[-1], n)):
        cx, cy = np.interp(l, L, px_), np.interp(l, L, py_); tx, ty = np.interp(l + 1, L, px_) - np.interp(l - 1, L, px_), np.interp(l + 1, L, py_) - np.interp(l - 1, L, py_); k = np.hypot(tx, ty) + 1e-6; tx, ty = tx / k, ty / k; ya, xa = int(cy - o.Y0) - 8, int(cx - o.X0) - 8
        if xa < 0 or ya < 0 or xa + 17 > o.W or ya + 17 > o.H: continue
        s = np.s_[ya:ya + 17, xa:xa + 17]; u = (X[s] - cx) * tx + (Y[s] - cy) * ty; v_ = -(X[s] - cx) * ty + (Y[s] - cy) * tx; sub = o.im[s]
        if i % 2: m = (np.abs(u) < r + .8) & (np.abs(v_) < 1.3)
        else: e = np.hypot(u / (r + 1.2), v_ / r); m = (e < 1.12) & (e > .42)
        b = (np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & ~m; pinta(sub, b & (sub[..., 3] == 0), FERRO[0]); pinta(sub, m, dith(0.52 - (Y[s] - cy) * 0.12, FERRO))
for (cx, w, topo) in [(-452, 34, -340), (-392, 18, -196), (456, 36, -340), (398, 16, -176)]:       # colunas de basalto nas pontas
    for i, dx in enumerate(np.arange(-w, w + 1, 11.0)):
        t_ = topo if topo < -300 else topo + 34 * np.random.RandomState(int(cx) % 97 + i).rand(); u = (X - cx - dx) / 6.2; m = (np.abs(u) < 1) & (Y > t_ + np.abs(u) * 2) & (Y < -72); nq = np.floor((Y + 31 * i) / 37)
        pinta(o.im, m, dith(0.40 - np.where(u > .35, .15, np.where(u < -.35, -.12, 0)) + o.gr + (nq % 3 - 1) * .04, ROCHA)); pinta(o.im, borda(m, 0, -1), ROCHA[7]); pinta(o.im, borda(m, 1, 0), ROCHA[0]); pinta(o.im, m & ((Y + 31 * i) % 37 < 1), ROCHA[1])
o.cola(peca(engrenagem, 76, 76, 38, 38, MATS, 0.4, sd=103, **kw), -338, -98, 38, 38); o.cola(peca(lambda q: engrenagem(q * 1.7, 9), 50, 50, 25, 25, MATS, 0.4, sd=105, **kw), -298, -88, 25, 25)
o.cola(peca(suporte, 76, 78, 38, 70, MATS, 0.3, sd=107, **kw), 338, -76, 38, 70); o.cola(peca(lingotes, 66, 40, 33, 34, MATS, 0.3, sd=109, **kw), -226, -76, 33, 34); o.cola(peca(lingotes, 66, 40, 33, 34, MATS, 0.3, sd=111, vira=True, **kw), 268, -75, 33, 34)
pt = peca(poste, 34, 62, 17, 54, MATS, 0.3, sd=113, **kw); POSTES = [-420, -262, -148, -40, 72, 180, 306, 424]
for a, b in zip(POSTES[:-1], POSTES[1:]):
    if (a, b) in ((-420, -262), (180, 306)): continue
    elos(a + 6, -106, b - 6, -106, 11); elos(a + 6, -92, b - 6, -92, 9)
for cx in POSTES: o.cola(pt, cx, -74, 17, 54)
for cx, y2 in ((-196, -196), (-184, -168), (150, -206), (232, -176), (-352, -210)): elos(cx, -329, cx, y2, 0, 5.2, 3.2); u = np.hypot(X - cx, Y - y2 - 8); m = (np.abs(u - 6) < 1.6) & ~((X < cx) & (Y < y2 + 7)); pinta(o.im, m, dith(0.55 - (X - cx) * .04, FERRO)); pinta(o.im, borda(m, 0, 1), FERRO[0])
m = (Y > -76 - (fbm(X / 16, X * 0, 115, 3) - .5) * 5) & (Y < -70); pinta(o.im, m, dith(0.34 + o.gr, ROCHA)); pinta(o.im, borda(m, 0, -1), ROCHA[6])
P.camada("frente", o.im, o.X0, o.Y0, 0.5, 1.0, -60)
Q = []; w, h = 24, 34; x, y = malha(w, h)                                                          # fogo dos braseiros
for q in range(8):
    im = vazio(w, h); t = np.clip((h - y) / h, 0, 1); n_ = ruido(y / 5 + q, x / 5, 121, 8); n2 = ruido((y + q * 5) / 5, x / 3.4, 123, 8); lg = 8.2 * (1 - t) ** .75 * np.clip(t * 6 + .6, 0, 1); d = np.abs(x - 12 - (n2 - .5) * 9 * t) / np.maximum(lg, .01) + (n2 - .5) * .9 * t; m = d < 1
    pinta(im, m, dith(1.02 - d * .42 - t * .42, LAVA)); pinta(im, borda(m, 1, 0) | borda(m, -1, 0), LAVA[3]); Q.append(im)
P.anim("fogo", Q, 10, [(c - 12, -74 - 46 - 32, (i * 3) % 8) for i, c in enumerate(POSTES)], 0.5, 1.0, -59)
P.pulso("halo_fogo", halo(84, (120, 58, 20)), [(c - 42, -74 - 56 - 42) for c in POSTES], 0.5, 1.0, -61, 0.45, 0.85, 1.3)

# ================================================================ 6. chão: lajes de basalto com brasa nas juntas e o selo do ferreiro
X, Z = chao3d(); rs = np.random.RandomState(9); n1 = fbm(X / 90, Z / 90, 901); n2 = fbm(X / 12, Z / 18, 903, 3); n3 = fbm(X / 60, Z / 60, 905, 3)
pts = np.array([(a * 92 + (b % 2) * 46 + rs.uniform(-17, 17), b * 84 + rs.uniform(-15, 15)) for b in range(-2, 11) for a in range(-19, 20)]); d1 = np.full(X.shape, 1e9); d2 = d1.copy(); idp = np.zeros(X.shape, int)      # lajes quase hexagonais (basalto esfria assim)
for i, (a, b) in enumerate(pts): d = np.hypot(X - a, Z - b); nv = d < d1; d2 = np.where(nv, d1, np.minimum(d2, d)); idp = np.where(nv, i, idp); d1 = np.where(nv, d, d1)
bd = d2 - d1; tom = rs.rand(len(pts))[idp]; junta = bd < 3.2; quina = (bd >= 3.2) & (bd < 7)
v = 0.40 + (tom - .5) * .22 + (n1 - .5) * .22 + (n2 - .5) * .22 - np.clip(Z, 0, 700) / 2600; base = dith(v, ROCHA, .6); base[quina & (n2 > .45)] = dith(v + .16, ROCHA, .6)[quina & (n2 > .45)]; base[junta] = CARVAO[1]
racha = linha(fbm(X / 80, Z / 90, 907, 4) - .5, .7) & (n3 > .60) & (Z < 420); base[racha] = CARVAO[1]
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X)
def metal(m, ramp, c=.5): base[m] = dith(c + (n2 - .5) * .34 + (rs.rand(*X.shape) - .5) * .12 - np.clip(Z - 250, -250, 400) / 2200, ramp, .5)[m]; base[borda(m, 0, 1) & m] = ramp[0]
an = np.abs(R - 176) < 25; metal(an, FERRO[1:7], .42); metal((np.abs(R - 202) < 4) | (np.abs(R - 150) < 4), BRONZE[1:], .55); reb = np.hypot((((A / (2 * np.pi) * 24) % 1) - .5) * 2 * np.pi / 24 * R, R - 176) ; metal(reb < 5, BRONZE[2:], .7)
xz, zz = X / 1.12, (250 - Z) / 1.75                                                                                # o selo: bigorna e martelo cruzado
big = ((np.abs(xz) < 62) & (np.abs(zz + 20) < 17)) | ((xz > 60) & (np.abs(zz + 26) < 11 - (xz - 60) * .3)) | ((np.abs(xz) < 24) & (zz > -5) & (zz < 40)) | ((np.abs(xz) < 50 - (62 - zz) * .5) & (zz > 34) & (zz < 60)); big &= R < 142; metal(big, BRONZE[1:], .52)
mar = ((np.abs(xz * .8 + zz * .6 + 66) < 15) & (np.abs(-xz * .6 + zz * .8 + 56) < 26)); mar &= R < 142; metal(mar, FERRO[2:8], .55)
sulco = ((junta | racha) & (n3 + (n2 - .5) * .3 > .47 + np.clip(Z - 160, 0, 600) / 2600) & ~an & ~big & ~mar) | ((np.abs(R - 163) < 2.4) | (np.abs(R - 189) < 2.4)) | (borda(big, 1, 0) | borda(big, -1, 0) | borda(mar, 1, 0) | borda(mar, -1, 0))
perto_ = np.clip(.62 + (n3 - .4) * 1.2, 0, 1); qs = []
for k, (a, b) in enumerate([(0, 2), (2, 4), (4, 6), (5, 7)]):
    q = base.copy(); q[sulco] = dith(perto_, LAVA[a:b + 1], .9)[sulco]
    brilho_ = (np.roll(sulco, 1, 0) | np.roll(sulco, -1, 0)) & ~sulco & (bayer(*X.shape) < .22 + k * .2); q[brilho_] = (q[brilho_] * (.75 - k * .1) + LAVA[2 + k // 2] * (.25 + k * .1)).astype(np.uint8); qs.append(np.dstack([q, np.full(q.shape[:2], 255, np.uint8)]))
P.chao(qs)
W, H = 1100, 40; x, y = malha(W, H); k = np.clip(1 - y / H, 0, 1) ** 1.4 * (.6 + .6 * fbm(x / 60, x * 0, 131, 3)); P.pulso("clarao", degraus(k, (110, 40, 12)), [(-550, -76)], 0.9, 1.0, -39, 0.35, 0.9, 4.8)      # o lago ilumina a beira da ponte

miudos(P, (LAVA[7], LAVA[6], LAVA[4], LAVA[2]), (LAVA[7], LAVA[5]))
P.l["vagalumes"] = [{"area": [-300, -220, 600, 130], "qtd": 16, "f": 0.4, "fy": 0.9, "z": -56}, {"area": [-260, -200, 520, 90], "qtd": 10, "f": 0.2, "fy": 0.6, "z": -86}]
P.l["brilhos"] = [[-262, -130], [246, -160], [-338, -120], [338, -140], [60, -150]]; P.fim()

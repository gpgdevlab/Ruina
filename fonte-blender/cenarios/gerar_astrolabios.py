"""Palco "O JARDIM DOS ASTROLÁBIOS" (AUREON): um jardim noturno onde o que se planta é latão. As árvores são astrolábios de anéis e dão fruta:
planetas pequenos, que giram no galho. No meio, três arcos de cerca viva, um atrás do outro (o sinal de ORYND); do outro lado do terceiro
é de manhã. O céu gira em volta de uma estrela só, e no golpe forte dá um salto: as estrelas riscam o céu e uma constelação acende
(scripts/ceu_palco.gd). Tudo desenhado em código (original). Formato: scripts/cenario_pixel.gd.   uso: python gerar_astrolabios.py <pasta assets/cenarios>"""
import sys
from multiprocessing import Pool
from ferramentas import *

CEU = hexs("070a24 0b1234 101c48 16305e 1f4a74 34698a 5c8e98 94b4a0 cfd2a0 f2e6b4")
VIA = hexs("16244e 24346a 3c4a86 6a6aa0 a890b0 dcc0b4")
NUVEM = hexs("0f1c46 183060 24487a 3a6890 5e8ea6 94b8ba cfdcc4 f6f0d0")
PEDRA = hexs("0e1434 1a2450 2a3a6a 435886 6880a2 98aebc c8d4cc eff0dc")
SEBE = hexs("04101e 08202e 0c343c 14504a 24705a 4a946a 88b87c c8dc98")
LATAO = hexs("1e1228 3e2430 6c4030 a06a34 d09a42 f0c866 ffe89c fffbdc")
FLOR = hexs("4a5a90 7c90c0 b4c8e4 e4f0f8 ffffff")
LUZ = hexs("a86c34 e8a848 ffd878 fff2b8 fffff0")
DIA = hexs("5ab4d8 80cce4 aee2ec d8f2ec fff6d4 fffdf0")
TRONCO = hexs("0e0c1e 1e1628 342436 543844 7c5650 a8785c cca070")
TRACO = (6, 8, 26)
P = None; CH = -74
MATS = {"latao": (LATAO, .84, .10, .12), "velho": (LATAO[:6], .74, .04, .3), "tronco": (TRONCO, .82, .08, .4), "pedra": (PEDRA, .80, .08, .3), "folha": (SEBE, .80, .02, .8), "luz": (LUZ, .3, .66, 0), "terra": (TRONCO[:4], .6, .1, .6), "vidro": (FLOR, .6, .3, 0), "agua": (hexs("0c1c48 14386c 2c6894 68acc0 c8eceb"), .7, .2, .4)}


def ceu():
    W, H = 640, 320; o = Tela(W, H, -320, -330, 3); X, Y = o.X, o.Y; v = np.clip((Y + 262) / 176, 0, 1) ** 1.7 * .92 + .02 + (fbm(X / 90, Y / 16, 5, 4) - .5) * .07; pinta(o.im, v > -9, dith(v, CEU, .8))
    d = (Y + 214) + (X + 30) * .34 + (fbm(X / 60, Y / 40, 9, 3) - .5) * 40; m = np.exp(-(d / 30) ** 2) * (.35 + .9 * fbm(X / 22, Y / 16, 11, 4)) - .9 * np.exp(-((d - 4) / 8) ** 2) * np.clip(fbm(X / 26, Y / 12, 13, 3) - .36, 0, 1)      # a via de poeira clara, com o rasgo escuro no meio
    q = (m > .30) & (bayer(H, W) < (m - .24) * 3.2); pinta(o.im, q, dith((m - .30) * 1.7, VIA, .8)); P.camada("ceu", o.im, o.X0, o.Y0, .04, .16, -100)


def mar(h, sd, esc, topo, claro):
    """mar de nuvens que emenda nas pontas, aceso por baixo pela manhã do outro lado"""
    W = 640; x, y = malha(W, h); im = vazio(W, h); rs = np.random.RandomState(sd)
    for (cx, cy, r) in sorted([(rs.uniform(0, W), topo + rs.uniform(0, 1) ** 1.3 * (h - topo), rs.uniform(9, 24) * esc) for _ in range(150)], key=lambda q: q[1]):
        dx = (x - cx + W / 2) % W - W / 2; d = np.hypot(dx / 1.5, y - cy) + (ruido(x / 5 % 128, y / 5, sd + 1, 128) - .5) * 3.5; m = d < r; pinta(im, m, dith(claro - (y - cy) / r * .22 - (cy / h) * .16, NUVEM, .8)); pinta(im, m & (d > r - 1.2) & (y < cy), NUVEM[6])
    im[y > h - 6] = [*NUVEM[1], 255]; return im


def longe():
    """terraços soltos com observatórios de cúpula aberta e, no meio, a silhueta de um astrolábio grande como um prédio"""
    o = Tela(680, 220, -340, -260, 21); X, Y = o.X, o.Y
    for cx, ty, w, alt, sd in ((-236, -138, 60, 40, 31), (-92, -150, 34, 30, 33), (112, -156, 40, 34, 35), (252, -140, 62, 42, 37)):
        u = (X - cx) / w; f_ = ty + alt * (1 - np.abs(u) ** 1.4) * (.7 + .6 * fbm(X / 7, X * 0, sd, 3)); m = (np.abs(u) < 1) & (Y > ty) & (Y < f_); pinta(o.im, m, dith(.44 - (Y - ty) / alt * .36 + o.gr + u * .08, PEDRA)); pinta(o.im, m & (Y < ty + 3 + 3 * ruido(X / 3, X * 0, sd)), dith(.42 + o.gr * 2, SEBE)); pinta(o.im, borda(m, 0, -1), SEBE[5])
        for k in range(5): c, r = cx + w * (-.7 + .35 * k), 4 + 3 * ruido(np.array([k * 1.3]), np.array([0.]), sd)[0]; m = np.hypot(X - c, (Y - ty + 2) * 1.1) < r; pinta(o.im, m & (Y < ty + 1), dith(.50 - (Y - ty) / r * .2 + o.gr, SEBE))
    for cx, by, r, vira in ((-248, -139, 21, 1), (238, -141, 25, -1), (112, -157, 11, -1)):      # observatórios
        c = np.abs(X - cx) < r; m = c & (Y < by) & (Y > by - r * .8); pinta(o.im, m, dith(.66 - (X - cx) / r * .28 * vira + o.gr, PEDRA)); pinta(o.im, m & (np.mod(X - cx + 1.5, 7) < 3) & (np.abs(Y - by + r * .38) < r * .18), LUZ[2]); pinta(o.im, c & (np.abs(Y - by + r * .8) < 1), LATAO[4])
        e = np.hypot(X - cx, Y - by + r * .8); m = (e < r * .96) & (Y < by - r * .8); pinta(o.im, m, dith(.62 - (X - cx) / r * .30 * vira - (Y - by + r * .8) / r * .1 + o.gr * .5, LATAO[:7])); an = np.arctan2(-(Y - by + r * .8), (X - cx) * vira); fe = m & (np.abs(an - 1.05) < .16); pinta(o.im, fe, CEU[0])
        a, b = (cx + vira * np.cos(1.05) * r * .4, by - r * .8 - np.sin(1.05) * r * .4), (cx + vira * np.cos(1.05) * r * 1.45, by - r * .8 - np.sin(1.05) * r * 1.45); d, l = segmento(X, Y, a, b, r * .10, r * .14); pinta(o.im, d < 1, dith(.66 - l * .3, LATAO))
    im = F.contorna(o.im, TRACO); nevoa(im, .30 + np.clip((Y + 140) / 50, 0, 1) * .35, NUVEM[3]); P.camada("longe", im, o.X0, o.Y0, .10, .32, -95)


# ---------------------------------------------------------------- árvores de latão
def anel3(p, c, R, r, gx, gz, chato=1.):
    """anel inclinado (gx deita, gz roda), com seção mais larga que grossa"""
    q = F.gira(F.gira(p - V(*c), 2, -gz), 0, -gx); return (np.hypot((np.hypot(q[..., 0], q[..., 2]) - R), q[..., 1] / chato) - r) * .9
def elipse_do(c, R, gx, gz):
    """os dois eixos do mesmo anel, para a fruta andar em cima dele: centro + a*cos + b*sin (y da tela para baixo; z = para a câmera)"""
    vs = []
    for v in ((R, 0, 0), (0, 0, R)): q = F.gira(F.gira(np.array([v], np.float32), 0, gx), 2, gz)[0]; vs.append(q)
    return vs
# x do pé, altura, inclinação do tronco, copas (x, y, raio, deita, roda), semente
ARV = [(-188, 124, 10, ((-4, 104, 34, 24, 16), (-42, 66, 19, 30, -26), (38, 62, 15, 18, 34)), 1),
       (196, 128, -12, ((2, 108, 36, 22, -18), (-42, 66, 17, 28, 24), (40, 62, 19, 26, -36)), 2),
       (-366, 120, 6, ((0, 98, 32, 26, -14), (34, 58, 16, 20, 30)), 3), (370, 120, -6, ((0, 100, 33, 24, 18), (-34, 60, 17, 26, -28)), 4)]
AW, AH = 170, 170
def arvore(k):
    x0, alt, inc, copas, sd = ARV[k]
    def cena(p):
        y = p[..., 1]; L = []; tr = []
        mei = V(inc * .9, alt * .30, 0); topo = V(copas[0][0], copas[0][1] - copas[0][2], 0); torce = .9 * np.sin(np.arctan2(p[..., 2], p[..., 0]) * 4 + y * .16)
        tr += [capsula(p, (0, 0, 0), mei, 7.5, 5.2), capsula(p, mei, topo, 5.2, 3.2)]
        for a in range(5): g = a * 1.26 + sd; tr.append(capsula(p, (0, 7, 0), (np.cos(g) * 17, -2, np.sin(g) * 11), 4.2, 1.8))      # raízes
        for (cx, cy, R, *_ ) in copas[1:]: tr.append(capsula(p, V(inc * .75, cy * .52, 0), (cx * .72, cy - R - 3, 0), 3.4, 2.2)); tr.append(capsula(p, (cx * .72, cy - R - 3, 0), (cx, cy - R, 0), 2.2, 1.7))
        L.append((fundir(tr, 5) - torce * .5, "tronco"))
        for (cx, cy, R, gx, gz) in copas:
            c = (cx, cy, 0); L.append((anel3(p, c, R, 1.9, gx, gz, 1.5), "latao")); L.append((np.maximum(np.abs(np.hypot(p[..., 0] - cx, p[..., 1] - cy) - R) - 1.5, np.abs(p[..., 2]) - 1.5), "velho"))      # o anel de fora, de pé, e o que a fruta percorre
            L.append((anel3(p, c, R * .66, 1.2, gx - 78, gz + 40), "velho")); L.append((bola(p, c, R * .15), "luz")); L.append((capsula(p, (cx, cy - R, 0), (cx, cy + R + 5, 0), .9), "velho")); L.append((ovo(p, (cx, cy + R + 6, 0), (2.4, 4, 2.4)), "latao"))
            q = p - V(*c); an = np.arctan2(q[..., 1], q[..., 0]); den = np.maximum(np.abs(np.hypot(q[..., 0], q[..., 1]) - R - 2.4) - 1.2, np.abs(q[..., 2]) - 1.2); L.append((np.where(np.mod(an * 24 / 6.2832, 1) < .35, den, 9.), "latao"))      # a régua de graus
        for (cx, cy, R, *_ ) in copas:      # folhas onde o galho segura o anel
            L.append((fundir([ovo(p, (cx + a * R * .34, cy - R + b, 3 * (-1) ** i), (R * .26, R * .13, R * .2)) for i, (a, b) in enumerate(((-1, 1), (1, 1), (-.4, -4), (.5, -3)))], 2) + .7 * np.sin(p[..., 0] * 1.3) * np.sin(p[..., 1] * 1.5 + p[..., 2]), "folha"))
        return L
    return volume(cena, AW, AH, AW // 2, AH - 10, MATS, luz=(-.35, .55, .76) if x0 > 0 else (.35, .55, .76), prof=80, passos=70, traco=TRACO, sd=sd)


def planeta(R, tipo, anel=False, n=12):
    """um planeta que gira: a pele é uma faixa que emenda, vista na esfera. Luz de cima, borda escura"""
    W = int(R * (3.4 if anel else 2)) + 5; H = int(R * 2) + 5; x, y = malha(W, H); ux, uy = (x - W / 2) / R, (y - H / 2) / R; d = np.hypot(ux, uy); ok = d < 1; z = np.sqrt(np.clip(1 - d * d, 0, 1)); pal = [hexs("142a5c 2058a0 4a9cc8 bfe6dc 3c8a58 8cc070"), hexs("4a1c30 8c3c38 cc7444 f0b468 ffe4a8"), hexs("2c2050 5a3c88 9470bc d4b0e0 fff0f4"), hexs("4a4060 84789a bcb4c4 f0ecdc"), hexs("0c3444 1c7478 58bca0 c4ecc0")][tipo]; Q = []
    for k in range(n):
        lon = np.arctan2(ux, z) / (2 * np.pi) + k / n; lat = np.arcsin(np.clip(uy, -1, 1)); v = fbm(np.mod(lon, 1) * 6, lat * (2.4 if tipo in (0, 3) else 5) + 3, 40 + tipo, 3, 6); lu = .30 + .62 * (z * .62 - uy * .55 - ux * .20); q = vazio(W, H)
        if tipo == 0: terra = v > .55; pinta(q, ok, dith(lu * .62, pal[:4], .5)); pinta(q, ok & terra, dith(lu, pal[4:], .5)); pinta(q, ok & (fbm(np.mod(lon + .3, 1) * 8, lat * 6, 61, 2, 8) > .66), pal[3])
        else: pinta(q, ok, dith(lu * .8 + (v - .5) * (.75 if tipo != 3 else .5) + (.12 * np.sin(lat * 9) if tipo in (1, 2) else 0), pal, .4))
        q = F.contorna(q, TRACO)
        if anel: e = np.hypot(ux / 1.62, (uy + ux * .16) / .34); m = (np.abs(e - .92) < .12) & ((uy + ux * .16 > 0) | (d > 1.05)); pinta(q, m, LATAO[6]); pinta(q, m & (e > .98), LATAO[4])
        Q.append(q)
    return Q


# ---------------------------------------------------------------- os três arcos
def arcos():
    W, H = 720, 190; o = Tela(W, H, -360, -70 - 190, 41); X, Y = o.X, o.Y; b = CH; gr = fbm(X / 2.2, Y / 2.2, 43, 2) - .5; gr2 = fbm(X / 7, Y / 6, 45, 3) - .5
    def sebe(m, alto, k=0., topo=None): pinta(o.im, m, dith(alto + gr * .62 + gr2 * .5 + k, SEBE, .6))
    for cx, w, h in ((-300, 74, 38), (-164, 70, 48), (164, 70, 48), (300, 76, 38)):      # muros de cerca viva, com bolas e cones aparados
        m = (np.abs(X - cx) < w + gr * 4) & (Y < b + 2) & (Y > b - h + gr * 4); sebe(m, .44 - (Y - b + h) / h * .20); sebe(m & (Y < b - h + 5), .66); pinta(o.im, borda(m, 0, -1) & (gr > -.1), SEBE[6])
        for s in (-.7, 0, .7):
            c = cx + s * w; e = np.hypot(X - c, Y - b + h + 7) + gr * 4; m = e < 10; sebe(m, .56 - (Y - b + h + 7) / 10 * .24 - (X - c) / 10 * .10); pinta(o.im, borda(m, 0, -1) & (gr > 0), SEBE[6])
    fl = np.random.RandomState(5)
    for _ in range(150):      # flores que só abrem de noite
        a, c = fl.uniform(-356, 356), fl.uniform(b - 46, b); i, j = int(c - o.Y0), int(a - o.X0)
        if 1 < i < H - 2 and 1 < j < W - 2 and o.im[i, j, 3] and abs(a) > 98: o.im[i, j, :3] = FLOR[4]; [o.im.__setitem__((i + p, j + q, slice(0, 3)), FLOR[2]) for p, q in ((0, 1), (1, 0), (0, -1)) if o.im[i + p, j + q, 3]]
    esc = ((101, 116, 1.0), (65, 85, .72), (43, 62, .5))      # meia largura por fora, altura por fora, tamanho
    def dentro(l, a): return (np.abs(X) < l) & (Y < b + 2) & ((Y > b - a + l) | (np.hypot(X, Y - (b - a + l)) < l))
    vaos = []
    for n, (l, a, k) in enumerate(esc):
        g = 20 * k + 6 * (n == 0); li, ai = l - g, a - g; fora, vao = dentro(l + gr * 4, a + gr2 * 3), dentro(li + gr * 2, ai); m = fora & ~vao; r = np.where(Y > b - a + l, np.abs(X), np.hypot(X, Y - (b - a + l))); t = (r - li) / g
        lado = np.where(Y > b - a + l, np.sign(X), X / np.maximum(r, 1)); alto = .40 + .24 * np.sin(np.clip(t, 0, 1) * np.pi) - (Y > b - 26) * .05 + np.where(Y < b - a + l, .16 * (-(Y - (b - a + l)) / np.maximum(r, 1)), 0) - lado * .05
        sebe(m, alto, n * .02); mio = m & (t < .24); pinta(o.im, mio, dith(.52 + n * .14 + gr * .5, SEBE[2:] if n < 2 else np.concatenate([SEBE[3:], LUZ[3:4]]), .6)); pinta(o.im, borda(fora, 0, -1) & (gr > -.1), SEBE[6])
        for s in (-1, 1):      # pé de mármore
            u = X - s * (l - g / 2); m = (np.abs(u) < g / 2 + 3 * k) & (Y > b - 11 * k) & (Y < b + 2); pinta(o.im, m, dith(.62 - u / g * .3 + o.gr, PEDRA)); pinta(o.im, m & (Y < b - 9 * k), PEDRA[6])
        c_ = b - a - 3 * k; m = np.maximum(np.abs(X) * .9, np.abs(Y - c_)) + .45 * np.minimum(np.abs(X), np.abs(Y - c_)) < 8.5 * k; pinta(o.im, m, dith(.72 - (X + Y - c_) / 24, LATAO, .4)); pinta(o.im, np.hypot(X, Y - c_) < 2.6 * k, LUZ[3])      # fecho de latão
        vaos.append((vao, li, ai))
        if n < 2: prof = vao & ~dentro(esc[n + 1][0], esc[n + 1][1]); alto_ = np.clip((b - Y) / 100, 0, 1); pinta(o.im, prof, dith(.20 + .14 * n + gr * .3 + gr2 * .3 + (.10 if n else 0), SEBE, .6)); ch = prof & (Y > b - 7 + 3 * n) & (np.abs(X) < li); pinta(o.im, ch, dith(.40 + n * .16 + gr * .3, PEDRA, .6))
    v = vaos[-1][0]; hz = b - 15; cy = .30 + np.clip((Y - b + 58) / 46, 0, 1) * .62 + (fbm(X / 14, Y / 5, 47, 3) - .5) * .3; pinta(o.im, v, dith(cy, DIA, .7))      # a manhã
    m = v & (np.hypot(X - 7, Y - hz + 9) < 6); pinta(o.im, m, DIA[5]); co = hz + 2 - 4 * np.sin(X / 9 + 1) - 2 * np.sin(X / 4); m = v & (Y > co); pinta(o.im, m, dith(.55 + (co - Y) / 30 + gr * .5, hexs("2c7c54 4aa45c 84c468 c4e080 f0f0a4"), .6)); m = v & (np.abs(X + 2 + (Y - b) * .25) < 1.5 + (Y - co) * .35) & (Y > co); pinta(o.im, m, DIA[4])
    for a_ in (-15, 14, -9): m = v & (np.hypot((X - a_) * 1.2, Y - hz - 1) < 3.4); pinta(o.im, m, hexs("3c945a")[0])
    m = (np.abs(X) < esc[2][0] - 10 + (Y - b + 4) * 4) & (Y > b - 2) & (Y < b + 8); q = m & (bayer(H, W) < .5); pinta(o.im, q & (o.im[..., 3] > 0), DIA[4])
    for cx, h in ((-222, 30), (222, 30), (-118, 24), (118, 24)):      # canteiros de pedra com relógio de sol
        m = (np.abs(X - cx) < 3.2) & (Y < b + 2) & (Y > b - h); pinta(o.im, m, dith(.62 - (X - cx) / 9 + o.gr, PEDRA)); m = (np.abs(X - cx) < 9) & (np.abs(Y - b + h) < 1.7); pinta(o.im, m, dith(.74 - (X - cx) / 30, LATAO)); m = (X - cx > -4) & (X - cx < 5) & (Y < b - h) & (Y > b - h - 1.1 * (5 - (X - cx))); pinta(o.im, m, LATAO[5])
    im = F.contorna(o.im, TRACO); nevoa(im, np.where(v, 0, .14 + np.clip((np.abs(X) - 104) / 200, 0, 1) * .10), NUVEM[2]); P.camada("arcos", im, o.X0, o.Y0, .30, .66, -86); P.l["porta"] = [0, b - 30]


def vaso(k):
    """à frente: canteiro de pedra com muda de astrolábio, esfera de água presa em aros, e regador esquecido"""
    def muda(p):
        an = np.arctan2(p[..., 2], p[..., 0]); L = [(np.maximum(np.hypot(p[..., 0], p[..., 2]) - (13 + 4 * np.clip(p[..., 1] / 18, 0, 1) - 1.2 * np.abs(np.sin(an * 5))), np.maximum(-p[..., 1], p[..., 1] - 18)) * .8, "pedra"), (np.maximum(np.hypot(p[..., 0], p[..., 2]) - 18.5, np.abs(p[..., 1] - 19) - 2), "pedra"), (np.maximum(np.hypot(p[..., 0], p[..., 2]) - 15.5, np.abs(p[..., 1] - 20.6) - 1), "terra"), (capsula(p, (0, 20, 0), (3, 36, 0), 1.6, 1.2), "tronco"), (bola(p, (3, 46, 0), 2.6), "luz")]
        L += [(anel3(p, (3, 46, 0), 9.5, 1.2, 24, 20), "latao"), (anel3(p, (3, 46, 0), 7, .9, -60, -30), "velho")]; L.append((fundir([ovo(p, (a, 24 + b, c), (6, 2.4, 4)) for a, b, c in ((-7, 0, 6), (8, 1, 6), (0, 0, 10), (-3, 5, 2), (8, 6, 0))], 1.5) + .6 * np.sin(p[..., 0] * 1.6) * np.sin(p[..., 2] * 1.4), "folha")); return L
    def fonte(p):
        rr = np.hypot(p[..., 0], p[..., 2]); L = [(np.maximum(rr - (9 + 7 * np.exp(-p[..., 1] / 3)), np.maximum(-p[..., 1], p[..., 1] - 17)) * .7, "pedra"), (np.maximum(np.abs(rr - 13) - 5, np.abs(p[..., 1] - 18) - 1.6), "pedra"), (bola(p, (0, 36, 0), 13.2) + .35 * np.sin(p[..., 0] * .8 + p[..., 1] * .5), "agua")]
        return L + [(anel3(p, (0, 36, 0), 17, 1.4, 78, 0), "latao"), (anel3(p, (0, 36, 0), 17, 1.4, 20, 24), "latao"), (ovo(p, (0, 55, 0), (2, 4, 2)), "latao")]
    def regador(p):
        rr = np.hypot(p[..., 0], p[..., 2]); al = np.maximum(np.abs(np.hypot(p[..., 0] + 8, p[..., 1] - 9) - 8) - 1.1, np.abs(p[..., 2]) - 1.2)
        return [(np.maximum(rr - (8.5 - p[..., 1] * .10), np.maximum(-p[..., 1], p[..., 1] - 14)) * .9, "latao"), (capsula(p, (7, 4, 0), (21, 17, 0), 2, 1.4), "latao"), (ovo(p, (22, 18, 0), (3.4, 2, 3.4)), "velho"), (np.where(p[..., 0] < -6, al, 9), "velho"), (np.maximum(rr - 7, np.abs(p[..., 1] - 13.6) - .8), "agua")]
    c, W, H = ((muda, 56, 72), (fonte, 56, 76), (regador, 60, 40))[k]; return volume(c, W, H, W // 2, H - 8, MATS, luz=(-.3, .6, .74), prof=40, passos=60, traco=TRACO, sd=70 + k)


def perto(arv, vas):
    W, H = 860, 240; T = Tela(W, H, -430, CH + 8 - 240, 60); X, Y = T.X, T.Y; im = T.im; P.l["frutas"] = []; gr = fbm(X / 2.4, Y / 2.4, 63, 2) - .5; tex = {}
    for k in (2, 3, 0, 1):
        x0, alt, inc, copas, sd = ARV[k]; T.cola(arv[k], x0, CH + 2, AW // 2, AH - 10)
        for i, (cx, cy, R, gx, gz) in enumerate(copas):
            a, b = elipse_do((cx, cy, 0), R, gx, gz); n = 2 if i == 0 else 1
            for j in range(n):
                r = [(9, 6), (6, 5), (5, 4)][min(i, 2)][j] if k < 2 else [(7, 5), (5, 4)][min(i, 1)][j]; t = (k * 2 + i * 3 + j) % 5; an = i == 0 and j == 0 and k in (0, 3); nome = f"fruta_{r}{t}{'a' if an else ''}.png"
                if nome not in tex: Q = planeta(r, t, an); tex[nome] = Q[0].shape[1], Q[0].shape[0]; P.tex(nome, np.concatenate(Q, 1))
                P.l["frutas"].append(dict(tex=nome, quadros=12, centro=[x0 + cx, CH + 2 - cy], a=[round(float(a[0]), 2), round(float(-a[1]), 2), round(float(a[2]), 2)], b=[round(float(b[0]), 2), round(float(-b[1]), 2), round(float(b[2]), 2)], volta=round((9 + R * .28) * (1 if (i + k) % 2 else -1) * (1 + .5 * j), 2), fase=round(j * .47 + i * .3 + k * .21, 3), f=.5, z=-60))
    for cx, w, h, sd in ((-286, 48, 17, 1), (-110, 30, 13, 2), (112, 32, 13, 3), (290, 46, 17, 4), (-416, 30, 20, 5), (420, 30, 20, 6)):      # canteiros baixos
        alt = h * np.sqrt(np.clip(1 - ((X - cx) / w) ** 2, 0, 1)) * (.75 + .5 * fbm(X / 6, X * 0, sd, 2)); m = (np.abs(X - cx) < w) & (Y < CH + 4) & (Y > CH + 4 - alt + gr * 5); pinta(im, m, dith(.44 - (Y - CH + h) / h * .16 + gr * .9 + (fbm(X / 7, Y / 5, sd + 80, 3) - .5) * .5, SEBE, .6)); pinta(im, borda(m, 0, -1) & (gr > -.1), SEBE[6])
        rs = np.random.RandomState(sd)
        for _ in range(int(w * .5)):
            a, c = rs.uniform(cx - w, cx + w), rs.uniform(CH - h, CH + 2); i, j = int(c - T.Y0), int(a - T.X0)
            if 2 < i < H - 2 and 2 < j < W - 2 and m[i, j]:
                for p, q, cor in ((0, 0, 4), (0, 1, 3), (0, -1, 3), (1, 0, 2), (-1, 0, 3)): im[i + p, j + q, :3] = FLOR[cor]
                im[i, j, :3] = LUZ[2]
    for k, x in ((1, -132), (0, 138), (2, -84), (0, -312), (1, 318)): q = vas[k]; T.cola(q, x, CH + 6, q.shape[1] // 2, q.shape[0] - 8)
    im2 = F.contorna(im, TRACO); P.camada("perto", im2, T.X0, T.Y0, .5, 1., -60)
    lin, col = np.nonzero((im2[..., :3].astype(int).sum(-1) > 660) & (im2[..., 3] > 0)); s = np.random.RandomState(2).choice(len(lin), 18, False); P.l["brilhos"] = [[int(col[i] + T.X0), int(lin[i] + T.Y0)] for i in s]
    P.pulso("clarao", halo(70, (92, 64, 24), 1.6, 6), [(ARV[k][0] + c[0] - 35, CH + 2 - c[1] - 35) for k in range(4) for c in ARV[k][3][:1]], .5, 1., -59, .45, .85, 3.6)


def chao():
    """lajes claras com relva nas juntas e, no meio, a chapa do astrolábio: a rede de ponteiros, cada um para uma estrela"""
    X, Z = chao3d(); w, h = 1520, 116; f = ((-76 + np.arange(h) + .5 + 152) / 152)[:, None]; ZC = 150.; e = .024 / np.sqrt(np.maximum(f, .5)); pu, pz = 1 / np.maximum(f, .5), 4.6 / np.maximum(f, .5) ** 2; so = np.random.RandomState(6).rand(64, 64)
    LA, LZ = 96., 84.; lin = np.floor(Z / LZ); u = X / LA + .5 * np.mod(lin, 2); col = np.floor(u); fx, fz = (u - col) * LA, (Z / LZ - lin) * LZ; s = so[lin.astype(int) % 64, col.astype(int) % 64]; nuv = fbm(X / 150, Z / 110, 9, 4); bor = fbm(X / 8, Z / 14, 21, 2)
    dx, dz = np.minimum(fx, LA - fx), np.minimum(fz, LZ - fz); v0 = .46 + (nuv - .5) * .40 - (1 - f) * .02 + .12 * np.exp(-(X / 330) ** 2) + (fbm(X / 9, Z / 14, 12, 2) - .5) * .12; luz_ = np.clip(1 - np.abs(X) / (60 + Z * .10), 0, 1) * np.clip((Z - 60) / 500, 0, 1); v = v0 + (s - .5) * .16; im = vazio(w, h); im[..., 3] = 255
    im[..., :3] = dith(v, PEDRA, .7); pinta(im, (dz < pz * 1.3) & (fz > LZ / 2), dith(v + .14, PEDRA, .5)); jun = (dx < pu * .8 + 5 * np.clip(bor - .42, 0, 1) * 4) | (dz < pz * .5 + 5 * np.clip(bor - .42, 0, 1) * 5); pinta(im, jun, dith(.34 + (bor - .5) * 1.1, SEBE, .7)); pinta(im, (dx < pu * .7) | (dz < pz * .4), SEBE[1])
    R = np.hypot(X, Z - ZC) / 150; an = np.arctan2(Z - ZC, X); disco = R < 1.2; pinta(im, disco, dith(v0 - .16 + (R > 1.02) * .10, PEDRA, .6)); pinta(im, np.abs(R - 1.2) < e, PEDRA[0])
    ex = np.hypot(X, Z - ZC - 34) / 150      # o círculo da eclíptica, fora do centro como em todo astrolábio
    risc = (np.abs(R - 1.02) < e * 1.5) | (np.abs(R - 1.14) < e * .9) | (np.abs(R - .30) < e) | (np.abs(ex - .60) < e * 1.5) | (np.abs(ex - .70) < e * .8) | ((R > 1.03) & (R < 1.13) & (np.mod(an * 72 / 6.2832, 1) < .22)) | ((ex > .60) & (ex < .70) & (np.mod(np.arctan2(Z - ZC - 34, X) * 36 / 6.2832, 1) < .25))
    risc |= ((np.abs(X) < pu * 1.2) | (np.abs(Z - ZC) < pz * .55)) & (R < 1.02) & (R > .30)
    for i, (r_, g) in enumerate(((.80, .5), (.86, 1.3), (.78, 2.2), (.88, 2.7), (.84, 4.2), (.80, 5.4), (.46, .1), (.42, 3.3))):      # ponteiros curvos: chamas finas que apontam uma estrela
        t = np.clip((R - r_ + .20) / .20, 0, 1); d = np.abs(np.angle(np.exp(1j * (an - g - .35 * (1 - t))))) * R; risc |= (d < .045 * (1 - t) + e * .5) & (R > r_ - .20) & (R < r_)
    risc &= disco; pinta(im, np.roll(risc, 1, 0) & ~risc & disco, PEDRA[1]); pinta(im, risc, dith(.60 + (nuv - .5) * .5, LATAO, .5)); cl = (luz_ * .7 > bayer(h, w)) & ~risc; im[cl, :3] = np.minimum(255, im[cl, :3].astype(int) + (46, 44, 16)).astype(np.uint8); qs = []      # a manhã que escapa pelos arcos
    for n in range(4):
        q = im.copy()
        if n: k = n / 3; pinta(q, risc, LATAO[min(7, 4 + n)]); ha = disco & ~risc & (np.minimum(np.abs(R - 1.02), np.abs(ex - .60)) < .04 + .07 * k) & (.25 + .4 * k > bayer(h, w)); q[ha, :3] = np.minimum(255, q[ha, :3].astype(int) + (54, 38, 8))
        qs.append(q)
    P.chao(qs)


if __name__ == "__main__":
    P = Palco(sys.argv[1], "astrolabios", "O JARDIM DOS ASTROLÁBIOS", 26, [12, 20, 54], [226, 236, 255])
    with Pool(4) as pool: A_ = pool.map_async(arvore, range(4), 1); B_ = pool.map_async(vaso, range(3), 1); arv, vas = A_.get(), B_.get()
    ceu(); longe(); P.camada("nuvens_longe", mar(74, 131, .62, 20, .62), 0, -140, .07, .28, -97, vel=2); P.camada("nuvens", mar(86, 137, 1., 24, .50), 0, -126, .14, .38, -93, vel=4); arcos(); perto(arv, vas); chao()
    P.pulso("manha", halo(150, (88, 84, 40), 1.4, 6), [(-75, CH - 36 - 75)], .30, .66, -85, .45, .8, 5.0)
    P.l["ceu_gira"] = dict(centro=[-34, -196], f=.04, fy=.16, z=-99, raio=330, qtd=230, piso=-128); P.l["vagalumes"] = [{"area": [-320, -170, 640, 84], "qtd": 14, "f": .5, "fy": 1., "z": -57}, {"area": [-240, -150, 480, 60], "qtd": 8, "f": .3, "fy": .66, "z": -84}]
    miudos(P, [(255, 250, 200), (255, 216, 120), (150, 110, 60), (60, 50, 60)], [(255, 255, 255), (255, 232, 170)]); P.fim()

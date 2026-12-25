"""Palco "O MAR PETRIFICADO" (OSSARA): o fundo do mar que secou. As ondas viraram pedra no meio do movimento, com um bicho no salto e
um barco no alto de uma vaga. Não há água, mas o mar não foi embora de todo: sombras de cardume cruzam o chão e, nos golpes fortes, a
luz de água volta a dançar na pedra. No centro, o sol cortado por uma linha. Tudo desenhado em código (original).
Formato: scripts/cenario_pixel.gd.      uso: python gerar_marpedra.py <pasta assets/cenarios>"""
import sys
from ferramentas import *

CEU = hexs("1c4a62 24627a 34808e 52a09e 7cbcac a8d2b4 d2e2ba f2e8c0 fff4d6")
PEDRA = hexs("202c4a 2e4a66 48707e 789490 a8ac94 d0c298 e8d8ac f8f0d0")       # onda de perto: ainda azul na sombra, creme no sol
LONGE = hexs("4a6478 668088 8a9c94 b0b4a0 d0caa8 eadfb8")
SAL = hexs("6c6a80 948e98 bcb4ae dcd6c4 f4f0dc ffffff")
BICHO = hexs("22263e 363a52 505464 727474 98948a bcb49e dcd4b4 f6f0d2")
MADEIRA = hexs("241c2c 3a2a34 5a3e3c 7c5a48 a07c5a c4a478")
PANO = hexs("5a4a54 84706c b09c88 d6c6a6 f0e6c8")
AGUA = hexs("2c7c88 48aca8 84d8c4 c8f4dc f8fff0")
CHAO = hexs("443c56 5c4e62 7a6668 988070 b49a7c ccb48e e0cca6 f2e4c4")
TRACO = (30, 26, 48)
P = Palco(sys.argv[1], "marpedra", "O MAR PETRIFICADO", 24, [82, 150, 154], [255, 244, 222])
CH = -73


def campo(pts, passo=1.0, folga=70):
    """distância com sinal até um contorno fechado, numa grade que o traçado de raios consulta"""
    pts = np.asarray(pts, float); x0, y0 = pts.min(0) - folga; x1, y1 = pts.max(0) + folga; gx, gy = np.meshgrid(np.arange(x0, x1, passo), np.arange(y0, y1, passo)); D = np.full(gx.shape, 1e9)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]; ab = b - a; t = np.clip(((gx - a[0]) * ab[0] + (gy - a[1]) * ab[1]) / max(ab @ ab, 1e-9), 0, 1); D = np.minimum(D, np.hypot(gx - a[0] - ab[0] * t, gy - a[1] - ab[1] * t))
    D = np.where(poligono(gx, gy, pts), -D, D).astype(np.float32); h, w = D.shape

    def f(x, y):
        u = np.clip((x - x0) / passo, 0, w - 1.01); v = np.clip((y - y0) / passo, 0, h - 1.01); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
        return (D[j, i] * (1 - a) + D[j, i + 1] * a) * (1 - b) + (D[j + 1, i] * (1 - a) + D[j + 1, i + 1] * a) * b
    return f


def curva(pts, n=10):
    """linha macia que passa por todos os pontos"""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); s = []
    for i in range(1, len(p) - 2):
        for t in np.arange(n) / n: s.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return np.array(s + [p[-2]])


def ceu():
    W, H = 640, 200; x, y = malha(W, H); v = np.clip(y / 186, 0, 1) ** 1.25 + (fbm(x / 120, y / 14, 3) - .5) * .13; im = vazio(W, H); im[..., 3] = 255; im[..., :3] = dith(v, CEU, .9)
    d = np.hypot(x - 330, y - 118); im[d < 15] = [255, 252, 236, 255]; h = np.clip(1 - (d - 15) / 60, 0, 1) ** 1.6 * (d >= 15); q = h * .8 > bayer(H, W); im[q, :3] = CEU[8]
    for sd, yy, k in ((11, 52, 1.0), (15, 84, .7), (19, 132, .5)):       # nuvens compridas, em escamas, como areia de maré
        n = fbm(x / 70, (y - yy) / 7, sd, 3) - np.abs(y - yy) / (30 * k) + .1 * np.sin(x / 5 + y * .9); m = n > .40; pinta(im, m, dith(.70 + (n - .40) * 1.4 - (y - yy) / 90, CEU, .7))
    P.camada("ceu", im, -320, -262, .05, .15, -100)


def vagas():
    """as ondas de longe, em fileiras, todas de pedra"""
    W, H = 640, 80; L = 72; x, y = malha(W, H); im = vazio(W, H)
    for sd, base, alt, per, k in ((3, 26, 9, 58, .55), (7, 15, 15, 92, .32), (13, 3, 20, 137, .12)):
        c = np.arange(W) + .5; f = np.mod(c / per + .25 * np.sin(c / 71 + sd), 1); cr = np.where(f < .72, (f / .72) ** 1.9, 1 - (np.maximum(f - .72, 0) / .28) ** .55); am = .55 + .6 * fbm(c / 90, c * 0, sd, 2); topo = L - base - alt * cr * am; prof = y - topo[None]; m = (prof > 0) & (y < H)
        face = f[None] > .72; v = np.where(face, .22 + prof / 60, .72 - prof / 46) + .16 * np.sin(prof * 1.1 + 3 * fbm(x / 22, y / 9, sd + 2, 2)) * .5 + (fbm(x / 9, y / 4, sd + 5, 2) - .5) * .2; q = im.copy(); pinta(q, m, dith(v, LONGE, .6)); pinta(q, m & (prof < 1.6) & (f[None] > .3), LONGE[5]); a = q.copy(); a[~m, 3] = 0; nevoa(a, k, CEU[6]); im[m] = a[m]
    P.camada("vagas", im, -320, -76 - L, .18, .4, -92)


def barco():
    """um barco parado no alto de uma vaga, torto, com o que sobrou da vela"""
    W, H = 200, 150; T = Tela(W, H, -100, -150 + 8, 30); X, Y = T.X, T.Y; im = T.im; h = -Y
    cr = 40 * np.exp(-((X + 6) / 52) ** 2) + 9 * np.exp(-((X - 66) / 24) ** 2) + 5; prof = cr - h; m = prof > 0
    a = -.20; bx, by = -4, 44; u = (X - bx) * np.cos(a) + (h - by) * np.sin(a); v = -(X - bx) * np.sin(a) + (h - by) * np.cos(a)
    borda_ = 15 + (u / 44) ** 2 * 11 + (u > 30) * (u - 30) * .5; casco = (np.abs(u) < 47) & (v < borda_) & (v > -4 + (np.abs(u) / 47) ** 3.2 * 26)
    for mx, alt, ra in ((-14, 72, 1.9), (18, 46, 1.6)):
        q = (np.abs(u - mx - .02 * v) < ra) & (v > 10) & (v < alt + 3 * ruido(u * 2, u * 0, 6)); pinta(im, q, dith(.55 - (u - mx) / 6 + T.gr, MADEIRA, .5))
    q = (np.abs(v - 58 + u * .04) < 1.3) & (np.abs(u + 14) < 24); pinta(im, q, dith(.6 + T.gr, MADEIRA, .5))
    pinta(im, casco, dith(.50 - u / 160 - (np.mod(v - (u / 44) ** 2 * 8, 5) < 1) * .24 + (v - 8) / 70 + T.gr * 1.4, MADEIRA, .5)); pinta(im, casco & (v > borda_ - 2.6), MADEIRA[5])
    rombo = ((u + 20) / 11) ** 2 + ((v - 7) / 6) ** 2 + (ruido(u / 3, v / 3, 8) - .5) < 1; pinta(im, rombo & casco, MADEIRA[0]); pinta(im, rombo & casco & (np.mod(u, 6) < 1.4), MADEIRA[2])
    ps = prof + 5 * fbm(X / 14, Y / 14, 33, 2) - 2; m = ps > 0; pinta(im, m, dith(.66 - ps / 62 - (X + 6) / 260 + .10 * np.sin(ps * .85) + T.gr, PEDRA, .6)); pinta(im, m & (ps < 2.2), SAL[4])
    im2 = F.contorna(im, TRACO); nevoa(im2, .26, CEU[5]); P.camada("barco", im2, 14 - 100, CH - 142, .32, .65, -86)
    qs = []      # a vela rasgada: a única coisa mole do lugar
    for n in range(6):
        q = vazio(W, H); f = 2 * np.pi * n / 6; k = np.clip((56 - v) / 40, 0, 1); on = np.sin(u / 7 - v / 9 + f) * (1 + 3 * k); larg = 21 - 7 * k; mm = (np.abs(u + 14 - 5 * k - on * .5 - 4 * k * np.sin(f)) < larg) & (v < 57) & (v > 24 + 13 * ruido((u + 90) / 4.5, u * 0 + 1, 12) + on * .6); mm &= ~((((u + 22 - on) / 5) ** 2 + ((v - 42) / 4) ** 2) < 1)
        pinta(q, mm, dith(.60 + .20 * np.sin(u / 7 - v / 9 + f + .8) - k * .1, PANO, .6)); q = F.contorna(q, TRACO); nevoa(q, .22, CEU[5]); qs.append(q)
    P.anim("vela", qs, 7, [(14 - 100, CH - 142, 0)], .32, .65, -85)


def onda():
    """a onda grande quebrando, em 3D: o corte da ponta mostra as camadas da pedra"""
    dorso = curva([(-150, -8), (-120, 14), (-84, 44), (-52, 82), (-18, 116), (22, 134), (62, 130), (92, 108), (106, 78), (103, 58)]); dentro = curva([(103, 58), (94, 74), (76, 90), (48, 96), (20, 84), (4, 58), (8, 32), (30, 14), (66, 5), (112, -8)])
    f = campo(np.vstack([dorso, dentro[1:]])); fi = np.radians(47); ex, ez = V(np.cos(fi), 0, np.sin(fi)), V(-np.sin(fi), 0, np.cos(fi)); O = V(-232, 0, 60); L = 330.0
    def cena(Q):
        p = Q - O; a, b = p @ ex, -(p @ ez); k = np.clip(b / L, -.1, 1.1); s = 1.12 - .62 * k + .05 * np.sin(k * 11); x, y = a / s + 14 * np.sin(k * 6), p[..., 1] / s
        cr = np.hypot(x - 52, y - 50); an = np.arctan2(y - 50, x - 52); cam = np.sin(cr * .42 + an * 1.4 + 1.5 * np.sin(k * 9)) ; lab = np.clip((x - 60) / 45, 0, 1) * np.clip(y / 60, 0, 1)
        d = f(x, y) * s * .8; par_ = np.clip(1 - np.abs(cr - 48) / 16, 0, 1) * np.clip((x - 0) / 10 + 1, 0, 1); d = d + par_ * 1.3 * np.sin(b * .16 + an * 1.5 + 1.5 * np.sin(b * .05)) ** 3 + cam * .75 + lab * 3.5 * np.clip(1.25 - k, .1, 1) ** 1.5 * np.sin(b * (.21 + .12 * k) + 2 * np.sin(b * .06)); corte = -b + 5 * np.sin(y * .13) + 3 * np.sin(x * .21 + y * .1) + 1.1 * np.sign(np.sin(cr * .30 + an)); d = np.maximum(d, np.maximum(corte, b - L))
        sal = d + np.where((y > 96) | (lab > .55), 0, .9) + .5 * np.sin(b * .4) * np.sin(x * .3); return [(d, "pedra"), (sal + .25, "sal")]
    W, H = 460, 190; im = volume(cena, W, H, 350, 172, {"pedra": (PEDRA, .86, .06, .16), "sal": (SAL, .72, .24, .12)}, luz=(.62, .60, .50), prof=330, passos=120, traco=TRACO, sd=9); return im, 350, 172


def bicho():
    """bicho do mar antigo no salto: cabeça larga, boca aberta, nadadeiras de leque; a água do salto virou pedra em volta"""
    eixo = curva([(-30, -26, 0), (-26, 8, 0), (-14, 42, 0), (6, 74, 0), (32, 98, 0)], 6); R = np.interp(np.linspace(0, 1, len(eixo)), [0, .35, .7, 1], [30, 35, 33, 25])
    ch = np.radians(28); hx, hy = V(np.cos(ch), np.sin(ch), 0), V(-np.sin(ch), np.cos(ch), 0); C = V(48, 108, 0)

    def leque(Q, o, dire, larg_, comp, esp):
        """nadadeira chata: dedos de osso com pele entre eles, borda recortada"""
        d_ = V(*dire); d_ = d_ / np.linalg.norm(d_); l_ = V(*larg_); l_ = l_ - d_ * (l_ @ d_); l_ = l_ / np.linalg.norm(l_); n_ = np.cross(d_, l_); q = Q - V(*o); a, b, c = q @ d_, q @ l_, q @ n_
        k = np.clip(a / comp, 0, 1); an = np.arctan2(b, a + 14); dedo = np.cos(an * 17); fim_ = comp * (1 - .55 * np.abs(an) ** 1.3) + 4 * dedo; return np.maximum(np.maximum(np.abs(c + .012 * a * a / comp * 8) - esp * (1.25 - .8 * k) - .9 * dedo, a - fim_), np.maximum(-a - 6, np.abs(b) - 7 - a * .62)) * .7
    def cena(Q):
        d, s, q = F.corda(Q, eixo); r = np.interp(s, np.linspace(0, 1, len(R)), R); lado_ = (q @ V(.80, -.60, 0)) / np.maximum(r, 1); corpo = d - r
        p = Q - C; u, w, z = p @ hx, p @ hy, p[..., 2]; g = np.clip((u + 26) / 78, 0, 1)
        cima = ovo(np.stack([u, w - 3 + g * 5, z], -1), (4, 0, 0), (46, 21, 27)); q2 = np.stack([u * .96 + (w + 12) * .30, (w + 12) * .96 - u * .30, z], -1); baixo_ = ovo(q2 + V(0, 15, 0) + np.stack([u * 0, g * 11, u * 0], -1) * 0, (0, 0, 0), (43, 10, 25))
        ceu_ = ovo(np.stack([u, w, z], -1), (32, -11, 0), (36, 9, 21)); cima = np.maximum(cima, -ceu_); cab = np.minimum(cima, np.maximum(baixo_, -ceu_)); corpo = funde(corpo, cab, 12)
        sulco = np.abs(np.sin(lado_ * 11 + .4)) ** .6; bar = np.clip((lado_ - .15) * 4, 0, 1) * (u < 10); corpo = corpo + bar * (1 - sulco) * 1.6 + .5 * np.sin(s * 40) * (1 - bar) * (u < -10)
        racha = np.abs(np.sin(Q[..., 0] * .11 + 1.3 * np.sin(Q[..., 1] * .09) + Q[..., 1] * .05)) < .035; corpo = corpo + racha * 1.4
        L = [(corpo, "bicho"), (corpo - .25 + 60 * ((bar < .5) | (u > 0)), "barriga")]
        L.append((leque(Q, (-6, 44, 27), (.52, -.34, .75), (.55, .75, 0), 66, 2.4), "nada")); L.append((leque(Q, (-26, 52, -18), (-.80, .42, -.3), (.3, .9, 0), 50, 2.2), "nada"))
        L.append((leque(Q, (-8, 84, 0), (-.72, .74, .12), (.8, .6, 0), 34, 1.8), "nada"))
        for i in range(9):
            t = .1 + i * .098; c = C + hx * (6 + 38 * t * 1.1) + hy * (-5 - 2 * np.sin(t * 3)) + V(0, 0, 21 * np.sqrt(max(0, 1 - (t * .95) ** 2))); L.append((capsula(Q, c, c - hy * (7 + 2 * (i % 2)), 2.0, .5), "osso"))
        ol = C + hx * -1 + hy * 7 + V(0, 0, 24.5); L.append((bola(Q, ol, 4.4), "olho")); L.append((aro(Q, ol, 5.2, 1.5), "osso")); r_ = np.random.RandomState(4)
        for i in range(17):      # a coroa de respingo: folhas de água que sobem e se abrem
            an = i / 17 * 2 * np.pi + r_.uniform(-.12, .12); h = r_.uniform(14, 34) * (1 + .3 * np.cos(an + .6)); a = V(-26 + 40 * np.cos(an), -8, 34 * np.sin(an)); b = a + V(17 * np.cos(an), h, 15 * np.sin(an)); L.append((capsula(Q, a, b, 8, 2.2), "pedra")); L.append((bola(Q, b + V(2 * np.cos(an), 3, 0), 2.6), "sal"))
        L.append((ovo(Q, (-24, -8, 0), (78, 15, 50)) + .8 * np.sin(np.hypot(Q[..., 0] + 26, Q[..., 2]) * .5), "pedra")); return L
    W, H = 260, 176; im = volume(cena, W, H, 126, 158, {"bicho": (BICHO, .86, .04, .20), "barriga": (BICHO, .72, .30, .12), "nada": (BICHO, .80, .12, .14), "osso": (SAL, .8, .16, .1), "olho": (hexs("14182c 1c4a52 3c9c98"), .8, 0, 0), "pedra": (PEDRA, .86, .06, .16), "sal": (SAL, .7, .28, .08)}, luz=(.25, .72, .62), prof=110, passos=80, traco=TRACO, sd=14); return im, 126, 158


def concha(d, sd):
    """fóssil de concha enrolada, visto de lado"""
    x, y = malha(d, d); u, v = (x - d / 2) / (d / 2 - 1), (y - d / 2) / (d / 2 - 1); r = np.hypot(u, v); an = np.arctan2(v, u) + sd; volta = np.mod(np.log(np.maximum(r, .06)) / .72 - an / (2 * np.pi), 1); im = vazio(d, d); m = r < .96
    pinta(im, m, dith(.30 + .55 * np.sin(volta * np.pi) - u * .16 - v * .22 - (np.mod(an * 14 / (2 * np.pi), 1) < .25) * .16 * (r > .34), SAL[:5], .4)); pinta(im, m & (volta < 1.1 / np.maximum(r * d / 2 * .72, 2)), TRACO); return F.contorna(im, TRACO)


def perto():
    W, H = 800, 200; T = Tela(W, H, -400, CH + 8 - 200, 60); X, Y = T.X, T.Y; im = T.im; h = CH - Y
    im_o, ox, oy = onda(); T.cola(im_o, 0, CH + 2, ox, oy); im_b, bx, by = bicho(); T.cola(im_b, 176, CH + 2, bx, by)
    for x0, la, al, sd in ((-392, 70, 34, 1), (40, 46, 15, 5), (88, 60, 11, 2), (318, 74, 50, 3), (385, 60, 72, 4)):      # vagas pequenas, com a crista virada
        t = (X - x0) / la; f = np.clip(1 - np.abs(t), 0, 1); cr = al * np.where(t < .15, np.clip((t + 1) / 1.15, 0, 1) ** 1.7, np.clip(1 - (t - .15) / .85, 0, 1) ** 2.6); p = cr - h + 2 * (T.gr); m = (p > 0) & (h > -3) & (f > 0); pinta(im, m, dith(np.where(t < .15, .76, .34) - p / 80 + .13 * np.sin(p * .9 + t * 3) + T.gr, PEDRA, .6)); pinta(im, m & (p < 2) & (cr > 3), SAL[4])
    r = np.random.RandomState(8)
    for cx, d, s in ((-346, 33, 1), (-20, 27, 2.2), (58, 19, 4), (306, 37, .4), (366, 23, 3)): T.cola(concha(d, s), cx, CH + 3, d / 2, d * .84)
    for i in range(34):      # cristais de sal no pé de tudo
        a = r.uniform(-396, 396); hh = r.uniform(4, 13); la = r.uniform(1.8, 3.6); t = r.uniform(-.5, .5); g = CH + 3 - Y; k = g / hh; c = a + t * g; m = (k > 0) & (k < 1) & (np.abs(X - c) < la * (1 - k ** 1.8)); pinta(im, m, dith(np.where(X < c, .86, .48) + T.gr, SAL, .4))
    mo = 3 + 7 * fbm(X / 38, X * 0 + 2, 140, 3) ** 1.4 * 1.5; m = (CH + 3 - Y < mo) & (Y < CH + 4); pinta(im, m, dith(.78 - (Y - (CH + 3 - mo)) / 15 + T.gr, CHAO, .6)); im2 = F.contorna(im, TRACO); P.camada("perto", im2, -400, CH + 8 - 200, .5, 1., -60)
    claro = (im2[..., :3].astype(int).sum(-1) > 690) & (im2[..., 3] > 0) & (T.Y < -90); pts = [(int(a) - 400, int(b) + CH + 8 - 200) for b, a in zip(*np.nonzero(claro))]; r.shuffle(pts); P.l["brilhos"] = [list(map(int, p)) for p in pts[:16]]


def chao():
    X, Z = chao3d(); w, h = 1520, 116; f = ((-76 + np.arange(h) + .5 + 152) / 152)[:, None]; r = np.random.RandomState(5)
    A = X + 26 * (fbm(X / 90, Z / 70, 6, 2) - .5) ; B = Z + 34 * (fbm(X / 80 + 9, Z / 60, 7, 2) - .5); rip = np.sin(B / 5.2 + 1.6 * np.sin(A / 47)); nuv = fbm(X / 170, Z / 110, 9, 4); forca = np.clip((fbm(X / 210 + 5, Z / 120, 41, 2) - .3) * 3, 0, 1) * np.clip((f - .52) * 4, 0, 1)
    v = .50 + (nuv - .5) * .55 + rip * .13 * forca + (1 - f) * .30; im = vazio(w, h); im[..., 3] = 255; im[..., :3] = dith(v, CHAO, .7)
    pts = np.stack([r.uniform(-1500, 1500, 90), r.uniform(-180, 720, 90)], 1); d1 = np.full((h, w), 1e9); d2 = d1.copy()
    for a, b in pts: d = np.hypot(A - a, B - b); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    rac = d2 - d1; larg = 1.6 / np.maximum(f, .5) * (.4 + 1.5 * fbm(X / 60, Z / 60, 14, 2)); falha = fbm(X / 60, Z / 60, 15, 2) > .42; cor = (rac < larg) & falha; pinta(im, cor, CHAO[1]); pinta(im, np.roll(cor, 1, 0) & ~cor, CHAO[7])
    sal = (fbm(X / 105 + 3, Z / 85, 22, 3) + (fbm(X / 9, Z / 9, 23, 2) - .5) * .06) > .72; pinta(im, sal, dith(.66 + (nuv - .5) * .7, SAL, .6)); pinta(im, sal & ~np.roll(sal, 1, 0), SAL[5]); pinta(im, ~sal & np.roll(sal, 1, 0), CHAO[2])
    for i in range(26):      # conchas presas na rocha
        cx, cz, R = r.uniform(-900, 900), r.uniform(-110, 420), r.uniform(9, 22); u, t = (X - cx) / R, (Z - cz) / R; q = np.hypot(u, t); an = np.arctan2(t, u) + i; m = q < 1
        if abs(cx) < 175 and abs(cz - 150) < 170: continue
        vo = np.mod(np.log(np.maximum(q, .05)) / .45 - an / (2 * np.pi), 1); pinta(im, m, dith(.62 + .24 * np.sin(vo * np.pi), CHAO, .5)); pinta(im, m & (vo < .20), CHAO[2]); pinta(im, (q > .92) & (q < 1.08), CHAO[2])
    ZC = 150.; u, t = X / 150, (Z - ZC) / 150; R = np.hypot(u, t); an = np.arctan2(t, u); e = .02 / np.sqrt(np.maximum(f, .5)); raio = (np.abs(np.mod(an / (2 * np.pi) * 16, 1) - .5) < .17 * (1.35 - R) / .6) & (R > .68) & (R < .98)       # o sol cortado por uma linha, de lascas de concha
    sinal = (R < .56) | raio; linha_ = np.abs(t - u * .18) < .05; sinal &= ~linha_; borda_ = (R < .56) & (R > .56 - e * 2.2); gasto = fbm(X / 20, Z / 20, 25, 2) > .37; cel = (np.abs(R - .30) < e) | (np.abs(np.mod(an / (2 * np.pi) * 8, 1) - .5) > .5 - .012 / np.maximum(R, .1)) & (R < .56)
    pinta(im, sinal & gasto, dith(.60 + (ruido(X / 8, Z / 8, 27) - .5) * .7 + rip * .06, hexs("5c8c90 84b4ac b0d0bc d8e4cc f6f4e0"), .5)); pinta(im, sinal & gasto & (cel | borda_), hexs("447078")[0]); pinta(im, linha_ & (np.abs(u) < 1.12), CHAO[1])
    ca = caustica(X / 2.2, Z / 2.2, 60); perto_ = np.clip(1.3 - np.hypot(X / 700, (Z - 120) / 520), 0, 1); qs = []
    for n in range(4):      # 0 seco; 1 a 3: a luz da água volta
        q = im.copy()
        if n:
            g = ca * perto_ * (.45 + .25 * n); fio = g > 1.10 - .14 * n; ha = (g > .66 - .10 * n) & (bayer(h, w) < .5) & ~fio; b = q[..., :3].astype(float); q[ha, :3] = (b[ha] * .62 + AGUA[2] * .38); q[..., :3][~ha & ~fio] = (b * (1 - .10 * n) + AGUA[0] * .10 * n)[~ha & ~fio]; pinta(q, fio, AGUA[min(4, n + 1)])
        qs.append(q)
    P.chao(qs)


def cardume():
    """sombras de peixe no chão, sem peixe nenhum em cima (pontilhado, para o chão aparecer)"""
    qs = []; r = np.random.RandomState(3); onde = [(x + r.uniform(-7, 7), r.uniform(8, 27), r.uniform(1.2, 1.8), r.uniform(0, 6)) for x in (24, 52, 84, 112, 140)]
    for n in range(6):
        W, H = 170, 36; x, y = malha(W, H); m = np.zeros((H, W), bool)
        for cx, cy, s, ph in onde:
            u = (x - cx) / s; b = np.sin(2 * np.pi * n / 6 + ph + u * .35) * np.clip(-u / 7, 0, 1) * 1.3; v = (y - cy - b) / s * 1.45; m |= (u / 8) ** 2 + (v / 2.9) ** 2 < 1; m |= (u < -6) & (u > -12) & (np.abs(v) < (-6 - u) * .62 + .4); m |= (np.abs(u - 1 + np.abs(v) * .7) < 1.5) & (np.abs(v) < 6)
        im = vazio(W, H); pinta(im, m & (bayer(H, W) < .82), CHAO[0]); qs.append(im)
    P.anim("cardume", qs, 8, [(-300, -58, 0), (360, -44, 3)], .68, 1., -39, [26, -620, 620])
    W, H = 250, 40; qs = []
    for n in range(8):      # e, uma vez ou outra, uma sombra grande
        x, y = malha(W, H); u = x - 150; b = np.sin(2 * np.pi * n / 8 + u * .03) * np.clip(-u / 90, 0, 1) * 5; v = (y - 20 - b) * 2.1; q = np.clip((u + 130) / 215, 0, 1); m = np.abs(v) < 21 * np.sin(np.pi * q ** .72) ** .8; m &= (u > -130) & (u < 85); m |= (u < -112) & (u > -140) & (np.abs(v) < (-112 - u) * .9); ba = 3 * np.sin(2 * np.pi * n / 8)
        m |= (np.abs(u - 24 + np.abs(v) * .9) < 13 - np.abs(v) * .28) & (np.abs(v) < 38 + ba); im = vazio(W, H); pinta(im, m & (bayer(H, W) < .56), CHAO[0]); qs.append(im)
    P.anim("sombra", qs, 6, [(-900, -34, 0)], .84, 1., -39, [44, -1500, 1500])


ceu(); vagas(); barco(); perto(); chao(); cardume()
W, H = 520, 22; x, y = malha(W, H); n = fbm(x * 8 / 520, y / 6, 200, 3, 8) * (1 - np.abs(y / H * 2 - 1)); im = vazio(W, H); pinta(im, n * 1.2 > bayer(H, W) * .55 + .36, CEU[7]); P.camada("poeira", im, 0, -106, .3, .7, -84, 9.)
P.l["vitrine"] = -90; miudos(P, [(255, 250, 226), (200, 226, 200), (130, 180, 170), (80, 130, 136)], [(255, 255, 255), (232, 226, 196)]); P.fim()

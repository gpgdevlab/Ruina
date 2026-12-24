"""Os três ancestrais da Palavra (ISKRA): anciã de véu e cajado, guerreiro de elmo e escudo, criança de capuz. Gente feita de pó dourado, com pano que ondula.
uso: python iskra.py <pasta assets/iskra/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_iskra.gd
O braço que segura o rival é à parte (manga, braço e mão): o jogo dobra o cotovelo até onde o rival está."""
import math, numpy as np, forma as F
from forma import V, capsula, bola, ovo, caixa, aro, fundir, funde
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"ouro": h("5a3014", "965820", "d08c34", "f8bc58", "ffe8a0"), "pele": h("6a3c1c", "a86a2c", "dc9c44", "fcc870", "fff0b8"), "veu": h("4c446c", "7c74a0", "b4aed0", "dedaf0", "ffffff"), "bronze": h("3c2210", "6c4018", "a46a2c", "dc9e50", "ffe094"), "escuro": h("1c1024", "2a1a34", "3c2848", "544060", "786488"), "luz": h("ffd878", "ffe69c", "fff2c4", "ffffff", "ffffff")}
TRACO = (28, 14, 24); E = .92; X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1); N = 6
def manto(P, ys, xs, rx, rz, dobras, fase, fundo=.10, onda=0.):
    """pano em volta do corpo: elipse que muda com a altura, com dobras que crescem para a barra"""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; k = np.clip((ys[-1] - y) / (ys[-1] - ys[0]), 0, 1); c = np.interp(y, ys, xs) + onda * k * k * np.sin(y * .13 + fase); a = np.interp(y, ys, rx); b = np.interp(y, ys, rz); t = np.arctan2(z / b, (x - c) / a); f = 1 + fundo * k ** .8 * (np.sin(t * dobras + 1.4 * np.sin(y * .06 + fase)) + .5 * np.sin(t * (dobras * 2 + 1) - fase)); q = np.hypot((x - c) / a, z / b) / f; return np.maximum((q - 1) * np.minimum(a, b) * .72, np.maximum(ys[0] + 2.2 * np.sin(t * dobras * 1.5 + fase) - y, y - ys[-1]) * .8)
def casca(d, e): return np.abs(d) - e
GANCHO = [(-17.5, 104, 9), (-16.5, 111, 9), (-11, 115, 9), (-5.6, 112.4, 9), (-5.4, 107, 9), (-9.2, 105.2, 9)]
def ancia(f):
    w = 2 * math.sin(f)
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; saia = manto(P, [2, 14, 34, 50, 60, 68], [-13, -8, -2, 1, 2, 3], [8, 12, 12, 9, 9, 5], [5, 9, 10.5, 9, 9, 5], 5, f, .13, 2.2); cab = ovo(P, (9, 78, 0), (7.4, 8.6, 7.2)); rosto = fundir([ovo(P, (12.2, 77, 0), (5.4, 7.2, 5.6)), capsula(P, (17.0, 78, 0), (18.6, 75.6, 0), 1.3, 1.2), ovo(P, (15.2, 71.6, 0), (2.6, 2.4, 3))], 1.2)      # testa, nariz de velha e queixo
        capuz = np.maximum(casca(ovo(P, (8, 79, 0), (10.8, 12.4, 10.6)), 1.3), (x - 13.2) * .8 + (y - 78) * -.12); veu = manto(P, [16, 36, 56, 72, 86], [-19, -13, -5, 1, 4], [7, 9, 11, 11.5, 9], [6, 10, 12, 11.5, 9], 4, f + 1, .15, 3.2); veu = np.maximum(veu, (x - np.interp(y, [16, 56, 74, 90], [-8, 1, 8, 12])) * .8)
        caj = [capsula(P, (-18, 5, 9), (-16, 60, 9), 1.5), capsula(P, (-16, 60, 9), (-17.5, 104, 9), 1.5, 1.7)] + [capsula(P, p, q, 1.7 - i * .2, 1.5 - i * .2) for i, (p, q) in enumerate(zip(GANCHO, GANCHO[1:]))]      # cajado de ponta enrolada
        man = capsula(P, (0, 64, 6), (-10, 55, 9), 4.6, 5.6); mao = fundir([bola(P, (-15.4, 55, 10), 2.7), capsula(P, (-15.4, 56, 11), (-18.6, 56.4, 10.6), 1.2), capsula(P, (-15.2, 53.8, 11.2), (-18.6, 53.8, 10.8), 1.2)], .6)
        faixa = np.abs(y - 47 - .15 * x) < 1.6; barra = (y < 12 + 2 * np.sin(x * .4 + f)) & (y > 8.4 + 2 * np.sin(x * .4 + f)); olho = np.minimum(ovo(P, (16.2, 79.4, 3.0), (1.5, .8, 1.2)), ovo(P, (15.4, 79.6, 5.0), (1.2, .7, 1.)))
        return [(saia, "ouro"), (F.pinta(saia, faixa | barra), "bronze"), (np.minimum(np.minimum(capuz, veu), man), "veu"), (np.minimum(funde(cab, rosto, 1), mao), "pele"), (np.min(caj, 0), "bronze"), (np.minimum(bola(P, (-10.6, 109.8, 9), 2.0 + .35 * math.sin(f)), olho), "luz")]
    return cena
def guerreiro(f):
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; pt = fundir([capsula(P, (-3, 48, -4), (-6, 26, -5), 6.0, 4.4), capsula(P, (-6, 26, -5), (-9, 5, -5), 4.4, 2.9), capsula(P, (-9.5, 2.6, -5), (-3, 1.8, -5), 2.7, 2.1)], 1.2); pf = fundir([capsula(P, (4, 48, 4), (10, 27, 5), 6.2, 4.6), capsula(P, (10, 27, 5), (8, 5, 5), 4.6, 3.0), capsula(P, (7.5, 2.8, 5), (15, 1.9, 5), 2.8, 2.2)], 1.2)
        grev = np.minimum(np.maximum(capsula(P, (10.3, 25, 5), (8.2, 7, 5), 5.2, 3.6), 7 - y), ovo(P, (11.6, 27, 6), (4.6, 4.8, 4.6))); grev = np.minimum(grev, np.maximum(capsula(P, (-6, 24, -5), (-8.8, 7, -5), 5.0, 3.5), 7 - y))
        tr = fundir([ovo(P, (2, 73, 0), (12.6, 11.5, 9.6)), ovo(P, (1, 58, 0), (9.4, 9.5, 8)), ovo(P, (-3, 80, 0), (10, 7, 9))], 3.); pei = np.where((y > 60), ovo(P, (7, 74, 3.2), (6.6, 6.4, 5.6)), 60.); tr = funde(tr, pei, 1.2); abd = (np.abs(np.sin(y * .62)) < .13) & (y < 66) & (y > 52) & (x > 0)
        saia = manto(P, [31, 42, 52], [3, 2, 1], [13.5, 11.5, 9.4], [11.5, 10, 8], 8, f, .15, 1.); cinto = np.maximum(manto(P, [48, 53], [1, 1], [10.4, 10.4], [9.2, 9.2], 3, 0, 0), -99)
        omb = [np.maximum(ovo(P, (7, 82, 7), (8.4, 7.4, 7.4)), 77 - y), np.maximum(ovo(P, (7, 78, 7), (8.8, 7.2, 7.8)), np.maximum(72.5 - y, y - 76.5))]; pesc = capsula(P, (2, 84, 0), (4, 92, 0), 4.6, 4.2)
        elmo = np.maximum(ovo(P, (4, 97, 0), (9.4, 10.8, 8.6)), 88 - y); face = np.maximum(elmo - .6, -(np.where((x > 6.5) & (y > 88) & (y < 98), 1, -1) * 1.)); viseira = (x > 7) & (y > 90.5) & (y < 97.4) & ~((np.abs(z - 1.2) < 1.2)); aba = np.maximum(casca(ovo(P, (3, 93, 0), (11.2, 9, 10)), 1.1), np.maximum(np.abs(y - 90) - 1.7, x - 4)); testa = np.abs(y - 98.6 + .1 * x) < 1.2; ror = capsula(P, (-3, 90, 0), (-9, 86, 0), 4.6, 2.)
        cr = []
        for i in range(9): a = math.radians(158 - i * 19); w = 1.1 * math.sin(f + i * .8) * (1 - i / 9); b = V(3 + 10 * math.cos(a), 97 + 11 * math.sin(a), 0); D = b - V(3, 97, 0); D /= np.linalg.norm(D); cr.append(capsula(P, b - D, b + D * (6.8 - .25 * i) + V(-2.2 - w, w * .5, 0), 2.7, 1.5))      # penacho
        capa = manto(P, [10, 30, 56, 84], [-21, -16, -10, -4], [6, 7, 8, 9], [9, 12, 12, 10], 4, f + 2, .16, 3.); capa = np.maximum(capa, (x - np.interp(y, [10, 56, 86], [-10, -5, 0])) * .8)
        q = F.gira(P - V(-15, 60, 13), 1, 18); rr = np.hypot(q[..., 0], q[..., 1]); esc = np.maximum(ovo(P=q, c=(0, 0, -3), r=(15, 15, 6.5)), -q[..., 2] - 1); aro_ = aro(q, (0, 0, .2), 13.8, 1.6, 2); boss = ovo(q, (0, 0, 3), (4, 4, 3)); raio = (np.abs(np.sin(np.arctan2(q[..., 1], q[..., 0]) * 3)) < .16) & (rr > 4.5) & (rr < 12.5)
        br = capsula(P, (-3, 80, 6), (-13, 66, 8), 4.6, 3.8)
        return [(np.min([pt, pf, tr, br, pesc], 0), "pele"), (F.pinta(tr, abd), "ouro"), (np.min([grev, cinto, aro_, boss] + omb, 0), "bronze"), (np.min([elmo, ror, esc], 0), "ouro"), (np.minimum(F.pinta(elmo, testa), F.pinta(esc, raio)), "bronze"), (F.pinta(elmo - .02, viseira), "escuro"), (np.min([saia, capa] + cr, 0), "veu"), (ovo(P, (11.6, 95, 4.6), (1.6, .8, 1.6)), "luz")]
    return cena
def crianca(f):
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; pt = fundir([capsula(P, (-3, 21, -3), (-5, 11, -3), 3.7, 2.9), capsula(P, (-5, 11, -3), (-7, 3, -3), 2.9, 2.2), capsula(P, (-7, 1.8, -3), (-2.6, 1.4, -3), 2.1, 1.7)], .8); pf = fundir([capsula(P, (3, 21, 3), (6, 12, 3.5), 3.8, 3.0), capsula(P, (6, 12, 3.5), (5, 3, 3.5), 3.0, 2.3), capsula(P, (4.8, 1.9, 3.5), (9.8, 1.5, 3.5), 2.2, 1.8)], .8)
        tun = manto(P, [16, 24, 34, 43], [1.5, 1, 1, 1], [10.5, 8.8, 7.4, 5], [9.5, 8.2, 7, 5], 6, f, .13, .8); cinto = np.abs(y - 29) < 1.2; cab = ovo(P, (3.4, 51, 0), (7.6, 8, 7.4)); rosto = fundir([ovo(P, (6, 49.6, 0), (5.6, 6.2, 5.8)), bola(P, (11.8, 49.4, 0), 1.2)], 1.)
        capuz = np.maximum(casca(ovo(P, (1.6, 52, 0), (10.4, 11, 9.8)), 1.3), (x - 6.6) * .85 + (y - 50) * -.1); pont = [capsula(P, (-5, 57, 0), (-12, 53 + math.sin(f), 0), 4.4, 2.6), capsula(P, (-12, 53 + math.sin(f), 0), (-16, 46 + 1.6 * math.sin(f + .8), 0), 2.6, 1.)]      # a ponta do capuz cai para trás, como gorro
        gola = manto(P, [36, 43], [1, 1.6], [9.4, 7.6], [9, 7.6], 5, f, .1); fran = [capsula(P, (7, 57.4, z_), (10.6, 54.2 - abs(z_) * .3, z_), 1.6, .7) for z_ in (-2, 1.4, 4.4)]
        cach = [capsula(P, (-6 - i * 4.4, 40 - i * 1.4 + (1 + .6 * i) * math.sin(f - i * .9), 2), (-10.4 - i * 4.4, 38.6 - i * 1.4 + (1.6 + .6 * i) * math.sin(f - (i + 1) * .9), 2), 2.5 - .3 * i, 2.2 - .3 * i) for i in range(4)]; br = capsula(P, (-2, 38, -5), (-7, 29, -4), 3, 2.6)
        olho = [ovo(P, (10.4, 51, 2.8), (1.1, 1.5, 1.3)), ovo(P, (8.6, 51.2, 5.4), (1.0, 1.4, 1.0))]
        return [(np.min([pt, pf, funde(cab, rosto, 1.)], 0), "pele"), (np.minimum(tun, br), "ouro"), (F.pinta(tun, cinto), "bronze"), (np.min([capuz, gola] + pont + cach, 0), "veu"), (np.min(fran, 0), "bronze"), (np.min(olho, 0), "luz")]
    return cena
def membro(tipo, parte):
    """em pé, da junta de baixo (y=0) até a de cima"""
    L = {"ancia": 29, "guerreiro": 32, "crianca": 20}[tipo]; g = {"ancia": 1., "guerreiro": 1.35, "crianca": .82}[tipo]
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        if parte == "braco":      # do cotovelo ao ombro
            if tipo == "guerreiro": return [(fundir([capsula(P, (0, 0, 0), (0, L, 0), 4.4, 5.2), ovo(P, (1.2, L * .55, 0), (5.6, 9, 5.4))], 1.5), "pele"), (np.minimum(np.maximum(ovo(P, (0, L - 2, 0), (7.4, 9, 7.2)), L - 6 - y), np.maximum(ovo(P, (0, L - 5, 0), (7.6, 9, 7.4)), np.abs(y - L + 9) - 2.2)), "bronze")]
            return [(capsula(P, (0, 0, 0), (0, L, 0), 4.6 * g, 4.0 * g) + .45 * np.sin(y * .7 + x * .4), "veu")]
        if tipo == "guerreiro": return [(fundir([capsula(P, (0, 0, 0), (0, L, 0), 2.9, 4.2), ovo(P, (.8, L * .66, 0), (4.8, 8, 4.6))], 1.4), "pele"), (np.maximum(np.hypot(x, z) - np.interp(y, [3, 18], [4.0, 5.4]), np.abs(y - 10) - 7) * .9, "bronze"), (np.maximum(np.hypot(x, z) - np.interp(y, [3, 18], [4.5, 5.9]), np.minimum(np.abs(y - 4), np.abs(y - 16)) - .8) * .9, "ouro")]      # braçadeira
        s = np.clip(y / L, 0, 1); man = np.maximum(np.hypot(x, z) - (np.interp(s, [.3, .45, 1], [6.4, 5.2, 4.2]) * g + .4 * np.sin(np.arctan2(z, x) * 5 + y * .2)), L * .34 + 1.2 * np.sin(x * .9) - y) * .75
        return [(capsula(P, (0, 0, 0), (0, L, 0), 1.9 * g, 2.6 * g), "pele"), (np.maximum(man, y - L), "veu"), (F.pinta(man, y < L * .34 + 3), "bronze")]
    return cena, 24, L + 14, 12, L + 7
def mao(tipo, fecha):
    """palma para baixo, dedos para a frente (x); fecha: os dedos dobram e agarram"""
    g = {"ancia": .95, "guerreiro": 1.2, "crianca": .72}[tipo]; fino = {"ancia": .8, "guerreiro": 1.05, "crianca": 1.}[tipo]
    def cena(P0):
        P = P0 / g; D = [caixa(P, (3.4, 0, 0), X, Y, Z, (3.8, 1.9, 3.8), 1.5), capsula(P, (-1.5, 0, 0), (1.5, 0, 0), 2.1, 2.3)]; un = []
        for i in range(4):
            z = 3.1 - i * 2.05; a = math.radians(-12 - 46 * fecha - 4 * i); p = V(6.6, .3, z); c = (3.6, 4.1, 3.9, 3.0)[i]
            for j in range(3): q = p + V(math.cos(a), math.sin(a), .04 * (1.5 - i)) * c * (1, .75, .6)[j]; D.append(capsula(P, p, q, (1.25 - .17 * j) * fino, (1.1 - .17 * j) * fino)); p = q; a -= math.radians(14 + 38 * fecha)
        D += [capsula(P, (2, -.6, 3.4), (4.6, -3.0 - fecha, 4.6), 1.35 * fino, 1.15 * fino), capsula(P, (4.6, -3.0 - fecha, 4.6), (7.6, -4.4 - 1.6 * fecha, 4.0), 1.1 * fino, .8 * fino)]; return [(fundir(D, .7) * g, "pele")]
    return cena, 30, 24, 8, 11
FIG = {"ancia": (ancia, 64, 122, 34, 119), "guerreiro": (guerreiro, 66, 126, 36, 122), "crianca": (crianca, 50, 70, 30, 67)}
LISTA = {n + s: (N, True) for n in FIG for s in ("", "_po")} | {f"{p}_{n}": (2 if p == "mao" else 1, False) for n in FIG for p in ("braco", "ante", "mao")}
CORTE = (.15, .36, .62, .87)
def quadro(x):
    n, k = x; esc = lambda c: (lambda P: [(d * E, m) for d, m in c(P / E)]); base = n.replace("_po", "")
    if base in FIG:
        fn, W, H, ox, oy = FIG[base]; im = F.desenha(esc(fn(k / N * math.tau)), W, H, ox, oy, PAL, TRACO, prof=34, passos=46, corte=CORTE)
        if n != base: yy, xx = np.mgrid[:H, :W]; im[((xx + yy) % 2 == 0) | (im[..., :3] == TRACO).all(-1)] = 0      # o mesmo quadro já virando pó
        return n, k, im, ox, oy
    p, t = n.split("_"); c, W, H, ox, oy = mao(t, k * .85) if p == "mao" else membro(t, p); return n, k, F.desenha(esc(c), W, H, ox, oy, PAL, TRACO, prof=16, passos=34, corte=CORTE), ox, oy
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

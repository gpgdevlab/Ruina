"""O portão da Grade de Runas (YSOLDE): ferro batido entre dois pilares de pedra, visto meio de lado para ter espessura. "aceso" = o mesmo, quando segura um golpe.
uso: python ysolde.py <pasta assets/ysolde/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_ysolde.gd"""
import math, numpy as np, forma as F
from forma import V, capsula, bola, ovo, caixa, aro
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"pedra": h("1c1434", "2c2150", "443574", "685498", "9c88cc"), "ferro": h("120c22", "1e1638", "322658", "56478a", "9c8cd4"), "luz": h("8c50f0", "a874ff", "c8a0ff", "e4ceff", "ffffff")}
ACESO = {"pedra": h("5a3aa4", "7c5ad0", "a884f0", "d0b4ff", "f4ecff"), "ferro": h("7a4ce0", "9c74f6", "c0a0ff", "e0ccff", "ffffff"), "luz": h("e0c8ff", "ece0ff", "f8f0ff", "ffffff", "ffffff")}
TRACO = (12, 6, 24); X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1); rnd = lambda i: (math.sin(i * 127.1 + 11.7) * 43758.5453) % 1.0; ALT = 96; VAO = 17.5
RUNAS = ("101111101", "111010110", "110011101", "011110011", "101010111", "111101010")
def runa(u, v, i, cu, cv, e=1.35):
    """runa 3x3 acesa na face da pedra"""
    a, b = np.floor((u - cu) / e + 1.5).astype(int), np.floor((cv - v) / e + 1.5).astype(int); ok = (a >= 0) & (a < 3) & (b >= 0) & (b < 3); m = np.array([c == "1" for c in RUNAS[i % 6]]); return ok & m[np.clip(b, 0, 2) * 3 + np.clip(a, 0, 2)]
def portao(k):
    f = k / 4 * math.tau
    def cena(P0):
        P = F.gira(P0, 1, -27); x, y, z = P[..., 0], P[..., 1], P[..., 2]; nr = F.ruido(x * 1.6 + z, y * 1.3, 2); ped, luz, fer = [], [], []; cor = 62.
        for l in (-1, 1):
            c = l * 22.5
            for j in range(6): t = 1 + 11.2 * j; ped.append(caixa(P, (c + .5 * (rnd(j + l) - .5), t + 5.6, .4 * (rnd(j * 3 + l) - .5)), X, Y, Z, (4.7 - .25 * (j % 2), 5.45, 5.6), 1.1))      # blocos empilhados, nenhum igual
            ped += [caixa(P, (c, 2.6, 0), X, Y, Z, (6.6, 3.6, 7.4), 1.2), caixa(P, (c, 70, 0), X, Y, Z, (6.6, 2.4, 7.2), 1.)]
        aa = np.arctan2(y - 71, x); rr = np.hypot(x, (y - 71) * 1.08); aduela = np.abs((aa / math.pi * 9) % 1 - .5) > .44; arco = np.maximum(np.maximum(np.abs(rr - 22.3) - 4.4, np.abs(z) - 5.4), 70 - y) + .9 * aduela; ped.append(arco); ped.append(caixa(P, (0, 95.2, 0), X, Y, Z, (4.4, 5.2, 6.4), .9))      # aduelas e pedra do fecho
        d = np.min(ped, 0) * .85 - .45 * nr
        for l in (-1, 1): luz.append(F.pinta(d, np.any([runa(x, y, j + (l > 0) * 2, l * 22.5, 14.5 + 11.2 * j) for j in range(5)], 0) & (z > 4)))
        for i, bx in enumerate((-14.4, -8.7, -2.9, 2.9, 8.7, 14.4)):      # barras quadradas torcidas a quente
            t = (np.abs((y - 40) % 34 - 17) < 10) * (y * .42 + i); c, s = np.cos(t), np.sin(t); u, w = x - bx, z; q = np.maximum(np.abs(c * u + s * w), np.abs(c * w - s * u)) * .82 + np.hypot(u, w) * .18; top = 71 + math.sqrt(max(0, 19 ** 2 - bx ** 2)); fer.append(np.maximum(np.maximum(q - 1.75, y - top), 4 - y) * .8); fer.append(capsula(P, (bx, 5, 0), (bx, -2.5, 0), 2.3, .3))
        for yy in (22, 45, 68):
            fer.append(caixa(P, (0, yy, 0), X, Y, Z, (18.5, 1.9, 2.5), .5)); fer += [ovo(P, (bx, yy, 2.6), (1.7, 1.7, 1.4)) for bx in (-14.4, -8.7, -2.9, 2.9, 8.7, 14.4)]
        for l in (-1, 1):      # volutas de ferro na bandeira do arco
            fer += [aro(P, (l * 9.4, 76, 0), 4.2, 1.1), aro(P, (l * 5.2, 83, 0), 3., 1.0)]
        orb = bola(P, (0, 78.5, 2.5), 4.6 + .35 * math.sin(f)); garra = [capsula(P, (4.9 * math.cos(a), 78.5 + 4.9 * math.sin(a), 0), (3.1 * math.cos(a), 78.5 + 3.1 * math.sin(a), 6.4), 1.1, .5) for a in (.8, 2.35, 3.9, 5.5)]
        luz.append(orb); fe = np.min(fer + garra, 0); veia = (np.abs(y - (8 + (k * 17) % 68)) < 2.2) | (np.abs(y - (42 + (k * 17) % 68)) < 1.6); luz.append(F.pinta(fe, veia & (np.abs(x) < 17) & (z > .3)))      # luz que corre pelas barras
        return [(d, "pedra"), (fe - .15 * nr, "ferro"), (np.min(luz, 0), "luz")]
    return cena
LISTA = {"portao": (4, True), "aceso": (1, True)}
def quadro(x):
    n, k = x; W, H, ox, oy = 78, 112, 39, 104; im = F.desenha(portao(k), W, H, ox, oy, PAL if n == "portao" else ACESO, TRACO, chao=-4., prof=40, passos=52, corte=(.17, .38, .60, .82), luz=(-.5, .55, .67))
    yy, xx = np.mgrid[:H, :W]; u, v = (xx + .5 - ox) / math.cos(math.radians(27)), oy - yy - .5; vao = (np.abs(u) < 19) & (v > 0) & ((v < 71) | (np.hypot(u, (v - 71)) < 20)) & (im[..., 3] == 0); im[vao] = (30, 14, 64, 215) if n == "portao" else (150, 100, 240, 220); m = vao & ((xx + yy) % 2 == 0) & ((yy + k * 5) % 20 < 8); im[m] = (84, 44, 160, 200); return n, k, im, ox, oy
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

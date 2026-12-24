"""Raízes da Muralha de Raízes (MORROWEN): cada uma é um desenho reto e comprido, com duas raízes torcidas uma na outra; o jogo dobra esse desenho pela curva do golpe.
uso: python morrowen.py <pasta assets/morrowen/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_morrowen.gd"""
import math, numpy as np, forma as F
from forma import V, capsula, bola, ovo, fundir
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"casca": h("2e1c14", "4e321e", "74502e", "a07444", "ccA064".lower()), "lenho": h("4a3020", "7a5230", "a87a48", "d0a468", "f0d49c"), "folha": h("123c18", "24702a", "52aa40", "96dc64", "dcffaa"), "terra": h("20161a", "382828", "54403a", "7a6250", "a88c6c")}
TRACO = (16, 10, 12); rnd = lambda i: (math.sin(i * 127.1 + 11.7) * 43758.5453) % 1.0
def folha_(P, b, lado, sobe, tam, z):
    """folha dobrada no meio, presa por um cabinho"""
    D = V(lado, sobe, .25); D /= np.linalg.norm(D); c = V(*b) + D * tam * .95 + V(0, 0, z); q = P - c; u = q @ D; v = q @ V(-D[1], D[0], 0); w = q[..., 2]; larg = np.clip(1 - (u / tam) ** 2, 0, 1) * tam * .46 * (1 - .35 * u / tam); return np.maximum(np.hypot(np.maximum(np.abs(v) - larg, 0), np.maximum(np.abs(w - .35 * np.abs(v)) - .55, 0)), np.abs(u) - tam) * .7
def raiz(k, alt):
    f, passo = k * 1.9, .10 + .02 * rnd(k)
    def eixo(y, m): s = np.clip(y / alt, 0, 1); a = y * passo + f + m * math.pi; r = 5.6 * (1 - s) ** .6 * (.75 + .35 * np.sin(y * .07 + k)); return np.cos(a) * r + 3.6 * np.sin(y * .062 + f * 1.3) * np.minimum(1, (alt - y) / 22) * np.minimum(1, y / 12), np.sin(a) * r
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; s = np.clip(y / alt, 0, 1); T = []
        for m, g in ((0, 1.), (1, .7)):
            cx, cz = eixo(y, m); r = g * (4.1 * (1 - s) ** .6 + .5) * (1 + .10 * np.sin(y * .33 + m * 2 + f)); a = np.arctan2(z - cz, x - cx); r = r + (.55 * np.sin(a * 4 + y * .16 + m) + .25 * np.sin(a * 9 - y * .4)) * (1 - s) ; T.append((np.hypot(x - cx, z - cz) - r) * .8)
        d = F.funde(T[0], T[1], .7); d = np.maximum(d, y - alt); nos, fol, esp = [], [], []
        for i in range(4): yy = alt * (.12 + .19 * i + .06 * rnd(k * 7 + i)); cx, cz = eixo(yy, i % 2); nos.append(bola(P, (cx + 2.6 * (1 - 2 * (i % 2)), yy, cz + 2.5), 2.7 * (1 - yy / alt) + .8))      # nós da madeira
        for i in range(5):      # raminhos que se soltam e enrolam
            yy = alt * (.16 + .16 * i); l = 1 if (i + k) % 2 else -1; cx, cz = eixo(yy, 0); p = V(cx + l * 2, yy, cz + 1); q = p + V(l * 4.4, 4.5, 1.5); r = q + V(l * 1.2, 5.2, 0); g = .75 + .7 * (1 - yy / alt); T2 = [capsula(P, p, q, 1.5 * g, 1.0 * g), capsula(P, q, r, 1.0 * g, .35)]; nos += T2
            if i in (1, 3): fol.append(folha_(P, q, l, .55, 4.4 + 1.2 * rnd(i + k * 3), 1.0))
            nos.append(capsula(P, p - V(l * 4, 5, 0), p - V(l * (8.4 - i * .5), 8.2, 0) + V(0, 6.5, 0), 1.5 * g, .3))      # espinho
            if i in (2, 4): fol.append(folha_(P, p + V(-l * 3.4, 5, 0), -l, .75, 3.8 + rnd(i * 5 + k), 1.4))
        d = F.funde(d, np.min(nos, 0), 1.1); racha = (np.abs(np.sin(np.arctan2(z, x) * 3 + y * passo * 1.5 + 1.2 * F.ruido(x, y, k))) < .17) & (F.ruido(x * 1.7, y * .8, k + 4) > .05)
        return [(d, "casca"), (F.pinta(d, racha), "lenho"), (np.min(fol, 0), "folha")]
    return cena
def pe(k):
    """onde a raiz rasga o chão: sapopemas que se espalham e torrões levantados"""
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; R = []
        for i in range(6): a = math.tau * (i + .5 * rnd(i + k * 9)) / 6; c = 9 + 5 * rnd(i * 3 + k); D = V(math.cos(a), 0, math.sin(a) * .7); R += [capsula(P, V(0, 11, 0), D * c * .45 + V(0, 4.5, 0), 3.6, 2.9), capsula(P, D * c * .45 + V(0, 4.5, 0), D * c + V(0, -.5, 0), 2.9, 1.2)]
        d = fundir(R, 1.6) + .3 * np.sin(x * 1.1 + y * .5); T = [F.caixa(P, (11 * math.cos(a), 1.2, 7 * math.sin(a)), *(lambda g: (V(math.cos(g), math.sin(g), 0), V(-math.sin(g), math.cos(g), 0), V(0, 0, 1)))((rnd(i + k) - .5) * 1.6), (3.6, 1.5, 3), .5) for i, a in enumerate((.35, 1.5, 2.7, 4.2, 5.6))]; monte = ovo(P, (0, -3.2, 2), (15, 5.4, 9)) - .9 * F.ruido(x * 3, z * 3, k); return [(d, "casca"), (np.minimum(np.min(T, 0), monte * .8), "terra")]
    return cena
ALT = (66, 88, 106, 116, 98)
LISTA = {f"raiz{i}": (1, False) for i in range(5)} | {"pe": (3, False)}
def quadro(x):
    n, k = x
    if n == "pe":
        im = F.desenha(pe(k), 46, 22, 23, 18, PAL, TRACO, chao=-2.); alto = im[:11]; alto[(alto[..., :3] == TRACO).all(-1)] = 0; return n, k, im, 23, 18      # sem contorno em cima: emenda com a raiz
    i = int(n[4:]); a = ALT[i]; im = F.desenha(raiz(i, a), 40, a + 8, 20, a + 4, PAL, TRACO, chao=-3., prof=16, passos=30, corte=(.18, .4, .64, .86)); return n, k, im, 20, a + 4
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

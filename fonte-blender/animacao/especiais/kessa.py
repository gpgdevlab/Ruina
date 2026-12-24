"""A Corrente de Captura (KESSA): o grilhão de runas que fecha em volta do preso, os elos e a garra de cobre.
uso: python kessa.py <pasta assets/kessa/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_kessa.gd"""
import math, numpy as np, forma as F
from forma import V, capsula, bola, caixa
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"aco": h("24283a", "4e566e", "808a9e", "b8c2d2", "eef4fc"), "cobre": h("5c2a1a", "8e4628", "c8703e", "ec9e62", "ffd6a8"), "runa": h("2a6ae0", "489eff", "8cccff", "d0ecff", "ffffff"), "furo": h("0e1022", "0e1022", "16182c", "20243c", "2c3048")}
TRACO = (14, 16, 34); X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
def grilhao(lado, vira, tomba, gira_, acende):
    """losango de quatro barras de aço com cantoneira de cobre; lado: do centro ao vértice; acende: 0..1 a runa nas barras"""
    def cena(P0):
        P = F.gira(F.gira(F.gira(P0, 0, tomba), 1, vira), 2, gira_); aco, cob, ru = [], [], []
        for i in range(4):
            a, b = math.pi / 2 * i, math.pi / 2 * (i + 1); A, B = V(math.cos(a) * lado, math.sin(a) * lado, 0), V(math.cos(b) * lado, math.sin(b) * lado, 0); m = (A + B) / 2; u = (B - A) / np.linalg.norm(B - A); n = V(u[1], -u[0], 0); L = np.linalg.norm(B - A) / 2
            aco.append(caixa(P, m, u, n, Z, (L - 1, 1.7, 2.3), .6)); cob += [caixa(P, A, X, Y, Z, (2.5, 2.5, 3.0), .8), bola(P, tuple(A * (1 + 3.2 / lado)), 1.5)]
            t = (P - m) @ u; w = (P - m) @ n; ru.append(F.pinta(aco[-1], (np.abs(w) < .75) & (np.abs(t) < L * acende - 3) & (np.sin(t * 1.35) > -.72)))      # friso aceso, picado como letra
        cu = np.min(cob, 0); olho = np.min([F.pinta(cu, np.linalg.norm(P - V(math.cos(math.pi / 2 * i) * lado, math.sin(math.pi / 2 * i) * lado, 3), axis=-1) < 1.25) for i in range(4)], 0)
        return [(np.min(aco, 0), "aco"), (cu, "cobre"), (np.min(ru, 0) - .05, "runa"), (olho - .05, "runa")]
    return cena
def elo(vira):
    def cena(P0):
        P = F.gira(P0, 0, vira); x = P[..., 0]; q = np.stack([np.maximum(np.abs(x) - 2.1, 0), P[..., 1], P[..., 2]], -1); d = np.hypot(np.hypot(q[..., 0], q[..., 1]) - 2.5, q[..., 2]) - 1.15; return [(d, "aco"), (F.pinta(d - .03, (np.abs(x) < 1.1)), "runa")]
    return cena
def garra(abre):
    def cena(P):
        cabo = np.min([capsula(P, (-7, 0, 0), (0, 0, 0), 2.4, 3.2), bola(P, (-7, 0, 0), 3.3)], 0); dente, ponta = [], []
        for g in (0, 180, 90):                                                                                                                              # três dentes: em cima, embaixo e na frente
            Q = F.gira(P, 0, g); q = [(0, 1.8, 0), (4.5, 5.6 + abre, 0), (10, 6.2 + abre, 0), (14.5, 3.4 + abre * .7, 0), (17.5, -.2 + abre * .5, 0)]; q = q if g != 90 else [(x_, y_ * .8, 0) for x_, y_, _ in q]; dente += [capsula(Q, q[i], q[i + 1], (1.9, 1.9, 1.6)[i], (1.9, 1.6, 1.3)[i]) for i in range(3)]; ponta.append(capsula(Q, q[3], q[4], 1.4, .3))
        c = np.minimum(cabo, np.min(dente, 0)); return [(c, "cobre"), (np.min(ponta, 0), "aco"), (bola(P, (3.2, 0, 0), 1.9), "runa"), (F.pinta(cabo - .03, np.abs(P[..., 0] + 3.6) < .7), "runa")]
    return cena
LISTA = {"prende": (10, False), "elo": (2, True), "garra": (2, True)}
def quadro(x):
    n, k = x
    if n == "prende": u = min(1, k / 4.); e = 1 - (1 - u) ** 2; c = grilhao(27 - 15.5 * e - (1.6 if k == 5 else 0), 58 * (1 - e) + 16, 24 * (1 - e) + 8, 70 * (1 - e), (0, .3, .6, 1, 1, 1, 1, .8, .5, .25)[k]); W = 76
    elif n == "elo": c = elo((14, 82)[k]); W = 16
    else: c = garra((3.0, .0)[k]); W = 44
    im = F.desenha(c, W, W, W // 2, W // 2, PAL, TRACO, prof=W * .6, passos=44, corte=(.14, .34, .60, .84))
    if k >= 7 and n == "prende": g = np.random.RandomState(4).rand(W, W); im[g < (k - 6) * .22] = 0
    return n, k, im, W // 2, W // 2
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

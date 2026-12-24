"""O Devorador do Chamado da Duna (VESSRA): corpo de anéis que serpenteia, afina no pescoço e abre cinco presas em volta da garganta acesa.
uso: python vessra.py <pasta assets/vessra/pixel> [só estas animações, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_vessra.gd"""
import math, numpy as np, forma as F
from forma import V, capsula, bola, ovo, fundir
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"couro": h("3a1a24", "5e2a2c", "8c4636", "b86c44", "e4a868"), "barriga": h("5a3028", "8a5038", "b87c50", "dcaa74", "f8dcac"), "presa": h("4a2a28", "7c5040", "b88c60", "e4c490", "fff0cc"), "goela": h("2a0c18", "46121c", "701e1e", "a03424", "d0582c"), "luz": h("c04a20", "ec7a30", "ffb04c", "ffd890", "fff4c8"), "areia": h("6a4424", "966636", "b98a4c", "dcb272", "f6dca4")}
TRACO = (30, 12, 20); W, H, OX, OY = 150, 196, 60, 180
liso = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., (x - a) / (b - a))))
def estado(k):
    """quadro -> (quanto saiu do chão, boca aberta 0..1, curva do pescoço, balanço). 0-7 sobe (0,24 s), 8-11 fecha, 12-19 volta: os tempos do jogo"""
    if k < 8: u = (k + .8) / 8; return math.sin(min(1, u) * math.pi / 2), .35 + .65 * liso(.1, .6, u), 10 + 22 * u, 1.9 - 1.9 * u
    if k < 12: u = (k - 7) / 4; return 1., 1 - .93 * liso(0, .7, u), 32 + 26 * u, -.5 * u
    u = (k - 11) / 9; return 1 - liso(0, 1, u) ** 1.3 * .97, .07, 58 + 30 * u, -.5 - 1.4 * u
def verme(k):
    sai, boca, curva, fase = estado(k); L = 136; n = 20; pts = [np.array([-2., -L * (1 - sai) - 6, 0.])]
    for i in range(n):      # do chão ao pescoço: primeiro joga para trás, depois cai para a frente
        s = (i + .5) / n; a = -20 * math.sin(s * math.pi * .95) * 1.2 + (curva + 14) * s ** 2.2 + 17 * math.sin(s * 7.2 + fase * 1.6) * (1 - s * .4); a = math.radians(a); z = .28 * math.sin(s * 6 + fase) + 1.5 * s ** 3.5; pts.append(pts[-1] + V(math.sin(a), math.cos(a), z) * (L + 6) / n)
    A = np.array(pts, np.float32); i = int(np.argmax(A[:, 1] > 0)); A[:, 0] -= A[max(i, 1) - 1, 0] + 2      # sai sempre do meio do monte de areia
    T = A[-1] - A[-2]; T /= np.linalg.norm(T); X = np.cross(T, V(0, 1, 0) if abs(T[1]) < .3 else V(0, 0, 1)); X /= np.linalg.norm(X); Z = np.cross(X, T); topo = A[-1]
    aneis = 17
    def cena(P):
        d, s, q = F.corda(P, A); lado = q @ X / np.maximum(d, 1e-3); r = np.interp(s, [0, .25, .6, .84, .95, 1], [18.5, 18, 15.5, 11.8, 12.2, 12.6]); f = (s * aneis) % 1; r = r + 1.2 * f ** 1.6 - 1.6 * np.exp(-(np.minimum(f, 1 - f) / .09) ** 2) + .35 * F.ruido(P[..., 0] * 2.4, P[..., 1] * 2.4)
        pele = (d - r) * .72; bar = F.pinta(pele, (lado > .34) & (f > .16) & (lado < .93)); esp = []
        for i in range(1, aneis - 1):      # espinhos do dorso, curvados para baixo
            u = (i + .9) / aneis * n; j = min(int(u), n - 1); b = A[j] + (A[j + 1] - A[j]) * (u - j); t = A[j + 1] - A[j]; t /= np.linalg.norm(t); x = np.cross(t, V(0, 0, 1)); R = float(np.interp((i + .9) / aneis, [0, .25, .6, .84, 1], [18.5, 18, 15.5, 11.8, 12])); c = 5.6 - 2.4 * i / aneis; esp += [capsula(P, b - x * (R - 1) + V(0, 0, 3), b - x * (R + c * .6) - t * 1. + V(0, 0, 3), 2.3, 1.4), capsula(P, b - x * (R + c * .6) - t * 1. + V(0, 0, 3), b - x * (R + c) - t * 4.2 + V(0, 0, 3), 1.4, .3)]
        pet, den = [], []
        for i in range(5):      # mandíbulas largas na base e pontudas, que abrem para fora e curvam para dentro
            a = math.tau * (i + .75) / 5; D = X * math.cos(a) + Z * math.sin(a); E = np.cross(T, D); ab = math.radians(4 + 54 * boca); c = 31 + 4 * math.cos(a); p0 = topo + D * 8.5 - T * 3; e1 = T * math.cos(ab) + D * math.sin(ab); p1 = p0 + e1 * c * .5; a3 = ab - math.radians(26 + 20 * boca); p2 = p1 + (T * math.cos(a3) + D * math.sin(a3)) * c * .5
            pet += [fundir([capsula(P, p0 + E * m * 5.4, p1 + E * m * 3.0, 4.0, 3.0) for m in (-1, 0, 1)] + [capsula(P, p1 + E * m * 3.0, p2, 3.0, .3) for m in (-1, 1)], 1.6)]
            for m in range(4): b = p0 + (p1 - p0) * (.45 + .36 * m) if m < 2 else p1 + (p2 - p1) * (.3 * m - .4); den += [capsula(P, b + E * l * (4.6 - m * 1.1) - D * 2, b + E * l * (3 - m * .8) - D * (7.6 - m) + e1 * 2, 1.3, .25) for l in (-1, 1)]
        oco = topo + T * 5; abre = 9.4 * min(1, boca * 1.6); q = np.linalg.norm(P - oco, axis=-1); dentro = pele; pele = np.maximum(pele, abre - q); goela = F.pinta(pele, (q < abre + 1.2) & (abre > 1.5)); bar = np.where(q < abre + 1.2, 60., bar)      # boca oca de verdade
        for i in range(9): a = math.tau * i / 9; D = X * math.cos(a) + Z * math.sin(a); den.append(capsula(P, topo + D * 10 + T * .5, topo + D * (10 - 5.2 * boca) + T * (3.5 - 1.5 * boca), 1.7, .3))      # coroa de dentes
        luz = [bola(P, topo - T * 3.5, 4.6 if abre > 6 else .3)]
        monte = ovo(P, (0, -7, 2), (40, 14 + 1.2 * math.sin(k), 25)) - .8 * F.ruido(P[..., 0] * 3, P[..., 2] * 3 + k, 2) - .5 * np.sin(P[..., 0] * 1.3 + P[..., 2])
        return [(np.minimum(pele, fundir(pet, 1.2)), "couro"), (bar, "barriga"), (goela, "goela"), (np.min(esp + den, 0), "presa"), (np.min(luz, 0), "luz"), (monte * .8, "areia")]
    return cena
LISTA = {"verme": (20, False)}
def quadro(x): n, k = x; return n, k, F.desenha(verme(k), W, H, OX, OY, PAL, TRACO, chao=-4., prof=60, passos=40, corte=(.2, .42, .7, .9)), OX, OY
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

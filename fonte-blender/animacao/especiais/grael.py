"""O sino do Sino Emborcado (GRAEL): bronze fundido com frisos, amassados, lábio lascado, azinhavre escorrido e coroa de alças. Um quadro por runa acesa.
uso: python grael.py <pasta assets/grael/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_grael.gd"""
import math, numpy as np, forma as F
from forma import V, capsula, bola, ovo, aro
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"bronze": h("2c180c", "5a3618", "946226", "cc9444", "f8dc92"), "azinhavre": h("143430", "26584e", "44867a", "78b8a2", "c0e8d0"), "runa": h("8a6a3c", "b8945a", "e0c690", "f6ecd0", "ffffff"), "acesa": h("60a8e0", "8cccfa", "b4e4ff", "e0f6ff", "ffffff"), "fenda": h("140a06", "140a06", "1e1008", "2a180c", "3a2210")}
TRACO = (22, 12, 6); GLIFOS = ("111100101", "101111010", "110101011", "010111101", "101010111", "111001110", "011110101")
PY = [0, 2, 6, 12, 20, 30, 44, 60, 74, 79, 83, 86, 88, 90]; PR = [33.6, 34.2, 33.0, 30.3, 27.0, 24.6, 23.0, 21.8, 21.2, 20.4, 18.2, 14.6, 9.0, 1.0]
def sino(k):
    def cena(P0):
        P = F.gira(P0, 0, 11); x, y, z = P[..., 0], P[..., 1], P[..., 2]; a = np.arctan2(x, z); r = np.interp(y, PY, PR)
        for yy, g, l in ((4, 1.5, 1.7), (9.5, .8, 1.1), (17, 1.2, 1.5), (39, 1.5, 1.6), (43, .8, 1.), (70.5, 1.3, 1.5), (74, .7, .9)): r = r + g * np.exp(-((y - yy) / l) ** 2)      # frisos
        for aa, yy, f, t in ((.55, 27, 2.6, 7), (-.75, 55, 2.0, 6), (-.2, 12, 1.5, 5), (.95, 62, 1.8, 6), (-1.05, 31, 1.8, 5)): r = r - f * np.exp(-(((a - aa) * 24) ** 2 + (y - yy) ** 2) / t ** 2)      # amassados
        r = r - .25 * F.ruido(a * 40, y * 1.7, 1); fora = (np.hypot(x, z) - r) * .84; oco = np.hypot(x, z) - (r - 4); d = np.maximum(np.maximum(np.maximum(fora, y - 90.), -y - 0.), np.where(y < 60, -oco, -60)); lasca = np.hypot((a - .42) * 33, y + 1) - 4.6; d = np.maximum(d, -lasca * .8)
        n = F.ruido(a * 26, y * .55, 3) + .5 * F.ruido(a * 60, y * .4, 8); perto = np.max([np.exp(-((np.maximum(yy - y, 0)) / t) ** 2) * (y < yy + 1) for yy, t in ((38, 10), (16, 8), (70, 9))], 0); verde = n + perto * .75 > .82
        arq = a * 24; ru = np.zeros((5,) + a.shape, bool)
        for i in range(5):
            u, v = np.floor((arq - (i - 2) * 8.4) / 1.5 + 1.5).astype(int), np.floor((60.5 - y) / 1.9 + 1.5).astype(int); ok = (u >= 0) & (u < 3) & (v >= 0) & (v < 3) & (z > 0); m = np.array([c == "1" for c in GLIFOS[i]]); ru[i] = ok & m[np.clip(v, 0, 2) * 3 + np.clip(u, 0, 2)]
        lit = ru[k % 5] if k < 5 else np.zeros_like(ru[0]); fio = np.abs(arq - (10 + 2.2 * np.sin(y * .55) + 1.2 * np.sin(y * 1.3))); fenda = (fio < .85 * np.clip((31 - y) / 18, 0, 1) + .25) & (y < 31) & (z > 0)
        C = [ovo(P, (0, 90, 0), (8.5, 2.6, 7.5))] + [capsula(P, (0, 89, 0), (0, 95, 0), 2.6, 2.2)]
        for l in (-1, 1): C += [aro(P, (l * 4.6, 94, 0), 4.0, 1.55, 2), capsula(P, (l * 3, 90, 3.5), (l * 1.5, 98.5, 2.4), 1.6, 1.4)]
        c = np.min(C, 0); d = np.minimum(d, c); return [(d, "bronze"), (F.pinta(d, verde & (y < 88)), "azinhavre"), (F.pinta(d - .03, ru.any(0) & ~lit), "runa"), (F.pinta(d - .04, lit), "acesa"), (F.pinta(d - .05, fenda), "fenda")]
    return cena
LISTA = {"sino": (5, True)}
def quadro(x): n, k = x; return n, k, F.desenha(sino(k), 84, 116, 42, 106, PAL, TRACO, prof=50, passos=56, luz=(-.62, .5, .6), corte=(.15, .36, .60, .86)), 42, 106
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

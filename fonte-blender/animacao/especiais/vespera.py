"""O eclipse do Voo para a Chama (VESPERA): astro escuro com crateras, borda acesa por trás e coroa de línguas de luz rosa.
uso: python vespera.py <pasta assets/vespera/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_vespera.gd"""
import math, numpy as np, forma as F
from forma import bola
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"astro": h("08041a", "140c30", "261a56", "44347e", "7a62b4"), "borda": h("e87cd2", "ff9ee4", "ffc0f0", "ffe4fa", "ffffff"), "chama": h("80307a", "b84aa8", "e87cd2", "ffb0ea", "fff0fc"), "miolo": h("ffc0f0", "ffd4f4", "ffe8fa", "ffffff", "ffffff")}
TRACO = (30, 8, 38); N = 11; S = np.random.RandomState(7); FASE = S.rand(N) * 6.28; COMP = S.uniform(.65, 1.25, N)
def eclipse(R, f, L):
    """R: raio do astro; f: fase da chama (0..2pi); L: comprimento das línguas"""
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; r = np.linalg.norm(P, axis=-1); pl = np.hypot(x, y)
        d = r - R                                                                                                                                       # crateras rasas, com a beirada levantada
        for cx, cy, t in ((-.34, .36, .30), (.30, -.12, .22), (-.12, -.48, .19), (.42, .46, .14), (-.62, -.12, .13), (.12, .16, .10)):
            c = np.array([cx, cy, math.sqrt(1 - cx * cx - cy * cy)]) * R; q = np.linalg.norm(P - c, axis=-1) / (t * R); d = d + np.where(q < 1, 1.5 * t * R * .5 * (1 - q * q), 0) - .35 * np.exp(-((q - 1.08) / .16) ** 2)
        a = np.arctan2(y, x); chamas = np.full(x.shape, 1e3); mio = np.full(x.shape, 1e3)
        for i in range(N):
            comp = L * COMP[i] * (.82 + .30 * math.sin(f + FASE[i])); an = 2 * math.pi * i / N + .12 * math.sin(f * 1 + FASE[i] * 2); u = np.clip((pl - R + 2) / max(comp + 2, .1), 0, 1.05)
            da = np.angle(np.exp(1j * (a - an - .26 * u * u - .10 * np.sin(u * 5 - f + FASE[i])))) * pl; larg = np.interp(u, [0, .35, 1], [3.7, 2.2, .1]) * min(1, L / 7 + .35)
            dd = np.maximum(np.hypot(da, (z + 3) * .8) - larg, pl - R - comp); chamas = np.minimum(chamas, dd); mio = np.minimum(mio, np.hypot(da, (z + 1.5) * .9) - larg * .42 + np.where(u > .62, 9, 0))
        coroa = np.hypot(pl - R - .9, (z + 1) * .8) - 1.35
        return [(d * .7, "astro"), (coroa, "borda"), (chamas * .62, "chama"), (mio * .62 - .25, "miolo")]
    return cena
LISTA = {"nasce": (3, False), "arde": (8, True), "some": (6, False)}
def quadro(x):
    n, k = x; c = {"nasce": lambda: eclipse((8, 12.5, 15.5)[k], k * .8, (4, 14, 17)[k]), "arde": lambda: eclipse(15, k / 8 * 2 * math.pi, 12), "some": lambda: eclipse(15 * (1 - .11 * k), k * .8, 10 - k * 1.7)}[n]()
    im = F.desenha(c, 84, 84, 42, 42, PAL, TRACO, prof=22, passos=46, luz=(-.55, .55, .5), corte=(.14, .36, .62, .86))
    if n == "some":                                                                                                                                      # vira poeira de asa: some aos grãos
        ru = np.random.RandomState(5).rand(28, 28).repeat(3, 0).repeat(3, 1)[:84, :84] * .5 + np.random.RandomState(6).rand(84, 84) * .5; im[ru < (k / 6) * .8 + .02] = 0
    return n, k, im, 42, 42
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

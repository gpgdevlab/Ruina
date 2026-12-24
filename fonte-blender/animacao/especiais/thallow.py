"""O Bolso Sem Fundo (THALLOW): boca de sombra em pé, com aro de cordão de ouro torcido e costurado no pano franzido, e um redemoinho que afunda.
uso: python thallow.py <pasta assets/thallow/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_thallow.gd"""
import numpy as np, forma as F
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"ouro": h("6a3c0e", "a87020", "e8b03c", "ffd86e", "fff8d2"), "pano": h("1a1036", "2c1e58", "443282", "6450ac", "9078d4"), "fundo": h("04020a", "0a0616", "140c28", "20163c", "2e2254"),
       "roxo": h("4a2896", "6e46c8", "9a72f0", "c4a6ff", "f0e6ff"), "ponto": h("2a1608", "2a1608", "3c200c", "3c200c", "5a3414")}
TRACO = (16, 8, 24)
def bolso(abre, giro, incha):
    """abre: 0..1 (a fresta vira boca); giro: volta do redemoinho; incha: a boca arregala antes de cuspir"""
    rx, ry = (13 + incha * 3.5) * abre, (25 + incha * 4) * (.45 + .55 * abre)
    def cena(P0):
        P = F.gira(P0, 1, 24); x, y, z = P[..., 0], P[..., 1], P[..., 2]; a = np.arctan2(y / ry, x / rx); e = np.hypot(x / rx, y / ry)
        px, py = rx * np.cos(a), ry * np.sin(a); perto = np.hypot(x - px, y - py) * np.where(e < 1, -1, 1); g = min(1., .55 + abre * .45)
        torce = np.arctan2(z, perto); cordao = np.hypot(perto, z) - (2.5 + .65 * np.sin(a * 26 + torce * 1.0)) * g                                      # cordão torcido
        saia = np.abs(z + 1.2 - (1.9 * np.sin(a * 13) + .8 * np.sin(a * 29 + 1)) * np.clip(perto / 4, 0, 1)) - .8; saia = np.maximum(saia, np.maximum(-perto, perto - (4.6 + 1.1 * np.sin(a * 13 + 1) + .7 * np.sin(a * 5)) * g)) * .55      # pano franzido por fora
        r = np.clip(e, .02, 1); on = np.sin(2 * a + 7.5 * r - giro) ; fundo = z + 13 * (1 - r) ** .8 - 2.6 * np.clip(on, 0, 1) * np.clip(r * 3, 0, 1); fundo = np.maximum(fundo * .42, perto - .5); luz = (on > .42 - .3 * (1 - r)) & (r > .13) & (r < .95)
        fino = on > .92 - .1 * (1 - r)
        pontos = np.abs(((a / (2 * np.pi) * 13 + 99) % 1) - .5) < .10
        return [(cordao * .7, "ouro"), (F.pinta(cordao * .7 - .03, pontos & (perto > .4)), "ponto"), (saia, "pano"), (fundo, "fundo"), (F.pinta(fundo - .03, luz), "roxo")]
    return cena
LISTA = {"abre": (5, False), "gira": (10, True), "incha": (6, True)}
def quadro(x):
    n, k = x; c = {"abre": lambda: bolso((.18, .42, .66, .84, .95)[k], k * .5, 0), "gira": lambda: bolso(1, k / 10 * 2 * np.pi, 0), "incha": lambda: bolso(1, k / 6 * 2 * np.pi, (.55, 1, .7, 1, .6, .9)[k])}[n]()
    return n, k, F.desenha(c, 60, 84, 30, 42, PAL, TRACO, prof=24, passos=46, corte=(.10, .28, .52, .84)), 30, 42
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

"""Transforma textura fotográfica em pintura: é o que dá a mesma mão a tudo no jogo."""
import numpy as np
from PIL import Image


def _soma(a, r):
    """Média numa janela (2r+1), com a textura dando a volta para continuar emendando."""
    p = np.pad(a, ((r + 1, r), (r + 1, r)) + ((0, 0),) * (a.ndim - 2), "wrap").cumsum(0).cumsum(1); k = 2 * r + 1
    return (p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]) / k ** 2


def pincelada(a, r=5):
    """Filtro de Kuwahara: cada ponto pega a cor do quadrante vizinho mais uniforme, e a foto vira mancha de tinta."""
    m = _soma(a, r); v = (_soma(a * a, r) - m * m).sum(-1); best, bv = None, None
    for dy in (-r, r):
        for dx in (-r, r):
            q, w = np.roll(m, (dy, dx), (0, 1)), np.roll(v, (dy, dx), (0, 1))
            if best is None: best, bv = q, w
            else: k = w < bv; best = np.where(k[..., None], q, best); bv = np.where(k, w, bv)
    return best


def pinta(a, r=5, sat=1.25, contraste=1.1):
    """a em 0..1 sRGB. Duas passadas: manchas grandes e depois um pouco do traço fino por cima."""
    g = pincelada(pincelada(a, r), max(r // 2, 1)); g = g * .85 + pincelada(a, max(r // 3, 1)) * .15; m = g.mean((0, 1)); g = m + (g - m) * contraste; l = g @ [.3, .59, .11]; return np.clip(l[..., None] + (g - l[..., None]) * sat, 0, 1)


def abre(p, tam=None):
    i = Image.open(p).convert("RGB"); i = i.resize((tam, tam), Image.LANCZOS) if tam else i; return np.asarray(i, float) / 255

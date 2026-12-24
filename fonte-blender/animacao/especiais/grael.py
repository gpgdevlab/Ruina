"""O sino do Sino Emborcado e a cúpula da Badalada do Silêncio (GRAEL): bronze fundido com frisos, amassados, lábio lascado, azinhavre escorrido e coroa de alças. Um quadro por runa acesa.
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
PERFIL = [(0, 81), (4, 77.5), (12, 74), (28, 71), (52, 69), (76, 63), (94, 53), (107, 39), (115, 24), (120, 10), (122, 0)]      # meia largura por altura: ombro de sino em cima e boca aberta no chão. Cobre a área que a cúpula protege (esp_grael.gd)
AL = np.linspace(0, 122, 90); LA = np.interp(AL, *zip(*PERFIL)); LA = np.convolve(np.pad(LA, 4, "edge"), np.ones(9) / 9, "valid"); LA[-6:] = np.linspace(LA[-6], 1, 6)
def cupula(brilho):
    """a silhueta do sino em bronze com frisos, a coroa de alças e o lábio no chão, por onde corre a luz das runas"""
    def cena(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; d2 = np.full(x.shape, 1e6); ax = np.abs(x)
        for a, b, c, d in zip(LA[:-1], AL[:-1], LA[1:], AL[1:]): t = np.clip(((ax - a) * (c - a) + (y - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1); d2 = np.minimum(d2, (ax - a - (c - a) * t) ** 2 + (y - b - (d - b) * t) ** 2)
        perto = np.sqrt(d2) * np.sign(ax - np.interp(y, AL, LA)); aro_ = np.hypot(perto, z) - 2.3 - .8 * np.exp(-((y - 16) / 1.6) ** 2) - .8 * np.exp(-((y - 98) / 1.6) ** 2) - .35 * np.sin(perto * 3.2)
        T0 = 121; cor = [ovo(P, (0, T0 + .5, 0), (13, 4.2, 9)), ovo(P, (0, T0 + 4, 0), (7.5, 2.4, 6)), capsula(P, (0, T0 + 3, 0), (0, T0 + 9, 0), 2.4, 2.0)] + [aro(P, (l * 4.8, T0 + 8.5, 0), 4.0, 1.5, 2) for l in (-1, 1)]; coroa = np.min(cor, 0)
        Q = F.gira(P, 0, 7); th = np.arctan2(Q[..., 2] / 46, Q[..., 0] / 81); labio = np.sqrt((Q[..., 0] - 81 * np.cos(th)) ** 2 + (Q[..., 2] - 46 * np.sin(th)) ** 2 + (Q[..., 1] * .8) ** 2) - 2.6; labio = np.where(Q[..., 2] > -6, labio, 50)
        acende = np.abs(((th / (2 * np.pi) * 30 + brilho) % 1) - .5) < .13; s = np.min([aro_ * .8, coroa, labio * .7], 0); n = F.ruido(x * .8, y * .8, 4) + .4 * F.ruido(x * 2, y * 2, 7)
        return [(s, "bronze"), (F.pinta(s - .02, (n > .80) & (y > 6)), "azinhavre"), (F.pinta(labio * .7 - .04, acende & (Q[..., 1] < 1.4)), "acesa")]
    return cena
def pele(f):
    """a parede do sino, só luz: clara na beirada (como vidro), dois frisos em volta e a onda do silêncio subindo. Sai com transparência"""
    W, H, ox, oy = 176, 134, 88, 130; yy, xx = np.mgrid[:H, :W]; X = xx + .5 - ox; Y = oy - yy - .5; larg = np.interp(Y, AL, LA) - 1.5; u = X / np.maximum(larg, 1); dentro = (np.abs(u) < 1) & (Y > 0) & (Y < 120); z = np.sqrt(np.clip(1 - u * u, 0, 1)); curva = Y + 7 * z                       # as voltas descem no meio: é o sino visto de leve por cima
    esp = np.maximum((1 - z) ** 2.0, np.clip((Y - 104) / 40, 0, 1)); friso = np.max([np.exp(-((curva - a) / .8) ** 2) for a in (17, 21, 98)], 0); onda = np.exp(-(((curva / 122 * 2.5 - f) % 1 - .5) / .09) ** 2); bri = np.exp(-(((u + .56) / .10) ** 2 + ((Y - 74) / 22) ** 2)) + .6 * np.exp(-(((u + .36) / .035) ** 2 + ((Y - 80) / 14) ** 2)); b4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[yy % 4, xx % 4] / 16
    k = .06 + esp * .9 + onda * .22 + bri * .75 + friso * .42 + (b4 - .5) * .16; niv = np.digitize(k, [.12, .26, .44, .66, .90]); cor = np.array([(30, 70, 110), (44, 96, 146), (96, 156, 210), (150, 210, 255), (210, 238, 255), (244, 252, 255)], np.uint8)[niv]; al = np.array([12, 30, 58, 94, 136, 185], np.uint8)[niv]
    return np.dstack([cor, np.where(dentro, al, 0).astype(np.uint8)]), ox, oy
LISTA = {"sino": (5, True), "cupula": (4, True), "pele": (8, True), "cupula_some": (5, False)}
def quadro(x):
    n, k = x
    if n == "pele": return (n, k, *pele(k / 8))
    if n.startswith("cupula"):
        im = F.desenha(cupula(k / 4 if n == "cupula" else 0), 176, 150, 88, 143, PAL, TRACO, prof=50, passos=50, luz=(-.55, .6, .55), corte=(.15, .36, .60, .86))
        if n == "cupula_some": r = np.random.RandomState(9); g = r.rand(25, 30).repeat(6, 0).repeat(6, 1)[:150, :176] * .55 + r.rand(150, 176) * .45; im[g < .14 + k * .16] = 0      # quebra em cacos, não em névoa
        return n, k, im, 88, 143
    return n, k, F.desenha(sino(k), 84, 116, 42, 106, PAL, TRACO, prof=50, passos=56, luz=(-.62, .5, .6), corte=(.15, .36, .60, .86)), 42, 106
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)

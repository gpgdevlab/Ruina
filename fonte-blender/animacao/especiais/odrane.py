"""Efeitos dos dois especiais de ODRANE, por roupa: mãos do abismo, água (poça, respingo, onda, estouro) e a âncora com a corrente.
uso: python odrane.py <pasta assets/odrane/pixel> [só estas animações, vírgula] [prova.png]      (numpy e Pillow, sem Blender)
Grava efeitos.png e efeitos.json (a mesma medida para todas as roupas) e skins/<roupa>/efeitos.png. Quem usa é scripts/esp_odrane.gd."""
import sys, os, math
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import forma as F
from forma import V, capsula, bola, ovo, caixa, aro, funde, fundir
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
# água, luz (veias e olhos d'água), ferro, craca (o que cresceu no ferro), traço
ROUPAS = {"": {"agua": h("07282f", "125660", "2a8a8c", "6ad8c6", "d2fff4"), "luz": h("6ee2ce", "8cf0dc", "b4fbec", "d8fff8", "ffffff"), "ferro": h("1c1f28", "343a46", "5a636e", "8c969e", "ced6da"), "craca": h("1d3a30", "2e5a45", "4c8060", "86ae7e", "c8dcae"), "traco": h("071014")[0]},
          "futurista": {"agua": h("0a1c40", "14407c", "2474c0", "64c0f4", "dcf6ff"), "luz": h("64c8ff", "86d8ff", "b0e8ff", "daf6ff", "ffffff"), "ferro": h("20222e", "3e4456", "6a7488", "a2aec0", "e6eef8"), "craca": h("123048", "1c4c6c", "2c7898", "5cb4d0", "b4ecf8"), "traco": h("070a18")[0]},
          "fossa": {"agua": h("1c1030", "3a2060", "643a9c", "a878e4", "ecd8ff"), "luz": h("ffb45c", "ffc67c", "ffd89c", "ffeac4", "ffffff"), "ferro": h("1a1a22", "302e3c", "524e60", "868094", "ccc6d6"), "craca": h("3a1c30", "5e2c40", "8c4450", "c47464", "f0b890"), "traco": h("0a0612")[0]}}
rnd = lambda i: (math.sin(i * 127.1 + 11.7) * 43758.5453) % 1.0
liso = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., (x - a) / (b - a))))
TRACO = (7, 16, 20)

# ---------------------------------------------------------------- mãos: braço magro, tendões, juntas salientes, unhas; os dedos fecham para dentro
def mao(P, bx, topo, lado, fecha, fase):
    """lado: -1 a da esquerda, 1 a da direita. topo: altura da ponta dos dedos abertos. Devolve [(distância, material)]"""
    d = -lado; pul = V(bx + lado * 1.5 + d * 4.5 * fecha, topo - 25, 0); cot = V(bx + lado * (12.5 + 2 * fecha), topo - 47 - 3 * fecha, -3); omb = V(bx - lado * 1.5, min(-10., topo - 78), 1); meio = pul + (cot - pul) * .56 + V(lado * 1.6, 0, 0)      # cotovelo para fora: braço que faz força, não coluna
    a = math.radians(-lado * (10 - 16 * fecha)); Y = V(math.sin(a), math.cos(a), .10); Y /= np.linalg.norm(Y); g = math.radians(42); N = V(d * math.cos(g), 0, math.sin(g)); N -= (N @ Y) * Y; N /= np.linalg.norm(N); X = np.cross(Y, N)      # N: para onde a palma olha
    pal = pul + Y * 6.8
    carne = [capsula(P, omb, cot, 6.4, 4.7), ovo(P, (omb + cot) / 2 + V(lado * 1.4, 0, 1.5), (5.6, 9.5, 5.6)), capsula(P, cot, meio, 4.6, 5.0), ovo(P, cot + (pul - cot) * .36 + V(-lado * 1.2, 0, 1.6), (5.4, 9, 5.2)), bola(P, cot + V(lado * 1.8, -1.5, -1), 3.4), capsula(P, meio, pul, 4.8, 3.1), caixa(P, pal, X, Y, N, (6.6, 6.2, 2.7), 2.4), ovo(P, pul - N * .6, (3.8, 3.2, 3.4))]
    luz = []
    for i, (c, r) in enumerate(((11.5, 1.75), (14.0, 1.9), (13.2, 1.85), (10.0, 1.6))):
        u = i - 1.5; b = pal + Y * 5.2 + X * u * 3.5; ab = math.radians(u * (13 - 9 * fecha)); D = Y * math.cos(ab) + X * math.sin(ab); q = b; ang = math.radians(8 + 34 * fecha + 3 * math.sin(fase + i)); carne.append(bola(P, b, r + .55))
        for j, (f, dobra) in enumerate(((.44, 1), (.32, 1.55), (.24, 1.1))):
            if j: ang += math.radians(12 + 50 * fecha) * dobra * .8
            p = q + (D * math.cos(ang) + N * math.sin(ang)) * c * f; carne.append(capsula(P, q, p, r * (1 - j * .16), r * (1 - (j + 1) * .16))); q0, q = q, p
            if j == 0: carne.append(bola(P, p, r + .15))
        luz.append(capsula(P, q, q + (q - q0) * .85, r * .42, .25))      # unha
        carne.append(capsula(P, pul - N * 2.2 + X * u * 1.2, b - N * 2.0, .7, .9))      # tendão nas costas da mão
    b = pal - Y * 2.5 + X * -lado * (5.6 if (X @ V(d, 0, 0)) * -lado > 0 else -5.6) + N * 1.2; s = np.sign((b - pal) @ X); p = b + (X * s * .75 + Y * .5 + N * (.35 + .7 * fecha)) * 5.2; q = p + (X * s * (.25 - .7 * fecha) + Y * .85 + N * (.3 + .5 * fecha)) * 4.4
    carne += [capsula(P, pal - Y * 3, b, 2.6, 2.4), capsula(P, b, p, 2.3, 1.8), capsula(P, p, q, 1.8, 1.2)]
    for k in range(3):      # água que escorre do braço
        y = -((fase * 5 + k * 13) % 26); o = pul + (cot - pul) * (.12 + .25 * k); carne.append(capsula(P, o + V(lado * (3.4 - k), 0, 2), o + V(lado * (4.2 - k), y * .35 - 3, 2.4), 1.2, .5))
    Z = V(-lado * .25, 0, .97); veia = [capsula(P, cot + (meio - cot) * .1 + Z * 6.1, meio + Z * 4.9, .85), capsula(P, meio + Z * 4.9, pul + Z * 3.3, .8, .6), capsula(P, meio + Z * 4.9 + V(0, -3, 0), meio + V(lado * 2.6, 8, 3.9), .65, .4), capsula(P, meio + Z * 5.2 + V(0, -9, 0), meio + V(-lado * 3, -2, 4.6), .6, .4)]
    return [(fundir(carne, 1.5), "agua"), (np.min(luz + veia, 0), "luz")]
def maos(t, esq):
    """a mesma conta de tempo do jogo (esp_odrane.gd): sobem até 0,16 s, fecham até 0,24, jogam até 0,32 e afundam a partir de 0,5.
    Fecham só até virar garra: dois punhos erguidos dizem outra coisa"""
    sobe = liso(.03, .16, t); desce = min(1, max(0, (t - .5) / .28)) ** 2; fecha = .56 * liso(.12, .24, t) * (1 - .45 * liso(.34, .5, t)); joga = min(1, max(0, (t - .2) / .12)) * (1 - desce); alt = 58 * sobe * (1 - desce) + 7 * joga
    def cena(P): L = mao(P, -14, alt, -1, fecha, t * 9) + mao(P + V(0, 0, 3), 15, alt * (1 - .17 * sobe), 1, fecha * .8, t * 9 + 2); return [(min_(L[0][0], L[2][0]), "agua"), (min_(L[1][0], L[3][0]), "luz")]
    return cena, 88, 84, 44, 78, dict(chao=0., xadrez=7.)
min_ = np.minimum

# ---------------------------------------------------------------- água
def poca(k, n, rx, ry, abre=1.):
    """a boca do abismo: funda no meio, anéis de luz girando, espuma na beira. n quadros em laço"""
    W, H = int(rx * 2 + 14), int(ry * 2 + 10); y, x = np.mgrid[:H, :W]; u, v = (x + .5 - W / 2) / (rx * abre), (y + .5 - H / 2) / (ry * abre); a, r = np.arctan2(v, u), np.hypot(u, v); f = k / n * math.tau
    beira = 1 + .055 * np.sin(a * 5 + f) + .04 * np.sin(a * 8 - f * 2); q = r / beira; giro = np.sin(q * 13 - a * 2 - f * 2) + .45 * np.sin(q * 21 + a * 3 + f); tom = np.where(giro > .95, 3, np.where(giro > .35, 2, 1)); tom = np.where(q < .42, np.where(giro > 1.05, 2, 0), tom); esp = np.sin(a * 17 + f * 3) + np.sin(a * 11 - f * 2)
    tom = np.where(q > .86, np.where(esp > .2, 4, 3), tom); tom = np.where((q > .7) & (q <= .86) & (v > 0), 1, tom); im = np.zeros((H, W, 4), np.uint8); d = q < 1; return im, tom, d, W / 2, H / 2
def coroa(k, n, R0, R1, alt, jatos, sem):
    """respingo: a coroa de água sobe em volta do ponto, quebra em gotas e cai"""
    t = (k + .6) / n; R = R0 + (R1 - R0) * math.sqrt(t); y = 4 * t * (1 - t)
    def cena(P):
        L = [aro(P / V(1, 1, .55), (0, 0, 0), R * .9, 1.5 * (1 - t) + .2, 1) * .55]; G = []
        for i in range(jatos):
            a = math.tau * (i + .7 * rnd(i + sem)) / jatos; c, s = math.cos(a), math.sin(a) * .55; al = alt * (.35 + .9 * rnd(i * 3 + sem)) * (.62 if s > .1 else 1.); b = V(c * R * .9, 1, s * R * .9); m = V(c * R * 1.2, y * al * .7, s * R * 1.2); p = V(c * R * 1.75, y * al * .92, s * R * 1.7)
            if t < .72: L += [capsula(P, b, m, 3.0 * (1 - t), 2.3 * (1 - t * .8)), capsula(P, m, p, 2.3 * (1 - t * .8), .5)]
            tg = t * 1.15; G.append(bola(P, (c * R * (1.45 + .3 * rnd(i + 9)), max(-6., 4 * tg * (1 - tg) * al * 1.35 + 3 * rnd(i + 5)), s * R * 1.3), 1.5 * (1 - t * .45)))
        return [(fundir(L, 1.8), "agua"), (np.min(G, 0), "luz")]
    W = int(R1 * 4.2 + 16); return cena, W, int(alt * 1.8 + 14), W // 2, int(alt * 1.8 + 8), dict(chao=-2.)
def onda(k, n):
    """o que se vê de Odrane por baixo do chão: um lombo de água que corre para a direita e abre esteira atrás"""
    f = k / n * math.tau
    def cena(P):
        L = [ovo(P, (0, -2.5, 0), (14, 11.5 + .8 * math.sin(f), 8)), ovo(P, (7, -1, 0), (8, 8.5, 6)), capsula(P, (10, 4, 0), (13.5 + math.sin(f), 7.5 + math.cos(f), 0), 2.6, 1.1)]
        for i in range(9): u = ((i + k / n) % 9) / 9; x = -12 - u * 62; L.append(ovo(P, (x, -2.6, 0), (5.5, 6.0 * (1 - u) ** .8 + .8, 6)))
        G = [bola(P, (-6 - 58 * ((rnd(i) + k / n) % 1), 5 + 9 * math.sin(math.pi * ((rnd(i) * 3 + k / n) % 1)), 3), .6 + .9 * rnd(i + 4)) for i in range(7)]; G += [capsula(P, (3 - 5 * j, 6.6 - j * .6, 4), (-3 - 5 * j, 6.3 - j * .8, 4.3), .8, .5) for j in range(2)]
        d = fundir(L, 3.) + .38 * np.sin(P[..., 0] * .42 + P[..., 2] * .35 + f) * np.clip((14 - P[..., 0]) / 10, 0, 1) + .2 * np.sin(P[..., 0] * 1.1 - P[..., 2] * .8 + 2 * f)
        return [(d * .8, "agua"), (np.min(G, 0), "luz")]
    return cena, 110, 30, 84, 26, dict(chao=-2., corte=(.3, .55, .84, .955))
def estouro(k, n):
    """a água que explode no acerto: miolo que se abre em línguas para todos os lados"""
    t = (k + 1.2) / (n + .7); r = 27 * (1 - (1 - t) ** 2.6)
    def cena(P):
        L = [bola(P, (0, 0, 0), max(.2, 7.5 * (1 - t * 2.2)))]; G = []
        for i in range(13):
            a = math.tau * (i + .5 * rnd(i)) / 13; e = .7 + .55 * rnd(i + 20); D = V(math.cos(a), math.sin(a) * .9, .8 * (rnd(i + 40) - .5)); q = D * r * e
            if t < .8: L.append(capsula(P, D * max(0., r * e - 11 * (1 - t)), q, .5, 2.7 * (1 - t) + .5))
            G.append(bola(P, D * r * (e + .32) + V(0, -7 * t * t, 0), 1.7 * (1 - t * .7)))
        return [(fundir(L, 2.4), "agua"), (np.min(G, 0), "luz")]
    return cena, 84, 80, 42, 40, {}

# ---------------------------------------------------------------- âncora e corrente
def ancora(k, n, acesa=False):
    """âncora de almirantado: haste, cepo de través com bolas, braços em arco, patas em pá, argola; ferro comido, craca e alga"""
    g = math.radians(14 * math.sin(k / n * math.tau)) if n > 1 else 0.; c, s = math.cos(g), math.sin(g); M = np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float32)      # balança em volta da haste
    def cena(P0):
        P = P0 @ M; fer = [capsula(P, (-17, 0, 0), (12, 0, 0), 1.9, 2.7), ovo(P, (13.5, 0, 0), (4.6, 3.7, 3.4)), ovo(P, (-16.5, 0, 0), (2.6, 3.0, 2.4))]
        for z in (-1, 1): fer += [capsula(P, (-12, 0, 0), (-12, z * 11.5, z * 1.5), 1.7, 1.25), bola(P, (-12, z * 12.4, z * 1.6), 2.3)]      # cepo
        for z in (-1, 1):
            A = [(14.5 - 13.0 * (1 - math.cos(a)) , z * 14.5 * math.sin(a), 0) for a in np.radians([0, 22, 44, 66, 84])]; fer += [capsula(P, p, q, 2.7 - i * .32, 2.7 - (i + 1) * .32) for i, (p, q) in enumerate(zip(A, A[1:]))]
            e = V(*A[-1]); D = V(-.97, z * .24, 0); D /= np.linalg.norm(D); T = np.cross(D, V(0, 0, 1)); fer += [caixa(P, e + D * 2.2, D, T, V(0, 0, 1), (4.6, 1.15, 3.8), .9), capsula(P, e + D * 4, e + D * 9.2, 2.2, .5)]      # pata e bico
        fer.append(aro(P, (-22.2, 0, 0), 4.4, 1.35, 2)); cr = [bola(P, (x, y, zz), r) for x, y, zz, r in ((-3, 1.6, 1.6, 1.25), (-1, 2.0, 1.0, .9), (5, -1.8, 1.9, 1.35), (8, 1.2, 2.4, 1.0), (13, -7.4, 2.0, 1.2), (9.6, 9.6, 1.7, 1.15), (-12, 7, 1.7, .95), (-12, -5.4, 1.4, 1.2))]
        for i, (x, y) in enumerate(((-8, -1.4), (1, -2.0), (-12, -12))): w = 1.6 * math.sin(k / n * math.tau + i * 2); cr += [capsula(P, (x, y, 1.6), (x - 2.5 - w * .3, y - 3.4, 2.), .95, .8), capsula(P, (x - 2.5 - w * .3, y - 3.4, 2.), (x - 6.5 - w, y - 5.0 - i * .8, 2.), .8, .35)]      # algas que o voo joga para trás
        L = [(fundir(fer, .8), "agua" if acesa else "ferro"), (np.min(cr, 0), "luz" if acesa else "craca")]
        return L
    return cena, 60, 46, 32, 23, {}
def elo(lado, acesa):
    m = "agua" if acesa else "ferro"
    if lado: return (lambda P: [(np.min([capsula(P, (-2.3, 0, 0), (2.3, 0, 0), 1.35)], 0), m)]), 14, 10, 7, 5, {}
    def cena(P): q = P.copy(); q[..., 0] = np.sign(P[..., 0]) * np.maximum(np.abs(P[..., 0]) - 1.6, 0); return [(aro(q, (0, 0, 0), 2.35, 1.0, 2), m)]
    return cena, 14, 12, 7, 6, {}

LISTA = {"maos": (20, False), "poca_abre": (4, False), "poca": (8, True), "boca_abre": (4, False), "boca": (8, True), "respingo": (8, False), "respingo_mao": (6, False), "onda": (6, True), "estouro": (8, False), "ancora": (6, True), "ancora_acesa": (6, True), "elo": (1, True), "elo_lado": (1, True), "elo_aceso": (1, True), "elo_lado_aceso": (1, True)}
def quadro(x):
    nome, k, roupa = x; n = LISTA[nome][0]; pal = ROUPAS[roupa]; tr = pal["traco"]
    if nome.startswith(("poca", "boca")):
        rx, ry = (23, 5.5) if nome.startswith("poca") else (31, 7.5); im, tom, d, ox, oy = poca(k, n, rx, ry, (k + 1) / 5 if "abre" in nome else 1.); im[d, :3] = np.array(pal["agua"], np.uint8)[tom[d]]; im[d, 3] = 255; return nome, k, F.contorna(im, tr), ox, oy
    cena, W, H, ox, oy, op = {"maos": lambda: maos((k + .5) / 24, 0), "respingo": lambda: coroa(k, n, 6, 17, 30, 12, 0), "respingo_mao": lambda: coroa(k, n, 3, 8, 15, 7, 5), "onda": lambda: onda(k, n), "estouro": lambda: estouro(k, n), "ancora": lambda: ancora(k, n), "ancora_acesa": lambda: ancora(k, n, True),
        "elo": lambda: elo(0, 0), "elo_lado": lambda: elo(1, 0), "elo_aceso": lambda: elo(0, 1), "elo_lado_aceso": lambda: elo(1, 1)}[nome](); return nome, k, F.desenha(cena, W, H, ox, oy, pal, tr, **op), ox, oy
def troca(im, r):
    """a mesma imagem nas cores de outra roupa (cada tom da normal só aparece uma vez)"""
    o = im.copy(); N, R = ROUPAS[""], ROUPAS[r]
    for a, b in [(x, y) for m in N if m != "traco" for x, y in zip(N[m], R[m])] + [(N["traco"], R["traco"])]: o[(im[..., :3] == a).all(-1) & (im[..., 3] > 0), :3] = b
    return o
def main():
    dst = sys.argv[1]; so = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else list(LISTA); prova = sys.argv[3] if len(sys.argv) > 3 else None
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(quadro, [(n, k, "") for n in so for k in range(LISTA[n][0])], chunksize=2))
    for r in [""] if prova else ROUPAS:
        A = {n: ([(troca(im, r), ox, oy) for m, _, im, ox, oy in R if m == n], LISTA[n][1]) for n in so}
        print(r or "normal", F.folha(A, prova or (f"{dst}/skins/{r}/efeitos.png" if r else f"{dst}/efeitos.png"), None if r or prova else f"{dst}/efeitos.json"))
if __name__ == "__main__": main()

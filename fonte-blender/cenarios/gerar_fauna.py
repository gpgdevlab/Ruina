"""Fauna de fundo: bichos inventados, desenhados em código (original) e postos no layout.json de cada palco.
  bosque     GALHARDO   cervo de madeira viva, entre as árvores
  planalto   NUVARRAIA  arraias que planam em bando por cima da serra
  feixe      BRASENHO   matilha de crina em brasa, correndo contra o clarão
  invertido  ABISSAL    gigante que nada na névoa de barriga para cima
  jardins    CAUDALUME  ave de três caudas em fita, no pôr do sol
  orbe       AURILO     serpente alada que ondula na frente da esfera
São discretos de propósito, como as panteras da savana: pequenos, em silhueta e com as cores do próprio palco.
Rodar DEPOIS dos geradores dos palcos (eles reescrevem o layout.json). Pode rodar de novo à vontade: troca só o que é dela.
uso: python gerar_fauna.py <pasta assets/cenarios>"""
import sys, json
import numpy as np
from PIL import Image

DEST = sys.argv[1]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
TAU = 2 * np.pi
def hexs(s): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)
def rnd(sd): return np.random.RandomState(sd)


ESC = 1.0         # tamanho do desenho; as formas são vetores, então encolher não borra
ULTIMA = None     # a última tela aberta (para achar o olho do bicho)


# ---------------------------------------------------------------- desenho: volumes de cápsulas viram um relevo, e a luz sai dele
class Tela:
    def __init__(s, w, h, luz=(-0.45, -0.75, 0.5), sobra=0):      # sobra: linhas a mais em cima do y = 0
        global ULTIMA
        ULTIMA = s; s.e = ESC; s.w, s.h = w, h = int(np.ceil(w * ESC)), int(np.ceil(h * ESC)); s.im = np.zeros((h, w, 4), np.uint8); s.olhos = []; s._ant = None
        s.X, s.Y = np.meshgrid((np.arange(w) + 0.5) / ESC, (np.arange(h) + 0.5) / ESC - sobra); s.sobra = sobra
        s.luz = np.array(luz) / np.linalg.norm(luz); s.b = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
        s.grao = rnd(7).rand(h, w)

    def relevo(s, caps):
        """caps: (x0, y0, x1, y1, r0, r1[, avanço para a frente]); devolve a altura de cada pixel (-1 = fora)"""
        z = np.full((s.h, s.w), -1.0)
        for x0, y0, x1, y1, r0, r1, *fr in caps:
            dx, dy = x1 - x0, y1 - y0; t = np.clip(((s.X - x0) * dx + (s.Y - y0) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
            r = np.maximum(r0 + (r1 - r0) * t, 0.56 / s.e); d2 = (s.X - x0 - dx * t) ** 2 + (s.Y - y0 - dy * t) ** 2
            z = np.where(d2 < r * r, np.maximum(z, np.sqrt(np.maximum(r * r - d2, 0)) + (fr[0] if fr else 0)), z)
        return z

    def volume(s, caps, ramp, claro=0.0, textura=None, forca=0.35, contorno=True, brilho=None):
        z = s.relevo(caps); m = z >= 0
        if not m.any(): return m
        zz = np.where(m, z, 0); gy, gx = np.gradient(zz * s.e); n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        v = 0.12 + 0.80 * np.clip((n * s.luz).sum(-1), 0, 1) + claro
        if textura is not None and s.e == 1: v = v + textura
        s.poe(m, ramp, v, forca)
        if contorno and s.e == 1: s.im[m & ~s._dentro(m), :3] = ramp[0]
        if brilho is not None:                                             # fio de luz na borda de cima
            topo = m & ~np.roll(m, 1, 0); s.im[topo, :3] = brilho
        return m

    def _dentro(s, m):
        p = np.pad(m, 1); return p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]

    def poe(s, m, ramp, v, forca=0.35):
        k = len(ramp) - 1; i = np.clip(np.floor(np.clip(v, 0, 1) * k + 0.5 + (s.b - 0.5) * forca), 0, k).astype(int); s.im[m, :3] = ramp[i][m]; s.im[m, 3] = 255

    def poli(s, pts, ramp, v=0.5, forca=0.35, contorno=True):
        pts = np.array(pts, float); m = np.zeros((s.h, s.w), bool); n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            if y0 == y1: continue
            m ^= ((s.Y < y0) != (s.Y < y1)) & (s.X < x0 + (s.Y - y0) * (x1 - x0) / (y1 - y0))
        s.poe(m, ramp, v if np.ndim(v) else np.full((s.h, s.w), v), forca)
        if contorno and s.e == 1: s.im[m & ~s._dentro(m), :3] = ramp[0]
        return m

    def ponto(s, x, y, r, cor):
        escuro = np.mean(cor) < 60                                         # olho = ponto claro em cima de um escuro no mesmo lugar
        if s._ant and not escuro and np.hypot(x - s._ant[0], y - s._ant[1]) < 1: s.olhos.append((x, y))
        s._ant = (x, y) if escuro else None
        m = np.hypot(s.X - x, s.Y - y) < r; s.im[m, :3] = cor; s.im[m, 3] = 255; return m

    def traco(s, a, b, r, cor):
        m = s.relevo([(*a, *b, r, r)]) >= 0; s.im[m, :3] = cor; s.im[m, 3] = 255


def junta(a, b, l1, l2, lado):
    """joelho de uma perna de dois ossos, do quadril a até o pé b"""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = min(np.hypot(dx, dy), (l1 + l2) * 0.999); k = np.arccos(np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    an = np.arctan2(dy, dx) + lado * k; return a[0] + np.cos(an) * l1, a[1] + np.sin(an) * l1


APOIO = 0.62      # parte do passo com o pé no chão; a velocidade sai daqui, para o pé não patinar
def passo(f, s, sobe):
    f %= 1.0
    if f < APOIO: return s - 2 * s * f / APOIO, 0.0
    k = (f - APOIO) / (1 - APOIO); return -s + 2 * s * k, -np.sin(k * np.pi) * sobe
def veloz(s, n, fps): return round(2 * s / (APOIO * n / fps), 1)


def perna(t, quadril, chao, f, s, sobe, l1, l2, lado, r, ramp, claro=0.0, casco=None, larg=0.0):
    dx, dy = passo(f, s, sobe); pe = (quadril[0] + dx + larg, chao + dy); j = junta(quadril, (pe[0], pe[1] - r[2]), l1, l2, lado)
    t.volume([(*quadril, *j, r[0], r[1]), (*j, pe[0], pe[1] - r[2], r[1], r[2])], ramp, claro)
    if casco is not None: t.volume([(pe[0] - 0.4, pe[1] - r[2] * 0.6, pe[0] + r[2] * 0.7, pe[1] - r[2] * 0.6, r[2], r[2] * 0.9)], casco)
    return pe


# ================================================================ 1. GALHARDO
def galhardo(q, n):
    MAD = hexs("1c1420 2e2130 463242 624a50 84685c a88c70 ccb48c"); FO = hexs("5a3010 96601a d09a2c f4cc50 fff0a4"); LUZ = hexs("fff8cc")[0]; MUS = hexs("1c3420 2e5430 4c7a3a 7ca44c")
    t = Tela(124, 128, sobra=24); f = q / n; ch = 100; bal = np.sin(f * 2 * TAU) * 0.9
    casca = (np.sin(t.X * 0.9 + np.sin(t.Y * 0.35) * 2.2) * 0.10)
    LONGE = hexs("140e18 201724 30222e 443238 5a463e 705a48 8a7458")
    for (x, y, d) in [(35, 57, 0.5), (66, 58, 0.0)]: perna(t, (x + 3, y + bal), ch - 2, f + d + 0.27, 8, 6, 23, 22, 1 if x < 50 else -1, (4.6, 2.4, 1.7), LONGE, -0.05, LONGE)
    t.volume([(18, 50 + bal, 12, 60 + bal, 3.0, 1.0)], MUS)                                                           # cauda de musgo
    t.volume([(34, 52 + bal, 48, 54 + bal, 11.5, 10), (48, 54 + bal, 68, 52 + bal, 10, 13), (70, 48 + bal, 82, 28 + bal, 9, 5.2)], MAD, 0.02, casca)
    for x, y, r in [(28, 42, 3.4), (35, 40.5, 3.8), (43, 42.5, 3.2), (52, 43.5, 3), (61, 41, 3.8), (69, 37, 3.2)]: t.volume([(x, y + bal, x + 4, y + bal, r, r * 0.8)], MUS, 0.1, contorno=False)
    hx, hy = 84, 25 + bal + np.sin(f * TAU) * 0.8
    t.volume([(hx - 1, hy, hx + 14, hy + 5.5, 5.4, 2.8)], MAD, 0.08, casca * 0.5); t.volume([(hx - 3, hy - 2, hx - 12, hy - 5, 2.4, 0.9)], MAD)
    t.traco((hx + 9, hy + 7), (hx + 14, hy + 7), 0.6, MAD[0]); t.ponto(hx + 4, hy, 1.8, MAD[0]); t.ponto(hx + 4.2, hy - 0.2, 1.1, LUZ)
    g = rnd(11); pontas = []
    def galho(x, y, an, c, r, k):
        x1, y1 = x + np.cos(an) * c, y + np.sin(an) * c; t.volume([(x, y, x1, y1, r, r * 0.7)], MAD, 0.1, contorno=False); pontas.append((x1, y1, k))
        if k < 3:
            for lado in (-1, 1): galho(x1, y1, an + lado * (0.42 + g.rand() * 0.22), c * (0.70 + g.rand() * 0.12), r * 0.7, k + 1)
    galho(hx + 1, hy - 4, -1.20, 11, 1.9, 0); galho(hx - 3, hy - 4, -2.10, 12, 1.9, 0)
    for i, (x, y, k) in enumerate(pontas):
        if k == 3 and i % 2: t.volume([(x - 1.0, y, x + 1.2, y - 0.5, 1.9, 1.4)], FO, 0.12 + 0.10 * np.sin(f * TAU + i), contorno=False)
        if k == 3 and (i + q // 2) % 5 == 0: t.ponto(x, y - 1, 1.0, LUZ)
    for (x, y, d) in [(31, 57, 0.0), (69, 58, 0.5)]: perna(t, (x, y + bal), ch, f + d, 8, 6, 23, 22, 1 if x < 50 else -1, (5.6, 2.8, 1.9), MAD, 0.04, MAD)
    for k in range(3):                                                                                                 # folhas que caem da galhada
        u = (f + k / 3) % 1; t.volume([(76 - k * 14 + np.sin(u * TAU * 2) * 3, 26 + u * 66, 77.6 - k * 14 + np.sin(u * TAU * 2) * 3, 26 + u * 66, 1.1, 0.8)], FO, 0.2, contorno=False)
    return t.im


# ================================================================ 2. NUVARRAIA
def nuvarraia(q, n):
    CO = hexs("10242e 1a3a46 265662 38767e 5a9a98 90c2b4 d4ecd8"); BA = hexs("4c6874 7c9aa2 aac6c6 dcece4 f8fff4"); AM = hexs("a85a14 f0a030 ffd868 fffbd0")
    t = Tela(150, 84); f = q / n; b = np.sin(f * TAU); b2 = np.sin(f * TAU - 0.9); cy = 42 - b * 2.0
    def asa(lado, claro):       # ponta atrasada em relação à raiz: a asa ondula
        rz = [(108, cy), (62, cy + 1)]; mx, px = 88, 66; k = lado
        a = (94, cy + k * (14 + b * 7)); p = (px, cy + k * (27 + b2 * 9) - (1 - k) * 2); c = (60, cy + k * (10 + b2 * 5))
        d = np.hypot(t.X - 98, t.Y - cy) / 44; pts = [rz[0], a, p, (px + 4, p[1] - k * 9), c, rz[1]]
        m = t.poli(pts, CO if lado < 0 else BA, claro + d * 0.30 + np.sin(t.X * 0.55 + t.Y * 0.25 * k) * 0.05)
        for u in (0.35, 0.62, 0.85):
            x, y = 98 + (p[0] - 98) * u, cy + (p[1] - cy) * u * 0.93
            if lado < 0: t.ponto(x, y, 2.0 - u * 0.8, AM[1 + int(1.99 * (0.5 + 0.5 * np.sin(f * TAU - u * 4)))])
        return m
    asa(-1, 0.24)
    pts = [(64 - i * 5.0, cy + np.sin(f * TAU - i * 0.42) * (0.6 + i * 0.75)) for i in range(11)]
    t.volume([(*pts[i], *pts[i + 1], max(0.9, 3.4 - i * 0.28), max(0.9, 3.2 - i * 0.28)) for i in range(10)], CO, 0.05)
    x, y = pts[-1]; t.volume([(x - 2, y, x - 4, y, 4.2, 3.4)], AM, 0.25 + 0.15 * b); t.ponto(x - 3, y - 0.5, 1.6, AM[3])       # lanterna
    t.volume([(62, cy, 88, cy - 1, 4.5, 8.5), (88, cy - 1, 110, cy, 8.5, 6.5)], CO, 0.10); asa(1, 0.42)
    t.volume([(74, cy + 3, 108, cy + 3.5, 2.0, 3.6)], BA, 0.10, contorno=False)
    for k in (-1, 1): t.volume([(111, cy + k * 4, 121, cy + k * 5 + b * 1.2, 2.2, 1.0)], CO, 0.1 if k < 0 else 0.0)            # os dois lobos da boca
    t.ponto(107, cy - 2.4, 2.1, CO[0]); t.ponto(107.4, cy - 2.6, 1.2, AM[3])
    return t.im


# ================================================================ os esguios: só silhueta, por isso usam uma rampa neutra (as cores de verdade vêm do palco)
CZ = hexs("101010 303030 505050 787878 a0a0a0 c8c8c8 f0f0f0"); BR = hexs("ffffff")[0]
def fita(t, x, y, comp, f, onda, voltas, r0, r1, n=14, cai=0.0, atraso=0.0, claro=0.1):
    """tira que voa para trás a partir de (x, y), ondulando da raiz para a ponta"""
    P = [(x - comp * u, y + cai * u * u + np.sin((f - atraso) * TAU - u * voltas * TAU) * onda * u) for u in np.linspace(0, 1, n)]
    t.volume([(*P[i], *P[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n) for i in range(n - 1)], CZ, claro); return P


def galope(t, f, quadril, ombro, chao, l1, l2, r, longe):
    """as duas patas de um lado; as de trás empurram e as da frente buscam o chão meio ciclo depois"""
    for (x, y), fase, lado in ((quadril, 0.0, 1), (ombro, 0.45, -1)):
        p = (f + fase + (0.12 if longe else 0)) * TAU; alvo = np.array([x + 2 + np.cos(p) * 25, chao - max(0, -np.sin(p)) * 17]); d = alvo - (x, y); k = np.hypot(*d); alvo = np.array([x, y]) + d * min(1, (l1 + l2) * 0.98 / k)
        j = junta((x, y), alvo, l1, l2, lado); t.volume([(x, y, *j, r, r * 0.55), (*j, *alvo, r * 0.55, r * 0.34)], CZ, -0.25 if longe else 0.02)


# ---- BRASENHO: cão esguio de orelhas compridas, com a crina em brasa
def brasenho(q, n):
    t = Tela(150, 88); f = q / n; b = np.sin(f * TAU) * 3.0; g = np.cos(f * TAU) * 1.6
    galope(t, f, (54, 42 + b), (89, 40 - b), 84, 19, 20, 5.4, True); fita(t, 48, 38 + b, 38, f, 7, 0.7, 2.0, 0.5, cai=-7)
    t.volume([(55, 41 + b, 71, 36, 8, 5.4), (71, 36, 89, 39 - b, 5.4, 9.4), (91, 34 - b, 106, 26 - b + g, 6, 3.8)], CZ, 0.05)
    hx, hy = 107, 25 - b + g; t.volume([(hx, hy, hx + 17, hy + 4.5, 4.0, 1.5)], CZ, 0.1); t.volume([(hx + 4, hy + 5, hx + 13, hy + 8.5, 1.6, 0.8)], CZ, 0.0)
    for i in range(6): k = 5 + 3 * np.sin(f * TAU * 2 + i * 1.9); x, y = 104 - i * 8, 21 + i * 2.6 - b * (1 - i / 3); t.volume([(x, y, x - 9, y - 4 - k, 2.8, 0.6)], CZ, 0.3)
    for dx in (0, 3): fita(t, hx - 1 + dx, hy - 3, 22, f, 4, 0.5, 2.1, 0.6, n=8, cai=-5, atraso=dx * 0.05)
    t.ponto(hx + 5, hy - 0.2, 1.6, CZ[0]); t.ponto(hx + 5, hy - 0.2, 1.0, BR); galope(t, f, (54, 43 + b), (89, 41 - b), 84, 19, 20, 6.2, False); return t.im


# ---- CAUDALUME: ave de três caudas em fita, com um ponto de luz na ponta de cada uma
def caudalume(q, n):
    t = Tela(196, 116); f = q / n; b = np.sin(f * TAU); b2 = np.sin(f * TAU - 0.9); cy = 58 - b * 3.0
    def asa(k, claro): t.poli([(150, cy - 1), (147 + 4 * abs(b), cy - 22 * b - k), (136, cy - 46 * b2 - k * 2), (118, cy - 50 * b2 + 2), (127, cy - 30 * b2), (118, cy - 25 * b2 + 3), (129, cy - 12 * b2), (133, cy + 3)], CZ, claro)
    asa(6, 0.15)
    for i in range(3): P = fita(t, 134, cy + 1 + i, 112 + (i == 1) * 14, f, 10 + i * 2.5, 1.15, 3.0, 1.5, n=20, atraso=i * 0.13, cai=(i - 1) * 17); t.volume([(P[-1][0] - 1, P[-1][1], P[-1][0] - 7, P[-1][1], 4.6, 1.4)], CZ, 0.4)
    t.volume([(133, cy + 2, 151, cy, 4.4, 6.2), (152, cy - 1, 167, cy - 9, 3.8, 2.4), (167, cy - 9, 173, cy - 9, 3.2, 2.2), (173, cy - 9, 183, cy - 7, 1.6, 0.6)], CZ, 0.05)
    for i in range(3): fita(t, 167 - i, cy - 12 + i, 15 - i * 2, f, 2, 0.4, 1.3, 0.5, n=6, cai=-9 + i * 4)
    asa(0, 0.4); return t.im


# ---- AURILO: serpente do ar, com pares de asas que batem em onda da cabeça à cauda
def aurilo(q, n):
    t = Tela(250, 116); f = q / n; eixo = lambda u: (16 + 208 * u, 60 + np.sin(f * TAU + (1 - u) * -9.5) * (17 - 9 * u) - 16 * max(0, u - 0.8)); U = np.linspace(0, 1, 60)
    R = lambda u: np.interp(u, [0, 0.1, 0.5, 0.86, 0.94, 1], [1.0, 2.6, 6.6, 5.6, 7.4, 3.2])
    def asas(k, claro):         # asa em foice, varrida para trás: é ela que faz a serpente não parecer um galho
        for u in np.linspace(0.26, 0.80, 5):
            x, y = eixo(u); c = 26 * np.interp(u, [0.2, 0.6, 0.84], [0.5, 0.9, 1.2]); a = np.sin(f * TAU - (1 - u) * 5 + k * 0.6) * 0.55 + 0.55; h = np.sin(a) * c * 1.35
            t.poli([(x + 9, y), (x + 1, y - h * 0.72), (x - c * 0.55, y - h), (x - c * 1.25, y - h * 0.92), (x - c * 0.55, y - h * 0.50), (x - 9, y + 1)], CZ, claro)
    asas(1, 0.1); t.volume([(*eixo(U[i]), *eixo(U[i + 1]), R(U[i]), R(U[i + 1])) for i in range(59)], CZ, 0.05); x, y = eixo(1.0)
    t.volume([(x - 4, y, x + 9, y + 2, 5.4, 2.0)], CZ, 0.1)
    for k in (0, 1): fita(t, x - 3, y - 4 + k * 9, 30, f, 5, 0.7, 1.4, 0.5, n=9, cai=-8 + k * 14, atraso=k * 0.2)
    x, y = eixo(0.0); t.poli([(x + 6, y), (x - 12, y - 10), (x - 6, y), (x - 12, y + 9)], CZ, 0.4); asas(0, 0.5); return t.im


# ---- ABISSAL: corpo de baleia e nadadeiras de véu; nada de barriga para cima (virado no fim)
def abissal(q, n):
    t = Tela(330, 128, (-0.35, 0.75, 0.55)); f = q / n; eixo = lambda u: (26 + 270 * u, 56 + np.sin(f * TAU - (1 - u) * 4.2) * (13 * (1 - u) ** 1.4 + 1.5)); U = np.linspace(0, 1, 60)
    R = lambda u: np.interp(u, [0, 0.12, 0.35, 0.62, 0.82, 0.94, 1], [1.4, 3.0, 9, 19, 21, 15, 7])
    def veu(u0, c, k, claro): x, y = eixo(u0); m = np.sin(f * TAU - k); t.poli([(x + 10, y + 8), (x - c * 0.25, y + c * 0.55 + m * 5), (x - c * 0.85, y + c * 0.95 + m * 10), (x - c * 0.72, y + c * 0.55 + m * 7), (x - c * 0.95, y + c * 0.45 + m * 8), (x - 14, y + 8)], CZ, claro)
    veu(0.76, 62, 0.6, 0.15); t.volume([(*eixo(U[i]), *eixo(U[i + 1]), R(U[i]), R(U[i + 1])) for i in range(59)], CZ, 0.05, contorno=False)
    x, y = eixo(0.0); m = np.sin(f * TAU - 4.4) * 5
    for k in (-1, 1): t.poli([(x + 8, y), (x - 8, y + k * 15 + m), (x - 22, y + k * 22 + m * 1.5), (x - 10, y + k * 5 + m * 0.6)], CZ, 0.35)
    for i in range(7): x, y = eixo(0.30 + i * 0.085); r = R(0.30 + i * 0.085); t.volume([(x, y - r + 1, x - 9, y - r - 8 - 3 * np.sin(f * TAU - i * 0.7), 1.8, 0.7)], CZ, 0.3)
    veu(0.80, 76, 0.0, 0.42); x, y = eixo(0.95); t.ponto(x + 1, y + 3, 3.2, CZ[0]); t.ponto(x + 1, y + 3, 1.6, BR); return t.im[::-1].copy()


# ================================================================ onde cada um vive: palco, quadros, fps, [x, y do pé (ou do centro), camada f, fy, z, passo, vira, escala]
N = 12
def assenta(im, tela, ramp, fio, olho, vira_y=False):
    """põe o bicho na luz do palco: silhueta de quatro tons do próprio cenário, com um fio de luz em cima e sem contorno"""
    m = im[..., 3] > 0; L = im[..., :3] @ np.array([0.299, 0.587, 0.114]); lo, hi = np.percentile(L[m], [5, 95]); ramp, o = hexs(ramp), np.zeros_like(im)
    v = np.clip((L - lo) / max(1, hi - lo), 0, 1) * (len(ramp) - 1); o[m, :3] = ramp[np.clip(np.round(v), 0, len(ramp) - 1).astype(int)][m]; o[m, 3] = 255
    topo = m & ~np.pad(m, 1)[:-2, 1:-1]; o[topo, :3] = hexs(fio)[0]
    for x, y in tela.olhos if olho else []:
        px, py = int(x * tela.e), int((y + tela.sobra) * tela.e); py = im.shape[0] - 1 - py if vira_y else py; o[py, px] = (*hexs(olho)[0], 255)
    return o
# regra da casa (medida nas panteras, nos pernaltas e no leviatã): bicho de fundo tem de 20 a 45 px de altura, usa a paleta do palco e fica atrás de alguma coisa
FAUNA = [
    dict(id="galhardo", palco="bosque", faz=galhardo, esc=0.40, fps=9, y=-86, lugar=(-150, 0.28, 0.62, -87), s=8, ramp="3c4c6c 4a5c7e 5a6e92 6e84a6", fio="b8c8dc", olho="fff0b0"),
    dict(id="nuvarraia", palco="planalto", faz=nuvarraia, esc=0.36, fps=9, y=-186, lugar=(-60, 0.10, 0.36, -92), v=6.0, ramp="465362 536171 64727f 7a8894", fio="dce4ec", olho="", mais=[(-112, -196, 4), (-20, -200, 8)]),
    dict(id="brasenho", palco="feixe", faz=brasenho, esc=0.36, fps=13, y=-80, lugar=(-60, 0.31, 0.86, -83), v=24.0, ramp="0e0405 180808 280e0a 40180e", fio="ff9a40", olho="ffe090", mais=[(-108, -82, 5), (-142, -79, 9)]),
    dict(id="abissal", palco="invertido", faz=abissal, esc=0.42, fps=7, y=-138, lugar=(70, 0.09, 0.32, -97), v=-5.0, ramp="16293a 1a3040 203848 284452", fio="5c8898", olho="a0f0f0", vira_y=True),
    dict(id="caudalume", palco="jardins", faz=caudalume, esc=0.44, fps=10, y=-96, lugar=(-84, 0.22, 0.46, -86), v=11.0, ramp="2a1840 38224e 4a2c60 603a72", fio="d890a8", olho="", mais=[(-176, -124, 4)]),
    dict(id="aurilo", palco="orbe", faz=aurilo, esc=0.46, fps=10, y=-150, lugar=(-20, 0.08, 0.32, -95), v=9.0, ramp="3c4664 4c5878 64708e 8490ac", fio="ffe48c", olho=""),
]
DESCANSO = 15.5         # segundos com o palco vazio entre uma passagem e outra
def trajeto(v, f, w, xs):
    """[velocidade, x mínimo, x máximo]: depois que o ÚLTIMO do bando sai, ninguém aparece por DESCANSO segundos, onde quer que a câmera esteja (ela vai até ±240)"""
    borda = 240 + 240 * f + 2; volta = 2 * borda + w + (max(xs) - min(xs)) + DESCANSO * abs(v); return v, round(borda - volta), round(borda)
if __name__ == "__main__":
    for palco in sorted({b["palco"] for b in FAUNA}):
        arq = f"{DEST}/{palco}/layout.json"; l = json.load(open(arq)); l["animados"] = [a for a in l.get("animados", []) if not a["tex"].startswith("fauna_")]
        for b in [b for b in FAUNA if b["palco"] == palco]:
            ESC = b["esc"]; Q = [assenta(b["faz"](q, N), ULTIMA, b["ramp"], b["fio"], b["olho"], b.get("vira_y", False)) for q in range(N)]
            v = b["v"] if "v" in b else round(veloz(b["s"], N, b["fps"]) * ESC, 1)
            if v < 0: Q = [i[:, ::-1] for i in Q]
            h, w = Q[0].shape[:2]; x, f, fy, z = b["lugar"]; Image.fromarray(np.concatenate(Q, 1)).save(f"{DEST}/{palco}/fauna_{b['id']}.png", optimize=True)
            bando = [(x, b["y"], 0)] + b.get("mais", []); a, de, ate = trajeto(v, f, w, [m[0] for m in bando])
            for x, y, fase in bando: l["animados"].append(dict(tex=f"fauna_{b['id']}.png", quadros=N, fps=b["fps"], pos=[x, y - h], f=f, fy=fy, z=z, fase=fase, anda=[a, de, ate]))
            print(b["id"], palco, (w, h), "vel", v)
        json.dump(l, open(arq, "w"), indent=1)

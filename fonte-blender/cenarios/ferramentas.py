"""Ferramentas dos palcos desenhados em código: ruído, pontilhado, paletas, a classe Palco (grava os PNG e o layout.json lidos por
scripts/cenario_pixel.gd) e volume(): objetos em 3D (contas de distância, animacao/especiais/forma.py) pintados na paleta do palco.
Os geradores antigos têm a sua própria cópia; os novos (forja, feira, praia) usam esta."""
import sys, os, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "animacao", "especiais"))
import forma as F
from forma import V, capsula, bola, ovo, caixa, aro, funde, fundir

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
EX, EY, EZ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


def hexs(s): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)
def bayer(h, w): return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def dith(v, ramp, forca=0.6):
    h, w = v.shape; b = bayer(h, w); n = len(ramp) - 1
    return ramp[np.clip(np.floor(np.clip(v, 0, 1) * n + 0.5 + (b - 0.5) * forca), 0, n).astype(int)]


def ruido(x, y, seed, px=0):
    r = np.random.RandomState(seed).rand(257, max(257, px + 1))
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    g = lambda a, b: r[b % 257, (a % px if px else a % 257)]
    return (g(xi, yi) * (1 - fx) + g(xi + 1, yi) * fx) * (1 - fy) + (g(xi, yi + 1) * (1 - fx) + g(xi + 1, yi + 1) * fx) * fy


def fbm(x, y, seed, n=4, px=0):
    s = a = 0; k = 0.5
    for o in range(n):
        s = s + k * ruido(x * 2 ** o, y * 2 ** o, seed + o, px * 2 ** o if px else 0); a += k; k *= 0.5
    return s / a


def malha(w, h): return np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
def vazio(w, h): return np.zeros((h, w, 4), np.uint8)


def pinta(im, masc, cor):
    im[masc, :3] = cor[masc] if getattr(cor, "ndim", 1) == 3 else cor
    im[masc, 3] = 255


def linha(campo, larg):
    gy, gx = np.gradient(campo); return np.abs(campo) / (np.hypot(gx, gy) + 1e-6) < larg


def borda(m, dx, dy):   # pixels da máscara cujo vizinho (dx, dy) está fora
    return m & ~np.roll(np.roll(m, -dy, 0), -dx, 1)


def caustica(x, y, sd):
    """rede de luz da água: 1 nas linhas finas, 0 no meio das malhas"""
    a = x + 6 * fbm(x / 13, y / 13, sd, 2); b = y + 6 * fbm(x / 13 + 40, y / 13, sd + 2, 2)
    n1 = 1 - np.abs(2 * ruido(a / 15, b / 15, sd + 4) - 1); n2 = 1 - np.abs(2 * ruido(a / 11 + 9, b / 11, sd + 6) - 1)
    return np.clip(np.maximum(n1, n2) * 0.7 + n1 * n2 * 0.5 - 0.55, 0, 1) / 0.65


def nevoa(im, k, cor):
    """ar entre a câmera e a camada: quanto mais longe, mais ela puxa para a cor do fundo (k pode variar por pixel)"""
    op = im[..., 3] > 0
    kk = (np.ones(op.shape) * k)[op][:, None]
    im[op, :3] = (im[op, :3] * (1 - kk) + np.asarray(cor, float) * kk).astype(np.uint8)


class Palco:
    def __init__(s, destino, id_, nome, ordem, fundo, luz):
        s.d = f"{destino}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        json.dump({"nome": nome, "ordem": ordem}, open(s.d + "info.json", "w", encoding="utf-8"), ensure_ascii=False)
        s.l = {"cam0": [0, -101], "fundo_rgb": fundo, "luz": luz, "camadas": [], "animados": [], "ruinas_f": 0.5,
               "brilhos": [], "vagalumes": [], "pulsos": []}; s.id = id_

    def tex(s, nome, im): Image.fromarray(im).save(s.d + nome, optimize=True)

    def camada(s, nome, im, x, y, f, fy, z, vel=None):
        s.tex(nome + ".png", im)
        c = dict(nome=nome, tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z)
        if vel is not None: c["vel"] = vel
        s.l["camadas"].append(c)

    def anim(s, nome, quadros, fps, lugares, f, fy, z, anda=None):
        """lugares: lista de (x, y, fase): o mesmo PNG em vários pontos; anda = [vel, x_min, x_max] atravessa a camada"""
        s.tex(nome + ".png", np.concatenate(quadros, 1))
        for (x, y, fase) in lugares:
            a = dict(tex=nome + ".png", quadros=len(quadros), fps=fps, pos=[x, y], f=f, fy=fy, z=z, fase=fase)
            if anda: a["anda"] = anda
            s.l["animados"].append(a)

    def pulso(s, nome, im, lugares, f, fy, z, a0, a1, periodo):
        s.tex(nome + ".png", im)
        for (x, y) in lugares:
            s.l["pulsos"].append(dict(tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z, a0=a0, a1=a1, periodo=periodo))

    def chao(s, quadros):
        s.tex("chao.png", np.concatenate(quadros, 0))
        s.l["chao"] = dict(tex="chao.png", x0=-760, y0=-76, h=116, quadros=4, E=152.0, D=700.0, z=-40)

    def fim(s): json.dump(s.l, open(s.d + "layout.json", "w"), indent=1); print("OK", s.d)


def poligono(xx, yy, pts):
    """máscara de um polígono (regra par-ímpar)"""
    m = np.zeros(xx.shape, bool); n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if y1 != y2: m ^= ((y1 > yy) != (y2 > yy)) & (xx < (x2 - x1) * (yy - y1) / (y2 - y1) + x1)
    return m


def segmento(X, Y, a, b, ra, rb):
    """distância normalizada a um galho que afina de ra para rb (< 1 = dentro) e o lado (-1..1) para o volume"""
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy + 1e-6
    t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / L2, 0, 1); r = ra + (rb - ra) * t
    return np.hypot(X - a[0] - dx * t, Y - a[1] - dy * t) / r, (X - a[0] - dx * t) / r


class Tela:
    """uma camada em coordenadas do mundo: X0, Y0 é o canto de cima à esquerda; x cresce para a direita, y para baixo, chão dos lutadores = 0"""
    def __init__(s, W, H, X0, Y0, sd=0):
        s.W, s.H, s.X0, s.Y0 = W, H, X0, Y0; s.x, s.y = malha(W, H); s.X = s.x + X0; s.Y = s.y + Y0; s.im = vazio(W, H); s.sd = sd
        s.gr = (fbm(s.x / 3, s.y / 3, sd + 1, 2) - 0.5) * 0.16 + (fbm(s.x / 26, s.y / 18, sd + 2, 3) - 0.5) * 0.22

    def cola(s, im, cx, cy, ox, oy):
        """põe a imagem com o seu ponto (ox, oy) em cima do ponto (cx, cy) do mundo"""
        x0, y0 = int(round(cx - ox - s.X0)), int(round(cy - oy - s.Y0)); h, w = im.shape[:2]
        a, b, c, d = max(0, x0), max(0, y0), min(s.W, x0 + w), min(s.H, y0 + h)
        if c <= a or d <= b: return
        p = im[b - y0:d - y0, a - x0:c - x0]; m = p[..., 3] > 0; s.im[b:d, a:c][m] = p[m]


def volume(cena, W, H, ox, oy, mats, luz=(-.45, .72, .53), prof=60, passos=50, traco=None, sd=5, chao=None, vira=False, extra=None):
    """traça o objeto 3D e pinta com o pontilhado do palco. mats: {material: (rampa, ganho, base, quanto de grão)}; traco: cor do contorno (None = sem).
    extra(ok, luz, mat, X, Y) devolve um ajuste da luz por pixel (luz de lava por baixo, por exemplo)"""
    ok, lu, mat, z, nomes, n = F.traca(cena, W, H, ox, oy, luz, prof, passos, chao); im = vazio(W, H); x, y = malha(W, H)
    g = (fbm(x / 2.5, y / 2.5, sd, 2) - 0.5) + (fbm(x / 14, y / 11, sd + 3, 3) - 0.5) * 1.2; viz = np.max([np.roll(z, a, b) for a, b in ((1, 0), (-1, 0), (1, 1), (-1, 1))], 0); atras = ok & (viz - z > 3.0) & (viz > -90)
    if extra is not None: lu = lu + extra(ok, lu, n, x - ox, oy - y)
    for k, m in enumerate(nomes):
        ramp, ganho, base, grao = mats[m]; q = ok & (mat == k); pinta(im, q, dith(base + lu * ganho + g * grao - atras * 0.16, ramp, 0.6))
    if traco is not None: im = F.contorna(im, tuple(int(v) for v in traco))
    return im[:, ::-1].copy() if vira else im


def degraus(k, cor, n=6, forca=0.9):
    """luz que se soma ao palco (camada de pulso): k 0..1 vira n degraus pontilhados da cor"""
    h, w = k.shape; niv = np.floor(np.clip(k, 0, 1) * n + (bayer(h, w) - 0.5) * forca + 0.5); im = vazio(w, h); im[..., :3] = np.clip(niv[..., None] * np.asarray(cor, float) / n, 0, 255); im[..., 3] = np.where(niv > 0, 255, 0); return im


def halo(d, cor, p=1.7, n=6): x, y = malha(d, d); return degraus(np.clip(1 - np.hypot(x - d / 2, y - d / 2) / (d / 2 - 1), 0, 1) ** p, cor, n)


def chao3d():
    """malha do chão em perspectiva: X, Z do piso para cada pixel da imagem 1520x116 (a mesma conta das linhas roladas do cenario_pixel.gd)"""
    c, r = malha(1520, 116); f = (-76 + r + 152) / 152; return (c - 760) / f, (1 / f - 1) * 700


def miudos(P, vaga, brilho):
    """vagalume.png (4 quadros de 3x3, do aceso ao apagado) e brilho.png (5 quadros de 7x7)"""
    pol = []
    for i, c in enumerate(vaga):
        q = vazio(3, 3); q[1, 1] = [*c, 255]
        if i == 0: q[0, 1] = q[1, 0] = q[1, 2] = q[2, 1] = [*vaga[2], 255]
        pol.append(q)
    P.tex("vagalume.png", np.concatenate(pol, 1)); br = vazio(35, 7)
    for q, r_ in enumerate([1, 2, 3, 2, 0]):
        for d in range(-r_, r_ + 1) if r_ else ():
            for (a, b) in ((3 + d, 3), (3, 3 + d)): br[b, q * 7 + a] = [*brilho[0 if abs(d) < r_ else 1], 255]
    P.tex("brilho.png", br)

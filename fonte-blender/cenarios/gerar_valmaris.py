"""(22/12) Palco "VALMARIS, A CIDADE AFOGADA" da Ruína Arcana: uma cidade inteira no fundo do mar. Lá em cima a superfície
com o sol atravessando a água; ao longe torres e cúpulas azuladas e um leviatã passando; no meio o palácio em degraus com
janelas ainda acesas e um estilhaço do Cristal-Mãe no topo; na frente colunas com cracas e coral e a cabeça de uma
estátua colossal meio enterrada na areia. Os bichos são todos inventados, mexidos pela luz do cristal: o leviatã de asas-vela,
os lumes (flores vivas com um cristal dentro), as mariposas-do-mar e os estilhinhos. No chão, mármore com um anel de mosaico que acende. Tudo desenhado em código
(original), no mesmo formato dos outros palcos (ver scripts/cenario_pixel.gd e gerar_planalto.py).
uso: python gerar_valmaris.py <pasta assets/cenarios>"""
import sys, os, json
import numpy as np
from PIL import Image

DEST = sys.argv[1]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


# ---------------------------------------------------------------- ferramentas (as mesmas dos outros palcos)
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
    """água entre a câmera e a camada: quanto mais longe, mais ela puxa para a cor do mar (k pode variar por pixel)"""
    op = im[..., 3] > 0
    kk = (np.ones(op.shape) * k)[op][:, None]
    im[op, :3] = (im[op, :3] * (1 - kk) + np.asarray(cor, float) * kk).astype(np.uint8)


class Palco:
    def __init__(s, id_, nome, ordem, fundo, luz):
        s.d = f"{DEST}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        json.dump({"nome": nome, "ordem": ordem}, open(s.d + "info.json", "w", encoding="utf-8"), ensure_ascii=False)
        s.l = {"cam0": [0, -101], "fundo_rgb": fundo, "luz": luz, "camadas": [], "animados": [], "ruinas_f": 0.5,
               "brilhos": [], "vagalumes": [], "pulsos": []}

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


# ---------------------------------------------------------------- paletas
MAR = hexs("08203a 0a2a48 0c3556 0f4266 135076 1a6088 247298 3286a6 469ab2 62b0be 86c6ca aedcd6 d6f0e4 f4fff4")
PEDRA = hexs("0c1a2c 122638 1a3446 264656 365a68 4a707a 62888c 80a29e a2bcb0 c6d6c4 e8eedc")
COBRE = hexs("0c2a34 124040 1a5850 287262 3c8c76 5aa88a 82c4a0 b0deba")
OURO = hexs("3a2418 6a441e 9c6e28 cc9a3a eec45c fce694 fffad2")
AREIA = hexs("26343e 3c4a50 566262 727c74 90948400"[:35].replace("90948400", "909484") + " b0b096 cecaaa e8e2c2")
ALGA = hexs("0a2420 103428 184830 246038 367a40 549448 7cb052 aacc68")
JANELA = hexs("7a4220 d08030 ffc860 fff0b0")
ROSA = hexs("4a1838 7a2450 b03a66 dc5c7c f48c98 ffc4bc")
LARANJA = hexs("541e20 8a3424 c0522c e67c3c f8aa58 ffd890")
ROXO = hexs("28184e 442a78 6a42a4 9464cc bc92e8 e2c8fc")
AMARELO = hexs("4e3a1c 80602a b48c38 dcb84c f4dc78 fff4b8")
CRISTAL = hexs("3a1e7a 6a3cc0 a070f0 d0b0ff f8eeff")
AGUA_LONGE = MAR[6]; AGUA_MEIO = MAR[4]
SOLX = 60                                                                       # onde o sol bate na superfície

P = Palco("valmaris", "VALMARIS, A CIDADE AFOGADA", 19, [int(c) for c in MAR[3]], [206, 234, 240])

# ================================================================ 1. a água: superfície acesa em cima, fundo azul
W, H = 520, 400; X0, Y0 = -260, -340; x, y = malha(W, H); X = x + X0; Y = y + Y0
ds = np.hypot((X - SOLX) * 0.62, (Y + 268))
v = 0.30 + 0.34 * np.exp(-np.clip(Y + 290, 0, 999) / 62) + 0.42 * np.exp(-ds / 46) + 0.10 * np.exp(-((Y + 104) / 34) ** 2)
v += (fbm(x / 90, y / 26, 11, 3) - 0.5) * 0.12
im = np.dstack([dith(v, MAR, 0.7), np.full((H, W), 255, np.uint8)])
prof = np.clip((-206 - Y) / 60, 0, 1)                                            # a superfície vista por baixo: ondas achatadas
onda = caustica(X * (0.5 + 0.2 * prof), (Y + 206) * (3.4 - 1.6 * prof), 21)
m = (onda * prof ** 0.8 * (0.55 + 0.8 * np.exp(-np.abs(X - SOLX) / 110)) > 0.30 + bayer(H, W) * 0.22)
pinta(im, m, dith(v + 0.20, MAR, 0.5))
P.camada("ceu", im, X0, Y0, 0.03, 0.2, -100)

# raios de sol descendo da superfície: dois conjuntos que respiram em tempos diferentes (luz somada)
for (nome, sd, per, a0, a1) in [("raios_a", 31, 7.0, 0.25, 0.8), ("raios_b", 37, 9.5, 0.75, 0.2)]:
    W, H = 640, 260; x, y = malha(W, H); Xr = x - 320; im = vazio(W, H)
    fonte_y = -120.0
    ang = (Xr - SOLX) / (y - fonte_y)                                            # tudo sai de um ponto acima da superfície
    r = ruido(ang * 13 + 50, ang * 0, sd) * 0.65 + ruido(ang * 31 + 80, ang * 0, sd + 1) * 0.35
    k = np.clip((r - 0.52) * 3.2, 0, 1) * np.clip(1 - y / H, 0, 1) ** 0.8 * np.clip(1.25 - np.abs(ang) * 0.9, 0, 1)
    niv = np.floor(k * 5 + (bayer(H, W) - 0.5) * 0.9 + 0.5)
    im[..., :3] = (niv[..., None] * np.array([7, 15, 14])).clip(0, 255); im[..., 3] = np.where(niv > 0, 255, 0)
    P.pulso(nome, im, [(-320, -300)], 0.10, 0.3, -86, a0, a1, per)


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


# ================================================================ arquitetura (torres redondas e cúpulas vistas de frente)
class Obra:
    """uma camada com peças de arquitetura; a luz vem de cima e um pouco da direita"""
    def __init__(s, W, H, X0, Y0, sd):
        s.W, s.H, s.X0, s.Y0 = W, H, X0, Y0; s.x, s.y = malha(W, H); s.X = s.x + X0; s.Y = s.y + Y0
        s.im = vazio(W, H); s.sd = sd; s.rs = np.random.RandomState(sd)
        s.gr = (fbm(s.x / 3, s.y / 3, sd, 2) - 0.5) * 0.16 + (fbm(s.x / 26, s.y / 18, sd + 1, 3) - 0.5) * 0.22

    def torre(s, cx, base, w, h, ramp=PEDRA, passo=0, arco=0, acesas=0.4, claro=0.5, inclina=0.0, sobe=3):
        """corpo cilíndrico com cornija; passo > 0: volta de arcos (altura arco), parte deles com luz dentro"""
        X = s.X - cx - (base - s.Y) * inclina; Y = s.Y
        m = (np.abs(X) < w) & (Y > base - h) & (Y <= base)
        nx = np.clip(X / w, -0.999, 0.999); a = np.arcsin(nx)
        v = claro + nx * 0.20 - np.abs(nx) ** 4 * 0.16 + s.gr - (Y - (base - h)) / max(h, 1) * 0.12
        pinta(s.im, m, dith(v, ramp))
        if passo:
            u = a * w; c = np.floor(u / passo + 0.5); du = np.abs(u - c * passo); lg = passo * 0.30
            topo = base - sobe - arco
            vao = m & (np.abs(nx) < 0.96) & (Y < base - sobe) & (((Y > topo + lg) & (du < lg)) | (np.hypot(du, Y - topo - lg) < lg))
            sorte = np.random.RandomState(s.sd + int(cx) * 7 % 997 + int(base) % 91).rand(400)[(c.astype(int) + 200) % 400]
            pinta(s.im, vao, ramp[0])
            luz = vao & (sorte < acesas)
            pinta(s.im, luz, dith(0.25 + (Y - topo) / max(arco, 1) * 0.75, JANELA, 0.8))
            pinta(s.im, borda(vao, 1, 0) | borda(vao, 0, -1), ramp[2])
            pil = m & (np.abs(np.abs(u - c * passo) - passo / 2) < 0.7) & (Y > topo - 1)          # pilastras entre os arcos
            pinta(s.im, pil, dith(v + 0.14, ramp))
        for (dy, cor) in [(0, 0.34), (1, 0.22), (2, -0.30)]:                      # cornija: aresta acesa e a sombra dela
            mm = (np.abs(X) < w + (1.5 if dy < 2 else 0)) & (np.floor(Y) == np.floor(base - h) + dy)
            pinta(s.im, mm, dith(v + cor, ramp))
        return base - h

    def cupula(s, cx, base, r, alt, ramp=COBRE, gomos=8, ouro=True, quebra=0):
        """cúpula de cobre esverdeado com nervuras de ouro"""
        dy = (base - s.Y) / alt; dx = s.X - cx
        meia = r * np.sqrt(np.clip(1 - dy ** 2, 0, 1)) + 1e-3
        m = (dy > 0) & (dy < 1) & (np.abs(dx) < meia)
        if quebra: m &= ~(np.hypot((dx - r * 0.42) / (r * 0.42), (dy - 0.72) / 0.42) < 1 + (fbm(s.x / 4, s.y / 4, quebra, 3) - 0.5) * 0.9)
        nx = np.clip(dx / meia, -0.999, 0.999)
        v = 0.40 + nx * 0.20 + dy * 0.34 - np.abs(nx) ** 4 * 0.2 + s.gr
        pinta(s.im, m, dith(v, ramp))
        g = np.arcsin(nx) / np.pi * gomos
        nerv = m & (np.abs(g - np.round(g)) * np.pi / gomos * meia < 0.75)
        pinta(s.im, nerv, dith(v + 0.06, OURO if ouro else ramp))
        pinta(s.im, m & (dy < 2.2 / alt), dith(v + 0.1, OURO if ouro else PEDRA))
        return base - alt

    def ponta(s, cx, base, w, h, ramp=OURO):
        m = (np.abs(s.X - cx) < w * (s.Y - (base - h)) / h) & (s.Y < base) & (s.Y > base - h)
        pinta(s.im, m, dith(0.5 + (s.X - cx) / w * 0.4, ramp))

    def arcada(s, xa, xb, topo, base, passo, ramp=PEDRA, claro=0.46, lg=0.34, quebra=0.0):
        """aqueduto: uma fila de arcos vazados (vê-se o mar por eles), com pedaços caídos"""
        X, Y = s.X, s.Y
        m = (X > xa) & (X < xb) & (Y > topo) & (Y < base)
        c = np.floor((X - xa) / passo); du = np.abs((X - xa) - (c + 0.5) * passo); l = passo * lg
        vao = ((du < l) & (Y > topo + 7 + l)) | (np.hypot(du, Y - topo - 7 - l) < l)
        m &= ~vao
        if quebra: m &= Y > topo + np.clip(fbm(s.x / 26, s.y * 0, s.sd + 71, 3) - (1 - quebra), 0, 1) * 160
        v = claro + s.gr + np.where(du > l, (X - xa - (c + 0.5) * passo) / passo * 0.2, 0) - (Y - topo) / (base - topo) * 0.16
        pinta(s.im, m, dith(v, ramp)); pinta(s.im, borda(m, 0, -1), ramp[min(8, len(ramp) - 1)])
        pinta(s.im, m & (np.floor(Y) == np.floor(topo) + 5), ramp[2])

    def algas(s, forca=0.5):
        """limo verde nas faces que olham para cima e escorrendo delas"""
        op = s.im[..., 3] > 0
        cima = np.zeros(op.shape); topo = borda(op, 0, -1)
        for k in range(12): cima = np.maximum(cima, np.roll(topo, k, 0) * (1 - k / 12))
        m = op & (cima * forca + fbm(s.x / 7, s.y / 5, s.sd + 51, 3) > 1.02 - forca * 0.18)
        pinta(s.im, m, dith(0.35 + cima * 0.4 + s.gr, ALGA))


# ================================================================ 2. cidade ao longe (duas fileiras de torres na névoa azul)
for (nome, sd, f, fy, z, kn, n, hmin, hmax, y0) in [("cidade_2", 101, 0.05, 0.24, -98, 0.80, 34, 40, 104, -96),
                                                   ("cidade_1", 131, 0.08, 0.28, -96, 0.62, 24, 30, 84, -92)]:
    o = Obra(620, 220, -310, -260, sd)
    for i in range(n):
        cx = -300 + 600 * (i + o.rs.uniform(-0.3, 0.3)) / (n - 1); w = o.rs.uniform(6, 15)
        h = o.rs.uniform(hmin, hmax) * (1.0 if abs(cx) > 90 else 0.62)            # no meio fica baixo: é onde o palácio aparece
        y_ = o.torre(cx, y0 + 60, w, h + 60, passo=5, arco=5, acesas=0.12, claro=0.42)
        t = o.rs.randint(0, 4)
        if t < 2: y_ = o.cupula(cx, y_, w * 0.9, w * o.rs.uniform(0.8, 1.3), ouro=False, gomos=6); o.ponta(cx, y_ + 1, 1.6, 9, PEDRA)
        elif t == 2: o.ponta(cx, y_, w * 0.8, w * 2.4, COBRE)
        else:
            y_ = o.torre(cx, y_, w * 0.62, h * 0.24, passo=4, arco=4, acesas=0.2); o.ponta(cx, y_, w * 0.5, w * 1.6, COBRE)
    if nome == "cidade_1": o.arcada(-310, 310, -112, -30, 22, claro=0.42, quebra=0.42)
    nevoa(o.im, kn + np.clip((o.Y + 130) / 60, 0, 1) * 0.14, AGUA_LONGE)
    P.camada(nome, o.im, o.X0, o.Y0, f, fy, z)

# ---- o leviatã: serpente de asas-vela que passa devagar na frente do palácio, com cristais acendendo no corpo
Q = []; w, h, n = 216, 104, 12; xb, yb = malha(w, h)
US = np.linspace(0, 1, 90)                                                        # 0 = ponta da cauda, 1 = focinho (nada para a direita)
GROSSO = lambda u: np.interp(u, [0, 0.12, 0.30, 0.50, 0.64, 0.76, 0.86, 0.91, 0.96, 1.0], [0.8, 1.8, 4.5, 9.0, 10.5, 7.0, 4.6, 6.4, 5.2, 1.6])
for q in range(n):
    fa = q / n * 2 * np.pi; im = vazio(w, h)
    eixo = lambda u: (10 + 192 * u, 52 + np.sin(fa - (1 - u) * 6.0) * (2.0 + 10 * (1 - u) ** 0.8) - 15 * np.clip((u - 0.70) / 0.3, 0, 1) ** 1.5)
    def vela(u0, larg, comp, lado, fz, claro):
        """asa de membrana com nervuras, varrida para trás, batendo com atraso em relação ao corpo"""
        a, b = eixo(u0), eixo(u0 - larg); bat = np.sin(fa - fz) * 0.55 + 0.62
        t1 = (a[0] - comp * 0.62, a[1] + lado * comp * bat); t2 = (b[0] - comp * 0.62, b[1] + lado * comp * bat * 0.46); meio = ((t1[0] + t2[0]) / 2 + 7, (t1[1] + t2[1]) / 2)
        m = poligono(xb, yb, [a, t1, meio, t2, b]); d = np.hypot(xb - a[0], yb - a[1]) / comp
        pinta(im, m, dith(claro + d * 0.26, hexs("1c2a54 283c6e 385489 4c70a2 6890ba 90b8d0 c4e0e4")))
        for t in (t1, meio, t2):
            dd, _l = segmento(xb, yb, a, t, 0.9, 0.5); pinta(im, dd < 1, PEDRA[9] if claro > 0.3 else PEDRA[7])
    for (u0, lg_, cp, fz) in [(0.67, 0.13, 40, 0.0), (0.45, 0.10, 27, 1.1), (0.27, 0.07, 17, 2.0)]: vela(u0, lg_, cp, -1, fz + 0.5, 0.18)
    corpo = np.zeros((h, w), bool); v = np.zeros((h, w)); U = np.zeros((h, w))
    for u in US:
        cx, cy = eixo(u); g = GROSSO(u); d = np.hypot(xb - cx, yb - cy) / g; m = d < 1
        v = np.where(m, 0.50 - (yb - cy) / g * 0.34, v); U = np.where(m, u, U); corpo |= m
    esc = np.sin(U * 150) * 0.05 * (U < 0.86)
    for s_ in (-1, 1):                                                           # cauda em lua, com as pontas longas
        cx, cy = eixo(0.02); m = poligono(xb, yb, [(cx + 5, cy), (cx - 9, cy + s_ * 13 + np.sin(fa - 6.4) * 3), (cx - 3, cy + s_ * 3)]); pinta(im, m, dith(0.42 - s_ * 0.12 + v * 0, PEDRA))
    pinta(im, corpo, dith(v + esc + 0.04, PEDRA)); pinta(im, corpo & (v < 0.36) & (U > 0.3), dith(v + 0.42 + (np.floor(U * 70) % 2) * -0.14, PEDRA)); pinta(im, borda(corpo, 0, -1), PEDRA[8])
    hx, hy = eixo(0.93)                                                          # cabeça: dois chifres varridos, crista e barbilhões
    for (a, b, g) in [((hx - 3, hy - 4), (hx - 25, hy - 15), 2.0), ((hx + 1, hy - 5), (hx - 15, hy - 20), 1.7)]:
        d, _l = segmento(xb, yb, a, b, g, 0.5); pinta(im, d < 1, PEDRA[9])
    for k_ in (0, 1):
        t = np.clip((hx + 9 - xb) / 26, 0, 1); m = (np.abs(yb - (hy + 4 + k_ * 2 + t * 13 + np.sin(fa - t * 5 + k_) * 2.5 * t)) < 0.7) & (xb < hx + 9) & (xb > hx - 17); pinta(im, m, PEDRA[7])
    pinta(im, (np.abs(yb - (hy + 2.6)) < 0.6) & (xb > hx + 2) & (xb < hx + 13), PEDRA[1])
    for (u0, lg_, cp, fz) in [(0.63, 0.13, 34, 0.0), (0.42, 0.09, 22, 1.1)]: vela(u0, lg_, cp, 1, fz, 0.42)
    nevoa(im, 0.24, AGUA_LONGE)
    for i, u in enumerate(np.linspace(0.16, 0.86, 11)):                           # os cristais acendem em onda, da cabeça à cauda (sem névoa)
        cx, cy = eixo(u); on = 0.5 + 0.5 * np.cos(fa + (i / 11) * 2 * np.pi); tam = 1.0 + 0.09 * GROSSO(u)
        pinta(im, (np.abs(xb - cx) + np.abs(yb - cy + GROSSO(u) * 0.12)) < tam + 0.5, CRISTAL[1 + int(on * 2.99)])
    pinta(im, np.hypot(xb - hx - 4, yb - hy + 1) < 1.5, MAR[13]); pinta(im, np.hypot(xb - hx - 4, yb - hy + 1) < 0.8, CRISTAL[3])
    Q.append(im)
P.anim("leviata", Q, 8, [(-270, -236, 0)], 0.18, 0.45, -89, [15.0, -620, 420])

# ================================================================ 3. o palácio em degraus, com o estilhaço aceso no topo
o = Obra(700, 250, -350, -260, 201)
o.arcada(-350, 350, -128, -40, 26, claro=0.44, quebra=0.30)
for (cx, w, h) in [(-262, 17, 74), (-196, 15, 88), (-150, 13, 62), (150, 13, 66), (200, 16, 92), (268, 17, 70)]:
    y_ = o.torre(cx, -86, w, h, passo=8, arco=9, acesas=0.3, claro=0.5); y_ = o.torre(cx, y_, w * 0.74, 14, passo=6, arco=7, acesas=0.6)
    y_ = o.cupula(cx, y_, w * 0.78, w * 0.95, gomos=6); o.ponta(cx, y_ + 1, 1.8, 11)
C = -6                                                                           # um pouco fora do centro, atrás dos lutadores
for (w, h, ps, ar) in [(126, 30, 15, 18), (98, 26, 13, 16), (70, 24, 11, 14)]:
    y_ = o.torre(C, {126: -86, 98: -114, 70: -138}[w], w, h, passo=ps, arco=ar, acesas=0.45, claro=0.54)
    for s_ in (-1, 1):                                                           # torreões nas pontas de cada degrau
        yt = o.torre(C + s_ * (w - 7), y_, 6.5, 12, passo=5, arco=6, acesas=0.7, claro=0.56); yt = o.cupula(C + s_ * (w - 7), yt, 6, 7, gomos=4); o.ponta(C + s_ * (w - 7), yt + 1, 1.2, 6)
y_ = o.torre(C, y_, 40, 10, passo=8, arco=6, acesas=0.8, claro=0.58)
y_ = o.cupula(C, y_, 38, 32, gomos=10)
y_ = o.torre(C, y_ + 3, 8, 9, passo=5, arco=5, acesas=1.0, claro=0.62)
# escadaria central do palácio
esc = (np.abs(o.X - C) < 12 + (o.Y + 116) * 0.55) & (o.Y > -116) & (o.Y < -86)
pinta(o.im, esc, dith(np.where(np.floor(o.Y) % 3 == 0, 0.78, 0.50) + o.gr, PEDRA)); pinta(o.im, borda(esc, 1, 0) | borda(esc, -1, 0), PEDRA[8])
o.algas(0.42)
nevoa(o.im, 0.30 + np.clip((o.Y + 120) / 40, 0, 1) * 0.22, AGUA_MEIO + np.array([4, 14, 14]))
topo_pal = y_
# o estilhaço (sem névoa: é a luz mais forte do fundo)
dx = o.X - C; dy = o.Y - (y_ - 9); cr = (np.abs(dx) / 5 + np.abs(dy) / 11) < 1
pinta(o.im, cr, dith(0.62 + dx * 0.09 - dy * 0.02, CRISTAL)); pinta(o.im, cr & (np.abs(dx + dy * 0.12) < 0.6), CRISTAL[4])
P.camada("palacio", o.im, o.X0, o.Y0, 0.14, 0.4, -92)
w = h = 110; xh, yh = malha(w, h); rh = np.hypot(xh - 55, yh - 55); im = vazio(w, h)
niv = np.floor(np.clip(1 - rh / 54, 0, 1) ** 1.8 * 6 + (bayer(h, w) - 0.5) * 0.9 + 0.5)
im[..., :3] = niv[..., None] * np.array([17, 11, 25]); im[..., 3] = np.where(niv > 0, 255, 0)
P.pulso("halo_cristal", im, [(C - 55, int(y_) - 9 - 55)], 0.14, 0.4, -91, 0.45, 1.0, 4.0)

# estilhinhos: lascas de cristal que viraram bicho e nadam em bando (um bando vai, o outro volta)
for (nome, sd, dir_, vx, yy, z, f, n) in [("estilhinhos_a", 301, 1, 20.0, -196, -90, 0.2, 26), ("estilhinhos_b", 311, -1, -15.0, -158, -78, 0.32, 17)]:
    rs = np.random.RandomState(sd); w, h = 110, 50; Q = []
    px_, py_, fz = rs.normal(55, 22, n).clip(9, 101), rs.normal(25, 9, n).clip(7, 43), rs.rand(n) * 6.28
    for q in range(8):
        im = vazio(w, h); fa = q / 8 * 2 * np.pi
        for i in range(n):
            a, b = int(px_[i] + np.sin(fa + fz[i]) * 1.6), int(py_[i] + np.sin(fa + px_[i] / 14) * 2.4)
            k = int((0.5 + 0.5 * np.sin(fa + px_[i] / 11)) * 2.99)                  # o brilho corre pelo bando
            c0, c1, c2 = [(CRISTAL[2], CRISTAL[1], MAR[7]), (CRISTAL[3], CRISTAL[2], MAR[8]), (CRISTAL[4], CRISTAL[3], MAR[10])][k]
            for (ox, oy, c_) in [(3, 0, c0), (2, 0, c0), (1, 0, c0), (0, 0, c1), (-1, 0, c1), (1, -1, c0), (0, -1, c1), (0, 1, c1), (-1, -2, c1), (-2, -2 + (q + i) // 2 % 2, c2), (-1, 2, c2), (-3, 0, c2), (-5, [0, 1, 0, -1][(q // 2 + i) % 4], c2)]:
                im[b + oy, a + ox * dir_] = [*c_, 255]                            # ponta de flecha com nadadeiras e a cauda em pedacinhos soltos
        Q.append(im)
    P.anim(nome, Q, 8, [(-40 if dir_ > 0 else 90, yy, 0)], f, 0.5, z, [vx, -710, 290] if dir_ > 0 else [vx, -661, 319])      # pelo menos 15 s entre duas passagens (gerar_fauna.trajeto)

# ================================================================ 4. ruínas dos dois lados: templo quebrado e torre caída
o = Obra(820, 260, -410, -270, 401)
def coluna(o, cx, base, topo, r, quebrada=False, sd=0):
    """coluna canelada; a quebrada termina num corte irregular"""
    X = o.X - cx; m = (np.abs(X) < r) & (o.Y > topo) & (o.Y < base)
    if quebrada: m &= o.Y > topo + 3 + (X / r + 1) * 6 + (fbm(o.x / 3, o.y * 0, sd, 2) - 0.5) * 10
    nx = np.clip(X / r, -0.999, 0.999); a = np.arcsin(nx)
    v = 0.50 + nx * 0.24 - np.abs(nx) ** 4 * 0.2 + np.sin(a * max(5, r * 0.8)) * 0.12 + o.gr
    pinta(o.im, m, dith(v, PEDRA))
    partes = [(base - 5, base, r + 3), (base - 8, base - 5, r + 1.5)]
    if not quebrada: partes += [(topo - 3, topo + 3, r + 4), (topo + 3, topo + 6, r + 1.5)]
    for (ya, yb, rr) in partes:
        mm = (np.abs(X) < rr) & (o.Y > ya) & (o.Y <= yb)
        pinta(o.im, mm, dith(0.52 + X / rr * 0.22 + o.gr, PEDRA)); pinta(o.im, borda(mm, 0, -1), PEDRA[9]); pinta(o.im, borda(mm, 0, 1), PEDRA[1])
    return m
# templo à esquerda: colunas, viga e o frontão partido na diagonal
for i, cx in enumerate([-342, -312, -282, -252, -222, -192, -162]): coluna(o, cx, -84, -166, 7, i in (4, 6), 420 + i)
viga = (o.X > -354) & (o.X < -238 + (o.Y + 180) * 0.8) & (o.Y > -180) & (o.Y < -168)
fr = (o.X > -356) & (o.Y < -180) & (o.Y > -180 - (62 - np.abs(o.X + 262) * 0.62).clip(0)) & (o.X < -246 + (fbm(o.y / 7, o.y * 0, 431, 3) - 0.5) * 26)
for mm, c_ in ((viga, 0.52), (fr, 0.46)):
    pinta(o.im, mm, dith(c_ + o.gr, PEDRA)); pinta(o.im, borda(mm, 0, -1), PEDRA[9]); pinta(o.im, borda(mm, 0, 1) | borda(mm, 1, 0), PEDRA[2])
tri = viga & (np.floor(o.X / 3) % 4 == 0) & (o.Y > -177); pinta(o.im, tri, PEDRA[2])
frisos = fr & (np.abs((o.Y + 180) + (62 - np.abs(o.X + 262) * 0.62) - 5) < 0.8); pinta(o.im, frisos, PEDRA[2])
# torre inclinada à direita, com a cúpula rachada
y_ = o.torre(286, -84, 34, 84, passo=14, arco=18, acesas=0.25, claro=0.48, inclina=-0.13, sobe=40)
y_ = o.torre(286 + -0.13 * 84, y_ + 2, 27, 24, passo=11, arco=14, acesas=0.0, claro=0.5, inclina=-0.13)
o.cupula(272, y_ + 1, 27, 30, gomos=8, quebra=441)
o.arcada(318, 410, -150, -84, 30, claro=0.46, quebra=0.35); o.torre(176, -84, 14, 30, passo=9, arco=12, acesas=0, claro=0.46)
# chão de areia e pedras do meio, com o recife subindo nas pontas
Xs = o.X[0]; perfil = -92 - 10 * np.abs(Xs / 330) ** 2 - (fbm(Xs / 34, Xs * 0, 451, 4) - 0.5) * 16
areia = o.Y > perfil[None, :]
va = 0.50 - (o.Y - perfil[None, :]) / 60 + (fbm(o.x / 16, o.y / 4, 453, 3) - 0.5) * 0.4
o.algas(0.55)
pinta(o.im, areia, dith(va, AREIA)); pinta(o.im, borda(areia, 0, -1), AREIA[6])
nevoa(o.im, 0.15 + np.clip((o.Y + 104) / 30, 0, 1) * 0.10, AGUA_MEIO + np.array([2, 10, 12]))
P.camada("ruinas", o.im, o.X0, o.Y0, 0.30, 0.66, -80)


# ================================================================ 5. frente: colunas, mureta, corais e a estátua
def coral_galho(o, cx, by, alt, ramp, sd, abre=0.55, grosso=3.0):
    rs = np.random.RandomState(sd); m = np.zeros(o.X.shape, bool); v = np.zeros(o.X.shape)
    fila = [((cx, by), -np.pi / 2 + rs.uniform(-0.2, 0.2), alt * 0.36, grosso, 0)]
    while fila:
        (a, an, L, g, n) = fila.pop(0); b = (a[0] + np.cos(an) * L, a[1] + np.sin(an) * L)
        d, lado = segmento(o.X, o.Y, a, b, g, g * 0.78); mm = d < 1
        v = np.where(mm, 0.42 + lado * 0.24 + n * 0.09, v); m |= mm
        if n < 4 and L > 2.5:
            for s_ in (-1, 1): fila.append((b, an + s_ * rs.uniform(0.25, abre), L * rs.uniform(0.66, 0.86), max(0.9, g * 0.74), n + 1))
    m &= o.Y < by + 1
    pinta(o.im, m, dith(v, ramp)); pinta(o.im, borda(m, 0, 1) | borda(m, -1, 0), ramp[0]); pinta(o.im, borda(m, 0, -1), ramp[-1])


def coral_leque(o, cx, by, r, ramp, sd, vira=0.0):
    """gorgônia: um leque plano de nervuras com furos"""
    dx = o.X - cx; dy = by - o.Y; a = np.arctan2(dx, dy + 1e-3) - vira; R = np.hypot(dx, dy)
    rr = r * (1 - 0.13 * np.abs(np.sin(a * 5 + sd))) * (0.9 + 0.2 * ruido(a * 6 + 20, a * 0, sd))
    m = (R < rr) & (np.abs(a) < 1.15) & (dy > 0)
    ner = np.abs(np.sin(a * (7 + R / 7) + ruido(o.x / 6, o.y / 6, sd + 1) * 2.4))
    furo = (ner < 0.42) & (R > r * 0.22) & (np.sin(R * 0.95 + a * 3) > -0.35)
    m &= ~furo
    pinta(o.im, m, dith(0.30 + R / r * 0.5 + (ner - 0.6) * 0.3, ramp)); pinta(o.im, m & (R > rr - 1.3), ramp[-1])


def coral_cerebro(o, cx, by, r, ramp, sd, ach=0.8):
    dx = (o.X - cx) / r; dy = (o.Y - by) / (r * ach); m = (np.hypot(dx, dy) < 1) & (dy < 0.1)
    lab = np.sin(8 * fbm(o.x / 9, o.y / 9, sd, 2) * np.pi * 1.6)
    v = 0.48 + dx * 0.22 - dy * 0.34 + np.where(lab > 0.1, 0.10, -0.16)
    pinta(o.im, m, dith(v, ramp, 0.4)); pinta(o.im, borda(m, 0, 1) | borda(m, -1, 0), ramp[0])


def esponja(o, cx, by, alt, r, ramp):
    """tubo com a boca escura"""
    X = o.X - cx - np.sin((by - o.Y) / 13 + cx) * 1.5; rr = r * (0.75 + 0.35 * (by - o.Y) / alt)
    m = (np.abs(X) < rr) & (o.Y < by) & (o.Y > by - alt)
    pinta(o.im, m, dith(0.46 + X / r * 0.3 + (ruido(o.x / 2, o.y / 2, 7) - 0.5) * 0.3, ramp)); pinta(o.im, borda(m, -1, 0), ramp[0])
    boca = np.hypot(X / (r * 1.12), (o.Y - (by - alt)) / 2.6) < 1
    pinta(o.im, boca, ramp[-1]); pinta(o.im, np.hypot(X / (r * 0.8), (o.Y - (by - alt)) / 1.5) < 1, ramp[0])


def pedregulho(o, cx, by, rx, ry, sd):
    dx = (o.X - cx) / rx; dy = (o.Y - by) / ry
    m = (np.hypot(dx, dy) < 1 + (fbm(o.x / 7, o.y / 7, sd, 3) - 0.5) * 0.5) & (o.Y < -74)
    fac = fbm(o.x / 9 + o.y / 14, o.y / 7, sd + 3, 3)
    pinta(o.im, m, dith(0.42 + dx * 0.14 - dy * 0.26 + np.gradient(fac, axis=1) * 5 + (fac - 0.5) * 0.4, PEDRA))
    pinta(o.im, borda(m, 0, -1), PEDRA[8]); return m


o = Obra(940, 270, -470, -330, 501)
# mureta do terraço: balaústres, tampo e os trechos que ruíram
nq = fbm(o.x / 24, o.y * 0, 511, 3)
inteiro = nq < 0.56
tampo = (o.Y > -100) & (o.Y < -95) & inteiro; pe = (o.Y > -80) & (o.Y < -72)
cb = (o.X + 470) % 9 - 4.5; rb = 1.5 + 1.5 * np.sin(np.clip((o.Y + 95) / 15, 0, 1) * np.pi)
bal = (np.abs(cb) < rb) & (o.Y >= -95) & (o.Y <= -80) & (nq < 0.60 + (o.Y + 95) / 200)
pinta(o.im, bal, dith(0.46 + cb / 3 * 0.24 + o.gr, PEDRA))
for mm in (tampo, pe):
    pinta(o.im, mm, dith(0.56 + o.gr - (o.Y - o.Y[mm].min()) / 40, PEDRA)); pinta(o.im, borda(mm, 0, -1), PEDRA[9]); pinta(o.im, borda(mm, 0, 1), PEDRA[1])
for k, cx in enumerate(range(-430, 470, 96)):                                     # pilaretes com uma concha de ouro em cima
    if fbm(np.array([[(cx + 470) / 24]]), np.zeros((1, 1)), 511, 3)[0, 0] > 0.62: continue
    mm = (np.abs(o.X - cx) < 7) & (o.Y > -104) & (o.Y < -72); pinta(o.im, mm, dith(0.52 + (o.X - cx) / 7 * 0.2 + o.gr, PEDRA))
    pinta(o.im, borda(mm, 0, -1), PEDRA[9]); pinta(o.im, borda(mm, -1, 0), PEDRA[1])
# colunas gigantes que sobem até sair da tela
cols = np.zeros(o.X.shape, bool)
for (cx, topo, r, q) in [(-214, -340, 17, False), (-392, -340, 17, False), (-318, -178, 16, True), (354, -340, 17, False), (432, -196, 16, True)]:
    cols |= coluna(o, cx, -72, topo, r, q, 521 + cx % 50)
anel = cols & ((np.abs(((o.Y + 72) % 46) - 1) < 0.8)); pinta(o.im, anel, PEDRA[2]); pinta(o.im, np.roll(anel, 1, 0) & cols, PEDRA[8])
for sd in (531, 533):                                                            # cracas
    for i in range(46):
        r_ = np.random.RandomState(sd * 100 + i); bx, by = r_.uniform(-470, 470), r_.uniform(-190, -80); q_ = np.hypot(o.X - bx, o.Y - by)
        pinta(o.im, (q_ < 2.1) & cols, PEDRA[7]); pinta(o.im, (q_ < 2.1) & cols & (o.Y > by), PEDRA[4]); pinta(o.im, (q_ < 0.8) & cols, PEDRA[1])
o.algas(0.5)
nl = fbm(o.x / 6, o.y / 22, 541, 3); limo = cols & (nl > 0.63)                       # limo escorrido, seguindo as caneluras
pinta(o.im, limo, dith(o.im[..., 1] / 255 * 0.85 + (nl - 0.63) * 1.2 - 0.05, ALGA)); pinta(o.im, borda(limo, 0, 1) & cols, ALGA[0])
faixa_o = cols & (np.abs(o.Y + 150) < 5) & (np.abs(o.X + 318) > 30)              # cinta de ouro nas colunas inteiras
pinta(o.im, faixa_o, dith(0.45 + np.sin(o.X * 0.9) * 0.1 + o.gr, OURO)); pinta(o.im, faixa_o & (np.abs(np.abs(o.Y + 150) - 4) < 0.6), OURO[5])


# ---- a estátua: cabeça colossal de um rei do mar, traçada em 3D (campo de distâncias) e pintada na paleta
def estatua(W, H, escala):
    xg, yg = malha(W, H); u = (xg - W / 2) / escala; v_ = (yg - H * 0.52) / escala
    ro, gi = np.radians(-11), np.radians(30)                                      # tombada para trás e virada para a arena
    def loc(px, py, pz):
        a = px * np.cos(ro) + py * np.sin(ro); b = -px * np.sin(ro) + py * np.cos(ro)
        return a * np.cos(gi) - pz * np.sin(gi), b, a * np.sin(gi) + pz * np.cos(gi)
    def eli(p, c, r):
        q = np.sqrt(sum(((p[i] - c[i]) / r[i]) ** 2 for i in range(3))); return (q - 1) * min(r)
    def cap(p, a, b, ra, rb):
        d = [b[i] - a[i] for i in range(3)]; t = np.clip(sum((p[i] - a[i]) * d[i] for i in range(3)) / sum(k * k for k in d), 0, 1)
        return np.sqrt(sum((p[i] - a[i] - d[i] * t) ** 2 for i in range(3))) - (ra + (rb - ra) * t)
    def sm(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
    def campo(px, py, pz):
        """rosto olhando para -z; y para baixo. Devolve a distância e o material (0 pedra, 1 ouro, 2 barba/cabelo)"""
        p = loc(px, py, pz); s_ = (np.abs(p[0]), p[1], p[2])                      # s_: espelhado, para olhos e bochechas
        d = eli(p, (0, -0.12, 0.05), (0.62, 0.80, 0.72)); d = sm(d, eli(p, (0, 0.34, -0.10), (0.46, 0.46, 0.50)), 0.18)
        d = sm(d, eli(s_, (0.30, 0.14, -0.42), (0.20, 0.17, 0.18)), 0.12)          # maçãs do rosto
        d = -sm(-d, eli(s_, (0.25, -0.11, -0.70), (0.19, 0.115, 0.17)), 0.07)      # órbitas
        d = sm(d, cap(s_, (0.07, -0.25, -0.68), (0.45, -0.23, -0.50), 0.075, 0.05), 0.05)   # sobrancelha
        d = sm(d, eli(s_, (0.25, -0.10, -0.50), (0.125, 0.085, 0.13)), 0.015)      # olhos cegos
        d = sm(d, cap(p, (0, -0.24, -0.70), (0, 0.13, -0.88), 0.065, 0.105), 0.06) # nariz
        d = sm(d, eli(s_, (0.10, 0.15, -0.76), (0.07, 0.055, 0.08)), 0.04)
        d = sm(d, eli(p, (0, 0.44, -0.60), (0.19, 0.055, 0.11)), 0.03)             # lábio de baixo
        lx = p[0] + np.sin(p[1] * 11) * 0.05; sul = np.sin(lx * 26) * 0.022
        bar = eli(p, (0, 0.86, -0.32), (0.50, 0.66, 0.42)) + sul                   # barba em mechas
        bar = np.minimum(bar, cap(s_, (0.03, 0.27, -0.76), (0.40, 0.48, -0.46), 0.085, 0.05) + sul * 0.6)   # bigode
        cab = eli(p, (0, -0.05, 0.22), (0.76, 0.92, 0.70)) + np.sin((p[1] + np.sin(p[2] * 7) * 0.06) * 24) * 0.022
        cab = np.maximum(cab, -(p[2] + 0.20 - np.clip(-p[1] - 0.45, 0, 1) * 0.5))   # cabelo só atrás do rosto
        ra = np.hypot(p[0] / 0.72, (p[2] - 0.05) / 0.78); th = np.arctan2(p[0] / 0.72, -(p[2] - 0.05) / 0.78)
        dente = np.abs(((th / (2 * np.pi) * 9 + 0.32) % 1) - 0.5) * 2               # 0 no meio de cada ponta
        alto = -0.66 - np.clip(1 - dente * 1.25, 0, 1) * 0.42
        cor = np.maximum(np.maximum(np.abs(ra - 1.0) * 0.72 - 0.05, p[1] + 0.46), (alto - p[1]) * 0.42)
        cor = np.minimum(cor, np.maximum(np.abs(ra - 1.03) * 0.72 - 0.075, np.abs(p[1] + 0.50) - 0.055))
        t = np.minimum(np.minimum(d, np.minimum(bar, cab)), cor)
        return t, np.where(t == cor, 1, np.where((t == bar) | (t == cab), 2, 0))
    z = np.full(u.shape, -2.4); vivo = np.ones(u.shape, bool)
    for _ in range(110):
        d, _m = campo(u[vivo], v_[vivo], z[vivo]); z[vivo] += d * 0.62
        k = np.zeros(u.shape, bool); k[vivo] = (np.abs(d) > 0.003) & (z[vivo] < 2.4); vivo = k
        if not vivo.any(): break
    dentro = z < 2.0; pu, pv, pz = u[dentro], v_[dentro], z[dentro]; e = 0.012
    _d, mat = campo(pu, pv, pz)
    n = np.stack([campo(pu + e, pv, pz)[0] - campo(pu - e, pv, pz)[0], campo(pu, pv + e, pz)[0] - campo(pu, pv - e, pz)[0],
                  campo(pu, pv, pz + e)[0] - campo(pu, pv, pz - e)[0]]); n /= np.sqrt((n ** 2).sum(0)) + 1e-9
    L = np.array([0.16, -0.78, -0.60]); L /= np.linalg.norm(L); luz = np.clip((n * L[:, None]).sum(0), 0, 1)
    sombra = np.ones(pu.shape); t = 0.05                                          # sombra projetada (nariz, sobrancelha, coroa)
    for _ in range(16):
        d = campo(pu + n[0] * 0.02 + L[0] * t, pv + n[1] * 0.02 + L[1] * t, pz + n[2] * 0.02 + L[2] * t)[0]
        sombra = np.minimum(sombra, np.clip(d * 9 / t + 0.1, 0, 1)); t += 0.055
    oc = np.clip(sum(campo(pu + n[0] * k, pv + n[1] * k, pz + n[2] * k)[0] / k for k in (0.06, 0.14, 0.26)) / 3, 0, 1)
    vv = 0.12 + luz * (0.30 + 0.70 * sombra) * 0.62 + oc * 0.20 + np.clip(n[0], 0, 1) * 0.06
    S = np.zeros(u.shape); M = np.zeros(u.shape, int); NY = np.zeros(u.shape); S[dentro] = vv; M[dentro] = mat; NY[dentro] = n[1]
    return dentro, S, M, NY


W_, H_ = 130, 170
dentro, S, M, NY = estatua(W_, H_, 50.0)
ex, ey = 214, -128                                                               # centro da estátua no mundo
xa, ya = int(ex - W_ / 2 - o.X0), int(ey - H_ * 0.52 - o.Y0); fim = min(H_, o.H - ya)
sub = o.im[ya:ya + fim, xa:xa + W_]; xs, ys = malha(W_, fim); dentro, S, M, NY = dentro[:fim], S[:fim], M[:fim], NY[:fim]
dentro &= (ys + ya + o.Y0) < -73
gr = (fbm(xs / 2.5, ys / 2.5, 551, 2) - 0.5) * 0.10 + (fbm(xs / 18, ys / 18, 553, 3) - 0.5) * 0.12
pinta(sub, dentro, dith(S + gr, PEDRA)); pinta(sub, dentro & (M == 1), dith(S * 1.05 + gr, OURO))
rach = dentro & (M == 0) & linha(fbm(xs / 26, ys / 22, 557, 4) - 0.5, 0.7) & (fbm(xs / 20, ys / 20, 559, 2) > 0.50)
rach &= np.hypot((xs - 58) / 26, (ys - 84) / 17) > 1                             # nada de rachadura por cima do olho
pinta(sub, rach, PEDRA[1])
limo = dentro & (fbm(xs / 8, ys / 6, 561, 3) - NY * 0.16 > 0.70); pinta(sub, limo, dith(S * 0.85 + gr, ALGA))
fora = ~dentro & (np.roll(dentro, 1, 0) | np.roll(dentro, -1, 0) | np.roll(dentro, 1, 1) | np.roll(dentro, -1, 1)); fora[0] = fora[-1] = False
pinta(sub, fora, PEDRA[0])
# ---- areia amontoada, pedregulhos e o jardim de corais
for (cx, by, rx, ry, sd) in [(-262, -74, 26, 15, 601), (-170, -72, 20, 11, 603), (166, -72, 20, 10, 605), (292, -73, 26, 16, 607), (-440, -72, 34, 22, 609), (400, -72, 26, 14, 611)]: pedregulho(o, cx, by, rx, ry, sd)
for (cx, by, r, ramp, sd, vi) in [(-244, -80, 34, ROSA, 621, -0.25), (284, -84, 36, ROXO, 623, 0.2), (-366, -76, 32, LARANJA, 625, 0.1), (396, -80, 34, ROSA, 627, -0.1)]: coral_leque(o, cx, by, r, ramp, sd, vi)
for (cx, by, al, ramp, sd) in [(-186, -76, 30, LARANJA, 631), (-286, -76, 36, ROXO, 633), (154, -74, 24, ROSA, 635), (312, -76, 32, AMARELO, 637), (-428, -86, 34, ROSA, 639), (440, -74, 30, LARANJA, 641), (238, -190, 0, ROSA, 643)]:
    if al: coral_galho(o, cx, by, al, ramp, sd)
for (cx, by, r, ramp, sd) in [(-160, -73, 10, AMARELO, 651), (-226, -73, 12, ROSA, 653), (182, -73, 9, LARANJA, 655), (268, -73, 12, COBRE, 657), (-338, -73, 13, AMARELO, 659), (336, -73, 11, ROXO, 661)]: coral_cerebro(o, cx, by, r, ramp, sd)
for (cx, by, al, r, ramp) in [(-202, -73, 22, 3.4, ROXO), (-196, -73, 15, 3.0, ROXO), (-209, -73, 13, 2.8, ROXO), (300, -73, 24, 3.6, AMARELO), (307, -73, 16, 3.0, AMARELO), (170, -73, 13, 2.6, ROXO), (-300, -73, 20, 3.4, LARANJA), (-307, -73, 13, 3, LARANJA)]: esponja(o, cx, by, al, r, ramp)
Xs = o.X[0]; mon = -76 - 7 * np.exp(-((Xs - 226) / 60) ** 2) - 6 * np.exp(-((Xs + 230) / 60) ** 2) - 4 * np.abs(Xs / 470) - (fbm(Xs / 20, Xs * 0, 671, 3) - 0.5) * 5
ar = (o.Y > mon[None, :]) & (o.Y < -72); pinta(o.im, ar, dith(0.66 - (o.Y - mon[None, :]) / 26 + (fbm(o.x / 9, o.y / 2, 673, 2) - 0.5) * 0.35, AREIA)); pinta(o.im, borda(ar, 0, -1), AREIA[7])
P.camada("frente", o.im, o.X0, o.Y0, 0.5, 1.0, -60)

# ---- algas compridas que balançam
Q = []; w, h = 44, 92; xk, yk = malha(w, h); rs = np.random.RandomState(701)
fitas = [(rs.uniform(12, 32), rs.uniform(46, 88), rs.uniform(0, 1.6), rs.uniform(1.5, 2.6), rs.randint(0, 3)) for _ in range(6)]
for q in range(12):
    im = vazio(w, h); fa = q / 12 * 2 * np.pi
    for (cx, al, fz, lg, tom) in fitas:
        t = np.clip((h - yk) / al, 0, 1); ex_ = cx + np.sin(fa + fz - t * 3.4) * 6.5 * t ** 1.3
        m = (np.abs(xk - ex_) < lg * (1 - t ** 3) * (0.8 + 0.35 * np.sin(yk * 0.9 + fz * 5))) & (h - yk < al)
        pinta(im, m, dith(0.30 + tom * 0.09 + (xk - ex_) * 0.09 + t * 0.30, ALGA)); pinta(im, borda(m, -1, 0), ALGA[0])
    Q.append(im)
P.anim("kelp", Q, 7, [(-272, -166, 0), (-182, -164, 5), (134, -164, 3), (316, -166, 8), (-352, -166, 2), (378, -165, 6)], 0.5, 1.0, -59)
Q2 = [q[24:] for q in Q]                                                         # as mesmas, mais baixas e na névoa, junto das ruínas
Q2 = [q.copy() for q in Q2]
for q in Q2: nevoa(q, 0.34, AGUA_MEIO)
P.anim("kelp_longe", Q2, 6, [(-140, -160, 4), (-94, -158, 9), (92, -159, 1), (210, -160, 7), (-300, -162, 6), (340, -162, 2)], 0.30, 0.66, -79)

# ---- lumes: flores vivas com um cristal dentro; as pétalas abrem e fecham e as caudas descem em hélice
def lume(w, h, r, ramp, n=12):
    Q = []; xj, yj = malha(w, h); cx = w / 2
    for q in range(n):
        fa = q / n * 2 * np.pi; ab = 0.5 + 0.5 * np.cos(fa); cy = r * 1.55 + 3 + 2 * np.sin(fa - 0.9); im = vazio(w, h)
        t = np.clip((yj - cy) / (h - cy - 2), 0, 1); fios = []
        for i in range(3):                                                       # três fios trançados: os de trás escuros, os da frente claros
            an = t * 7.5 - fa + i * 2.094; m = (np.abs(xj - cx - np.sin(an) * r * 0.62 * (1 - t * 0.75) * np.clip(t * 5, 0, 1)) < 0.95) & (yj > cy) & (t < 0.98 - i * 0.12)
            fios.append((m, np.cos(an)))
        for frente_ in (False, True):
            for (m, pf) in fios: pinta(im, m & ((pf > 0) == frente_), ramp[4] if frente_ else ramp[1])
        for (an0, tras) in [(0.0, True), (-0.62, True), (0.62, True), (-1.25, False), (1.25, False)]:     # pétalas em ponta
            an = an0 * (0.62 + 0.55 * ab); ux, uy = np.sin(an), -np.cos(an); a_ = (xj - cx) * ux + (yj - cy) * uy; b_ = (xj - cx) * -uy + (yj - cy) * ux
            L = r * 1.5; larg_ = r * 0.40 * np.sin(np.clip(a_ / L, 0, 1) ** 0.75 * np.pi); m = (a_ > 0) & (a_ < L) & (np.abs(b_) < larg_)
            pinta(im, m, dith((0.20 if tras else 0.36) + a_ / L * 0.42 + b_ / (r * 0.5) * 0.12, ramp)); pinta(im, m & (np.abs(b_) < 0.6), ramp[4]); pinta(im, borda(m, 0, 1), ramp[0])
        g = r * (0.34 + 0.06 * ab); m = np.abs(xj - cx) / g + np.abs(yj - cy + r * 0.35) / (g * 1.9) < 1     # o cristal
        pinta(im, m, dith(0.62 + (xj - cx) / g * 0.2 + ab * 0.2, CRISTAL)); pinta(im, m & (np.abs(xj - cx) < 0.7), CRISTAL[4])
        Q.append(im)
    return Q
P.anim("lume_g", lume(38, 62, 12, ROSA), 7, [(-128, -210, 0), (330, -224, 5)], 0.42, 0.85, -70)
P.anim("lume_p", lume(24, 40, 7.5, ROXO), 8, [(112, -186, 3), (-70, -172, 7), (-330, -200, 1), (250, -238, 5)], 0.34, 0.75, -76)
w = h = 70; xh, yh = malha(w, h); im = vazio(w, h); niv = np.floor(np.clip(1 - np.hypot(xh - 35, yh - 35) / 34, 0, 1) ** 1.6 * 5 + (bayer(h, w) - 0.5) * 0.9 + 0.5)
im[..., :3] = niv[..., None] * np.array([19, 8, 14]); im[..., 3] = np.where(niv > 0, 255, 0)
P.pulso("halo_lume", im, [(-128 + 19 - 35, -210 + 18 - 35), (330 + 19 - 35, -224 + 18 - 35)], 0.42, 0.85, -71, 0.5, 1.0, 12 / 7)

# ---- colunas de bolhas saindo das frestas
rs = np.random.RandomState(731); w, h, n = 18, 150, 15; Q = []
bol = [(rs.uniform(5, 13), rs.randint(0, 10) , rs.choice([0.8, 1.2, 1.9, 2.6], p=[0.35, 0.3, 0.22, 0.13]), rs.uniform(0, 6)) for _ in range(20)]
xb, yb = malha(w, h)
for q in range(n):
    im = vazio(w, h)
    for i, (bx, _k, r_, fz) in enumerate(bol):
        yy = h - ((i / len(bol) + q / n) % 1) * h                                  # cada bolha faz a subida inteira em uma volta: loop exato
        cx = np.floor(bx + np.sin(yy / 11 + fz) * 2.2) + (0.5 if r_ < 2.2 else 1.0); yy = np.floor(yy) + (0.5 if r_ < 2.2 else 1.0); d = np.hypot(xb - cx, yb - yy)
        if r_ < 1: pinta(im, d < 0.75, MAR[11])
        else:
            pinta(im, (d < r_ + 0.35) & (d > r_ - 0.65), MAR[10]); pinta(im, np.hypot(xb - cx + r_ * 0.4, yb - yy + r_ * 0.4) < 0.75, MAR[13])
    Q.append(im)
P.anim("bolhas", Q, 9, [(-158, -226, 0), (176, -224, 6), (-400, -224, 10), (384, -226, 3)], 0.5, 1.0, -58)

# ---- mariposas-do-mar perto da mureta: quatro asas, um olho só, antena acesa e a cauda enrolada
def mariposa(asa, corpo_, dir_):
    Q = []; w, h = 26, 22; xp, yp = malha(w, h)
    for q in range(6):
        im = vazio(w, h); fa = q / 6 * 2 * np.pi; b1, b2 = np.cos(fa), np.cos(fa - 1.0)
        for (bx, comp, bt, tras) in [(12.5, 7.0, b2, True), (15.5, 9.0, b1, True), (12.0, 6.5, b2, False), (15.5, 8.5, b1, False)]:
            s_ = -1 if tras else 1; al = (0.66 + 0.34 * bt) * comp * s_                # as de trás sobem quando as da frente descem
            m = poligono(xp, yp, [(bx + 2, 11), (bx - 2.5, 11 + al), (bx - 6.5, 11 + al * 0.72), (bx - 2, 11)])
            pinta(im, m, dith(0.30 + np.abs(yp - 11) / 9 * 0.62 + (0 if tras else 0.12), asa)); pinta(im, borda(m, 1, 0) & (not tras), asa[5])
        for k in range(26):                                                       # cauda em espiral
            t = k / 25; an = t * 6.2; rr = 3.0 * (1 - t * 0.75); cx = 6.5 - np.sin(an) * rr if t > 0.25 else 11 - t * 18; cy = 11 + np.sin(fa) * 0.6 + (3.0 - np.cos(an) * rr if t > 0.25 else t * 5)
            pinta(im, np.hypot(xp - cx, yp - cy) < 1.25 - t * 0.6, corpo_[2 + int(t * 2)])
        c_ = np.hypot((xp - 15) / 5.0, (yp - 11) / 2.3) < 1; pinta(im, c_, dith(0.62 - (yp - 11) / 4, corpo_)); pinta(im, borda(c_, 0, 1), corpo_[0])
        pinta(im, np.hypot(xp - 17.7, yp - 10.6) < 1.5, MAR[13]); pinta(im, np.hypot(xp - 18.1, yp - 10.6) < 0.7, MAR[0])
        d, _l = segmento(xp, yp, (18, 9), (22, 6 + np.sin(fa)), 0.6, 0.5); pinta(im, d < 1, corpo_[3]); pinta(im, np.hypot(xp - 22.5, yp - 5.5 - np.sin(fa)) < 1.1, CRISTAL[3 + (q % 3 == 0)])
        Q.append(im if dir_ > 0 else im[:, ::-1].copy())
    return Q
P.anim("mariposa_a", mariposa(LARANJA, ROXO, 1), 9, [(-200, -140, 0), (-232, -126, 2), (60, -148, 4)], 0.5, 1.0, -57, [15.0, -912, 362])
P.anim("mariposa_b", mariposa(AMARELO, ROSA, -1), 10, [(200, -128, 0), (232, -138, 3)], 0.5, 1.0, -57, [-19.0, -714, 362])


# ================================================================ 6. chão: mármore do terraço, areia e o anel de mosaico
c, r = malha(1520, 116); yy = -76 + r; f = (yy + 152) / 152
X, Z = (c - 760) / f, (1 / f - 1) * 700; rs = np.random.RandomState(9)
n1 = fbm(X / 90, Z / 90, 901); n2 = fbm(X / 14, Z / 20, 903, 3); n3 = fbm(X / 60, Z / 60, 905, 3)
R = np.hypot(X, Z - 250); A = np.arctan2(Z - 250, X)
TX, TZ = 74.0, 92.0; fila = np.floor(Z / TZ); xl = X + (fila % 2) * TX / 2; col = np.floor(xl / TX)      # lajes retangulares desencontradas
tom = rs.rand(97, 97)[(fila.astype(int)) % 97, (col.astype(int)) % 97]
bx, bz = np.abs(xl / TX - col - 0.5) * TX, np.abs(Z / TZ - fila - 0.5) * TZ
junta = (TX / 2 - bx < 0.9) | (TZ / 2 - bz < 1.8)
MARM = hexs("14283a 1e3a4a 2c4e5a 3e646c 547a7e 6e9290 8caaa2 acc2b4 cedaC8 ecf0de".lower())
veio = 1 - np.abs(2 * fbm(X / 30 + n2, Z / 46, 921, 4) - 1)                         # veios do mármore
v = 0.56 + (tom - 0.5) * 0.20 + (n1 - 0.5) * 0.20 + (n2 - 0.5) * 0.10 - np.clip(veio - 0.90, 0, 1) * 1.8 - np.clip(Z, 0, 700) / 2300
cau = caustica(X / 1.35, Z / 1.9, 931); v += np.clip(cau - 0.35, 0, 1) * 0.20       # a luz da água desenhada no chão
base = dith(v, MARM, 0.55); base[junta] = MARM[1]
base[np.roll(junta, 1, 0) & ~junta & (n2 > 0.46)] = MARM[6]
rach = linha(fbm(X / 110, Z / 130, 941, 4) - 0.5, 0.6) & (n3 > 0.56); base[rach] = MARM[1]
def mosaico(m, ramp, cl=0.55): base[m] = dith(cl + (n2 - 0.5) * 0.3 + (rs.rand(*X.shape) - 0.5) * 0.16 + np.clip(cau - 0.35, 0, 1) * 0.2, ramp, 0.5)[m]
an = np.abs(R - 172) < 26; mosaico(an, hexs("0a2844 0e3a5c 145078 1e6a92 3086a6"))
mosaico((np.abs(R - 200) < 4) | (np.abs(R - 144) < 4), OURO[1:5])
crista = R - 172 - 9 * np.sin(A * 18); mosaico(an & (np.abs(crista) < 4) & (np.abs(R - 172) < 20), hexs("4a8c9a 78b4b4 b0d8cc e0f2e2"))   # onda correndo no anel
# tridente no centro do anel
Zt = 250 - Z; ha = (np.abs(X) < 4.5) & (np.abs(Zt) < 104)
den = ((np.abs(np.abs(X) - 40 + np.clip(-Zt - 60, 0, 99) * 0.0) < 4.5) & (Zt < -34) & (Zt > -92)) | ((np.abs(Zt + 34) < 6) & (np.abs(X) < 44))
pts = np.zeros(X.shape, bool)
for cx_, zp in ((-40, -92), (40, -92), (0, -104)): pts |= (np.abs(X - cx_) < (Zt - zp + 26) * 0.42) & (Zt > zp - 26) & (Zt < zp)
trid = (ha | den | pts) & (R < 140); mosaico(trid, OURO[1:6], 0.6)
base[(borda(trid, 1, 0) | borda(trid, -1, 0) | borda(trid, 0, 1))] = OURO[0]
# areia por cima: tufos nas bordas e nas juntas
ar = (fbm(X / 80, Z / 60, 951, 4) + np.clip(np.abs(X) - 260, 0, 500) / 2600 + np.clip(Z - 480, 0, 400) / 1500 > 0.66) & ~((R < 204) & (R > 140) & (n3 < 0.62))
va = 0.52 + np.sin(Z / 9 + fbm(X / 40, Z / 40, 953, 2) * 14) * 0.10 + (n2 - 0.5) * 0.25 + np.clip(cau - 0.35, 0, 1) * 0.22 - np.clip(Z, 0, 700) / 2600
base[ar] = dith(va, AREIA[1:], 0.55)[ar]; base[borda(ar, 0, 1)] = AREIA[1]
for i in range(90):                                                               # cascalho e lascas do cristal
    fx_, fz_ = rs.uniform(-1500, 1500), rs.uniform(-30, 700); d = np.hypot(X - fx_, (Z - fz_) * 0.6); k = rs.randint(0, 5)
    if k == 0 and abs(fx_) > 200:
        m = np.abs(X - fx_) + np.abs(Z - fz_) * 0.35 < 4.5; base[m] = CRISTAL[2]; base[m & (X > fx_)] = CRISTAL[3]
    else: base[d < rs.uniform(1.5, 3.6)] = [AREIA[6], AREIA[7], MARM[8], ROSA[4], MARM[3]][k]
# o que acende no anel (4 níveis): os filetes de dentro e de fora da onda e as runas entre as cristas
k_ = A * 18 / (2 * np.pi); set_ = (k_ - np.round(k_)) * (2 * np.pi / 18) * R
sulco = ~ar & (linha(R - 193, 0.6) | linha(R - 151, 0.6) | (an & (np.abs(set_) < 2.2) & (np.abs(R - 172) < 15) & (np.abs(crista) > 5)))
qs = []
for cor in hexs("1c5a78 38b0c8 8af0ec f0fff8"):
    b = base.copy(); b[sulco] = cor; qs.append(np.dstack([b, np.full(b.shape[:2], 255, np.uint8)]))
P.chao(qs)
# rede de luz dançando no chão: duas camadas somadas que respiram fora de compasso
for (nome, sd, per, a0, a1) in [("caustica_a", 961, 3.1, 0.15, 0.85), ("caustica_b", 967, 4.3, 0.85, 0.1)]:
    W, H = 1100, 100; x, y = malha(W, H); f_ = (y - 76 + 152) / 152; k = caustica((x - 550) / f_ / 1.5, (1 / f_ - 1) * 700 / 2.3, sd)
    niv = np.floor(np.clip(k - 0.30, 0, 1) * 5 + (bayer(H, W) - 0.5) * 0.8 + 0.5); im = vazio(W, H)
    im[..., :3] = (niv[..., None] * np.array([9, 19, 17])).clip(0, 255); im[..., 3] = np.where(niv > 0, 255, 0)
    P.pulso(nome, im, [(-550, -76)], 0.9, 1.0, -39, a0, a1, per)

# ---- plâncton que brilha (vagalume) e a cintilação do ouro e do cristal (brilho)
pol = []
for c1 in (MAR[13], MAR[11], MAR[9], MAR[7]):
    q = vazio(3, 3); q[1, 1] = [*c1, 255]
    if c1 is pol or len(pol) == 0: q[0, 1] = q[1, 0] = q[1, 2] = q[2, 1] = [*MAR[9], 255]
    pol.append(q)
P.tex("vagalume.png", np.concatenate(pol, 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)): br[yy_, q * 7 + xx_] = [*(MAR[13] if abs(d) < raio_ else MAR[10]), 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-300, -200, 600, 110], "qtd": 12, "f": 0.5, "fy": 1.0, "z": -55}, {"area": [-200, -190, 400, 90], "qtd": 8, "f": 0.3, "fy": 0.7, "z": -75}]
P.l["brilhos"] = [[212, -168], [246, -164], [-214, -150], [354, -150], [190, -156]]
P.fim()

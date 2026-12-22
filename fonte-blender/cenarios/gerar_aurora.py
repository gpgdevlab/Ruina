"""(20/12) Palco "A SAVANA DA AURORA ROXA" da Ruína Arcana: um plano místico de fantasia, uma planície de savana
numa noite sem lua sob uma aurora roxa, magenta e rosa que ondula em cortinas. Acácias em silhueta, morros baixos,
capim alto azulado, e panteras negras (o felino) que rondam o capim ao fundo e descansam no galho da acácia, com
olhos âmbar que piscam. No chão de terra batida, um anel de pedras com glifos de garra inventados que acendem
em violeta nos golpes. Tudo desenhado em código (original), no formato dos outros palcos
(ver scripts/cenario_pixel.gd e gerar_cidadela.py).
uso: python gerar_aurora.py <pasta assets/cenarios>"""
import sys, os, json
import numpy as np
from PIL import Image

DEST = sys.argv[1]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def hexs(s): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)
def bayer(h, w): return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def dith(v, ramp, forca=0.8):
    h, w = v.shape; b = bayer(h, w); n = len(ramp) - 1
    i = np.clip(np.floor(np.clip(v, 0, 1) * n + 0.5 + (b - 0.5) * forca), 0, n).astype(int)
    return ramp[i]


def xadrez(h, w):   # 2x2 em xadrez: 0.25 / 0.75
    return ((np.arange(h)[:, None] + np.arange(w)[None, :]) % 2) * 0.5 + 0.25


def dith2(v, ramp, banda=0.32):
    """faixas limpas de cor: cada tom ocupa a sua faixa inteira e o xadrez só aparece numa banda estreita
    no meio da passagem entre dois tons (pixel art de fliperama, não ruído)"""
    h, w = v.shape; n = len(ramp) - 1
    t = np.clip(v, 0, 1) * n; lo = np.floor(t); fr = t - lo
    i = lo + (fr > 0.5 + (xadrez(h, w) - 0.5) * 2 * banda)
    return ramp[np.clip(i, 0, n).astype(int)]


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


class Palco:
    def __init__(s, id_, nome, ordem, fundo, luz):
        s.d = f"{DEST}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        json.dump({"nome": nome, "ordem": ordem}, open(s.d + "info.json", "w", encoding="utf-8"), ensure_ascii=False)
        s.l = {"cam0": [0, -101], "fundo_rgb": fundo, "luz": luz, "camadas": [], "animados": [], "ruinas_f": 0.5,
               "brilhos": [], "vagalumes": [], "pulsos": []}

    def tex(s, nome, im): Image.fromarray(im).save(s.d + nome, optimize=True)

    def camada(s, nome, im, x, y, f, fy, z, vel=None, ext=0):
        if ext:   # continua a camada pra baixo (nos pulos as camadas se separam: nenhuma borda pode aparecer)
            fim = im[-8:][im[-8:, :, 3] > 0][:, :3]
            cores, cont = np.unique(fim, axis=0, return_counts=True)
            ramp = cores[np.argsort(-cont)[:4]]; ramp = ramp[np.argsort(ramp.sum(1))]
            w = im.shape[1]; xx, yy = malha(w, ext)
            nz = fbm(xx / 40, yy / 14, 991, 4, w // 40) * 0.8 + fbm(xx / 9, yy / 5, 993, 2, w // 9) * 0.4
            add = np.dstack([dith2(nz - 0.1, ramp, 0.2), np.full((ext, w), 255, np.uint8)])
            im = np.concatenate([im, add], 0)
        s.tex(nome + ".png", im)
        c = dict(nome=nome, tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z)
        if vel is not None: c["vel"] = vel
        s.l["camadas"].append(c)

    def anim(s, nome, quadros, fps, lugares, f, fy, z):
        """lugares: lista de (x, y, fase) — o mesmo PNG em vários pontos"""
        s.tex(nome + ".png", np.concatenate(quadros, 1))
        for (x, y, fase) in lugares:
            s.l["animados"].append(dict(tex=nome + ".png", quadros=len(quadros), fps=fps, pos=[x, y], f=f, fy=fy, z=z, fase=fase))

    def pulso(s, nome, im, lugares, f, fy, z, a0, a1, periodo):
        s.tex(nome + ".png", im)
        for (x, y) in lugares:
            s.l["pulsos"].append(dict(tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z, a0=a0, a1=a1, periodo=periodo))

    def chao(s, quadros):
        s.tex("chao.png", np.concatenate(quadros, 0))
        s.l["chao"] = dict(tex="chao.png", x0=-760, y0=-76, h=116, quadros=4, E=152.0, D=700.0, z=-40)

    def fim(s): json.dump(s.l, open(s.d + "layout.json", "w"), indent=1); print("OK", s.d)


def plano():
    c, r = malha(1520, 116); y = -76 + r; f = (y + 152) / 152
    return (c - 760) / f, (1 / f - 1) * 700, f, y



from PIL import ImageDraw


def anda(P, vx, x0, x1, ultimos=1):
    """os últimos animados acrescentados atravessam a camada (chave "anda" do layout)"""
    for a in P.l["animados"][-ultimos:]:
        a["anda"] = [vx, x0, x1]


# ---------------------------------------------------------------- paletas (todas originais)
CEU = hexs("06051a 0a0822 0e0b2c 120e36 171140 1d144b 241857 2c1c63 35206f 3f257b 4a2a86 563090 64369a 733ca2 8443a8 9a4cac")
AUR = hexs("2e1a6a 3c1f80 4c2496 5e2aa8 7232b6 883cc0 9e48c8 b454cc c862ce d874d0 e68ad4 f2a4dc fbc4e8 fee6f6")
AZUL_AUR = hexs("241e6e 2e2a8a 3a38a4 4a4cbc")
NUVEM = hexs("0a0a1e 0f0f28 141432 1a1a3e 22204a 2b2758 362e66 44357a")
BORDA_N = hexs("5a3a8e 7e449e a04ea8 c060b0 dc7cbc f0a0cc")
NOITE = hexs("04060c 060a14 09101c 0c1524 101b2c 142234 192a3e 1f3348 263c52 2e465c 385166")
CAPIM = hexs("050a10 08101a 0b1622 0e1c2a 122332 162a3a 1b3244 213a4c 284456 304e5e 3a5a68 486872")
TERRA = hexs("08070e 0d0b14 12101b 181522 1e1a2a 252032 2d2639 362d42 40354b 4b3e55 58485f 66546a")
MORRO = hexs("12122e 181838 1e1e44 252450 2c2a5c 343168 3e3a74 4a4482")
CAPIM_L = hexs("0c1226 111a30 16203a 1b2744 212e4e 283758 304062 3a4a6c 46567a")
PEDRA = hexs("0a0a14 10101c 171726 1e1e30 26263a 2f2f46 393852 444360 53506e 645e7e")
PELO = hexs("040408 08080e 0c0c16 12121e 1a1a2a")
RIM = hexs("2a2858 3e3a80 5c54ac 7e74d4 a89cf0")
OLHO = hexs("5c3c08 a87814 e8b830 ffe478 fff8d0")
VIOLETA = hexs("1c1030 3c1c70 6a34b8 a46ef0 dcc4ff")
LUZ = [200, 192, 255]
SS = 4


# ---------------------------------------------------------------- pantera negra (o felino), desenhada em vetor e rasterizada
class Tela:
    """desenho vetorial em supersample (SS) num quadro w x h; y para cima a partir de gy (chão)"""
    def __init__(s, w, h, ox, gy, esc=1.0):
        s.w, s.h, s.ox, s.gy, s.e = w, h, ox, gy, esc
        s.camadas = {}

    def _d(s, nome):
        if nome not in s.camadas:
            s.camadas[nome] = Image.new("L", (s.w * SS, s.h * SS), 0)
        return ImageDraw.Draw(s.camadas[nome])

    def P(s, x, y): return ((s.ox + x * s.e) * SS, (s.gy - y * s.e) * SS)

    def elip(s, nome, cx, cy, rx, ry):
        (X, Y) = s.P(cx, cy); s._d(nome).ellipse([X - rx * s.e * SS, Y - ry * s.e * SS, X + rx * s.e * SS, Y + ry * s.e * SS], fill=255)

    def poli(s, nome, pts):
        s._d(nome).polygon([s.P(x, y) for (x, y) in pts], fill=255)

    def caps(s, nome, a, b, r1, r2):
        (ax, ay), (bx, by) = a, b
        dx, dy = bx - ax, by - ay; L = max(np.hypot(dx, dy), 1e-6); nx, ny = -dy / L, dx / L
        s.poli(nome, [(ax + nx * r1, ay + ny * r1), (bx + nx * r2, by + ny * r2), (bx - nx * r2, by - ny * r2), (ax - nx * r1, ay - ny * r1)])
        s.elip(nome, ax, ay, r1, r1); s.elip(nome, bx, by, r2, r2)

    def curva(s, nome, pts, r0, r1):
        n = len(pts)
        for i in range(n - 1):
            s.caps(nome, pts[i], pts[i + 1], r0 + (r1 - r0) * i / (n - 1), r0 + (r1 - r0) * (i + 1) / (n - 1))

    def masc(s, nome, th=0.42):
        if nome not in s.camadas: return np.zeros((s.h, s.w), bool)
        a = np.asarray(s.camadas[nome], np.float32).reshape(s.h, SS, s.w, SS).mean((1, 3)) / 255
        return a > th


def ik2(a, p, l1, l2, frente):
    """junta do meio de uma perna de dois segmentos (a: raiz, p: ponta); frente=+1 dobra pra frente"""
    ax, ay = a; px, py = p; d = np.hypot(px - ax, py - ay); d = min(d, l1 + l2 - 1e-3)
    cosa = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); al = np.arccos(np.clip(cosa, -1, 1))
    base = np.arctan2(py - ay, px - ax); ang = base + al * frente
    return (ax + l1 * np.cos(ang), ay + l1 * np.sin(ang))


def tinge_felino(T, masc_corpo, masc_perto, masc_longe, olhos, piscar, extra_brilho=None):
    """pinta pelo preto com luz da aurora no contorno de cima (rim) e brilho do pelo nos ombros/ancas"""
    h, w = T.h, T.w; im = vazio(w, h)
    todo = masc_corpo | masc_perto | masc_longe
    pinta(im, masc_longe, PELO[0])
    pinta(im, masc_corpo, PELO[2])
    pinta(im, masc_perto & ~masc_corpo, PELO[3]); pinta(im, masc_perto & masc_corpo, PELO[3])
    # separação: a perna de cá contra o corpo ganha um fio escuro atrás
    sep = masc_corpo & ~masc_perto & (np.roll(masc_perto, -1, 1) | np.roll(masc_perto, 1, 1)) & (np.arange(h)[:, None] > h * 0.0)
    pinta(im, sep & (masc_perto.sum() > 0), PELO[1])
    if extra_brilho is not None:
        pinta(im, extra_brilho & todo, PELO[4])
    topo = todo & ~np.roll(todo, 1, 0)                       # pixel sem nada em cima
    topo2 = todo & ~np.roll(todo, 2, 0) & ~topo
    lado = todo & (~np.roll(todo, 1, 1) | ~np.roll(todo, -1, 1)) & ~topo
    pinta(im, lado & (np.roll(topo, 1, 0) | np.roll(topo, 2, 0)), RIM[1])
    pinta(im, topo2 & (bayer(h, w) < 0.55), RIM[0])
    pinta(im, topo & masc_longe & ~masc_corpo & ~masc_perto, RIM[1])
    pinta(im, topo & (masc_corpo | masc_perto), RIM[2])
    yy = np.arange(h)[:, None] * np.ones((1, w))
    pinta(im, topo & masc_corpo & (yy < h * 0.55) & (bayer(h, w) < 0.5), RIM[3])
    if not piscar:
        for (ex, ey, k) in olhos:
            if 0 <= ey < h and 0 <= ex < w:
                im[ey, ex] = [*OLHO[3 + k], 255]
                for (dx, dy, c) in ((-1, 0, 1), (1, 0, 1)):
                    if k > 0 and 0 <= ex + dx < w and todo[ey + dy, ex + dx] and dx == -1: im[ey + dy, ex + dx] = [*OLHO[c], 255]
    else:
        for (ex, ey, k) in olhos:
            if 0 <= ey < h and 0 <= ex < w: im[ey, ex] = [*PELO[3], 255]
    return im


def pantera_andando(p, esc=1.0, piscar=False):
    """um quadro do ciclo de andar (p em 0..1), olhando para a direita. ~46 px de comprimento em esc=1"""
    w, h = int(64 * esc) + 4, int(30 * esc) + 4
    T = Tela(w, h, 18 * esc + 2, h - 2, esc)
    tp = 2 * np.pi * p
    S = 10.0; dur = 0.64
    def pata(fase):
        u = (p + fase) % 1.0
        if u < dur: return (S / 2 - S * u / dur, 0.0, 0.0)
        v = (u - dur) / (1 - dur)
        return (-S / 2 + S * (0.5 - 0.5 * np.cos(np.pi * v)), 2.6 * np.sin(np.pi * v) ** 1.2, v)
    fases = {"th": 0.0, "tf": 0.25, "ph": 0.5, "pf": 0.75}   # passo lateral: trás/frente de lá, depois de cá
    bob = 0.35 * np.cos(2 * tp)
    # omoplata de cá sobe quando a pata da frente de cá está apoiada (o peso passa por ela)
    uf = (p + fases["pf"]) % 1.0; ul = (p + fases["tf"]) % 1.0
    om_perto = 1.3 * np.sin(np.pi * min(uf / dur, 1.0)) if uf < dur else 0.0
    om_longe = 0.9 * np.sin(np.pi * min(ul / dur, 1.0)) if ul < dur else 0.0
    uh = (p + fases["ph"]) % 1.0
    anca = 0.8 * np.sin(np.pi * min(uh / dur, 1.0)) if uh < dur else 0.0
    yb = bob + 3.2
    # tronco
    topo = [(2.5, 11.5 + yb), (6, 14.2 + yb + anca * 0.6), (11, 15.2 + yb + anca), (16, 14.6 + yb), (22, 14.0 + yb),
            (27, 14.6 + yb + om_longe * 0.5), (30, 15.4 + yb + om_perto), (33.5, 14.6 + yb + om_perto * 0.4), (36.5, 13.6 + yb)]
    baixo = [(38, 9.5 + yb), (34, 7.0 + yb), (30, 6.2 + yb), (25, 7.0 + yb), (19, 8.4 + yb), (14, 8.8 + yb), (9, 8.0 + yb), (4.5, 8.6 + yb), (2, 10.2 + yb)]
    T.poli("corpo", topo + baixo)
    T.elip("corpo", 30.5, 10.5 + yb, 5.6, 4.6)               # peito fundo
    T.elip("corpo", 9.5, 11.4 + yb, 6.0, 3.9)                # anca
    # cabeça baixa de quem ronda
    hx, hy = 41.2, 11.6 + yb * 0.6 + 0.3 * np.sin(tp * 2 + 0.6)
    T.poli("corpo", [(33.5, 14.4 + yb), (38.5, 14.0 + yb), (hx, hy + 2.2), (hx - 0.5, hy - 2.4), (36, 8.0 + yb), (33, 8.4 + yb)])
    T.elip("corpo", hx, hy, 3.4, 2.8)
    T.elip("corpo", hx + 3.0, hy - 0.9, 2.1, 1.6)            # focinho
    T.elip("corpo", hx - 1.4, hy + 2.5, 1.45, 1.3)           # orelha curta e redonda
    T.elip("corpo", hx + 0.2, hy + 2.3, 1.0, 1.0)
    # cauda longa, baixa, com a ponta virada pra cima, balançando
    pts = []
    for k in range(13):
        u = k / 12
        sw = np.sin(tp + u * 2.4) * u ** 1.3 * 2.2
        pts.append((3.0 - 13.5 * u - 3.5 * u * u + sw * 0.4, 12.2 + yb - 15.5 * u + 11.0 * u ** 3 + sw))
    T.curva("cauda", pts, 1.35, 0.9)
    # pernas: (raiz, pata) com IK; as de lá primeiro (ficam mais escuras, atrás do corpo)
    for lado, nome in (("t", "longe"), ("p", "perto")):
        dx = 0.0 if lado == "p" else 1.2                         # as de lá aparecem um pouco deslocadas
        # dianteira: ombro -> cotovelo (dobra pra trás) -> pata
        ox_, oy_, v = pata(fases[lado + "f"])
        A = (29.5 + dx, 9.6 + yb + (om_perto if lado == "p" else om_longe) * 0.4)
        Pp = (29.5 + dx + ox_ + 1.0, oy_ + 0.9)
        E = ik2(A, Pp, 7.4, 6.6, +1)                             # cotovelo atrás (dobra pra trás vista da direita)
        T.caps(nome, A, E, 2.6, 1.5); T.caps(nome, E, Pp, 1.35, 1.05)
        T.elip(nome, Pp[0] + 0.9, 0.9, 1.6, 0.95)
        # traseira: anca -> joelho (frente) -> jarrete (trás) -> pata
        ox_, oy_, v = pata(fases[lado + "h"])
        A = (10.5 + dx, 10.2 + yb + anca * 0.5)
        Pp = (10.5 + dx + ox_ - 1.0, oy_ + 0.9)
        J = (Pp[0] - 2.4 - v * 0.8, Pp[1] + 5.0 + v * 0.6)      # jarrete
        K = ik2(A, J, 7.0, 6.0, -1)                              # joelho pra frente
        T.caps(nome, A, K, 3.4, 1.8); T.caps(nome, K, J, 1.6, 1.0); T.caps(nome, J, Pp, 1.0, 1.0)
        T.elip(nome, Pp[0] + 0.9, 0.9, 1.6, 0.95)
    mc, mp, ml = T.masc("corpo") | T.masc("cauda", 0.36), T.masc("perto"), T.masc("longe")
    mcau = T.masc("cauda", 0.36) & ~T.masc("corpo")
    # brilho do pelo (a luz da aurora escorrendo pela omoplata e pela anca)
    xx, yy = malha(w, h)
    def px_(x, y): return T.ox + x * esc, T.gy - y * esc
    sx, sy = px_(30.5, 13.4 + yb + om_perto); ax_, ay_ = px_(9.5, 13.6 + yb + anca)
    br = ((np.hypot(xx - sx, (yy - sy) * 1.6) < 2.6 * esc) | (np.hypot(xx - ax_, (yy - ay_) * 1.6) < 3.0 * esc)) & (bayer(h, w) < 0.6)
    br &= ~np.roll(mc, 1, 0) == False
    ex, ey = px_(hx + 1.2, hy + 0.5)
    im = tinge_felino(T, mc, mp, ml, [(int(ex), int(ey), 0)], piscar, br)
    cau_t = mcau & ~np.roll(mcau, 1, 0)
    pinta(im, mcau, PELO[2]); pinta(im, cau_t & (bayer(h, w) < 0.7), RIM[1]); pinta(im, mcau & ~cau_t & np.roll(cau_t,1,0) & (bayer(h,w)<0.3), RIM[0])
    return im


def pantera_deitada(p, piscar=False, olhar=0.0):
    """deitada de bruços num galho (o galho passa em y=0), patas e cauda pendendo; cabeça de 3/4 olhando pra cá.
    p em 0..1: a cauda balança como pêndulo e o peito respira."""
    w, h = 54, 44
    T = Tela(w, h, 12, 15, 1.0)
    tp = 2 * np.pi * p
    r = 0.35 * np.sin(tp * 2)                                    # respiração
    # tronco deitado, a barriga escorre dos dois lados do galho
    topo = [(-1, 3.2), (3, 5.8 + r * 0.5), (8, 6.2 + r), (14, 5.6 + r), (19, 6.0 + r), (23, 6.8 + r), (26.5, 6.8), (28.5, 5.4)]
    baixo = [(28, 1.0), (24, -1.0), (18, -2.9), (12, -3.2), (7, -2.0), (2, -0.9), (-1.5, 1.0)]   # barriga escorre pelos lados do galho
    T.poli("corpo", topo + baixo)
    T.elip("corpo", 3.5, 2.6, 5.2, 3.4)                          # anca
    T.elip("corpo", 23.5, 2.8, 5.0, 4.0)                         # ombro
    # pernas pendendo do galho, soltas e moles: ombro -> cotovelo -> punho -> pata caída (balançam como pêndulo)
    sw1 = 0.7 * np.sin(tp + 1.0); sw2 = 0.6 * np.sin(tp + 2.3)
    ombro, cot = (22.6, 0.6), (22.3 + sw1 * 0.3, -3.0)
    punho = (22.0 + sw1 * 0.7, -5.8); pata_ = (22.9 + sw1 * 0.9, -6.9)
    T.caps("perto", ombro, cot, 2.2, 1.35); T.caps("perto", cot, punho, 1.3, 1.0)
    T.caps("perto", punho, pata_, 1.0, 1.15); T.elip("perto", pata_[0] + 0.2, pata_[1] - 0.1, 1.55, 1.0)
    T.caps("longe", (25.5, 2.6), (30.6, 1.0), 1.8, 1.25); T.elip("longe", 31.6, 0.9, 1.8, 1.1)     # a outra pata dobrada no galho
    anca_, joe = (4.8, 0.4), (3.9 + sw2 * 0.3, -2.8)
    jar = (3.3 + sw2 * 0.6, -5.2); pata2 = (4.0 + sw2 * 0.8, -6.4)
    T.caps("perto", anca_, joe, 2.6, 1.5); T.caps("perto", joe, jar, 1.4, 0.95)
    T.caps("perto", jar, pata2, 0.95, 1.1); T.elip("perto", pata2[0] + 0.2, pata2[1] - 0.1, 1.5, 0.95)
    # cabeça de 3/4 levantada, olhando pra quem está na arena
    hx, hy = 31.4 + olhar * 0.5, 7.4
    T.poli("corpo", [(25.0, 7.2), (28.8, 8.2), (32.6, 7.0), (32.4, 3.6), (27.5, 2.0)])    # pescoço grosso, cabeça baixa
    T.elip("corpo", hx, hy + 0.2, 3.6, 3.0)                                               # crânio largo e redondo
    T.elip("corpo", hx - 2.6, hy - 0.6, 1.6, 1.8); T.elip("corpo", hx + 2.7, hy - 0.6, 1.6, 1.8)   # bochechas
    T.elip("corpo", hx + 0.3 + olhar * 0.4, hy - 2.1, 2.2, 1.6)                           # focinho
    T.elip("corpo", hx - 2.7, hy + 2.8, 1.35, 1.25); T.elip("corpo", hx + 2.6, hy + 2.8, 1.35, 1.25)   # orelhas curtas e redondas
    # cauda longa pendendo: pêndulo com a ponta enrolando
    pts = []
    for k in range(15):
        u = k / 14
        sw = np.sin(tp - u * 1.6) * u ** 1.4 * 4.0
        pts.append((-1.0 - 2.5 * u + sw + 2.2 * u ** 6, 2.0 - 25.0 * u + 4.0 * u ** 5))
    T.curva("cauda", pts, 1.4, 0.95)
    mc, mp, ml = T.masc("corpo") | T.masc("cauda", 0.36), T.masc("perto"), T.masc("longe")
    mcau = T.masc("cauda", 0.36) & ~T.masc("corpo")
    xx, yy = malha(w, h)
    sx, sy = T.P(23.5, 5.4); ax_, ay_ = T.P(4.0, 5.0)
    br = ((np.hypot(xx - sx / SS, (yy - sy / SS) * 1.6) < 2.6) | (np.hypot(xx - ax_ / SS, (yy - ay_ / SS) * 1.6) < 3.0)) & (bayer(h, w) < 0.6)
    e1 = T.P(hx - 1.3 + olhar * 0.6, hy + 0.3); e2 = T.P(hx + 1.5 + olhar * 0.6, hy + 0.3)
    olhos = [(int(e1[0] / SS), int(e1[1] / SS), 1), (int(e2[0] / SS), int(e2[1] / SS), 1)]
    im = tinge_felino(T, mc, mp, ml, olhos, piscar, br)
    fx_, fy_ = T.P(hx + 0.3 + olhar * 0.4, hy - 2.1); fx_, fy_ = int(fx_ / SS), int(fy_ / SS)
    for (dx, dy, c) in ((-1, 0, PELO[4]), (0, 0, PELO[4]), (1, 0, PELO[4]), (0, -1, RIM[1]), (0, 1, PELO[0])):   # focinho, luz no nariz, boca
        if 0 <= fy_ + dy < h and 0 <= fx_ + dx < w: im[fy_ + dy, fx_ + dx] = [*c, 255]
    for (ox_, oy_) in ((hx - 2.7, hy + 2.8), (hx + 2.6, hy + 2.8)):                      # dentro da orelha mais escuro
        ex_, ey_ = T.P(ox_, oy_ - 0.2); ex_, ey_ = int(ex_ / SS), int(ey_ / SS)
        if 0 <= ey_ < h and 0 <= ex_ < w and mc[ey_, ex_]: im[ey_, ex_] = [*PELO[0], 255]
    for (qx, qy) in (pata_, pata2):                                                       # dedos: dois risquinhos na pata
        px2, py2 = T.P(qx + 0.3, qy - 0.9); px2, py2 = int(px2 / SS), int(py2 / SS)
        for dx in (0, 2):
            if 0 <= py2 < h and 0 <= px2 + dx - 1 < w and mp[py2, px2 + dx - 1]: im[py2, px2 + dx - 1] = [*PELO[1], 255]
    cau_t = mcau & ~np.roll(mcau, 1, 0)
    lado_c = mcau & (~np.roll(mcau, 1, 1))
    pinta(im, mcau, PELO[2]); pinta(im, (cau_t | lado_c) & (bayer(h, w) < 0.6), RIM[1])
    return im


# ---------------------------------------------------------------- ferramentas do palco
def linhas_ss(w, h, segs, ss=3, th=0.4):
    """máscara de segmentos grossos [(x0,y0,x1,y1,r0,r1)] desenhados em supersample"""
    T = Tela(w, h, 0, 0, 1.0)
    img = Image.new("L", (w * ss, h * ss), 0); d = ImageDraw.Draw(img)
    for (x0, y0, x1, y1, r0, r1) in segs:
        dx, dy = x1 - x0, y1 - y0; L = max(np.hypot(dx, dy), 1e-6); nx, ny = -dy / L, dx / L
        d.polygon([((x0 + nx * r0) * ss, (y0 + ny * r0) * ss), ((x1 + nx * r1) * ss, (y1 + ny * r1) * ss),
                   ((x1 - nx * r1) * ss, (y1 - ny * r1) * ss), ((x0 - nx * r0) * ss, (y0 - ny * r0) * ss)], fill=255)
        for (cx, cy, r) in ((x0, y0, r0), (x1, y1, r1)):
            d.ellipse([(cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss], fill=255)
    a = np.asarray(img, np.float32).reshape(h, ss, w, ss).mean((1, 3)) / 255
    return a > th


def galho_torto(x0, y0, x1, y1, r0, r1, rs, n=6, torce=2.5):
    """galho fino e retorcido: polilinha com desvios aleatórios (lista de segmentos)"""
    pts = []
    for k in range(n + 1):
        u = k / n; j = 0 if k in (0, n) else rs.uniform(-torce, torce) * np.sin(np.pi * u)
        dx, dy = x1 - x0, y1 - y0; L = np.hypot(dx, dy) + 1e-6
        pts.append((x0 + dx * u - dy / L * j, y0 + dy * u + dx / L * j))
    return [(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], r0 + (r1 - r0) * k / n, r0 + (r1 - r0) * (k + 1) / n) for k in range(n)]


def acacia(w, h, cx, base, topo, larg, esp, sd, tronco=3.0, galho_baixo=None):
    """acácia de copa achatada em guarda-chuva com galhos finos e tortos. devolve (copa, lenho) em w x h.
    base: y do pé; topo: y de cima da copa; larg: largura da copa; esp: espessura da copa"""
    rs = np.random.RandomState(sd); x, y = malha(w, h)
    lean = rs.uniform(-0.08, 0.08) * larg
    fy_ = base - (base - topo) * rs.uniform(0.32, 0.42)          # onde o tronco se abre
    fx_ = cx + lean * 0.4
    segs = galho_torto(cx, base, fx_, fy_, tronco, tronco * 0.75, rs, 5, 1.2)
    segs += [(cx - tronco * 1.6, base + 0.5, cx, base - tronco * 1.5, 1.2, tronco * 0.8), (cx + tronco * 1.7, base + 0.5, cx, base - tronco * 1.5, 1.2, tronco * 0.8)]
    nl = rs.randint(4, 7)
    alvos = []
    for k in range(nl):
        u = (k + 0.5) / nl
        ax_ = cx + lean + (u - 0.5) * larg * rs.uniform(0.75, 0.95)
        ay_ = topo + esp * rs.uniform(0.55, 0.9)
        mx, my = fx_ + (ax_ - fx_) * 0.45 + rs.uniform(-3, 3), fy_ + (ay_ - fy_) * 0.5
        segs += galho_torto(fx_, fy_, mx, my, tronco * 0.62, tronco * 0.42, rs, 4, 1.6)
        for g in range(rs.randint(2, 4)):                         # ramos que se abrem até a copa
            gx = ax_ + rs.uniform(-0.12, 0.12) * larg
            segs += galho_torto(mx, my, gx, topo + esp * rs.uniform(0.45, 0.8), tronco * 0.4, 0.55, rs, 5, 2.2)
        alvos.append(ax_)
    if galho_baixo is not None:                                  # galho baixo grosso (para a pantera)
        (gx0, gy0, gx1, gy1, gr) = galho_baixo
        segs += galho_torto(gx0, gy0, gx1, gy1, gr, gr * 0.7, rs, 6, 0.6)
        segs += galho_torto(gx1, gy1, gx1 + (gx1 - gx0) * 0.35, gy1 - 9, gr * 0.6, 0.6, rs, 5, 1.5)
    lenho = linhas_ss(w, h, segs)
    # copa: guarda-chuva achatado, cimo levemente abaulado, borda de baixo em cachos com buracos
    u = (x - (cx + lean)) / (larg / 2)
    cimo = topo + 3.0 * u * u + (fbm(x / 9, y * 0, sd + 1, 3) - 0.5) * 4.0 + (fbm(x / 3, y * 0, sd + 2, 2) - 0.5) * 1.6
    fundo = topo + esp * (1 - 0.35 * u * u) + (fbm(x / 6, y * 0, sd + 3, 3) - 0.5) * esp * 0.9
    cach = fbm(x / 5, y / 3, sd + 4, 3); bur = fbm(x / 4, y / 3, sd + 5, 2)
    copa = (np.abs(u) < 1.02 + (cach - 0.5) * 0.25) & (y > cimo) & (y < fundo + (cach - 0.5) * 5)
    copa &= ~((bur > 0.73) & (y > cimo + 2.5) & (y < fundo - 1.5))
    copa &= ~((np.abs(u) > 0.82) & (cach < 0.42))                    # pontas se esfiapam
    return copa, lenho & ~copa, cimo


COPA = hexs("04050c 07081a 0a0c22 0e112a 131733 191d3e 20244a 282c56")
ARO = hexs("3a3478 5a4ca4 8a5cbc b866c8 dc82d2 f4a6e0")


def limpa(m, k=2):
    """tira pixels soltos (menos de k vizinhos de 4) de uma máscara"""
    v = sum(np.roll(np.roll(m, dy, 0), dx, 1) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    return m & (v >= k)


def acacia_rica(w, h, cx, base, topo, larg, esp, sd, tronco=3.0, galho_baixo=None, forte=1.0):
    """acácia em guarda-chuva achatada, feita de cachos de folhas recortados em camadas (de trás pra frente),
    a de baixo mais densa; aro rosa-violeta da aurora no topo de cada cacho; tronco que se abre em forquilhas
    com galhos finos e tortos. devolve (im RGBA w x h, lenho, copa)"""
    rs = np.random.RandomState(sd); x, y = malha(w, h); e = max(esp / 19.0, 0.28)
    lean = rs.uniform(-0.06, 0.06) * larg
    ccx = cx + lean
    # ---- lenho: tronco -> forquilha -> pernadas -> ramos até os cachos
    fy_ = base - (base - topo) * rs.uniform(0.36, 0.44); fx_ = cx + lean * 0.35
    segs = galho_torto(cx, base, fx_, fy_, tronco, tronco * 0.72, rs, 5, 1.0)
    segs += [(cx - tronco * 1.7, base + 0.5, cx - tronco * 0.3, base - tronco * 1.6, 0.9, tronco * 0.7),
             (cx + tronco * 1.8, base + 0.5, cx + tronco * 0.3, base - tronco * 1.6, 0.9, tronco * 0.7)]
    # copa = almofadas de folha (grupos) em 3 níveis, com vãos de céu entre elas; cada almofada é feita de lóbulos
    grupos = []   # (nivel, gx, gy, gw, gh, esc)
    for (niv, nfr, yfac, wfac, sp, esc_) in ((0, 3, 0.18, 0.62, 0.30, -0.06), (1, 4, 0.50, 1.0, 0.24, -0.02), (2, 3, 0.86, 0.9, 0.30, 0.03)):
        n = max(1, int(round(nfr * min(1.0, larg / 120) + (rs.rand() < 0.5))))
        for k in range(n):
            u = ((k + 0.5) / n - 0.5) * 2 * wfac + rs.uniform(-0.12, 0.12)
            if niv == 2 and n >= 3 and k == n // 2: u *= 0.3
            gw = larg * wfac / n * rs.uniform(0.82, 1.05) + 6 * e
            gx = ccx + u * larg / 2
            gy = topo + esp * yfac + 3.5 * e * u * u + rs.uniform(-1, 1) * e
            if niv == 2 and abs(u) > 0.55: gy += 2 * e
            gh = esp * rs.uniform(0.34, 0.48) * (1.1 if niv == 2 else 1.0)
            grupos.append((niv, gx, gy, gw, gh, esc_))
    cachos = []
    for gi, (niv, gx, gy, gw, gh, esc_) in enumerate(grupos):
        nl = max(2, int(gw / (5.5 * max(e, 0.5))))
        for k in range(nl):
            u = ((k + 0.5) / nl - 0.5) * 2
            rx = gw / nl * rs.uniform(0.75, 1.05) + 1.2 * e
            ry = gh * rs.uniform(0.42, 0.6) * (1 - 0.25 * u * u)
            px_ = gx + u * (gw / 2 - rx * 0.6)
            py_ = gy - (1 - u * u) * gh * 0.18 + rs.uniform(-0.8, 0.8) * gh * 0.25
            cachos.append((niv, px_, py_, rx, ry, esc_, rs.randint(1 << 20), gi))
        # miolo da almofada (barriga cheia, borda de baixo densa)
        cachos.append((niv, gx, gy + gh * 0.12, gw * 0.46, gh * 0.42, esc_ - 0.03, rs.randint(1 << 20), gi))
    cachos.sort(key=lambda c: (c[0], c[2]))
    # ramos: pernadas até a barriga de cada almofada, e de lá dois ou três gravetos curtos
    nper = rs.randint(3, 5)
    pern = []
    for k in range(nper):
        u = ((k + 0.5) / nper - 0.5) * 2
        ex = fx_ + u * larg * 0.26 + rs.uniform(-2, 2); ey = fy_ - (fy_ - (topo + esp)) * rs.uniform(0.40, 0.62)
        segs += galho_torto(fx_, fy_, ex, ey, tronco * 0.6, tronco * 0.4, rs, 4, 1.4 * max(e, 0.5))
        pern.append((ex, ey))
    for (niv, gx, gy, gw, gh, _) in grupos:
        ex, ey = min(pern, key=lambda p_: abs(p_[0] - gx) + 0.3 * abs(p_[1] - gy))
        bx_, by_ = gx + rs.uniform(-0.15, 0.15) * gw, gy + gh * 0.45
        segs += galho_torto(ex, ey, bx_, by_, tronco * 0.34, tronco * 0.2, rs, 4, 1.5 * max(e, 0.5))
        for g in range(rs.randint(2, 4)):
            segs += galho_torto(bx_, by_, gx + rs.uniform(-0.45, 0.45) * gw, gy - gh * 0.1, tronco * 0.17, 0.45, rs, 3, 1.0 * max(e, 0.5))
    for k in range(rs.randint(2, 4)):                                       # gravetos que escapam pelos lados
        sgn = -1 if k % 2 == 0 else 1
        ex, ey = max(pern, key=lambda p_: sgn * p_[0])
        tx = ccx + sgn * larg * rs.uniform(0.47, 0.53); ty = topo + esp * rs.uniform(0.55, 0.9)
        segs += galho_torto(ex, ey, tx, ty, tronco * 0.2, 0.45, rs, 5, 1.8 * max(e, 0.5))
    if galho_baixo is not None:                                             # galho baixo grosso (para a pantera)
        (gx0, gy0, gx1, gy1, gr) = galho_baixo
        segs += galho_torto(gx0, gy0, gx1, gy1, gr, gr * 0.7, rs, 6, 0.6)
        segs += galho_torto(gx1, gy1, gx1 + (gx1 - gx0) * 0.35, gy1 - 9, gr * 0.6, 0.6, rs, 5, 1.5)
        segs += galho_torto(gx1 - (gx1 - gx0) * 0.3, gy1 - 1, gx1 - (gx1 - gx0) * 0.05, gy1 - 7, gr * 0.4, 0.5, rs, 4, 1.0)
    lenho = linhas_ss(w, h, segs)
    # ---- cachos de folha, de trás pra frente
    dono = np.full((h, w), -1, int); val = np.zeros((h, w)); fino = fbm(x / 1.6, y / 1.2, sd + 7, 2)
    for i, (cam, px_, py_, rx, ry, esc_, s2, gi) in enumerate(cachos):
        x0_, x1_ = int(max(0, px_ - rx - 4)), int(min(w, px_ + rx + 5)); y0_, y1_ = int(max(0, py_ - ry - 4)), int(min(h, py_ + ry + 5))
        if x1_ <= x0_ or y1_ <= y0_: continue
        xs, ys = x[y0_:y1_, x0_:x1_], y[y0_:y1_, x0_:x1_]
        a_ = np.arctan2(ys - py_, xs - px_)
        ryy = np.where(ys < py_, ry * 0.78, ry * 1.05)                     # topo chato, barriga cheia
        d = np.hypot((xs - px_) / rx, (ys - py_) / ryy)
        borda_ = (fbm(a_ * 2.2 + s2 % 97, a_ * 0, s2 % 1000, 3) - 0.5) * 0.42 + (fino[y0_:y1_, x0_:x1_] - 0.5) * 0.36
        borda_ += np.where(ys > py_, (fbm(xs / 1.3, ys * 0, s2 % 1000 + 3, 2) - 0.5) * 0.5, 0)   # franja de baixo
        m = d < 1 + borda_
        tt = np.clip((ys - (py_ - ry)) / (2 * ry), 0, 1)
        vv = 0.50 - tt * 0.42 + esc_ + (fino[y0_:y1_, x0_:x1_] - 0.5) * 0.16 - d * 0.06
        sub_d = dono[y0_:y1_, x0_:x1_]; sub_v = val[y0_:y1_, x0_:x1_]
        sub_d[m] = gi; sub_v[m] = vv[m]
    copa = limpa(dono >= 0, 2)
    # folhas soltas: pontas de 1-2 px que escapam por cima e franjas que pendem por baixo (borda recortada)
    f2 = fbm(x / 0.9, y / 0.7, sd + 13, 2)
    cima = ~copa & np.roll(copa, -1, 0) & (f2 > 0.62)
    cima2 = ~copa & np.roll(cima, -1, 0) & (f2 > 0.74)
    baixo_ = ~copa & np.roll(copa, 1, 0) & (f2 < 0.40)
    baixo2 = ~copa & np.roll(baixo_, 1, 0) & (f2 < 0.28)
    lados = ~copa & (np.roll(copa, 1, 1) | np.roll(copa, -1, 1)) & (f2 > 0.7)
    for mm_, ref in ((cima, -1), (cima2, -2), (baixo_, 1), (baixo2, 2)):
        dono[mm_] = np.roll(dono, ref, 0)[mm_]; val[mm_] = np.roll(val, ref, 0)[mm_]
    dono[lados & (dono < 0)] = np.maximum(np.roll(dono, 1, 1), np.roll(dono, -1, 1))[lados & (dono < 0)]
    copa = copa | ((cima | cima2 | baixo_ | baixo2 | lados) & (dono >= 0))
    # mordidas: alguns pixels da borda somem (folhagem, não pudim)
    mord = copa & (f2 < 0.22) & ~(np.roll(copa, 1, 0) & np.roll(copa, -1, 0) & np.roll(copa, 1, 1) & np.roll(copa, -1, 1))
    copa &= ~mord
    dono[~copa] = -1
    im = vazio(w, h)
    # lenho primeiro (a copa cobre)
    pinta(im, lenho, COPA[1])
    pinta(im, lenho & ~np.roll(lenho, 1, 1) & (np.roll(lenho, -1, 1)), COPA[3])          # fio de luz do lado de lá
    pinta(im, lenho & ~np.roll(lenho, 1, 0), ARO[0])
    pinta(im, copa, dith2(val, COPA[1:8], 0.1))
    # luz salpicada nas folhas de cima de cada cacho (sem chuvisco: manchinhas de 1-2 px)
    acima = np.roll(dono, 1, 0); acima2 = np.roll(dono, 2, 0)
    lit = copa & (fino > 0.64) & (val > 0.26)
    pinta(im, lit, COPA[6])
    sombra_f = copa & (fino < 0.30) & (val < 0.2)
    pinta(im, sombra_f, COPA[0])
    # camadas: onde um cacho da frente encosta num de trás, o de trás ganha sombra e o da frente um aro fraco
    junta = copa & (acima >= 0) & (acima != dono)
    pinta(im, np.roll(junta, -1, 0) & copa, COPA[0])
    pinta(im, junta, ARO[0])
    # aro de luz da aurora no topo de cada cacho que vê o céu
    luz = np.clip(0.45 + 0.4 * fbm(x / 14, y * 0, sd + 9, 2) + 0.25 * (1 - np.abs(x - ccx) / (larg * 0.6)), 0, 1) * forte
    topo_ = copa & (acima < 0)
    pinta(im, topo_, dith2(luz * 0.92 * (0.65 + 0.5 * f2), ARO[1:6], 0.1))
    pinta(im, topo_ & (f2 < 0.3), ARO[0])
    seg_ = copa & (acima >= 0) & (acima2 < 0) & np.roll(topo_, 1, 0)
    pinta(im, seg_ & (luz > 0.5), ARO[1]); pinta(im, seg_ & (luz > 0.5) & (xadrez(h, w) > 0.5) & (luz > 0.75), ARO[2])
    # barriga dos cachos de baixo: franja mais escura
    pinta(im, copa & (np.roll(dono, -1, 0) < 0) & (xadrez(h, w) > 0.5), COPA[0])
    pinta(im, lenho & ~copa & ~np.roll(lenho, 1, 0) & (np.roll(copa, 1, 0)), COPA[0])   # galho saindo de baixo do cacho: sombra
    return im, lenho & ~copa, copa


def tinge_arvore(im, x, y, copa, lenho, cimo, ox, oy, forte=1.0, pal=None):
    """pinta uma acácia (contra-luz da aurora): miolo escuro, cachos com topo aceso, aro rosa-violeta em cima"""
    pal = NOITE if pal is None else pal
    h, w = copa.shape
    g = fbm((x + ox) / 4, (y + oy) / 3, 1201, 3)
    sl = (slice(oy, oy + h), slice(ox, ox + w))
    sub = im[sl]
    v = 0.18 + (g - 0.5) * 0.5 - np.clip(y[sl] - cimo, 0, 12) / 40
    pinta(sub, copa, dith(v, pal[0:5]))
    topo = copa & ~np.roll(copa, 1, 0)
    cacho = copa & (g > 0.58) & ~np.roll(copa & (g > 0.58), 1, 0)
    pinta(sub, cacho, pal[4])
    pinta(sub, topo, dith(np.full(copa.shape, 0.55 * forte), RIM[0:4]))
    pinta(sub, topo & (bayer(h, w) < 0.35 * forte), BORDA_N[1])
    pinta(sub, copa & ~np.roll(copa, -1, 0) & (bayer(h, w) < 0.5), pal[0])
    pinta(sub, lenho, pal[1])
    pinta(sub, lenho & ~np.roll(lenho, 1, 1) & (bayer(h, w) < 0.6), pal[3])           # aro do lado de lá (luz de trás)
    pinta(sub, lenho & ~np.roll(lenho, 1, 0), RIM[0])


def touceiras(w, h, linha_topo, sd, dens=1.0, alt=(3, 9), lean=0.4, pal=CAPIM, rim=True, base_v=0.22, fase=None, p_rim=0.55):
    """faixa de capim alto: lâminas finas saindo de uma linha, massa escura embaixo. linha_topo: y por coluna"""
    rs = np.random.RandomState(sd); im = vazio(w, h); x, y = malha(w, h)
    massa = y > linha_topo[None, :]
    g = fbm(x / 7, y / 3, sd + 1, 3, max(1, w // 7)); g2 = fbm(x / 2.5, y / 5, sd + 2, 2, max(1, int(w / 2.5)))
    v = base_v + (g - 0.5) * 0.25 + (g2 - 0.5) * 0.25 - np.clip(y - linha_topo[None, :], 0, 30) / 120
    pinta(im, massa, dith(v, pal[1:8]))
    # riscos verticais de touceira (textura de capim)
    pinta(im, massa & (g2 > 0.62), pal[4]); pinta(im, massa & (g2 < 0.3), pal[1])
    n = int(w * dens * 0.9)
    for _ in range(n):
        bx = rs.uniform(0, w); by = linha_topo[int(bx) % w] + rs.uniform(0, 3)
        hb = rs.uniform(*alt) * (0.6 + 0.8 * fbm(np.array([bx / 15]), np.array([0.0]), sd + 3, 2, max(1, w // 15))[0])
        ln = rs.uniform(-lean, lean) * hb + (0 if fase is None else fase(bx) * hb * 0.35)
        c = pal[rs.randint(2, 6)]
        for k in range(int(hb) + 1):
            t = k / max(hb, 1)
            px = int(round(bx + ln * t * t)) % w; py = int(round(by - k))
            if 0 <= py < h:
                im[py, px] = [*c, 255]
                if k == int(hb) and rim and rs.rand() < p_rim: im[py, px] = [*RIM[rs.randint(0, 3)], 255]
    return im


def pedras(w, h, lista, sd):
    """pedras/matacões arredondados com o topo aceso pela aurora: lista de (cx, cy, rx, ry)"""
    im = vazio(w, h); x, y = malha(w, h)
    for i, (cx, cy, rx, ry) in enumerate(lista):
        a = np.arctan2(y - cy, x - cx)
        r = np.hypot((x - cx) / rx, (y - cy) / ry) * (1 + (fbm(a * 2 + 9, np.zeros_like(a), sd + i, 3) - 0.5) * 0.35)
        m = r < 1
        nz = np.clip(-(y - cy) / ry, -1, 1); g = fbm(x / 3, y / 3, sd + 50 + i, 3)
        v = 0.25 + nz * 0.30 - (x - cx) / rx * 0.06 + (g - 0.5) * 0.3
        pinta(im, m, dith2(v, PEDRA[0:9], 0.15))
        racha = m & linha(fbm(x / 8, y / 8, sd + 80 + i, 2) - 0.5, 0.7) & (r < 0.85)
        pinta(im, racha, PEDRA[0])
        pinta(im, m & ~np.roll(m, 1, 0), RIM[2]); pinta(im, m & ~np.roll(m, 2, 0) & np.roll(m, 1, 0) & (bayer(h, w) < 0.5), RIM[1])
        pinta(im, m & ~np.roll(m, -1, 0), PEDRA[0])
    return im


def sobre(a, b):
    """b por cima de a (mesmo tamanho)"""
    m = b[..., 3] > 0; a = a.copy(); a[m] = b[m]; return a


P = Palco("aurora", "A SAVANA DA AURORA ROXA", 11, [12, 9, 30], LUZ)
P.l["ruinas_f"] = 0.03

# ================================================================ 1. a aurora (campo de intensidade animado)
AW, AH, AY0 = 520, 186, -306                                   # textura da aurora; y do topo no mundo
CORT = [  # (base_y, amp, λ, fase, n_tempo, altura, brilho, x0, x1, azul)
    (134, 10, 230, 0.3, 1, 72, 1.25, -30, 270, False),
    (118, 14, 180, 2.1, -1, 64, 1.15, 250, 560, False),
    (158, 6, 300, 4.0, 1, 40, 0.9, 150, 400, False),
    (92, 11, 200, 1.2, 1, 56, 0.95, -60, 230, True),
    (98, 8, 240, 5.1, -1, 60, 0.95, 200, 520, True),
    (70, 14, 160, 3.3, 1, 40, 0.72, 60, 360, False),
    (52, 10, 210, 0.9, -1, 36, 0.6, 330, 560, True),
]
RAIOS = [(52, 0.0, 58.0), (204, 2.0, 66.0), (292, 3.0, 48.0), (448, 1.5, 62.0), (131, 4.1, 40.0), (377, 5.0, 52.0)]
_XA = np.arange(AW) + 0.5
# ruídos por COLUNA (1D): as cortinas sobem em fios verticais de comprimentos diferentes (riscos limpos, sem chuvisco)
COL_R = [fbm(_XA / 2.2, _XA * 0, 1310 + k, 3) for k in range(3)]          # fios finos
COL_F = [fbm(_XA / 11.0, _XA * 0, 1320 + k, 3) for k in range(3)]         # feixes largos


def aurora_campo(t):
    """intensidade (0..~1.2) e tom (0 = violeta, 1 = rosa) da aurora no tempo t (0..1, fecha o ciclo)"""
    x, y = malha(AW, AH); tp = 2 * np.pi * t
    I = np.zeros((AH, AW)); TOM = np.zeros((AH, AW)); AZ = np.zeros((AH, AW))
    wts = [(1 + np.cos(tp - k * 2 * np.pi / 3)) / 3 for k in range(3)]       # três ruídos que se revezam (fecha o ciclo)
    fio = sum(w_ * n_ for w_, n_ in zip(wts, COL_R)); feixe = sum(w_ * n_ for w_, n_ in zip(wts, COL_F))
    fio = np.clip((fio - 0.5) * 2.4 + 0.5, 0, 1); feixe = np.clip((feixe - 0.5) * 2.0 + 0.5, 0, 1)
    for i, (b, amp, lam, ph, nt, alt, br, x0, x1, azul) in enumerate(CORT):
        X = _XA
        yb = (b + amp * np.sin(2 * np.pi * X / lam + ph + tp * nt) + amp * 0.5 * np.sin(2 * np.pi * X / (lam * 0.41) - ph * 1.7 - tp * nt)
              + (fbm(X / 30, X * 0, 1340 + i, 2) - 0.5) * 8)
        # dobras: dente de serra (um lado da dobra aceso e nítido, o outro se apaga devagar)
        per = lam * 0.32
        ser = ((X / per + ph + 0.35 * np.sin(tp * nt + X / 61)) % 1.0)
        dob = 0.62 + 0.38 * np.where(ser < 0.12, 1.0, (1 - (ser - 0.12) / 0.88) ** 1.5)
        # cada coluna sobe até uma altura própria (fios verticais)
        hcol = alt * (0.45 + 0.55 * feixe + 0.55 * (fio - 0.5)) * (0.8 + 0.3 * dob)
        env = np.clip(np.minimum(X - x0, x1 - X) / 60, 0, 1) ** 1.2
        d = yb[None, :] - y
        u = np.clip(d / np.maximum(hcol, 4)[None, :], 0, 9)
        perfil = np.where(d >= 0, np.clip(1 - u, 0, 1) ** 1.25 * (0.55 + 0.45 * np.exp(-d / 7)), np.exp(d / 1.6))
        c = br * (env * dob * (0.75 + 0.35 * fio))[None, :] * perfil
        if azul: AZ = np.maximum(AZ, c)
        else:
            I = np.maximum(I, c)
            TOM = np.where(c > 0.04, np.maximum(TOM, np.exp(-np.maximum(d, 0) / (alt * 0.35)) * env[None, :]), TOM)
    for (rx, ph, comp) in RAIOS:                                               # riscos finos de luz que acendem e apagam
        k = np.clip(np.sin(tp + ph * 2.1) * 1.4 - 0.2, 0, 1)
        lin = (np.abs(x - rx) < 0.6) * np.clip(1 - np.abs(y - (AH - 72)) / (comp * 0.6), 0, 1) ** 0.6 * k * np.clip(I * 3.0, 0, 1)
        I = np.maximum(I, lin * 1.0); TOM = np.maximum(TOM, lin * 0.5)
    return I, TOM, AZ


AUR2 = hexs("1c1450 221859 291c64 30206f 39247b 432887 4e2c93 5a309e 6834a8 7739b2 873ebb 9844c3 a94bc9 bb54cd cb60cf d96ed1 e580d5 ef96db f7b0e3 fccaee fee6f6")
AZUL2 = hexs("1a1850 1f1e5c 24246a 2a2b78 303386 383c94 4146a2 4b50ae 565cba")


def aurora_quadro(t):
    I, TOM, AZ = aurora_campo(t)
    im = vazio(AW, AH); xd = xadrez(AH, AW)
    ma = AZ > 0.10
    pinta(im, ma, dith2(np.clip((AZ - 0.08) * 1.05, 0, 1), AZUL2, 0.12))
    m = I > 0.09
    idx = np.clip((I - 0.07) * 0.72 + TOM * 0.30, 0, 1)
    pinta(im, m, dith2(idx, AUR2, 0.12))
    return im


N_AUR = 24
quadros_aur = [aurora_quadro(q / N_AUR) for q in range(N_AUR)]
P.anim("aurora", quadros_aur, 6, [(-260, AY0, 0)], 0.04, 0.2, -98)

# ================================================================ 2. o céu atrás (gradiente, véu da aurora, brilho do horizonte)
W, H = 520, 330; Y0 = -330; x, y = malha(W, H); Yw = y + Y0
v = 0.06 + np.clip((Yw + 300) / 190, 0, 1) ** 1.6 * 0.38                       # escurece pro alto
hor = np.exp(-np.abs(Yw + 138) / 22) * (0.55 + 0.25 * fbm(x / 70, y * 0, 1401, 3, W // 70))
v = v + hor * 0.38
# véu: o brilho MÉDIO da aurora no ciclo inteiro, bem espalhado e fraco (não forma silhueta que fique parada)
veu = np.zeros((H, W))
for tq in np.arange(8) / 8:
    I0, T0, A0 = aurora_campo(tq)
    veu[(AY0 - Y0):(AY0 - Y0) + AH] += np.clip(I0 + A0 * 0.8, 0, 1) / 8
from PIL import ImageFilter
veu = np.asarray(Image.fromarray((np.clip(veu, 0, 1) * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BILINEAR)
                 .filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR), np.float32) / 255
veu = 0.6 * veu.mean(1, keepdims=True) + 0.4 * veu                              # mais deitado que recortado
veu = np.clip(veu / max(veu.max(), 1e-3), 0, 1)
v = v + veu * 0.12 + np.exp(-((Yw + 205) / 70) ** 2) * 0.06 + (fbm(x / 30, y / 50, 1403, 3) - 0.5) * 0.04
im = np.dstack([dith2(v, CEU, 0.18), np.full((H, W), 255, np.uint8)])
# faixa clara rosa-azulada bem no horizonte (atrás das nuvens e dos morros)
hz = np.exp(-np.abs(Yw + 120) / 7) * (0.6 + 0.4 * fbm(x / 40, y * 0, 1405, 3, W // 40))
pinta(im, hz > 0.30 + (xadrez(H, W) - 0.5) * 0.1, dith2(hz * 0.8, hexs("4a3a8c 6a4aa0 8a5cb0 a874bc"), 0.15))
P.camada("ceu", im, -260, Y0, 0.03, 0.2, -100)

# estrelas cintilando (8 quadros: cada estrela tem a sua fase)
W, H = 520, 210
rs = np.random.RandomState(14)
est = [(rs.randint(1, W - 1), int(rs.rand() ** 1.25 * (H - 12)) + 1, rs.rand(), rs.rand()) for _ in range(260)]
Q = []
for q in range(8):
    im = vazio(W, H)
    for (ex, ey, fs, mag) in est:
        k = 0.5 + 0.5 * np.sin(2 * np.pi * (q / 8 + fs))
        if mag > 0.93:                                               # estrelas grandes em cruz
            c = hexs("8e86c8 d8d0ff ffffff")[min(2, int(k * 2.99))]
            im[ey, ex] = [*c, 255]
            if k > 0.45:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): im[ey + dy, ex + dx] = [*hexs("6a5eb0")[0], 255]
        elif mag > 0.6:
            im[ey, ex] = [*hexs("5a508e 8e86c8 c8c0f4")[min(2, int(k * 2.99))], 255]
        elif k > 0.35:
            im[ey, ex] = [*hexs("3e3474 5a508e")[int(k > 0.75)], 255]
    Q.append(im)
P.anim("estrelas", Q, 3, [(-260, -318, 0)], 0.03, 0.2, -97)

# estrela cadente de vez em quando (2 lugares, 10 s de ciclo cada)
def cadente(n, w=110, h=46):
    Q = []
    for q in range(n):
        im = vazio(w, h)
        if q < 9:
            hx_ = 104 - q * 12; hy_ = 4 + q * 4.6
            for k in range(min(q + 1, 5) * 7):
                px, py = int(hx_ + k * 2.4), int(hy_ - k * 0.92)
                if 0 <= px < w and 0 <= py < h:
                    c = hexs("ffffff f6d8ff c8a0f0 8a64c8 5a3e98")[min(4, k // 6 + (1 if q > 6 else 0))]
                    if k < 3 or (k + q) % 3: im[py, px] = [*c, 255]
        Q.append(im)
    return Q
P.anim("cadente", cadente(120), 12, [(-150, -300, 0), (80, -290, 63)], 0.035, 0.2, -97)

# pulsos aditivos: a aurora respira em brilho (períodos diferentes, nunca repete igual)
def nuvem_luz(w, h, cor, sd):
    x, y = malha(w, h); g = np.exp(-np.hypot((x - w / 2) / (w * 0.32), (y - h / 2) / (h * 0.32)) ** 1.6) * (0.7 + 0.5 * fbm(x / 20, y / 30, sd, 3))
    im = vazio(w, h); pinta(im, g > 0.10, dith2(np.clip((g - 0.10) * 1.05, 0, 1) ** 1.2, cor, 0.08)); return im   # faixas limpas, sem tela
P.pulso("respira_a", nuvem_luz(200, 130, hexs("060309 0e0616 160a22 1c0c2c 2a1036 34143e 4a1c50 60245e"), 1501), [(-210, -300)], 0.04, 0.2, -96, 0.0, 0.9, 5.3)
P.pulso("respira_b", nuvem_luz(220, 120, hexs("04030c 0a0618 100a24 140c34 1a103e 201448 2c1c5a 38246a"), 1503), [(20, -296)], 0.04, 0.2, -96, 0.0, 0.85, 7.7)
P.pulso("respira_c", nuvem_luz(160, 100, hexs("06030a 0e0618 160a22 200c30 2c1038 3a1444 521c56"), 1505), [(140, -262)], 0.04, 0.2, -96, 0.1, 0.8, 4.1)

# ================================================================ 3. nuvens baixas escuras com bordas acesas (faixa que rola)
NUVEM2 = hexs("100f2c 131234 171640 1b1a48 201e52 26235c 2d2866 352e72 3e357e")


def faixa_nuvens(w, h, sd):
    """banco de nuvens baixas, periódico em x, com formas variadas: torres de cúmulo de topo alto, bancos
    compridos e chatos, tufos pequenos e fiapos; cada bolha com o topo aceso de rosa pela aurora, barriga escura"""
    x, y = malha(w, h); im = vazio(w, h); rs = np.random.RandomState(sd)
    g = fbm(x / 6, y / 4, sd + 3, 3, w // 6)
    chao_n = h * 0.86
    grupos = []
    cx_ = 0.0; tipos = ["torre", "banco", "tufo", "fiapo", "torre2", "tufo", "banco", "fiapo"]; k = 0
    while cx_ < w - 30:
        tp_ = tipos[(k * 5 + rs.randint(0, 3)) % len(tipos)]; k += 1
        lg = {"torre": rs.uniform(70, 110), "torre2": rs.uniform(110, 160), "banco": rs.uniform(120, 220),
              "tufo": rs.uniform(26, 50), "fiapo": rs.uniform(60, 120)}[tp_]
        grupos.append((cx_ + lg / 2, lg, tp_)); cx_ += lg + rs.uniform(10, 70)
    bolhas = []
    for (gc, lg, tp_) in grupos:
        base_g = chao_n - (rs.uniform(0, 16) if tp_ not in ("torre", "torre2") else rs.uniform(0, 4))
        brilho_g = rs.uniform(0.45, 1.0)
        nb = {"torre": 12, "torre2": 16, "banco": int(lg / 8), "tufo": 4, "fiapo": int(lg / 14)}[tp_]
        for i in range(nb):
            u = rs.uniform(-0.5, 0.5); bx = gc + u * lg; prox = 1 - abs(u) * 2
            if tp_ in ("torre", "torre2"):
                r = rs.uniform(6, 10) + (16 if tp_ == "torre" else 12) * prox ** 1.3 * rs.uniform(0.7, 1.0)
                by = base_g - r * 0.5 - prox ** 1.4 * (26 if tp_ == "torre" else 16) * rs.uniform(0.6, 1.0)
                if tp_ == "torre2" and abs(u) > 0.2 and rs.rand() < 0.45: by -= 9   # dois cumes
                sy = 1.55
            elif tp_ == "banco":
                r = rs.uniform(5, 12) + 5 * prox; by = base_g - r * 0.4 - prox * 4 + rs.uniform(-3, 1); sy = 1.9
            elif tp_ == "tufo":
                r = rs.uniform(4, 8); by = base_g - 4 - r * 0.4 - rs.uniform(0, 10); sy = 1.7
            else:   # fiapo: comprido, fino, solto mais alto
                r = rs.uniform(7, 12); by = base_g - 18 - rs.uniform(0, 14) + u * 6; sy = 3.4
            bolhas.append((by + r / sy, bx, by, r, sy, tp_, brilho_g))
    bolhas.sort(key=lambda b: b[0])                                  # as mais baixas por último (mais perto)
    total = np.zeros((h, w), bool)
    for (_, bx, by, r, sy, tp_, brilho_g) in bolhas:
        dx = (x - bx + w / 2) % w - w / 2                             # distância periódica
        a_ = np.arctan2(y - by, dx)
        dd = np.hypot(dx, (y - by) * sy) / r
        corte = chao_n + (g - 0.5) * 6 + 3 * np.sin(x / 17 + bx)
        m = (dd < 1 + (fbm(a_ * 3 + bx, a_ * 0, sd + 7, 2) - 0.5) * 0.35) & (y < (corte if tp_ != "fiapo" else by + r / sy * 0.6))
        if not m.any(): continue
        v = 0.40 - (y - by) / (r / sy) * 0.18 + (g - 0.5) * 0.12 - dd * 0.10
        pinta(im, m, dith2(v, NUVEM2, 0.12))
        topo = m & ~np.roll(m, 1, 0); topo2 = m & ~np.roll(m, 2, 0) & ~topo
        luz_ = np.clip(0.78 - dx / r * 0.45, 0, 1) * (0.55 + 0.45 * fbm(x / 22, y * 0, sd + 11, 2, w // 22)) * brilho_g
        ceu_ = ~np.roll(total, 1, 0)                                   # só o topo que vê o céu leva a luz rosa
        pinta(im, topo & ceu_, dith2(luz_, BORDA_N[0:6], 0.1))
        pinta(im, topo & ~ceu_, NUVEM2[7]); pinta(im, np.roll(topo & ~ceu_, -1, 0) & total & ~m, NUVEM2[1])
        pinta(im, topo2 & np.roll(topo & ceu_, 1, 0) & (luz_ > 0.45), BORDA_N[0])
        pinta(im, topo2 & np.roll(topo & ceu_, 1, 0) & (luz_ > 0.8) & (xadrez(h, w) > 0.5), BORDA_N[2])
        total |= m
    baixo = total & ~np.roll(total, -1, 0)
    pinta(im, baixo, NUVEM2[0])
    return im


P.camada("nuvens", faixa_nuvens(1040, 74, 1601), 0, -186, 0.06, 0.24, -95, 1.3)

# ================================================================ 4. morros baixos ao longe, com acácias miúdas
W, H = 600, 56; Y0 = -146; x, y = malha(W, H); im = vazio(W, H); X = np.arange(W) + 0.5
alt = 22 + 12 * np.exp(-((X - 470) / 70) ** 2) + 8 * np.exp(-((X - 150) / 90) ** 2) + 6 * fbm(X / 30, X * 0, 1701, 3) - 3 * np.exp(-((X - 300) / 60) ** 2)
lt = H - alt
m = y > lt[None, :]
g = fbm(x / 10, y / 5, 1703, 3)
v = 0.34 - np.clip(y - lt[None, :], 0, 30) / 90 + (g - 0.5) * 0.2
pinta(im, m, dith2(v + 0.30, MORRO, 0.18))
pinta(im, m & ~np.roll(m, 1, 0), hexs("6a58a8")[0]); pinta(im, m & ~np.roll(m, 2, 0) & np.roll(m, 1, 0) & (bayer(H, W) < 0.4), MORRO[7])
rs = np.random.RandomState(17)
for k in range(11):                                                # acácias miúdas em silhueta no alto dos morros
    cx_ = rs.uniform(10, W - 10); by = int(lt[int(cx_)]) + 1; lg = rs.uniform(6, 14); ht = int(lg * rs.uniform(0.45, 0.7))
    ci = int(cx_); cy_ = by - ht
    for yy_ in range(cy_ + 1, by + 1): im[yy_, ci] = [*MORRO[1], 255]                       # tronco
    for d_ in (1, 2):                                                                          # forquilha
        if cy_ + d_ < by: im[cy_ + d_, ci - d_] = [*MORRO[1], 255]; im[cy_ + d_, ci + d_] = [*MORRO[1], 255]
    l0 = int(cx_ - lg / 2 + rs.uniform(-1, 1)); l1 = int(cx_ + lg / 2 + rs.uniform(-1, 1))
    for xx_ in range(max(0, l0), min(W, l1)):
        if rs.rand() < 0.88: im[cy_, xx_] = [*MORRO[1], 255]
        if rs.rand() < 0.5: im[cy_ + 1, xx_] = [*MORRO[0], 255]
    m0 = int(cx_ - lg * 0.32 + rs.uniform(-1.5, 1.5)); m1 = int(cx_ + lg * 0.3 + rs.uniform(-1.5, 1.5))
    for xx_ in range(max(0, m0), min(W, m1)):
        if rs.rand() < 0.8: im[cy_ - 1, xx_] = [*(hexs("6a58a8")[0] if rs.rand() < 0.6 else MORRO[3]), 255]
    for xx_ in range(max(0, l0), min(W, l1)):
        if im[cy_ - 1, xx_, 3] == 0 and im[cy_, xx_, 3]: im[cy_, xx_] = [*hexs("5a4c98")[0], 255]
# névoa violeta rasa no pé dos morros
nv = np.clip(1 - np.abs(y - (H - 6)) / 7, 0, 1) * (0.5 + 0.5 * fbm(x / 30, y / 4, 1705, 3))
pinta(im, m & (nv > 0.42 + (fbm(x / 6, y * 0, 1707, 2) - 0.5) * 0.25), dith2(nv * 0.6, hexs("161c34 1e2442 282c50"), 0.12))
P.camada("morros", im, -300, Y0, 0.1, 0.3, -94, ext=130)

# ================================================================ 5. savana distante (acácias pequenas, arbustos) + pantera longe
W, H = 660, 62; Y0 = -164; x, y = malha(W, H); X0 = -330
lt = (H - 12) + 2.0 * np.sin(np.arange(W) / 37) + 1.5 * fbm(np.arange(W) / 9, np.zeros(W), 1801, 2)
im = touceiras(W, H, lt, 1803, 0.8, (1.5, 4), 0.5, CAPIM_L, True, 0.44, None, 0.25)
for (cx_, larg_, alt_, sd) in [(70, 44, 36, 1811), (560, 36, 30, 1813), (395, 26, 22, 1815)]:   # acácias médias e pequenas
    by = int(lt[cx_]) + 2; topo_ = by - alt_
    sub, ln, cp = acacia_rica(W, H, cx_, by, topo_, larg_, max(4, larg_ * 0.13), sd, tronco=1.2, forte=0.7)
    im = sobre(im, sub)
for (cx_, r) in [(180, 6), (250, 4), (470, 5), (620, 7), (20, 5), (320, 3)]:                  # arbustos redondos
    by = lt[cx_] + 1; mm = (np.hypot((x - cx_) / r, (y - by) / (r * 0.55)) < 1 + (fbm(x / 2, y / 2, 1820 + cx_, 2) - 0.5) * 0.5) & (y < by + 2)
    pinta(im, mm, dith(0.3 + (fbm(x / 2, y / 2, 1830, 2) - 0.5) * 0.4, CAPIM_L[0:5]))
    pinta(im, mm & ~np.roll(mm, 1, 0), RIM[0])
P.camada("savana_longe", im, X0, Y0, 0.18, 0.4, -93, ext=120)
LT_LONGE = lt.copy()

# a pantera mais distante rondando para a esquerda (pés no capim da savana distante)
ESC_L = 0.72; NQ = 12
Q = [pantera_andando(k / NQ, ESC_L, piscar=(k == 7))[:, ::-1] for k in range(NQ)]
hq = Q[0].shape[0]; wq = Q[0].shape[1]
P.anim("pantera_longe", Q, 6, [(150, Y0 + int(lt[480]) - (hq - 2) + 1, 0)], 0.18, 0.4, -92)
anda(P, -7.8 * ESC_L, -528, 285)          # trajeto longo: pelo menos 15 s com o palco vazio entre duas passagens (gerar_fauna.trajeto)
# touceiras na frente das patas dela
lt2 = lt + 1.5
fr = touceiras(W, H, lt2, 1841, 1.1, (1, 3.2), 0.5, CAPIM_L, False, 0.42)
fr[np.arange(H)[:, None] < (lt2[None, :] - 4)] = 0
P.camada("savana_longe_frente", fr, X0, Y0, 0.18, 0.4, -91, ext=120)

# ================================================================ 6. capim do meio: touceiras altas, arbustos com olhos, a pantera rondando
W, H = 740, 46; Y0 = -142; X0 = -370; x, y = malha(W, H)
lt = (H - 10) + 2.5 * np.sin(np.arange(W) / 53 + 1) + 2 * fbm(np.arange(W) / 11, np.zeros(W), 1901, 2)
im = touceiras(W, H, lt, 1903, 1.0, (2.5, 7), 0.5, CAPIM_L, True, 0.27, None, 0.12)
ARB = [(120, 13, 8), (560, 15, 9), (330, 9, 6)]                    # arbustos escuros (dois guardam olhos)
for (cx_, r, rh) in ARB:
    by = lt[cx_] + 2
    a_ = np.arctan2(y - by, x - cx_)
    mm = (np.hypot((x - cx_) / r, (y - by) / rh) < 1 + (fbm(a_ * 3 + 5, a_ * 0, 1910 + cx_, 3) - 0.5) * 0.6) & (y < by + 3)
    g = fbm(x / 2.5, y / 2, 1920, 2)
    pinta(im, mm, dith(0.12 + (g - 0.5) * 0.4, CAPIM[0:5]))
    pinta(im, mm & ~np.roll(mm, 1, 0), dith(np.full((H, W), 0.5), RIM[0:3]))
    pinta(im, mm & (g > 0.66) & ~np.roll(mm & (g > 0.66), 1, 0), CAPIM[5])
pd = pedras(W, H, [(250, lt[250] + 1, 7, 4), (262, lt[262] + 2, 4, 3), (640, lt[640] + 1, 9, 5)], 1930)
im = sobre(im, pd)
P.camada("capim_meio", im, X0, Y0, 0.3, 0.55, -90, ext=110)
LT_MEIO = lt.copy()

Q = [pantera_andando(k / NQ, 1.0, piscar=(k == 3)) for k in range(NQ)]
hq = Q[0].shape[0]; wq = Q[0].shape[1]
P.anim("pantera", Q, 6, [(-120, Y0 + int(lt[250]) - (hq - 2) + 1, 0)], 0.3, 0.55, -89)
anda(P, 7.8, -645, 314)
lt2 = lt + 2.0
fr = touceiras(W, H, lt2, 1941, 1.2, (1.5, 4.5), 0.55, CAPIM_L, True, 0.25, None, 0.12)
fr[np.arange(H)[:, None] < (lt2[None, :] - 6)] = 0
P.camada("capim_meio_frente", fr, X0, Y0, 0.3, 0.55, -88, ext=110)

# olhos que se abrem no escuro dos arbustos, piscam e somem
def olhos_mato(n=48):
    Q = []
    for q in range(n):
        im = vazio(7, 3)
        if 8 <= q < 32 and q not in (19, 20):
            k = 1 if q in (8, 31) else 0                             # abrindo / fechando: só meio olho
            for ex in (1, 5):
                im[1, ex] = [*OLHO[3 - k], 255]
                if not k: im[1, ex + (1 if ex == 1 else -1)] = [*OLHO[1], 255]
            if not k:
                for ex in (1, 5): im[0, ex] = [*OLHO[0], 255]
        Q.append(im)
    return Q
P.anim("olhos_mato", olhos_mato(), 8, [(X0 + 120 - 3, Y0 + int(lt[120]) - 4, 0), (X0 + 560 - 3, Y0 + int(lt[560]) - 5, 27)], 0.3, 0.55, -89)

# espírito de luz: uma bolinha violeta que flutua devagar sobre o capim, com rastro de faíscas
def espirito(n=24):
    Q = []; w, h = 15, 22; x, y = malha(w, h)
    for q in range(n):
        im = vazio(w, h); tp = 2 * np.pi * q / n
        cy = 9 + 2.0 * np.sin(tp); cx = 7 + 0.8 * np.sin(tp * 2)
        d = np.hypot(x - cx, y - cy)
        pinta(im, (d < 3.6) & (bayer(h, w) < np.clip(1.2 - d / 3.6, 0, 1) * 0.8), VIOLETA[2])
        pinta(im, d < 1.9, VIOLETA[3]); pinta(im, d < 1.0, VIOLETA[4])
        rs = np.random.RandomState(q)
        for k in range(4):                                            # faíscas caindo atrás
            fy_ = int(cy + 3 + ((q * 1.5 + k * 5) % 10)); fx_ = int(cx + np.sin(tp + k * 2) * 2.5)
            if 0 <= fy_ < h and 0 <= fx_ < w and rs.rand() < 0.8: im[fy_, fx_] = [*VIOLETA[2 + (k % 2)], 255]
        Q.append(im)
    return Q
P.anim("espirito", espirito(), 8, [(60, -150, 0)], 0.3, 0.55, -88)
anda(P, -3.2, -400, 360)

# ================================================================ 7. frente: capim alto da beira da arena, a grande acácia e o morrote de pedras
W, H = 1000, 224; X0, Y0 = -500, -300; x, y = malha(W, H)
LX = lambda X: int(X - X0); LY = lambda Yw: int(Yw - Y0)
lt = LY(-97) + 3.0 * np.sin(np.arange(W) / 41) + 2.5 * fbm(np.arange(W) / 13, np.zeros(W), 2001, 3)
im = vazio(W, H)
# a grande acácia (lado esquerdo), com um galho baixo e grosso onde a pantera descansa
CXA = LX(-178)
GB = (CXA + 1, LY(-126), CXA + 58, LY(-133), 2.4)
im, ln, cp = acacia_rica(W, H, CXA, LY(-86), LY(-214), 186, 22, 2011, tronco=3.6, galho_baixo=GB)
# morrote de matacões (lado direito), com uma acácia menor atrás
sub, ln2, cp2 = acacia_rica(W, H, LX(262), LY(-120), LY(-184), 88, 11, 2021, tronco=1.8, forte=0.8); im = sobre(im, sub)
pd = pedras(W, H, [(LX(212), LY(-104), 22, 14), (LX(246), LY(-118), 19, 17), (LX(280), LY(-102), 26, 13),
                    (LX(232), LY(-138), 11, 9), (LX(318), LY(-96), 15, 8), (LX(176), LY(-94), 10, 6)], 2031)
im = sobre(im, pd)
pd2 = pedras(W, H, [(LX(-262), LY(-92), 12, 6), (LX(-112), LY(-91), 7, 4), (LX(410), LY(-93), 14, 7), (LX(-400), LY(-94), 16, 8)], 2041)
im = sobre(im, pd2)
gr = touceiras(W, H, lt, 2051, 1.3, (4, 12), 0.45, CAPIM, True, 0.22, None, 0.2)
gr[np.arange(H)[:, None] < (lt[None, :] - 16)] = 0
im = sobre(im, gr)
pinta(im, y >= H - 2, CAPIM[1])
P.camada("frente", im, X0, Y0, 0.5, 1.0, -60)

# a pantera deitada no galho baixo: acha o topo do galho e assenta a barriga nele
col = GB[0] + 34
lin_ = np.where(ln[LY(-142):LY(-116), col])[0]
topo_g = int(lin_.min()) + LY(-142)
NQd = 16
Qd = [pantera_deitada(k / NQd, piscar=(k in (9, 10)), olhar=0.0) for k in range(NQd)]
P.anim("pantera_galho", Qd, 5, [(X0 + col - 12 - 17, Y0 + topo_g - 15 + 1, 0)], 0.5, 1.0, -59)

# capim balançando na beira da arena (rajadas de vento correndo pela faixa)
def capim_vento(n=8, w=1000, h=26):
    Q = []
    for q in range(n):
        lt_ = (h - 7) + 1.5 * np.sin(np.arange(w) / 29) + 1.5 * fbm(np.arange(w) / 9, np.zeros(w), 2101, 2)
        fase = lambda bx: np.sin(2 * np.pi * q / n - bx / 46) * (0.6 + 0.4 * np.sin(bx / 130))
        im = touceiras(w, h, lt_, 2103, 1.5, (4, 14), 0.25, CAPIM, True, 0.22, fase, 0.2)
        im[np.arange(h)[:, None] < (lt_[None, :] - 18)] = 0
        Q.append(im)
    return Q
P.anim("capim_vento", capim_vento(), 7, [(-500, -96, 0)], 0.5, 1.0, -38)

# ================================================================ 8. chão: terra batida da savana, capim baixo, pedras e o anel de pedras com glifos de garra
X, Z, f, yy = plano(); rs = np.random.RandomState(23)
n1 = fbm(X / 120, Z / 120, 2201, 4); n2 = fbm(X / 16, Z / 22, 2203, 3); n3 = fbm(X / 45, Z / 60, 2205, 3)
n4 = fbm(X / 6, Z / 9, 2207, 2)
R = np.hypot(X, Z); A = np.arctan2(Z, X)
# terra: mais clara e lisa no meio (gasta pelas lutas), tufos de capim baixo crescendo pra fora
gasto = np.exp(-np.hypot(X / 330, Z / 260) ** 2)
v = 0.30 + (n1 - 0.5) * 0.30 + (n2 - 0.5) * 0.16 + gasto * 0.10 - np.clip(-Z, 0, 200) / 900 + np.clip(Z - 450, 0, 300) / 2200
# manchas calmas de terra (mais úmida / mais seca) para o meio não ficar liso
manch = fbm(X / 34, Z / 46, 2209, 3)
v = v + np.where(manch > 0.62, -0.035, 0) + np.where(manch < 0.33, 0.03, 0)
base = dith2(v, TERRA[1:11], 0.22)
# rachaduras finas da terra seca
rach = linha(fbm(X / 70, Z / 90, 2211, 3) - 0.5, 0.55) & (n4 > 0.35)
base[rach] = TERRA[1]
base[np.roll(rach, 1, 0) & ~rach & (n2 > 0.45)] = TERRA[5]
# capim baixo: manchas que engrossam nas bordas e no fundo
capim_m = (n3 + np.clip((np.abs(X) - 260) / 420, 0, 0.5) + np.clip((Z - 420) / 600, 0, 0.35) - gasto * 0.35)
base[capim_m > 0.62] = dith(0.20 + (n4 - 0.5) * 0.3 + (n2 - 0.5) * 0.15, hexs("0b0c16 10121e 141826 191e2e 1e2636"))[capim_m > 0.62]
# rastro de patas: uma pantera passou pela arena (pegadas afundadas, a borda de trás pega a luz)
for k in range(30):
    u = k / 29; tx = -900 + 1800 * u; tz = 640 - 820 * u + 120 * np.sin(u * 3.0)
    dxu, dzu = 1800, -820 + 360 * np.cos(u * 3.0); L = np.hypot(dxu, dzu); nx, nz = -dzu / L, dxu / L
    ld = 6.0 if k % 2 else -6.0
    for (ox, oz, rx, rz) in [(0, 0, 3.6, 2.8), (3.8, 3.2, 1.2, 1.1), (5.0, 0.6, 1.2, 1.1), (4.4, -2.2, 1.2, 1.1), (2.0, 4.6, 1.1, 1.0)]:
        cx_ = tx + nx * ld + dxu / L * ox - nx * (oz - 1); cz_ = tz + nz * ld + dzu / L * ox - nz * (oz - 1)
        pm = np.hypot((X - cx_) / rx, (Z - cz_) / rz) < 1
        if not pm.any(): continue
        base[pm] = TERRA[1]; base[np.roll(pm, 1, 0) & ~pm] = TERRA[0]; base[np.roll(pm, -1, 0) & ~pm] = TERRA[7]
# touceiras de capim baixo (lâminas em pé na tela; tamanho segue a perspectiva da linha)
for k in range(5200):
    c0 = rs.randint(0, 1520); r0 = rs.randint(2, 116)
    dens = capim_m[r0, c0] - 0.5 + rs.uniform(-0.12, 0.12)
    if dens < 0.1 or (gasto[r0, c0] > 0.5 and rs.rand() < 0.9): continue
    fr_ = f[r0, 0]; hb = (2.0 + rs.rand() * 5.0) * fr_ * (0.7 + dens)
    for b_ in range(rs.randint(3, 6)):
        bx = c0 + rs.uniform(-2.5, 2.5) * fr_; ln_ = rs.uniform(-0.6, 0.6) * hb; hh = hb * rs.uniform(0.6, 1.0)
        cor = CAPIM[rs.randint(3, 8)]
        for j in range(int(hh) + 1):
            t = j / max(hh, 1); px = int(round(bx + ln_ * t * t)) % 1520; py = r0 - j
            if py < 0: break
            base[py, px] = RIM[1 + int(rs.rand() < 0.3)] if (j == int(hh) and rs.rand() < 0.3) else cor
    base[r0, max(0, c0 - 2):c0 + 3] = CAPIM[1]
# detalhe calmo no meio gasto: touceirinhas baixas e escuras, cascalho miúdo (sem brilho, não briga com os lutadores)
for k in range(2600):
    c0 = rs.randint(0, 1520); r0 = rs.randint(3, 116)
    if gasto[r0, c0] < 0.35 or rs.rand() > 0.55: continue
    fr_ = f[r0, 0]
    if rs.rand() < 0.45:                                           # touceirinha: 2-4 lâminas curtas
        hb = (1.2 + rs.rand() * 2.2) * fr_
        for b_ in range(rs.randint(2, 5)):
            bx = c0 + rs.uniform(-1.8, 1.8) * fr_; ln_ = rs.uniform(-0.7, 0.7) * hb
            cor = CAPIM[rs.randint(1, 4)]
            for j in range(int(hb) + 1):
                t = j / max(hb, 1); px = int(round(bx + ln_ * t * t)) % 1520; py = r0 - j
                if py >= 0: base[py, px] = cor
        base[r0, max(0, c0 - 1):c0 + 2] = TERRA[1]
    else:                                                          # cascalho: 1-3 pedrinhas de 1-2 px
        for b_ in range(rs.randint(1, 4)):
            px = int(c0 + rs.uniform(-3, 3) * fr_) % 1520; py = int(np.clip(r0 + rs.uniform(-1, 1), 1, 115))
            base[py, px] = TERRA[7 + rs.randint(0, 2)]
            if rs.rand() < 0.5 and px + 1 < 1520: base[py, px + 1] = TERRA[6]
            base[min(115, py + 1), px] = TERRA[1]
# pedrinhas soltas
for k in range(140):
    px_, pz_ = rs.uniform(-1100, 1100), rs.uniform(-150, 720); rr = rs.uniform(4, 11)
    if np.hypot(px_, pz_) < 210 and rs.rand() < 0.8: continue
    pm = np.hypot((X - px_) / rr, (Z - pz_) / (rr * 0.8)) < 1
    if not pm.any(): continue
    base[pm] = dith(0.35 + (n4 - 0.5) * 0.5 - (Z - pz_) / rr * 0.1, PEDRA[1:8])[pm]
    base[pm & ~np.roll(pm, 1, 0)] = RIM[1]
    base[np.roll(pm, -1, 0) & ~pm] = TERRA[0]
# ---- o anel de pedras (marco do plano místico): lajes chatas em volta da arena, cada uma com um glifo de garra
RA = 172
NL = 14
ka = A * NL / (2 * np.pi); ki = np.round(ka).astype(int) % NL; setor = (ka - np.round(ka)) * (2 * np.pi / NL) * R
laje = (np.abs(R - RA) < 13) & (np.abs(setor) < 27 + (n2 - 0.5) * 6)
base[laje] = dith(0.42 + (n4 - 0.5) * 0.4 + (n2 - 0.5) * 0.2 + (Z < 0) * -0.06, PEDRA[1:10])[laje]
base[laje & ~np.roll(laje, 1, 0)] = PEDRA[8]
base[np.roll(laje, -1, 0) & ~laje] = TERRA[0]
base[laje & ~np.roll(laje, -1, 0)] = PEDRA[1]
# pedrinhas menores no anel de dentro
lajinha = (np.abs(R - 74) < 6) & (np.abs(((A * 9 / (2 * np.pi)) - np.round(A * 9 / (2 * np.pi))) * (2 * np.pi / 9) * R) < 14)
base[lajinha] = dith(0.36 + (n4 - 0.5) * 0.4, PEDRA[1:9])[lajinha]
base[lajinha & ~np.roll(lajinha, 1, 0)] = PEDRA[7]
# glifos (o "sulco" que acende em 4 níveis): em cada laje, três riscos de garra inclinados (alternando o lado)
# ou um olho felino (amêndoa com pupila em fenda); no anel de dentro, pontos; no meio, três rasgos de garra enormes
dr = R - RA
lado = np.where(ki % 2 == 0, 1.0, -1.0)
garra = np.zeros_like(laje)
for o in (-9, 0, 9):
    garra |= linha(setor - o - dr * 0.55 * lado, 0.55) & (np.abs(dr) < 8.5 - np.abs(o) * 0.25)
olho = (np.abs(setor) / 13 + (dr / 7) ** 2 < 1) & (np.abs(setor) / 11 + (dr / 5.6) ** 2 >= 1)
olho |= (np.abs(setor) < 1.4) & (np.abs(dr) < 5)
glifo = laje & np.where(ki % 3 == 1, olho, garra)
glifo |= lajinha & (np.hypot(((A * 9 / (2 * np.pi)) - np.round(A * 9 / (2 * np.pi))) * (2 * np.pi / 9) * R, R - 74) < 2.2)
# rasgos de garra no meio da arena (três sulcos curvos, cortando a terra de lado a lado)
rasgo = np.zeros_like(laje)
for o in (-20, 0, 20):
    c_ = X * 0.94 - Z * 0.34 - o - 0.0012 * (Z + X * 0.3) ** 2 * 0.0
    larg_r = 1.1 * np.clip(1 - np.abs(X * 0.34 + Z * 0.94) / (130 - abs(o) * 1.2), 0, 1)
    rasgo |= linha(c_, larg_r) & (larg_r > 0.25) & (R < RA - 18)
# veios de luz que ligam o anel ao meio (rachaduras irregulares)
veio = linha(fbm(X / 40, Z / 40, 2231, 3) - 0.5, 0.5) & (np.abs(R - 122) < 34) & (fbm(X / 25, Z / 25, 2233, 2) > 0.48)
veio |= linha(R - RA - 17, 0.5) & (fbm(A * 8, A * 0, 2235, 2) > 0.45)
sulco = glifo | rasgo | veio
base[rasgo & ~sulco] = TERRA[0]
qs = []
for k, cor in enumerate(hexs("0c0a16 3a1c6e 8a4ae0 eadcff")):
    b = base.copy(); b[sulco] = cor
    if k >= 2:                                                       # brilho escorrendo do sulco para a terra em volta
        hal = (np.roll(sulco, 1, 0) | np.roll(sulco, -1, 0) | np.roll(sulco, 1, 1) | np.roll(sulco, -1, 1)) & ~sulco
        b[hal & (bayer(116, 1520) < (0.35 if k == 2 else 0.7))] = VIOLETA[1 if k == 2 else 2]
    qs.append(b)
P.chao(qs)

# luz violeta da aurora deitada na terra do fundo (pulso aditivo bem fraco, respira com o céu)
W, H = 1000, 34; x, y = malha(W, H)
g = (0.6 + 0.4 * fbm(x / 80, y * 0, 2301, 3, W // 80)) * np.clip(1 - y / H, 0, 1) ** 1.6
im = vazio(W, H); pinta(im, g > 0.22 + (fbm(x / 5, y * 0, 2303, 2, W // 5) - 0.5) * 0.2, dith2(g, hexs("0e0a1e 160e2c 1e123a"), 0.1))
P.pulso("luz_chao", im, [(-500, -76)], 0.5, 1.0, -39, 0.2, 0.8, 5.3)

# ---- vagalumes = pólen luminoso violeta no capim; brilhos = estrelas que faíscam
P.tex("vagalume.png", np.concatenate([np.dstack([np.full((3, 3, 3), c, np.uint8), a]) for c, a in [
    (VIOLETA[4], np.array([[0, 255, 0], [255, 255, 255], [0, 255, 0]], np.uint8)),
    (VIOLETA[3], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (VIOLETA[2], np.array([[0, 0, 0], [0, 255, 0], [0, 0, 0]], np.uint8)),
    (VIOLETA[1], np.zeros((3, 3), np.uint8))]], 1))
br = vazio(35, 7)
for q, raio_ in enumerate([1, 2, 3, 2, 0]):
    if raio_ == 0: continue
    for d in range(-raio_, raio_ + 1):
        for (xx_, yy_) in ((3 + d, 3), (3, 3 + d)):
            br[yy_, q * 7 + xx_] = [*(hexs("f4eaff")[0] if abs(d) < raio_ else hexs("9a86e0")[0]), 255]
    br[3, q * 7 + 3] = [255, 255, 255, 255]
P.tex("brilho.png", br)
P.l["vagalumes"] = [{"area": [-330, -118, 260, 26], "qtd": 5, "f": 0.5, "fy": 1.0, "z": -55},
                    {"area": [80, -118, 260, 26], "qtd": 5, "f": 0.5, "fy": 1.0, "z": -55},
                    {"area": [-300, -128, 600, 20], "qtd": 6, "f": 0.3, "fy": 0.55, "z": -87}]
rs = np.random.RandomState(31)
P.l["brilhos"] = [[int(rs.uniform(-240, 236)), int(-232 + rs.rand() ** 1.4 * 80)] for _ in range(16)]
P.fim()

"""(19/12) Palcos de deserto da Ruína Arcana: dunas, salao, tempestade. Tudo desenhado em código (original).
Formato: ver scripts/cenario_pixel.gd (camadas com paralaxe f/fy, chão 1520x116 com 4 quadros de runas).
uso: python gerar_desertos.py <pasta assets/cenarios> [dunas,salao,tempestade]"""
import sys, os, json
sys.path.insert(0, r"C:\home\ruina\pylib")
import numpy as np
from PIL import Image

DEST = sys.argv[1]
SO = sys.argv[2].split(",") if len(sys.argv) > 2 else ["dunas", "salao", "tempestade"]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def hexs(s): return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)


def dith(v, ramp, forca=0.8):
    """valor 0..1 -> cor da rampa, com pontilhado 4x4 nas passagens"""
    h, w = v.shape; b = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    n = len(ramp) - 1
    i = np.clip(np.floor(np.clip(v, 0, 1) * n + 0.5 + (b - 0.5) * forca), 0, n).astype(int)
    return ramp[i]


def ruido(x, y, seed, px=0):
    """ruído de valor suave; px>0 = repete a cada px células em x"""
    r = np.random.RandomState(seed).rand(257, 257)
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


class Palco:
    def __init__(s, id_, nome, ordem, fundo, luz):
        s.d = f"{DEST}/{id_}/"; os.makedirs(s.d, exist_ok=True)
        json.dump({"nome": nome, "ordem": ordem}, open(s.d + "info.json", "w", encoding="utf-8"), ensure_ascii=False)
        s.l = {"cam0": [0, -101], "fundo_rgb": fundo, "luz": luz, "camadas": [], "animados": [], "ruinas_f": 0.5,
               "brilhos": [], "vagalumes": []}

    def tex(s, nome, im): Image.fromarray(im).save(s.d + nome, optimize=True)

    def camada(s, nome, im, x, y, f, fy, z, vel=None):
        s.tex(nome + ".png", im)
        c = dict(nome=nome, tex=nome + ".png", pos=[x, y], f=f, fy=fy, z=z)
        if vel is not None: c["vel"] = vel
        s.l["camadas"].append(c)

    def anim(s, nome, quadros, fps, x, y, f, fy, z):
        s.tex(nome + ".png", np.concatenate(quadros, 1))
        s.l["animados"].append(dict(tex=nome + ".png", quadros=len(quadros), fps=fps, pos=[x, y], f=f, fy=fy, z=z, fase=0))

    def chao(s, quadros):
        s.tex("chao.png", np.concatenate(quadros, 0))
        s.l["chao"] = dict(tex="chao.png", x0=-760, y0=-76, h=116, quadros=4, E=152.0, D=700.0, z=-40)

    def fim(s): json.dump(s.l, open(s.d + "layout.json", "w"), indent=1); print("OK", s.d)


# ---------------------------------------------------------------- chão em perspectiva
def plano():
    c, r = malha(1520, 116); y = -76 + r; f = (y + 152) / 152
    return (c - 760) / f, (1 / f - 1) * 700, f, y


def linha(campo, larg):
    """linha de espessura constante em pixels onde campo = 0"""
    gy, gx = np.gradient(campo); return np.abs(campo) / (np.hypot(gx, gy) + 1e-6) < larg


def areia_solta(base, X, Z, y, cores, seed, dens, extra=0):
    """areia soprada sobre a pedra: línguas compridas na direção do vento, com borda pontilhada. Devolve a máscara coberta"""
    h, w = X.shape; b = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    n = fbm(X / 170 + Z / 260, Z / 30, seed, 4); g = fbm(X / 420, Z / 160, seed + 7, 3)
    c = (n - 0.5) * 1.5 + (g - 0.5) * 1.5 + dens + extra
    m = c > 0.28 + (b - 0.5) * 0.42
    base[m] = dith(0.25 + (c - 0.2) * 0.9, cores)[m]
    return c > 0.42


def runas(X, Z):
    """círculo de runas original: dois anéis, raios curtos e losangos"""
    R = np.hypot(X, Z); A = np.arctan2(Z, X)
    m = linha(R - 178, 0.75) | linha(R - 150, 0.6) | linha(R - 60, 0.6)
    k = A * 12 / (2 * np.pi); setor = (k - np.round(k)) * (2 * np.pi / 12) * R
    m |= linha(setor, 0.6) & (R > 150) & (R < 178) & (np.round(k).astype(int) % 2 == 0)
    k2 = A * 4 / (2 * np.pi) + 0.5; s2 = (k2 - np.round(k2)) * (2 * np.pi / 4) * R
    m |= linha(np.abs(s2) * 1.2 + np.abs(R - 105) - 34, 0.6)
    return m


def duna_layer(W, H, lista, luz, som, seed, ond=0.0):
    """dunas com crista em S: lado do vento claro, lado de sotavento escuro, base some na névoa (última cor da rampa)"""
    im = vazio(W, H); x, y = malha(W, H)
    nz = (fbm(x / 60, y / 60, seed) - 0.5)
    for (px, py, wl, wr, cur) in lista:
        h = H - py
        s = np.where(x < px, (px - x) / wl, (x - px) / wr)
        topo = py + h * np.where(x < px, s ** 1.25, s ** 0.8) + nz[H // 2][None, :] * 5
        m = (y >= topo) & (s < 1.2)
        t = np.clip((y - py) / h, 0, 1)
        crista = px + cur * np.sin(t * 5.2) * t ** 0.6 + wr * 0.22 * t
        claro = x < crista + nz * 8
        rip = np.sin((y - topo) * 1.1 + x * 0.10 + nz * 22) * ond * (1 - t)
        a = dith(t * 1.02 + nz * 0.25 + rip, luz); b = dith(t * 0.95 + nz * 0.2, som)
        pinta(im, m, np.where(claro[..., None], a, b))
        fio = m & (np.abs(x - crista - nz * 8) < 0.7) & (t < 0.6)          # fio de luz na crista
        pinta(im, fio, luz[0])
        pinta(im, m & (y - topo < 1.0) & (x < px + 1), luz[0])
    return im


def areia_vento(w, h, cores, seed, dens):
    """faixa de areia soprada, repete em x"""
    x, y = malha(w, h); im = vazio(w, h)
    n = fbm(x / 64, y / 5, seed, 3, w // 64); env = np.sin(np.pi * y / h)
    b = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    v = (n - 0.5) * 2.4 * env * dens
    pinta(im, v > 0.35 + b * 0.5, cores[0]); pinta(im, v > 0.62 + b * 0.5, cores[-1])
    return im


# ================================================================ 1. MAR DE DUNAS
def dunas():
    P = Palco("dunas", "O NINHO DO VERME", 6, [214, 150, 100], [255, 232, 206])
    ceu = hexs("8a4a3c a05a42 b66c4a c98054 d99762 e6ae76 f0c48e f6d6a8 fae4c0")
    x, y = malha(520, 300)
    v = (y / 255) ** 1.15 + (fbm(x / 130, y / 26, 3) - 0.5) * 0.16
    d = np.hypot(x - 338, y - 178)                                            # sol enorme, velado pela poeira
    v = v + 0.30 * np.exp(-np.maximum(d - 46, 0) / 34)
    im = dith(v, ceu)
    im[d < 46] = dith(np.full(d.shape, 1.0) - (y - 132) / 500, hexs("f6d6a8 fdeccb fff6e0"))[d < 46]
    faixa = (d < 46) & (fbm(x / 50, y / 3.2, 9) > 0.60 - (y - 178) / 260)      # poeira cruzando o disco
    im[faixa] = hexs("f0c48e")[0]
    P.camada("ceu", im, -260, -320, 0.03, 0.10, -100)
    # torres-lâmina colossais no horizonte, quase apagadas pela névoa
    W, H = 600, 170; im = vazio(W, H); x, y = malha(W, H)
    for (cx, alt, b, t, inc) in [(150, 150, 30, 11, 5), (196, 104, 19, 8, 3), (112, 78, 14, 6, 2), (470, 62, 18, 8, -2)]:
        u = np.clip((H - y) / alt, 0, 1); meio = cx + inc * u; larg = b + (t - b) * u ** 0.7
        m = (np.abs(x - meio) < larg) & (H - y < alt - np.clip((x - meio) * 0.7, -9, 9))
        nev = np.clip(1 - u * 0.95, 0, 1)
        a = dith(nev, hexs("c08660 cd966c dba97c e6bc90 f0cca0")); s = dith(nev, hexs("9c6450 ae755a c48a68 d8a47c e8bc90"))
        pinta(im, m, np.where((x > meio + larg * 0.15)[..., None], a, s))
        for k in range(3, int(alt / 18)):                                     # frisos horizontais
            pinta(im, m & (np.abs(H - y - k * 18) < 0.6) & (x < meio + larg * 0.15) & (u > 0.35), hexs("b87e60")[0])
    P.camada("torres", im, -300, -238, 0.10, 0.45, -96)
    P.camada("poeira_longe", areia_vento(512, 40, hexs("eabf92 f2d0a4"), 21, 0.9), 0, -126, 0.14, 0.5, -93, 6.0)
    luz = hexs("f4c890 e8b27a dda26c d89c6a dda674 e4b484"); som = hexs("94503c a35c44 b4704f c4865e d29c70 dfb082")
    da = duna_layer(640, 80, [(90, 26, 190, 120, 12), (560, 20, 200, 130, -12), (330, 34, 200, 150, 14)], luz, som, 31)
    x, y = malha(640, 80); pinta(da, (da[..., 3] == 0) & (y > 62 + 5 * np.sin(x / 47)), dith((y - 60) / 30, hexs("eec896 e8b883 e0aa74")))
    P.camada("dunas_a", da, -320, -136, 0.2, 0.7, -90)
    luz = hexs("f0b878 de9c5e cf8a50 c47e4a c4804e cc8c5a"); som = hexs("7a3a2e 88442f 985236 a86240 b87450 c68660")
    P.camada("dunas_b", duna_layer(700, 92, [(610, 14, 210, 120, 16), (60, 24, 120, 170, 14), (380, 44, 180, 120, -10)], luz, som, 47, 0.06), -350, -148, 0.34, 0.9, -80)
    # costelas de um colosso antigo, meio enterradas
    W, H = 340, 130; im = vazio(W, H); x, y = malha(W, H)
    osso = hexs("5a2e2c 8a5040 b87c58 dcae80 f4d6a6")
    for k, (cx, alt, r) in enumerate([(52, 70, 34), (92, 92, 42), (138, 108, 48), (186, 104, 47), (232, 84, 40), (272, 58, 30)]):
        t = np.clip((H - y) / alt, 0, 1); eixo = cx + r * np.sin(t * 2.05) ** 1.0 * 0.95 - 10 * t
        esp = 6.2 * (1 - t) ** 0.75 + 1.2
        m = (np.abs(x - eixo) < esp) & (H - y <= alt)
        u = (x - eixo) / esp
        pinta(im, m, dith(0.62 - u * 0.45 + (fbm(x / 7, y / 11, 60 + k) - 0.5) * 0.5, osso))
        pinta(im, (np.abs(np.abs(x - eixo) - esp) < 0.7) & (H - y <= alt), osso[0])
    P.camada("costelas", im, -316, -186, 0.5, 1.0, -62)
    luz = hexs("e8a866 d08a4c be7640 ae6838 a66236 a26036"); som = hexs("5e2a26 6c3228 7c3e2c 8c4a32 985436 a05c38")
    P.camada("dunas_c", duna_layer(780, 70, [(120, 18, 170, 190, 16), (690, 10, 260, 120, 18), (430, 46, 200, 160, 10)], luz, som, 71, 0.10), -390, -126, 0.5, 1.0, -60)
    P.camada("poeira_meio", areia_vento(512, 30, hexs("d89c62 f0c88c"), 22, 1.0), 0, -100, 0.55, 1.0, -55, 34.0)
    # algo enorme passa por baixo da areia ao longe
    Q = []; w, h = 220, 34; x, y = malha(w, h)
    for q in range(40):
        im = vazio(w, h)
        if q < 24:
            cx = 14 + q * 8.2; a = np.sin(np.pi * (q + 0.5) / 24)
            m = (h - y) < 11 * a * np.exp(-((x - cx) / np.where(x < cx, 40, 11)) ** 2)
            pinta(im, m, np.where((x > cx - 3)[..., None], dith(0.2 + (h - y) / 24, som), dith(1 - (h - y) / 13, luz)))
            n = np.random.RandomState(q).rand(h, w)
            pinta(im, (n < 0.5 * a * np.exp(-((x - cx + 4) / 13) ** 2 - ((h - y - 10) / 8) ** 2)), hexs("f4d09a")[0])
        Q.append(im)
    P.anim("vulto", Q, 8, 6, -108, 0.42, 1.0, -59)
    # chão: areia com ondas de vento e uma plataforma de pedra meio coberta
    X, Z, f, yy = plano(); R = np.hypot(X, Z)
    n = fbm(X / 120, Z / 120, 80); n2 = fbm(X / 34, Z / 34, 85, 3)
    onda = np.sin(Z / (9 + 9 * (f < 0.8)) + n * 13 + X / 70) * np.clip((f - 0.52) * 5, 0.15, 1)
    areia = hexs("6a3429 7c402d 8e4e34 a05e3c b47046 c88452 dc9c64 ecb47c")
    brilho = np.exp(-((X - 70) / 120) ** 2) * np.clip(1.9 - f * 2, 0, 1)          # reflexo do sol na areia
    sand = dith(0.30 + onda * 0.13 + (n - 0.5) * 0.38 + np.clip(0.57 - f, 0, 1) * 6.5 + brilho * 0.35, areia)
    pedra = hexs("2e1c26 3a242c 482e32 573a3a 684843")
    ang = np.arctan2(Z, X); anel = np.digitize(R, [60, 150, 178, 250, 330])
    nl = np.array([1, 8, 12, 16, 20, 24])[anel]; k = ang * nl / (2 * np.pi) + anel * 0.37; laje = np.floor(k).astype(int)
    tom = np.random.RandomState(5).rand(4096)[(laje * 31 + anel * 97) % 4096]
    st = dith(0.45 + (tom - 0.5) * 0.35 + (n2 - 0.5) * 0.6, pedra)
    junta = linha((k - np.round(k)) * 2 * np.pi / nl * R, 0.6) & (R > 60)
    for r0 in (60, 150, 178, 250, 330): junta |= linha(R - r0, 0.6)
    cob = n * 0.9 + n2 * 0.35 + np.clip((R - 175) / 230, -0.5, 1) * 0.75
    ped = (cob < 0.80) & (R < 352)
    base = np.where(ped[..., None], st, sand); base[ped & junta] = hexs("22141e")[0]
    borda = (cob >= 0.80) & (cob < 0.83) & (R < 352); base[borda] = hexs("dc9c64")[0]; sopro = base.copy(); cb = areia_solta(sopro, X, Z, yy, hexs("7c402d 94543a a8643e c07a4a"), 88, 0.02); base = np.where(ped[..., None], sopro, base)
    sulco = runas(X, Z) & ped & ~cb; qs = []
    for c in hexs("1c1018 a8542c f0943c ffe09a"):
        b = base.copy(); b[sulco] = c; qs.append(b)
    P.chao(qs)
    P.l["brilhos"] = [[-240, -140], [-190, -160], [-140, -150], [-96, -120], [40, -92], [210, -96]]
    P.fim()


# ================================================================ 2. SALÃO MONUMENTAL
def salao():
    P = Palco("salao", "O SALÃO DO SILÊNCIO", 7, [30, 24, 26], [255, 236, 214])
    x, y = malha(520, 300)
    im = dith((y / 250) ** 1.2 + (fbm(x / 110, y / 18, 4) - 0.5) * 0.15, hexs("b88a64 cfa277 e2bc8e f0d2a6 fae6c2 fff4dc"))
    P.camada("ceu", im, -260, -320, 0.03, 0.10, -100)
    luz = hexs("f6cf98 e6b67e dca872 dcaa78 e6ba8a"); som = hexs("9a604a ac7256 be8664 d09c76 e0b48c")
    P.camada("dunas", duna_layer(620, 70, [(330, 12, 150, 120, 10), (200, 30, 160, 130, 8), (470, 26, 150, 150, -8)], luz, som, 12), -310, -136, 0.2, 0.7, -90)
    W, H = 800, 300; x, y = malha(W, H); X = x - 400; Y = y - 300 + 64 - 124 + 0  # Y do mundo
    Y = y - 364; alt = -76 - Y                                                # alt = altura acima do horizonte
    ramp = hexs("140f14 1e161a 2a2022 382b2b 483836 5a4742 6e5850 866d60 a08672 bea287")
    gr = (fbm(x / 26, y / 26, 14) - 0.5); esc = (fbm(x / 4, y / 70, 15, 3) - 0.5)  # concreto: manchas + escorridos
    v = 0.16 + gr * 0.16 + esc * 0.12 + np.clip(alt, 0, 200) / 2400
    im = vazio(W, H); im[..., 3] = 255
    # nave: molduras trapezoidais recuando até a fenda
    meias = [196, 160, 128, 100, 74, 52]; alts = [400, 224, 204, 186, 168, 150]
    fora = np.abs(X) > 196
    for i, (b, a) in enumerate(zip(meias, alts)):
        larg = b - alt * 0.10
        m = (np.abs(X) < larg) & (alt < a)
        vv = 0.24 + i * 0.075 + gr * 0.14 + esc * 0.10 - np.clip(alt, 0, 200) / 1500
        v = np.where(m, vv + np.where(X > 0, 0.07, -0.03), v)
        v = np.where(m & (np.abs(X) > larg - 1.6), np.where(X > 0, 0.16 + i * 0.07, 0.40 + i * 0.09), v)
        v = np.where(m & (alt > a - 2), 0.08, v)
    # pilares-lâmina gigantes nos lados
    for cx, s in [(-262, 1), (262, -1), (-372, 1), (372, -1)]:
        w = 40 - alt * 0.06; u = (X - cx) / w; m = np.abs(u) < 1
        v = np.where(m, np.where(u * s > 0.35, 0.50, 0.27) + gr * 0.16 + esc * 0.16 - alt / 900, v)
        v = np.where(m & (np.abs(u) > 0.96), 0.05, v)
        v = np.where(m & (np.abs(u - 0.35 * s) < 0.02), 0.62, v)
        for hh in (34, 40, 118, 124): v = np.where(m & (np.abs(alt - hh) < 1), 0.08, v)
    # relevo: disco com raios (original) sobre a fenda e friso de cunhas
    rr = np.hypot(X, alt - 196); aa = np.arctan2(alt - 196, X)
    rel = (rr < 30) & (rr > 5); dente = (np.floor(aa * 24 / (2 * np.pi)) % 2 == 0)
    v = np.where(rel, np.where(dente, 0.50, 0.22) + gr * 0.1, v); v = np.where((np.abs(rr - 30) < 1.2) | (np.abs(rr - 15) < 0.8), 0.06, v)
    fr = (np.abs(X) > 60) & (np.abs(X) < 176) & (alt > 2) & (alt < 12) ; cun = ((np.abs(X) % 14) - 2) > (alt - 2) * 0.9
    v = np.where(fr & cun, v + 0.16, v)
    # feixe de luz atravessando o salão
    fx = X + alt * 0.62; feixe = (fx > -30) & (fx < 92) & (np.abs(X) < 400)
    v = v + np.where(feixe, 0.17 * np.clip(1.2 - np.abs(fx - 31) / 75, 0, 1), 0)
    im[..., :3] = dith(v, ramp)
    fenda = (np.abs(X) < 30 - alt * 0.10) & (alt < 136)
    im[fenda] = 0
    for s in (-1, 1):                                                          # batente iluminado
        bb = (np.abs(X - s * (33 - alt * 0.10)) < 3) & (alt < 139)
        pinta(im, bb, hexs("fbe2b8")[0] if s > 0 else hexs("8c6a56")[0])
    pinta(im, (np.abs(X) < 20) & (np.abs(alt - 137.5) < 2), hexs("6e5850")[0])
    P.camada("nave", im, -400, -364, 0.5, 1.0, -60)
    P.camada("poeira_fenda", areia_vento(512, 44, hexs("e6be90 fae6c2"), 23, 0.9), 0, -124, 0.22, 0.8, -86, 12.0)
    # panos longos pendurados
    for j, (px, w, h, cor) in enumerate([(-214, 26, 150, "3c1418 5a1c1e 7c2a26 a0402e c8643c"), (188, 26, 150, "3c1418 5a1c1e 7c2a26 a0402e c8643c")]):
        Q = []; x, y = malha(w + 12, h); r = hexs(cor)
        for q in range(8):
            b = np.sin(y / 24 - q * 2 * np.pi / 8) * (y / h) * 3.2; u = (x - 6 - w / 2 - b) / (w / 2)
            m = (np.abs(u) < 1) & (y < h - 8 - 7 * np.abs((u * 2) % 2 - 1)); im = vazio(w + 12, h)
            pinta(im, m, dith(0.42 + 0.28 * np.sin(u * 5 + y / 30 - q * np.pi / 4) + y / h * 0.15, r))
            pinta(im, m & (np.abs(np.abs(u) - 0.72) < 0.06), hexs("d89a50")[0])
            d = np.hypot((x - 6 - w / 2 - b), y - 62); pinta(im, m & (np.abs(d - 7) < 0.9), hexs("e8b060")[0])
            pinta(im, m & (np.abs(u) > 0.93), r[0]); Q.append(im)
        P.anim(f"pano_{j}", Q, 6, px - 6, -262, 0.5, 1.0, -58)
    # braseiros baixos de pedra
    Q = []; w, h = 44, 62; x, y = malha(w, h)
    for q in range(6):
        im = vazio(w, h); c = np.abs(x - 22)
        pinta(im, (c < 6 + (y - 44) * 0.5) & (y > 44), dith(0.5 - (x - 22) / 30, hexs("161014 2a2022 483836 6e5850")))
        pinta(im, (y > 32) & (y < 45) & (c < 19 - (y - 32) * 0.7), dith(0.55 - (x - 22) / 34 , hexs("161014 2a2022 483836 6e5850 a08672")))
        alt_f = 26 + 4 * np.sin(q * 2.1 + x * 0.7) - c * c * 0.16; hh = 33 - y; m = (hh > 0) & (hh < alt_f) & (c < 13)
        pinta(im, m, dith(1 - hh / np.maximum(alt_f, 1) + 0.12 * np.sin(y * 0.6 + q * 2 * np.pi / 6 + x * .5), hexs("7c2a1c c8501e f08c2c ffcc5c fff2b4")))
        Q.append(im)
    for j, px in enumerate((-330, 290)): P.anim(f"braseiro_{j}", Q, 9, px, -122, 0.7778, 1.0, -35)
    # chão: lajes enormes polidas, com a luz da fenda refletida
    X, Z, f, yy = plano(); R = np.hypot(X, Z); n = fbm(X / 70, Z / 70, 90); n2 = fbm(X / 9, Z / 30, 92, 3)
    lx = np.floor(X / 130 + 0.5); lz = np.floor(Z / 130 + 0.5); tom = np.random.RandomState(8).rand(4096)[((lx * 37 + lz * 101).astype(int)) % 4096]
    v = 0.26 + (tom - 0.5) * 0.12 + (n - 0.5) * 0.26 + (n2 - 0.5) * 0.10
    refl = np.exp(-(X / (46 + (f - 0.5) * 120)) ** 2) * np.clip(1.25 - (f - 0.5) * 0.95, 0, 1)
    v = v + refl * 0.42
    piso = hexs("171116 221a1e 2f2526 3e3230 50423c 68564b 86705e aa9076 d4b890")
    base = dith(v, piso)
    j = linha(X / 130 + 0.5 - np.round(X / 130 + 0.5), 0.55) | linha(Z / 130 + 0.5 - np.round(Z / 130 + 0.5), 0.55)
    base[j] = dith(v - 0.16, piso)[j]
    sand = areia_solta(base, X, Z, yy, hexs("5c4436 7a5a44 98745a b89070"), 95, -0.02, np.clip((np.abs(X) - 220) / 500, 0, 0.45))
    sulco = runas(X, Z) & ~sand; qs = []
    for c in hexs("120c10 8c4c2c e08a3c ffe6aa"):
        b = base.copy(); b[sulco] = c; qs.append(b)
    P.chao(qs)
    P.l["brilhos"] = [[-36, -180], [34, -160], [60, -130], [-60, -120], [0, -270], [20, -100]]
    P.fim()


# ================================================================ 3. OLHO DA TEMPESTADE
def tempestade():
    P = Palco("tempestade", "O OLHO DA TEMPESTADE", 8, [44, 22, 30], [255, 214, 190])
    x, y = malha(520, 300); cx, cy = 258, 146
    dx, dy = (x - cx), (y - cy) * 2.1; r = np.hypot(dx, dy) + 1; a = np.arctan2(dy, dx)
    esp = a + 2.1 * np.log(r / 30)                                            # espiral de nuvens em volta do olho
    n = fbm(np.cos(esp) * 2.2 + 5 + r / 120, np.sin(esp) * 2.2 + 5 + r / 60, 5, 5)
    v = 0.30 + (n - 0.5) * 1.1 + 0.12 * np.sin(esp * 3 + n * 5) + 0.75 * np.exp(-(r / 52) ** 2)
    im = dith(v, hexs("1c0e1a 2a1420 3c1c26 52262a 6c332e 8a4632 aa603a cc8448 ecb468 fbe0a0"))
    P.camada("ceu", im, -260, -320, 0.03, 0.10, -100)
    # muralhas de areia que giram: duas faixas que rolam em sentidos diferentes
    for nome, h, yy, f, z, vel, cores, sd in [("muralha_a", 120, -176, 0.12, -95, 14.0, "2e1620 44202a 5e2e2e 7c4032 9c583a", 41), ("muralha_b", 92, -150, 0.26, -88, -24.0, "22101a 341822 4a2428 663430 84482f", 43)]:
        w = 1024; x, y = malha(w, h); im = vazio(w, h)
        n = fbm(x / 64, y / 46, sd, 5, w // 64)                                # nuvens de poeira em bolhas (ruído dobrado)
        bol = 1 - np.abs(2 * fbm(x / 32, y / 26, sd + 3, 4, w // 32) - 1) * 2.2
        topo = 46 * fbm(x / 128, y * 0 + 3, sd + 9, 2, w // 128)
        alt = y - topo - bol * 15 - (n - 0.5) * 34; bb = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
        pinta(im, alt > (bb - 0.5) * 7, dith(0.06 + bol * 0.55 + np.exp(-np.maximum(alt, 0) / 16) * 0.40 + (n - 0.5) * 0.5 - alt / 260, hexs(cores)))
        P.camada(nome, im, 0, yy, f, 0.6, z, vel)
    # relâmpagos dentro da muralha
    Q = []; w, h = 150, 130
    for q in range(36):
        im = vazio(w, h); fase = {3: 0, 4: 1, 6: 2, 19: 3, 20: 4, 22: 5}.get(q)
        if fase is not None:
            rs = np.random.RandomState(100 + fase // 3); px = 75.0 + (fase // 3) * 18; ram = []
            for yy in range(h):
                px += rs.randint(-2, 3); im[yy, int(np.clip(px, 2, w - 3)) - (fase % 3 == 0):int(np.clip(px, 2, w - 3)) + 1] = [255, 240, 196, 255]
                if rs.rand() < 0.05: ram.append([px, yy, rs.choice([-1, 1]), rs.randint(10, 30)])
                for b in ram:
                    if b[3] > 0: b[0] += b[2] * rs.rand() * 2; b[3] -= 1; im[yy, int(np.clip(b[0], 1, w - 2))] = [240, 168, 88, 255]
        Q.append(im)
    P.anim("raio", Q, 12, 70, -208, 0.16, 0.6, -92)
    # agulhas de rocha
    rocha = hexs("160b14 24121a 381c22 50292a 6e3b30 94553a c0783f")
    def agulhas(W, H, L, sd):
        im = vazio(W, H); x, y = malha(W, H); g = fbm(x / 14, y / 34, sd, 4)
        for (c, alt, b) in L:
            u = np.clip((H - y) / alt, 0, 1); ei = c + (fbm(y / 22, y * 0 + c, sd + 3) - 0.5) * 16 * u
            la = b * (1 - u) ** 0.62 + 2 + (g - 0.5) * 9; k = (x - ei) / np.maximum(la, 1)
            m = (np.abs(k) < 1) & (H - y < alt); fac = np.floor((k + g * 1.1) * 3) / 3
            pinta(im, m, dith(0.36 + fac * 0.36 + (g - 0.5) * 0.5 + u * 0.12, rocha)); pinta(im, m & (k > 0.90), rocha[5]); pinta(im, m & (k < -0.90), rocha[0])
        return im
    P.camada("agulhas_a", agulhas(640, 120, [(70, 100, 26), (116, 66, 22), (520, 110, 30), (572, 72, 24), (470, 46, 18)], 51), -320, -180, 0.3, 0.9, -75)
    P.camada("poeira", areia_vento(512, 46, hexs("7c4030 b0683c"), 24, 1.0), 0, -128, 0.4, 1.0, -70, 70.0)
    P.camada("agulhas_b", agulhas(780, 170, [(40, 160, 44), (104, 92, 34), (748, 165, 46), (690, 84, 32), (164, 34, 30), (640, 30, 26)], 57), -390, -228, 0.5, 1.0, -60)
    P.camada("poeira_frente", areia_vento(512, 24, hexs("8e4c34 d08a4c"), 25, 1.1), 0, -90, 0.7, 1.0, -36, 120.0)
    # chão: rocha rachada, com brasa no fundo das fendas
    X, Z, f, yy = plano(); R = np.hypot(X, Z); rs = np.random.RandomState(6)
    n = fbm(X / 80, Z / 80, 96); n2 = fbm(X / 15, Z / 24, 97, 3)
    C = 84.0; gx = np.floor(X / C); gz = np.floor(Z / C); J = rs.rand(64, 64, 2); d1 = np.full(X.shape, 1e9); d2 = d1.copy(); idc = np.zeros(X.shape, int)
    for i in (-1, 0, 1):
        for k in (-1, 0, 1):
            a_, b_ = (gx + i).astype(int), (gz + k).astype(int); j_ = J[a_ % 64, b_ % 64]
            d = np.hypot((a_ + j_[..., 0]) * C - X, (b_ + j_[..., 1]) * C - Z)
            novo = d < d1; d2 = np.where(novo, d1, np.minimum(d2, d)); idc = np.where(novo, (a_ * 71 + b_ * 13) % 4096, idc); d1 = np.where(novo, d, d1)
    tom = rs.rand(4096)[idc]; racha = linha(d2 - d1 + (n2 - 0.5) * 5, 0.9)
    piso = hexs("1c0f18 28151d 361d23 462729 583230 6c4036 845040")
    v = 0.42 + (tom - 0.5) * 0.30 + (n - 0.5) * 0.5 + (n2 - 0.5) * 0.35
    base = dith(v, piso); base[np.roll(racha, 1, 0)] = piso[5]; base[racha] = hexs("120810")[0]
    sand = areia_solta(base, X, Z, yy, hexs("4e2826 663228 7e4230 98563a"), 99, 0.0)
    sulco = runas(X, Z) & ~sand; ra = racha & ~sand; qs = []
    for c, e in zip(hexs("120810 a0402a f08038 ffe49c"), hexs("120810 5c2420 b04428 f09040")):
        b = base.copy(); b[ra] = e; b[sulco] = c; qs.append(b)
    P.chao(qs)
    P.l["brilhos"] = [[-300, -150], [-260, -110], [300, -150], [260, -110], [0, -90]]
    P.fim()


for n_ in SO: globals()[n_]()

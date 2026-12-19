#!/usr/bin/env python3
"""Ruína Arcana — converte os sprites renderizados (252 px/m) em PIXEL ART de fliperama a 63 px/m.

uso: python3 pixelizar.py <id> [--acoes a,b,...] [--nova-paleta] [--sem-previa]

Entrada : /home/ruina/work/out/sprites/<id>/frames/<acao>_NN.png + meta/<acao>.json
Saída   : /home/ruina/pdm/assets/<id>/pixel/<id>.json + <id>_N.png (páginas até 2048x2048, alfa 0/255)
Paleta  : /home/ruina/work/out/pixel/<id>_paleta.json (criada na 1a execução e REUTILIZADA depois,
          para ações novas casarem com as antigas; --nova-paleta recria)
Cache   : /home/ruina/work/out/pixel/<id>/quadros/<acao>.npz (quadros já convertidos; --acoes refaz só essas,
          as demais vêm do cache ou são convertidas se faltarem)

Método (por quadro):
 1. o quadro é posto no canvas da câmera fixa; a grade 4x4 é ancorada na ORIGEM da ação (ponto do chão sob a
    bacia), então a origem cai sempre num canto de pixel inteiro e nada treme entre quadros;
 2. cada bloco 4x4: cobertura de alfa -> alfa binário; cor = média em luz linear só dos pixels que não são
    tinta (o contorno de alta resolução é descartado e refeito na resolução final); pixels emissivos
    (runas/seiva) têm prioridade se ocupam parte do bloco, para não sumirem; blocos quase todos de tinta
    viram linha interna (separação braço/tronco etc.);
 3. limpeza da silhueta (pontinhos soltos, furos de 1 px);
 4. quantização na paleta FIXA do personagem (rampas por material, em OKLab), com leve pontilhado ordenado
    desligado — tons chapados de 2–6 níveis por material;
 5. limpeza de pixels isolados (mediana por moda dos vizinhos), preservando brilhos/runas;
 6. contorno de 1 px escuro COLORIDO (cor escura do material vizinho, não preto) na borda da silhueta, com
    contorno seletivo mais claro nas bordas iluminadas (cima/esquerda) e realce de 1 px logo dentro delas.
"""
import sys, os, json, glob, argparse
import numpy as np
from PIL import Image

WORK = "/home/ruina/work"
SRC_ROOT = WORK + "/out/sprites"
OUT_PIX = WORK + "/out/pixel"
PDM = "/home/ruina/pdm/assets"
VERSAO = "pixA-3"          # muda quando o método muda (invalida o cache de quadros)
F = 4                     # 252 -> 63 px/m
PXM_OUT = 63
FPS = 15
PAGE = 2048
PAD = 1
INK = np.array([11, 6, 18], np.float32)
UNSHARP = 0.7          # contraste local no tom
INK_W = 0.6            # peso da tinta de alta resolução no tom do bloco (dá textura/separação)
KNOWN_TOP = {"acao", "loop", "origem_canvas", "quadros"}
KNOWN_Q = {"i", "src", "arquivo", "rect_canvas", "origem", "ossos"}


# ------------------------------------------------------------------ cor
def srgb_to_lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055) * 255.0


def lin_to_oklab(c):
    M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(np.maximum(c @ M1.T, 0))
    return lms @ M2.T


def oklab_to_lin(L):
    M2i = np.array([[1.0, 0.3963377774, 0.2158037573],
                    [1.0, -0.1055613458, -0.0638541728],
                    [1.0, -0.0894841775, -1.2914855480]])
    M1i = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
                    [-1.2684380046, 2.6097574011, -0.3413193965],
                    [-0.0041960863, -0.7034186147, 1.7076147010]])
    lms = (L @ M2i.T) ** 3
    return lms @ M1i.T


def rgb_to_oklab(rgb):
    return lin_to_oklab(srgb_to_lin(np.asarray(rgb, np.float64)))


def oklab_to_rgb(lab):
    return np.clip(np.round(lin_to_srgb(oklab_to_lin(np.asarray(lab, np.float64)))), 0, 255).astype(np.uint8)


def kmeans(X, k, w=None, iters=40, seed=1):
    rng = np.random.default_rng(seed)
    n = len(X)
    if w is None: w = np.ones(n)
    k = min(k, n)
    # k-means++
    C = [X[rng.choice(n, p=w / w.sum())]]
    d2 = ((X - C[0]) ** 2).sum(1)
    for _ in range(1, k):
        p = d2 * w; s = p.sum()
        if s <= 0: break
        C.append(X[rng.choice(n, p=p / s)])
        d2 = np.minimum(d2, ((X - C[-1]) ** 2).sum(1))
    C = np.array(C)
    for _ in range(iters):
        lab = ((X[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
        Cn = C.copy()
        for j in range(len(C)):
            m = lab == j
            if m.any(): Cn[j] = (X[m] * w[m, None]).sum(0) / w[m].sum()
        if np.allclose(Cn, C, atol=1e-6): break
        C = Cn
    lab = ((X[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
    return C, lab


# ------------------------------------------------------------------ leitura
def load_metas(cid):
    metas = {}
    for mp in sorted(glob.glob(os.path.join(SRC_ROOT, cid, "meta", "*.json"))):
        try:
            m = json.load(open(mp))
            assert m["quadros"]
        except Exception as e:
            print("AVISO: meta ilegível/vazio, pulando:", mp, e); continue
        an = m.get("acao", os.path.splitext(os.path.basename(mp))[0])
        metas[an] = m
    return metas


def action_origin(m):
    if "origem_canvas" in m: return m["origem_canvas"]
    q = m["quadros"][0]
    return [q["rect_canvas"][0] + q["origem"][0], q["rect_canvas"][1] + q["origem"][1]]


# ------------------------------------------------------------------ direção de arte por personagem
# Cada material: sementes (L, C, h°) = cores típicas do RENDER que pertencem a ele (para classificar pixels),
# rampa (L, C, h°) = cores de SAÍDA estilizadas (sombra -> luz, com deslocamento de matiz), prioridade no voto
# do bloco 4x4 (acabamentos finos como ouro e runas ganham de áreas grandes), brilho = emissivo.
ARTE = {
    "ysolde": [
        dict(nome="aco", nitidez=0.35, prio=1.0,
             sementes=[(0.12, 0.03, -50), (0.17, 0.09, -84), (0.25, 0.088, -80), (0.33, 0.093, -79), (0.26, 0.054, -63),
                       (0.40, 0.055, -69), (0.49, 0.056, -69), (0.59, 0.043, -53), (0.67, 0.039, -42), (0.75, 0.038, -41),
                       (0.84, 0.04, -41), (0.93, 0.036, -36)],
             rampa=[(0.17, 0.055, -88), (0.25, 0.075, -82), (0.34, 0.085, -77), (0.45, 0.08, -70), (0.58, 0.065, -60),
                    (0.74, 0.05, -48), (0.90, 0.03, -30)],
             contorno=(0.11, 0.045, -60)),
        dict(nome="ouro", nitidez=0.3, prio=1.3,
             sementes=[(0.44, 0.061, 42), (0.51, 0.049, 41), (0.57, 0.043, 40), (0.63, 0.045, 44), (0.70, 0.049, 55),
                       (0.78, 0.045, 59), (0.88, 0.036, 61)],
             rampa=[(0.38, 0.085, 38), (0.50, 0.105, 52), (0.63, 0.125, 66), (0.76, 0.13, 80), (0.89, 0.11, 94),
                    (0.97, 0.05, 100)],
             contorno=(0.20, 0.06, 30)),
        dict(nome="tecido", nitidez=0.6, prio=1.0,
             sementes=[(0.29, 0.039, -4), (0.37, 0.041, -2), (0.44, 0.036, -4), (0.51, 0.035, -14)],
             rampa=[(0.21, 0.05, -45), (0.29, 0.06, -32), (0.38, 0.065, -18), (0.48, 0.065, -2), (0.60, 0.06, 20)],
             contorno=(0.12, 0.04, -30)),
        dict(nome="halo", nitidez=0.2, prio=1.0,
             sementes=[(0.38, 0.125, -60), (0.48, 0.126, -57), (0.58, 0.119, -52)],
             rampa=[(0.36, 0.11, -72), (0.48, 0.13, -64)],
             contorno=(0.14, 0.07, -68)),
        dict(nome="runa", nitidez=0.0, prio=2.8, brilho=True,
             sementes=[(0.68, 0.159, -53), (0.71, 0.14, -46), (0.78, 0.151, -49), (0.88, 0.12, -45), (0.95, 0.06, -40)],
             rampa=[(0.62, 0.2, -60), (0.77, 0.17, -51), (0.90, 0.10, -44), (0.98, 0.03, -40)],
             contorno=(0.18, 0.09, -65)),
    ],
    "morrowen": [
        dict(nome="casca", nitidez=0.8, prio=1.0,
             sementes=[(0.08, 0.013, -15), (0.19, 0.036, -35), (0.26, 0.034, -26), (0.26, 0.027, 58), (0.32, 0.034, 41),
                       (0.38, 0.04, 44), (0.43, 0.04, 43), (0.46, 0.052, 53), (0.50, 0.052, 55), (0.54, 0.053, 55),
                       (0.57, 0.055, 57), (0.61, 0.057, 58), (0.65, 0.05, 64), (0.70, 0.048, 64), (0.77, 0.037, 68),
                       (0.84, 0.028, 76)],
             rampa=[(0.20, 0.04, 10), (0.27, 0.05, 25), (0.34, 0.06, 38), (0.42, 0.068, 48), (0.50, 0.075, 56),
                    (0.59, 0.075, 63), (0.69, 0.065, 70), (0.81, 0.05, 78)],
             contorno=(0.13, 0.035, 0)),
        dict(nome="lilas", nitidez=0.4, prio=0.9,
             sementes=[(0.35, 0.045, -42), (0.44, 0.054, -49), (0.53, 0.046, -43), (0.63, 0.043, -37), (0.74, 0.043, -39)],
             rampa=[(0.44, 0.06, -40), (0.57, 0.065, -38), (0.71, 0.06, -34)],
             contorno=(0.13, 0.04, -40)),
        dict(nome="musgo", nitidez=0.6, prio=1.25,
             sementes=[(0.40, 0.068, 106), (0.50, 0.075, 108), (0.59, 0.082, 106), (0.66, 0.093, 108), (0.73, 0.084, 102),
                       (0.81, 0.084, 100)],
             rampa=[(0.30, 0.06, 135), (0.40, 0.08, 132), (0.51, 0.10, 128), (0.62, 0.11, 122), (0.73, 0.11, 114),
                    (0.84, 0.09, 105)],
             contorno=(0.16, 0.05, 140)),
        dict(nome="seiva", nitidez=0.0, prio=3.5, brilho=True,
             sementes=[(0.76, 0.147, 120), (0.86, 0.149, 119), (0.94, 0.145, 117)],
             rampa=[(0.64, 0.17, 140), (0.79, 0.21, 136), (0.90, 0.18, 126), (0.97, 0.08, 115)],
             contorno=(0.20, 0.08, 145)),
    ],
}


def lch(L, C, h):
    h = np.deg2rad(h)
    return np.array([L, C * np.cos(h), C * np.sin(h)])


def class_feats(lab):
    return np.stack([lab[..., 0] * 0.7, lab[..., 1] * 3.0, lab[..., 2] * 3.0], -1)


# ------------------------------------------------------------------ leitura de um quadro em blocos
def frame_blocks(cid, m, q):
    """Quadro posto no canvas com a grade 4x4 ancorada na origem da ação. Devolve arrays por bloco
    (hb, wb, 16[, 3]) e o canto (X0, Y0) em pixels baixos relativos à origem."""
    ox, oy = action_origin(m)
    gx, gy = int(round(ox)), int(round(oy))
    im = np.asarray(Image.open(os.path.join(SRC_ROOT, cid, "frames", q["arquivo"])).convert("RGBA")).astype(np.float32)
    rx, ry = q["rect_canvas"][:2]
    rh, rw = im.shape[:2]
    X0 = (rx - gx) // F; Y0 = (ry - gy) // F
    X1 = -((-(rx + rw - gx)) // F); Y1 = -((-(ry + rh - gy)) // F)
    W, H = (X1 - X0) * F, (Y1 - Y0) * F
    buf = np.zeros((H, W, 4), np.float32)
    px, py = rx - gx - X0 * F, ry - gy - Y0 * F
    buf[py:py + rh, px:px + rw] = im
    a = buf[..., 3] / 255.0
    rgb = buf[..., :3]
    lab = lin_to_oklab(srgb_to_lin(rgb).reshape(-1, 3)).reshape(H, W, 3)
    ink = (np.sqrt(((rgb - INK) ** 2).sum(-1)) < 20) & (a > 0.5)
    hb, wb = H // F, W // F

    def blk(x):
        return x.reshape(hb, F, wb, F, *x.shape[2:]).swapaxes(1, 2).reshape(hb, wb, F * F, *x.shape[2:])
    return dict(A=blk(a), LAB=blk(lab), INK=blk(ink), X0=X0, Y0=Y0, hb=hb, wb=wb)


# ------------------------------------------------------------------ paleta
def auto_arte(X):
    """direção de arte automática (personagem sem entrada em ARTE): k-means por matiz."""
    Fm = np.stack([X[:, 1] * 3.0, X[:, 2] * 3.0, X[:, 0] * 0.6], 1)
    Cm, labm = kmeans(Fm, 6, iters=60, seed=5)
    mats = []
    for j in range(len(Cm)):
        Xm = X[labm == j]
        if len(Xm) < 50: continue
        L = np.quantile(Xm[:, 0], [0.1, 0.3, 0.5, 0.7, 0.9])
        a, b = Xm[:, 1].mean(), Xm[:, 2].mean(); C = np.hypot(a, b); h = np.degrees(np.arctan2(b, a))
        glow = C > 0.1 and Xm[:, 0].mean() > 0.6
        sem = [(float(l), float(C), float(h)) for l in L]
        ramp = [(float(np.clip(0.55 + (l - 0.55) * 1.15, 0.12, 0.97)), float(C * 1.3 + 0.01), float(h + (l - 0.5) * 40))
                for l in L]
        mats.append(dict(nome="mat%d" % j, prio=2.5 if glow else 1.0, brilho=bool(glow), sementes=sem, rampa=ramp,
                         contorno=(0.14, C * 0.5, h)))
    return mats


def build_palette(cid, metas):
    # amostra de pixels válidos (não tinta) de todos os quadros (1 de cada 2)
    samples = []
    for an, m in metas.items():
        for q in m["quadros"][::2]:
            B = frame_blocks(cid, m, q)
            ok = (B["A"] > 0.5) & ~B["INK"]
            samples.append(B["LAB"][ok][::3])
    X = np.concatenate(samples)
    arte = ARTE.get(cid) or auto_arte(X)
    seeds, seedmat = [], []
    for mi, M in enumerate(arte):
        for s in M["sementes"]:
            seeds.append(lch(*s)); seedmat.append(mi)
    seeds = np.array(seeds); seedmat = np.array(seedmat)
    # refina as sementes (algumas iterações de k-means com rótulo de material fixo por semente)
    Fx = class_feats(X)
    for _ in range(6):
        lab = ((Fx[:, None, :] - class_feats(seeds)[None]) ** 2).sum(2).argmin(1)
        for j in range(len(seeds)):
            mm = lab == j
            if mm.sum() > 30: seeds[j] = 0.5 * seeds[j] + 0.5 * X[mm].mean(0)
    lab = ((Fx[:, None, :] - class_feats(seeds)[None]) ** 2).sum(2).argmin(1)
    pm = seedmat[lab]
    cores, materiais = [], []
    for mi, M in enumerate(arte):
        Lm = X[pm == mi, 0]
        n = len(M["rampa"])
        # limiares de tom: k-means 1D no L dos pixels do material
        if len(Lm) > n * 10:
            C1, _ = kmeans(Lm[:, None], n, iters=80, seed=11)
            c = np.sort(C1[:, 0])
            if len(c) < n: c = np.quantile(Lm, np.linspace(0.05, 0.95, n))
        else:
            c = np.linspace(0.15, 0.9, n)
        lim = ((c[1:] + c[:-1]) / 2).tolist()
        idxs = []
        for k, t in enumerate(M["rampa"]):
            cores.append({"rgb": oklab_to_rgb(lch(*t)[None])[0].tolist(), "mat": mi,
                          "papel": "brilho" if M.get("brilho") else "tom", "nivel": k})
            idxs.append(len(cores) - 1)
        cores.append({"rgb": oklab_to_rgb(lch(*M["contorno"])[None])[0].tolist(), "mat": mi, "papel": "contorno", "nivel": -1})
        materiais.append({"nome": M["nome"], "prioridade": M["prio"], "nitidez": M.get("nitidez", UNSHARP), "brilho": bool(M.get("brilho", False)),
                          "rampa": idxs, "contorno": len(cores) - 1, "limiares_L": [round(v, 4) for v in lim],
                          "fracao": round(float((pm == mi).mean()), 4)})
    return {"id": cid, "px_por_metro": PXM_OUT, "cores": cores, "materiais": materiais,
            "sementes": [[round(float(v), 5) for v in s] for s in seeds], "semente_material": seedmat.tolist()}


def palette_arrays(pal):
    rgb = np.array([c["rgb"] for c in pal["cores"]], np.uint8)
    n = len(rgb)
    up = np.arange(n); darkest = np.arange(n); outl = np.arange(n)
    for M in pal["materiais"]:
        r = M["rampa"]
        for k, i in enumerate(r):
            up[i] = r[min(k + 1, len(r) - 1)]; darkest[i] = r[0]; outl[i] = M["contorno"]
        darkest[M["contorno"]] = r[0]; outl[M["contorno"]] = M["contorno"]; up[M["contorno"]] = r[0]
    glow = np.array([c["papel"] == "brilho" for c in pal["cores"]])
    seeds = np.array(pal["sementes"]); seedmat = np.array(pal["semente_material"])
    prio = np.array([M["prioridade"] for M in pal["materiais"]])
    sharp = np.array([M.get("nitidez", UNSHARP) for M in pal["materiais"]])
    lims = [np.array(M["limiares_L"]) for M in pal["materiais"]]
    ramps = [np.array(M["rampa"]) for M in pal["materiais"]]
    return dict(rgb=rgb, up=up, darkest=darkest, outl=outl, glow=glow, seeds=seeds, seedmat=seedmat, prio=prio,
                lims=lims, ramps=ramps, sharp=sharp, matglow=np.array([M["brilho"] for M in pal["materiais"]]),
                matout=np.array([M["contorno"] for M in pal["materiais"]]))


# ------------------------------------------------------------------ conversão de um quadro
def neigh(x, fill):
    """vizinhos 8 (lista de arrays deslocados), na ordem N, S, W, E, NW, NE, SW, SE"""
    p = np.pad(x, 1, constant_values=fill)
    H, W = x.shape
    sh = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    return [p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy, dx in sh]


def mode_fill(idx, mask, nb_valid, min_count=1):
    """para cada pixel em mask, troca idx pela moda dos vizinhos válidos (se >= min_count)."""
    nb = np.stack(neigh(idx, -1), -1); nv = np.stack(neigh(nb_valid, False), -1)
    ys, xs = np.nonzero(mask)
    out = idx.copy()
    for y, x in zip(ys, xs):
        v = nb[y, x][nv[y, x]]
        v = v[v >= 0]
        if len(v) == 0: continue
        u, c = np.unique(v, return_counts=True)
        if c.max() >= min_count: out[y, x] = u[c.argmax()]
    return out


def convert_frame(cid, m, q, P, debug=False):
    B = frame_blocks(cid, m, q)
    A, LAB, INKm = B["A"], B["LAB"], B["INK"]
    hb, wb = B["hb"], B["wb"]
    nm = len(P["prio"])
    valid = (A > 0.5) & ~INKm
    Cpx = np.hypot(LAB[..., 1], LAB[..., 2])
    spec = valid & (Cpx < 0.06) & (LAB[..., 0] > 0.78)      # brilho especular neutro: não vota material
    vote = valid & ~spec
    # material de cada pixel de alta resolução
    d = ((class_feats(LAB)[..., None, :] - class_feats(P["seeds"])) ** 2).sum(-1)
    pm = P["seedmat"][d.argmin(-1)]                                     # (hb, wb, 16)
    wmat = np.zeros((hb, wb, nm))
    for mi in range(nm):
        wmat[..., mi] = ((pm == mi) & vote).sum(-1) * P["prio"][mi]
    win = wmat.argmax(-1)
    best = wmat.max(-1)
    win[best <= 0] = -1
    inkp = (A > 0.5) & INKm
    inkc = inkp.sum(-1)
    cov = A.mean(-1)
    op = cov >= 0.5
    # estruturas finas (galhos, chifres, dedos) que caem entre dois blocos: mantém a crista de cobertura
    cp = np.pad(cov, 1)
    c_ = lambda dy, dx: cp[1 + dy:1 + dy + hb, 1 + dx:1 + dx + wb]
    ridge = np.zeros_like(op)
    for (ay, ax), (by, bx) in (((0, -1), (0, 1)), ((-1, 0), (1, 0)), ((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        ridge |= (cov >= c_(ay, ax)) & (cov >= c_(by, bx)) & (c_(ay, ax) < 0.5) & (c_(by, bx) < 0.5)
    op |= ridge & (cov >= 0.28)
    thin_keep = ridge & (cov >= 0.28)
    for _ in range(2):
        nb = neigh(op, False)
        cnt8 = sum(n.astype(int) for n in nb); cnt4 = sum(n.astype(int) for n in nb[:4])
        op = op & ~((cnt8 <= 1) & ~(thin_keep & (cnt8 == 1)))
        op = op | (~op & (cnt4 >= 4))
        op = op | (~op & (cnt4 >= 3) & (cov >= 0.3))
    # linha interna: tinta domina o bloco
    nbo = neigh(op, False)
    interior = op & nbo[0] & nbo[1] & nbo[2] & nbo[3]
    line = interior & (inkc >= 7) & (inkc * 1.0 > best * 0.9)
    # blocos sem material (só tinta/especular): material da moda dos vizinhos
    und = op & (win < 0)
    for _ in range(6):
        if not und.any(): break
        win = mode_fill(win, und, op & (win >= 0))
        und = op & (win < 0)
    win[op & (win < 0)] = 0
    # tom: L médio dos pixels do material vencedor + especulares + tinta (peso menor)
    sel = (pm == win[..., None]) & vote
    wsum = sel + spec + INK_W * inkp
    Lmean = (LAB[..., 0] * wsum).sum(-1) / np.maximum(wsum.sum(-1), 1e-6)
    # contraste local (unsharp) dentro do mesmo material: realça vincos, músculos e placas
    have = op & (wsum.sum(-1) > 0)
    Lp = np.pad(np.where(have, Lmean, 0), 1); wp = np.pad(np.where(have, win, -2), 1, constant_values=-2)
    box = np.zeros_like(Lmean); cnt = np.zeros_like(Lmean)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            same = wp[1 + dy:1 + dy + hb, 1 + dx:1 + dx + wb] == win
            box += Lp[1 + dy:1 + dy + hb, 1 + dx:1 + dx + wb] * same; cnt += same
    sharp = P["sharp"][np.maximum(win, 0)]
    Lmean = np.where(have, Lmean + sharp * (Lmean - box / np.maximum(cnt, 1)), Lmean)
    idx = np.full((hb, wb), -1, int)
    for mi in range(nm):
        mm = (win == mi) & op
        t = np.searchsorted(P["lims"][mi], Lmean[mm])
        idx[mm] = P["ramps"][mi][t]
    idx[line] = -1
    # limpeza: pixel isolado (nenhum vizinho 8 igual) vira a moda dos vizinhos, se a moda for forte
    for lim_same, mc in ((0, 3), (1, 5)):
        okv = op & (idx >= 0)
        nb = neigh(idx, -1); nbv = neigh(okv, False)
        same = sum(((n == idx) & v).astype(int) for n, v in zip(nb, nbv))
        iso = okv & (same <= lim_same) & ~P["glow"][np.maximum(idx, 0)]
        idx = mode_fill(idx, iso, okv, min_count=mc)
    # linha interna: contorno do material dominante ao redor; afina linhas grossas (2 px -> mantém a de cima/esq.)
    if line.any():
        tmp = mode_fill(idx, line, op & (idx >= 0) & ~line)
        mat_of = np.zeros(len(P["rgb"]), int)
        for mi, r in enumerate(P["ramps"]):
            mat_of[r] = mi
        for y, x in zip(*np.nonzero(line)):
            v = tmp[y, x]
            idx[y, x] = P["outl"][v] if v >= 0 else P["matout"][0]
    idx[~op] = -1
    # contorno externo (1 px, dentro da silhueta)
    nbo = neigh(op, False)
    edge = op & ~(nbo[0] & nbo[1] & nbo[2] & nbo[3])
    base = np.maximum(idx, 0)
    out = idx.copy()
    out[edge] = P["outl"][base[edge]]
    # contorno seletivo: bordas de cima (luz principal vem de cima/esquerda) usam o tom mais escuro do material
    top = edge & ~nbo[0] & nbo[1]
    out[top] = P["darkest"][base[top]]
    # realce de 1 px logo abaixo da borda de cima
    inner = np.zeros_like(op); inner[1:] = top[:-1]
    inner &= op & ~edge & ~line
    out[inner] = P["up"][base[inner]]
    gl = edge & P["glow"][base]
    out[gl] = idx[gl]
    rgba = np.zeros((hb, wb, 4), np.uint8)
    rgba[..., :3] = P["rgb"][np.maximum(out, 0)]
    rgba[..., 3] = np.where(op, 255, 0)
    rgba[~op] = 0
    ys, xs = np.nonzero(op)
    if len(ys) == 0:
        return np.zeros((1, 1, 4), np.uint8), [0, 0]
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return rgba[y0:y1, x0:x1], [int(-(B["X0"] + x0)), int(-(B["Y0"] + y0))]


# ------------------------------------------------------------------ empacotamento (prateleiras)
def pack(imgs):
    order = sorted(range(len(imgs)), key=lambda i: (-imgs[i].shape[0], -imgs[i].shape[1]))
    pages = []          # [shelves], shelves = [y, h, x]
    pos = {}
    for i in order:
        h, w = imgs[i].shape[:2]; w2, h2 = w + PAD, h + PAD
        placed = False
        for pi, pg in enumerate(pages):
            for sh in pg["sh"]:
                if sh[1] >= h2 and sh[2] + w2 <= PAGE:
                    pos[i] = (pi, sh[2], sh[0]); sh[2] += w2; placed = True; break
            if placed: break
            if pg["y"] + h2 <= PAGE:
                pg["sh"].append([pg["y"], h2, w2]); pos[i] = (pi, 0, pg["y"]); pg["y"] += h2; placed = True; break
        if not placed:
            pages.append({"sh": [[0, h2, w2]], "y": h2}); pos[i] = (len(pages) - 1, 0, 0)
    out = []
    for pi, pg in enumerate(pages):
        Wp = max(sh[2] for sh in pg["sh"]); Hp = pg["y"]
        out.append(np.zeros((Hp, Wp, 4), np.uint8))
    for i, (pi, x, y) in pos.items():
        h, w = imgs[i].shape[:2]
        out[pi][y:y + h, x:x + w] = imgs[i]
    return out, pos


# ------------------------------------------------------------------ prévias
def preview_sheet(cid, anims, frames, path, scale=3, maxw=3300):
    bg1, bg2 = (58, 44, 82), (70, 54, 98)
    rows = []
    for an, fr in frames.items():
        rows.append((an, fr))
    cellh = max(f[0].shape[0] for _, fr in rows for f in fr) + 6
    cellh = min(cellh, 150)
    # monta linhas quebrando na largura
    lines = []
    for an, fr in rows:
        cur, wsum = [], 0
        for crop, org in fr:
            w = crop.shape[1] + 4
            if cur and wsum + w > maxw // scale:
                lines.append((an, cur)); cur, wsum = [], 0
            cur.append((crop, org)); wsum += w
        if cur: lines.append((an, cur))
    W = maxw // scale
    H = len(lines) * cellh
    sheet = np.zeros((H, W, 4), np.uint8)
    for yy in range(H):
        sheet[yy, :, :3] = bg1 if (yy // cellh) % 2 == 0 else bg2
    sheet[..., 3] = 255
    for li, (an, fr) in enumerate(lines):
        x = 2; base = li * cellh + cellh - 3
        for crop, org in fr:
            h, w = crop.shape[:2]
            y = base - org[1]
            y = max(li * cellh, min(y, li * cellh + cellh - h))
            sub = sheet[y:y + h, x:x + w]
            a = crop[..., 3:4] > 0
            sub[..., :3] = np.where(a, crop[..., :3], sub[..., :3])
            # chão
            sheet[base, x:x + w, :3] = (30, 22, 40)
            x += w + 4
    im = Image.fromarray(sheet, "RGBA").resize((W * scale, H * scale), Image.NEAREST)
    # rótulos
    try:
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        seen = set()
        for li, (an, fr) in enumerate(lines):
            if an in seen: continue
            seen.add(an); d.text((W * scale - 120, li * cellh * scale + 4), an, fill=(230, 220, 255, 255))
    except Exception:
        pass
    im.convert("RGB").save(path)


def compare_sheet(cid, metas, frames, path, picks):
    tiles = []
    for an, k in picks:
        if an not in frames or k >= len(frames[an]): continue
        q = metas[an]["quadros"][k]
        src = Image.open(os.path.join(SRC_ROOT, cid, "frames", q["arquivo"])).convert("RGBA")
        crop, org = frames[an][k]
        pix = Image.fromarray(crop, "RGBA")
        naive = src.resize((max(1, src.size[0] // F), max(1, src.size[1] // F)), Image.BOX)
        tiles.append((src, naive, pix))
    S = 3
    colw = max(max(t[0].size[0] * S // 4, t[1].size[0] * S, t[2].size[0] * S) for t in tiles) + 12
    hh = max(max(t[0].size[1] * S // 4, t[1].size[1] * S, t[2].size[1] * S) for t in tiles) + 12
    out = Image.new("RGBA", (colw * 3, hh * len(tiles)), (64, 50, 90, 255))
    for r, (src, naive, pix) in enumerate(tiles):
        a = src.resize((src.size[0] * S // 4, src.size[1] * S // 4), Image.LANCZOS)
        b = naive.resize((naive.size[0] * S, naive.size[1] * S), Image.NEAREST)
        c = pix.resize((pix.size[0] * S, pix.size[1] * S), Image.NEAREST)
        for ci, t in enumerate((a, b, c)):
            out.alpha_composite(t, (ci * colw + 6, r * hh + hh - 6 - t.size[1]))
    out.convert("RGB").save(path)


def palette_swatch(pal, path):
    cols = pal["materiais"]
    S = 24
    W = max(len(M["rampa"]) + 1 for M in cols) * S
    im = Image.new("RGB", (W, len(cols) * S), (40, 40, 40))
    px = im.load()
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    for r, M in enumerate(cols):
        for k, i in enumerate([M["contorno"]] + M["rampa"]):
            d.rectangle([k * S, r * S, k * S + S - 2, r * S + S - 2], fill=tuple(pal["cores"][i]["rgb"]))
    im.save(path)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--acoes", default="")
    ap.add_argument("--nova-paleta", action="store_true")
    ap.add_argument("--sem-previa", action="store_true")
    a = ap.parse_args()
    cid = a.id
    metas = load_metas(cid)
    if not metas: sys.exit("sem meta para " + cid)
    os.makedirs(OUT_PIX, exist_ok=True)
    cache = os.path.join(OUT_PIX, cid, "quadros"); os.makedirs(cache, exist_ok=True)
    pal_path = os.path.join(OUT_PIX, cid + "_paleta.json")
    fresh = False
    if os.path.exists(pal_path) and not a.nova_paleta:
        pal = json.load(open(pal_path))
    else:
        print("construindo paleta de", cid, "...")
        pal = build_palette(cid, metas); fresh = True
        json.dump(pal, open(pal_path, "w"), indent=1)
        palette_swatch(pal, os.path.join(OUT_PIX, cid + "_paleta.png"))
        for f in glob.glob(os.path.join(cache, "*.npz")): os.remove(f)
    print("paleta:", len(pal["cores"]), "cores,", len(pal["materiais"]), "materiais")
    P = palette_arrays(pal)
    redo = set(x for x in a.acoes.split(",") if x)
    for x in redo:
        if x not in metas: print("AVISO: ação sem meta:", x)
    frames = {}
    for an, m in metas.items():
        cp = os.path.join(cache, an + ".npz")
        sig = VERSAO + json.dumps([q["arquivo"] for q in m["quadros"]]) + str(os.path.getmtime(os.path.join(SRC_ROOT, cid, "meta", an + ".json")) if os.path.exists(os.path.join(SRC_ROOT, cid, "meta", an + ".json")) else "")
        use_cache = (an not in redo) and os.path.exists(cp)
        if use_cache:
            z = np.load(cp, allow_pickle=True)
            if str(z["sig"]) == sig and len(z["orgs"]) == len(m["quadros"]):
                frames[an] = [(z["f%d" % k], list(z["orgs"][k])) for k in range(len(m["quadros"]))]
                continue
        fr = [convert_frame(cid, m, q, P) for q in m["quadros"]]
        frames[an] = fr
        np.savez_compressed(cp, sig=sig, orgs=np.array([o for _, o in fr]), **{"f%d" % k: c for k, (c, _) in enumerate(fr)})
        print("  ", an, len(fr), "quadros")
    # empacota tudo
    flat, keys = [], []
    for an, fr in frames.items():
        for k, (c, o) in enumerate(fr):
            flat.append(c); keys.append((an, k))
    pages, pos = pack(flat)
    dest = os.path.join(PDM, cid, "pixel"); os.makedirs(dest, exist_ok=True)
    anims = {}
    for an, m in metas.items():
        A = {"loop": bool(m.get("loop", False)), "quadros": [None] * len(m["quadros"])}
        for k_, v in m.items():
            if k_ not in KNOWN_TOP: A[k_] = v
        anims[an] = A
    for i, (an, k) in enumerate(keys):
        pi, x, y = pos[i]
        c, o = frames[an][k]
        q = metas[an]["quadros"][k]
        Q = {"pagina": pi, "rect": [int(x), int(y), int(c.shape[1]), int(c.shape[0])], "origem": [int(o[0]), int(o[1])],
             "ossos": q["ossos"]}
        for k_, v in q.items():
            if k_ not in KNOWN_Q: Q[k_] = v
        anims[an]["quadros"][k] = Q
    for f in glob.glob(os.path.join(dest, "%s_*.png" % cid)): os.remove(f)
    for pi, pg in enumerate(pages):
        Image.fromarray(pg, "RGBA").save(os.path.join(dest, "%s_%d.png" % (cid, pi)), optimize=True)
        print("pagina", pi, pg.shape[1], "x", pg.shape[0])
    J = {"px_por_metro": PXM_OUT, "fps": FPS, "animacoes": anims}
    json.dump(J, open(os.path.join(dest, cid + ".json"), "w"), separators=(",", ":"))
    print("ok:", os.path.join(dest, cid + ".json"), sum(len(f) for f in frames.values()), "quadros")
    if not a.sem_previa:
        preview_sheet(cid, anims, frames, os.path.join(OUT_PIX, "folha_%s.png" % cid))
        picks = [("idle", 0), ("jab", 5), ("kick_round", 9), ("knockdown", 20)]
        compare_sheet(cid, metas, frames, os.path.join(OUT_PIX, "comparativo_%s.png" % cid), picks)


if __name__ == "__main__":
    main()

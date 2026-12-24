"""Estilo de pixel art do pixelB: passes 4x (raw/*.npz de pixel_render.py) -> sprite pixel 63 px/m.

Também roda sozinho (python3, sem Blender) para re-estilizar o que já foi renderizado:
  python3 pixelB_style.py --id ysolde --out /home/ruina/work/out/pixelB/ysolde [--actions a,b] [--nopack 1]

Passos (por quadro):
 1. classifica cada subpixel 4x numa CATEGORIA de material (aço, ouro, tecido, runa / casca, galho, musgo, corda,
    seiva) a partir do material + albedo + emissão;
 2. sombreado de desenho calculado aqui (não é a foto): luz principal quente da frente-cima (direção do
    sprite_common), "wrap" difuso + céu + brilho especular nos metais, sulcos do albedo escurecem; quantizado em
    3–5 faixas por categoria; emissões em 3 faixas pela intensidade;
 3. reduz 4x4 -> 1 por VOTO (moda do rótulo categoria+faixa; runas/seiva pesam mais para não sumirem),
    cobertura >= 6/16 -> opaco (alfa binário). A grade é ancorada na origem (pixel inteiro, estável);
 4. limpeza: pontos soltos na silhueta, furos, pixels isolados de rótulo diferente dos 4 vizinhos;
 5. linhas internas de 1 px onde há quebra de profundidade (no lado de trás);
 6. borda: realce de 1 px nas bordas viradas para a luz principal, contraluz violeta nas bordas viradas para
    as luzes de trás;
 7. contorno externo de 1 px escuro COLORIDO pela categoria vizinha; cores das rampas feitas à mão.
"""
import os, sys, json, glob, argparse
import numpy as np
from PIL import Image

F32 = np.float32


def rgb(*v): return np.array(v, F32)


# --------------------------------------------------------------------------- configuração por personagem
# pal: rampa escura -> clara (sRGB). thr: limites de v para as faixas (len = len(pal)-1).
# kd/ka/ks/sp: peso difuso (wrap), céu, especular, expoente. crev: força dos sulcos do albedo.
# line: cor do contorno/linha interna. glow: categoria emissiva (faixas pela intensidade da emissão).
CATS = {
    "ysolde": [
        dict(nome="aco", pal=[(18, 20, 46), (30, 36, 80), (48, 62, 122), (86, 112, 182), (176, 200, 244)],
             thr=[0.22, 0.50, 0.78, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=30, crev=0.6, line=(8, 8, 24), voto=1.0),
        dict(nome="ouro", pal=[(104, 54, 20), (168, 102, 34), (220, 162, 60), (244, 208, 112), (255, 240, 186)],
             thr=[0.15, 0.47, 0.80, 1.0], kd=0.75, ka=0.25, ks=0.45, sp=24, crev=0.4, line=(44, 18, 8), voto=1.5),
        dict(nome="tecido", pal=[(22, 16, 36), (38, 28, 60), (60, 46, 88), (94, 76, 126)],
             thr=[0.08, 0.22, 0.58], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=1.0, line=(12, 6, 20)),
        dict(nome="runa", pal=[(112, 52, 212), (172, 112, 255), (234, 210, 255)], glow=True,
             thr=[0.5, 1.6], line=(40, 14, 72), voto=6.0),
    ],
    "morrowen": [
        dict(nome="casca", pal=[(58, 34, 22), (96, 62, 38), (138, 96, 58), (180, 136, 88), (214, 178, 124)],
             thr=[0.10, 0.35, 0.61, 0.85], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.8, line=(26, 12, 8)),
        dict(nome="galho", pal=[(64, 42, 30), (102, 72, 48), (144, 108, 72), (186, 150, 104), (220, 192, 144)],
             thr=[0.08, 0.38, 0.68, 0.91], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.6, line=(30, 16, 8), cob=3),
        dict(nome="musgo", pal=[(40, 60, 24), (66, 94, 34), (102, 132, 50), (148, 172, 78)],
             thr=[0.26, 0.54, 0.77], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.5, line=(16, 30, 10)),
        dict(nome="corda", pal=[(92, 64, 34), (136, 102, 58), (180, 144, 90), (216, 186, 128)],
             thr=[0.14, 0.50, 0.83], kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.5, line=(40, 24, 10)),
        dict(nome="seiva", pal=[(84, 150, 22), (166, 230, 48), (228, 255, 150)], glow=True,
             thr=[0.5, 1.6], line=(14, 44, 10), voto=5.0),
    ],
}
RIM_COL = rgb(176, 136, 255)
GLOW_MIN = 0.07          # luminância linear de emissão para virar categoria brilhante
COVER = 6                # subpixels opacos (de 16) para o pixel final ser opaco
ZLINE = 0.09             # quebra de profundidade (m) que vira linha interna
WRAP = 0.0
CREV_F = 0.22           # fração (x crev da categoria) de subpixels de sulco que escurece o pixel
CREV_R = 0.70           # albedo abaixo de 55% da mediana da categoria = sulco/gravura
KEY_UP = 0.5             # a luz de desenho é a principal do sprite_common puxada para cima (sombras mais claras)


def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def classify(cid, matname, alb, emi, cats):
    """matname: array de nomes (por subpixel) -> índice de categoria (-1 = fundo)."""
    idx = {c["nome"]: i for i, c in enumerate(cats)}
    h, w = alb.shape[:2]
    cat = np.full((h, w), -1, np.int16)
    R, G, B = alb[..., 0], alb[..., 1], alb[..., 2]
    L = lum(alb); E = lum(emi)
    if _remodelado(cid): return _plugin(cid).classify(matname, alb, emi, cats, idx)
    if cid == "ysolde":
        aco = matname == "armadura_aco"; ouro = np.isin(matname, ["armadura_ouro", "armadura_ouro_escarpe"])
        gib = matname == "gibao"
        cat[aco] = idx["aco"]
        cat[aco & (R > 1.45 * B) & (L > 0.07)] = idx["ouro"]
        cat[ouro] = idx["ouro"]
        cat[gib] = idx["tecido"]
        cat[gib & (B > 1.8 * R) & (L < 0.08)] = idx["aco"]
        cat[(matname != "") & (E > GLOW_MIN)] = idx["runa"]
    elif cid != "morrowen":
        return _plugin(cid).classify(matname, alb, emi, cats, idx)
    else:
        cas = matname == "morrowen_casca"; ade = matname == "morrowen_adereco"
        verde = (G > 1.12 * R) & (G > 1.3 * B)
        cat[cas] = idx["casca"]; cat[cas & verde] = idx["musgo"]
        cat[ade] = idx["galho"]; cat[ade & verde] = idx["musgo"]
        sat = (np.max(alb, -1) - np.min(alb, -1)) / np.maximum(np.max(alb, -1), 1e-4)
        cat[ade & ~verde & (L > 0.085) & (sat < 0.75)] = idx["corda"]
        cat[(matname == "morrowen_olhos") | ((matname != "") & (E > GLOW_MIN))] = idx["seiva"]
    return cat


def _plugin(cid):
    """personagens novos: módulo pxchar_<id>.py com CATS (lista) e classify(matname, alb, emi, cats, idx)."""
    import importlib
    m = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelagem")
    if m not in sys.path: sys.path.append(m)
    return importlib.import_module("pxchar_" + cid)


def _remodelado(cid):
    """existe pxchar_<id>.py? então a paleta vem dele, mesmo para quem tinha a paleta fixa neste arquivo (Ysolde e Morrowen)"""
    return os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelagem", "pxchar_%s.py" % cid))


def config(cid):
    if cid not in CATS or _remodelado(cid): CATS[cid] = _plugin(cid).CATS
    cats = CATS[cid]
    for c in cats:
        c["pal_a"] = np.array(c["pal"], F32); c["line_a"] = np.array(c["line"], F32)
        c["nb"] = len(c["pal"])
    return {"id": cid, "cats": cats}


# --------------------------------------------------------------------------- utilidades de vizinhança
def sh(a, dy, dx, fill):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


N4 = ((-1, 0), (1, 0), (0, -1), (0, 1))
N8 = N4 + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def mode_neighbors(lab, valid, nbrs=N8):
    """rótulo mais comum entre vizinhos válidos (lab >= 0). Retorna (rótulo, contagem)."""
    stack = np.stack([sh(lab, dy, dx, -1) for dy, dx in nbrs], 0)
    best = np.full(lab.shape, -1, lab.dtype); bc = np.zeros(lab.shape, np.int16)
    for u in np.unique(stack[stack >= 0]):
        c = (stack == u).sum(0).astype(np.int16)
        m = c > bc; best[m] = u; bc[m] = c[m]
    return best, bc


# --------------------------------------------------------------------------- sombreado 4x
def shade_labels(raw, cfg):
    cats = cfg["cats"]
    A = raw["alpha"].astype(bool)
    alb = raw["alb"].astype(F32); emi = raw["emi"].astype(F32)
    N = raw["nrm"].astype(F32)
    N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6)
    luz = json.loads(str(raw["luz"]))
    K = np.array(luz["key"], F32); K[2] += KEY_UP; K /= np.linalg.norm(K)
    V = np.array(luz["view"], F32)
    Hh = (K + V); Hh /= np.linalg.norm(Hh)
    names = np.concatenate([[""], raw["matnames"].astype(str)]); tom = np.array([-1 if n.endswith("#e") else 1 if n.endswith("#c") else 0 for n in names], np.int16); names = np.array([n.split("#")[0] for n in names])      # cabelo: mecha de sombra e de brilho (base.py, tons())
    mat = raw["mat"].astype(np.int32); mat[~A] = 0; mat = np.clip(mat, 0, len(names) - 1)
    cat = classify(cfg["id"], names[mat], alb, emi, cats)
    cat[~A] = -1
    nk = N @ K
    wrap = np.clip((nk + WRAP) / (1 + WRAP), 0, 1)
    sky = 0.5 + 0.5 * N[..., 2]
    spec = np.clip(N @ Hh, 0, 1)
    L = lum(alb); E = lum(emi)
    band = np.zeros(cat.shape, np.int16); crev = np.zeros(cat.shape, bool)
    for ci, c in enumerate(cats):
        m = cat == ci
        if not m.any(): continue
        if c.get("glow"):
            band[m] = np.digitize(E[m], c["thr"])
            continue
        v = c["kd"] * wrap[m] + c["ka"] * sky[m] + c["ks"] * spec[m] ** c["sp"]
        med = np.median(L[m]) + 1e-4
        r = L[m] / med
        crev[m] = r < CREV_R                  # sulcos/gravuras: escurecem 1 faixa no pixel final (ver vote)
        if "_v" in cfg: cfg["_v"].setdefault(c["nome"], []).append(v)
        band[m] = np.digitize(v, c["thr"])
    if tom.any(): t = tom[mat]; t = np.where((t > 0) & (nk < .12), 0, t); m = (t != 0) & (cat >= 0); band[m] = np.clip(band[m] + t[m], 0, np.array([c["nb"] for c in cats])[cat[m]] - 1)      # do lado escuro não tem brilho
    return cat, band, N, raw["z"].astype(F32), A, crev


def vote(cat, band, N, Z, A, ss, cats, crev):
    h, w = cat.shape[0] // ss, cat.shape[1] // ss
    def blk(a):
        a = a[:h * ss, :w * ss]
        return a.reshape(h, ss, w, ss, *a.shape[2:]).swapaxes(1, 2).reshape(h, w, ss * ss, *a.shape[2:])
    lab = np.where(cat >= 0, cat * 16 + band, -1)
    Lb = blk(lab); Ab = blk(A)
    cover = Ab.sum(-1)
    best = np.full((h, w), -1, np.int32); bc = np.zeros((h, w), F32)
    for u in np.unique(lab[lab >= 0]):
        wgt = cats[u // 16].get("voto", 1.0)
        c = (Lb == u).sum(-1) * wgt
        m = c > bc; best[m] = u; bc[m] = c[m]
    cob = np.array([c.get("cob", COVER) for c in cats])
    need = np.where(best >= 0, cob[np.maximum(best, 0) // 16], COVER)
    opaque = (cover >= np.minimum(need, COVER)) & (best >= 0)
    # um fio brilhante (runa) com 2+ subpixels sobrevive mesmo em bloco de pouca cobertura
    best[~opaque] = -1
    # sulcos: se boa parte do bloco é sulco, desce uma faixa (casca em placas, gravuras do metal)
    cf = (blk(crev) & Ab).sum(-1) / np.maximum(cover, 1)
    cw = np.array([c.get("crev", 0.0) for c in cats])
    bc_ = np.maximum(best, 0) // 16
    dark = opaque & (cw[bc_] > 0) & (cf * cw[bc_] >= CREV_F) & (best % 16 > 0)
    best = np.where(dark, best - 1, best)
    Nb = blk(N); Zb = blk(Z)
    wsum = np.maximum(Ab.sum(-1, keepdims=True), 1)
    Nf = (Nb * Ab[..., None]).sum(2) / wsum
    Nf /= np.maximum(np.linalg.norm(Nf, axis=-1, keepdims=True), 1e-6)
    Zf = np.where(Ab, Zb, 1e9).min(-1)
    return best, Nf, Zf


# --------------------------------------------------------------------------- passo final (63 px/m)
def clean(lab, cats):
    op = lab >= 0
    # pontos soltos e furos na silhueta
    n4 = sum(sh(op, dy, dx, False).astype(np.int8) for dy, dx in N4)
    lab = np.where(op & (n4 == 0), -1, lab)
    op = lab >= 0
    n4 = sum(sh(op, dy, dx, False).astype(np.int8) for dy, dx in N4)
    hole = ~op & (n4 >= 3)
    if hole.any():
        mb, _ = mode_neighbors(lab, op, N4)
        lab = np.where(hole, mb, lab)
    # pixels isolados (rótulo diferente dos 4 vizinhos opacos) -> moda dos 8 vizinhos
    glowl = np.array([cats[i].get("glow", False) for i in range(len(cats))])
    for _ in range(2):
        op = lab >= 0
        same = np.zeros(lab.shape, bool); nop = np.zeros(lab.shape, np.int8)
        for dy, dx in N4:
            s = sh(lab, dy, dx, -1); same |= (s == lab); nop += (s >= 0)
        isglow = op & glowl[np.maximum(lab, 0) // 16]
        # brilho solto e fraco (faixa 0, sem vizinho brilhante nos 8) também sai
        g8 = np.zeros(lab.shape, bool)
        for dy, dx in N8:
            s = sh(lab, dy, dx, -1); g8 |= (s >= 0) & glowl[np.maximum(s, 0) // 16]
        weak = isglow & ~g8 & (lab % 16 == 0)
        iso = op & ((~same & (nop >= 2) & ~isglow) | weak)
        if not iso.any(): break
        mb, bc = mode_neighbors(lab, op, N8)
        lab = np.where(iso & (mb >= 0), mb, lab)
    return lab


ROSTO = ("pele", "boca", "olho", "iris", "escuro", "sobrancelha", "sombra")


def finalize(lab, Nf, Zf, raw, cfg):
    cats = cfg["cats"]
    luz = json.loads(str(raw["luz"]))
    K = np.array(luz["key"], F32); RA = np.array(luz["rimA"], F32); RB = np.array(luz["rimB"], F32)
    op = lab >= 0
    cat = np.where(op, lab // 16, -1); band = np.where(op, lab % 16, 0)
    nb = np.array([c["nb"] for c in cats]); glowl = np.array([bool(c.get("glow")) for c in cats])
    kind = np.zeros(lab.shape, np.int8)      # 0 corpo, 1 linha interna, 3 contraluz
    # linhas internas: quebra de profundidade -> marca o pixel de trás
    for dy, dx in N4:
        zs = sh(Zf, dy, dx, 1e9); os_ = sh(op, dy, dx, False)
        far = op & os_ & (Zf - zs > ZLINE)
        kind[far] = 1
    # bordas
    out_dx = np.zeros(lab.shape, np.int8); out_dy = np.zeros(lab.shape, np.int8)
    for dy, dx in N4:
        t = ~sh(op, dy, dx, True)   # vizinho na direção (-dy,-dx)? sh move a imagem; vizinho em (y-dy, x-dx)
        out_dy -= (t & op) * dy; out_dx -= (t & op) * dx
    edge = op & ((out_dx != 0) | (out_dy != 0))
    nk = Nf @ K; rim = np.maximum(Nf @ RA, Nf @ RB)
    cg = np.maximum(cat, 0)
    notglow = op & ~glowl[cg]
    # realce: borda virada para cima/esquerda (lado da luz principal) e iluminada
    hl = edge & notglow & ((out_dy < 0) | (out_dx < 0)) & (nk > 0.25) & (kind == 0)
    band = np.where(hl, np.minimum(band + 1, nb[cg] - 2), band)
    # contraluz violeta: borda virada para a direita/baixo-direita com normal para trás
    rl = edge & notglow & (out_dx > 0) & (rim > 0.15) & (nk < 0.45) & (kind == 0)
    kind[rl] = 3
    # cores
    col = np.zeros(lab.shape + (3,), F32)
    for ci, c in enumerate(cats):
        m = op & (cat == ci)
        if not m.any(): continue
        b = np.clip(band[m], 0, c["nb"] - 1)
        cc = c["pal_a"][b]
        k = kind[m]
        cc[k == 1] = np.array(c["dentro"], F32) if "dentro" in c else c["line_a"] * 0.6 + c["pal_a"][0] * 0.4      # dentro: linha interna de outra cor (contorno aceso por fora, escuro por dentro)
        if (k == 3).any():
            if c["nome"] in ROSTO: cc[k == 3] = c["pal_a"][max(0, c["nb"] - 3)] * 0.92 + RIM_COL * 0.08      # na pele o violeta comia a testa e o nariz
            else: cc[k == 3] = c["pal_a"][max(0, c["nb"] - 2)] * 0.35 + RIM_COL * 0.65
        col[m] = cc
    # contorno externo 1 px (vizinhança 4), cor da categoria vizinha
    alpha = op.copy()
    oc = np.full(lab.shape, -1, np.int16)
    for dy, dx in N4:
        s = sh(cat, dy, dx, -1)
        put = ~op & (oc < 0) & (s >= 0)
        oc[put] = s[put]
    ring = oc >= 0
    for ci, c in enumerate(cats):
        col[ring & (oc == ci)] = c["line_a"]
    alpha |= ring
    rgba = np.zeros(lab.shape + (4,), np.uint8)
    rgba[..., :3] = np.clip(col + 0.5, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(alpha, 255, 0)
    rgba[~alpha, :3] = 0
    return rgba


def olho_fixo(lab, cat, ss, cats):
    """O olho tem uns 3 pixels: por votação ele muda de cara a cada quadro (ora só íris, ora só branco) e pisca.
    Aqui ele vira um carimbo de desenho fixo, preso no centro do olho 3D: cílio em cima, íris de 1 x 2 e o branco atrás dela.
    Só para quem tem dict(nome="iris", fixo=True). Cabeça deitada ou olho tapado pelo cabelo: fica o que a votação deu."""
    ix = {c["nome"]: i for i, c in enumerate(cats)}
    if not ("iris" in ix and cats[ix["iris"]].get("fixo")): return lab
    I_, O_, E_, S_, P_ = (ix.get(k, -9) for k in ("iris", "olho", "escuro", "sobrancelha", "pele")); lab = lab.copy(); h, w = lab.shape
    face = [k for k in (I_, O_, E_, S_, P_, ix.get("sombra", -9)) if k >= 0]
    ys, xs = np.nonzero((cat == I_) | (cat == O_))
    if len(xs) < 10: return lab
    cols = np.unique(xs); grupos = np.split(cols, np.nonzero(np.diff(cols) > 3)[0] + 1); feito = []
    for g in grupos:
        m = (xs >= g[0]) & (xs <= g[-1]); y, x = ys[m], xs[m]; ir = cat[y, x] == I_
        if len(x) < 10 or ir.sum() < 4 or (x.max() - x.min()) / ss > 4.6: continue      # retrato grande: aí o olho tem pixel de sobra
        yc, xi, yi = y.mean(), x[ir].mean(), y[ir].mean(); ey, ex = np.nonzero(cat[max(0, int(yc) - 12):int(yc) + 12, max(0, int(xi) - 14):int(xi) + 14] == E_)
        if len(ey):      # cílio fora de cima do olho = cabeça tombada
            uy, ux = yc - (ey.mean() + max(0, int(yc) - 12)), ex.mean() + max(0, int(xi) - 14) - x.mean()
            if uy < .5 * np.hypot(uy, ux): continue
        X = int((xi + .5) // ss); Y = int(round((.6 * yc + .4 * yi + .5) / ss)) - 1; esq, dir_ = (xi - x.min()) / ss, (x.max() - xi) / ss
        L = [(X, Y, I_, 0), (X, Y + 1, I_, 1)]; b = []
        if len(grupos) > 1 and min(esq, dir_) > 1.05: b = [-1, 1]      # rosto de frente
        elif esq > .30 or dir_ > .55: b = [1 if dir_ > 2 * esq + .8 else -1]      # de lado ele olha para o adversário: íris na frente, branco só atrás
        L += [(X + s, Y + k, O_, 0 if k == 0 else 2) for s in b for k in (0, 1)]; lado = [0] + b; L += [(X + s, Y - 1, E_, 0) for s in sorted(set(lado))]
        feito.append((X, Y, L, b))
    for X, Y, L, b in feito:      # limpa o que a votação deixou em volta e carimba
        for yy in range(max(0, Y - 2), min(h, Y + 4)):
            for xx in range(max(0, X - 4), min(w, X + 5)):
                if lab[yy, xx] >= 0 and lab[yy, xx] // 16 in (I_, O_, E_) and not (len(feito) > 1 and any(abs(xx - q[0]) < abs(xx - X) for q in feito)):
                    v = [lab[a, c] for a in range(max(0, yy - 1), min(h, yy + 3)) for c in range(max(0, xx - 2), min(w, xx + 3)) if lab[a, c] >= 0 and lab[a, c] // 16 == P_]
                    if v: lab[yy, xx] = max(set(v), key=v.count)
    for X, Y, L, b in feito:
        for x, y, c, f in L:
            if 0 <= y < h and 0 <= x < w and lab[y, x] >= 0 and lab[y, x] // 16 in face: lab[y, x] = c * 16 + f
        sy, sx = np.nonzero(cat[max(0, (Y - 6) * ss):Y * ss, max(0, (X - 4) * ss):(X + 5) * ss] == S_)      # sobrancelha: um traço contínuo de 1 px
        if len(sx) > 8:
            sx = (sx + max(0, (X - 4) * ss)) // ss; sy = (sy + max(0, (Y - 6) * ss) + .5) / ss
            for yy in range(max(0, Y - 6), Y + 1):
                for xx in range(max(0, X - 4), min(w, X + 5)):
                    if lab[yy, xx] >= 0 and lab[yy, xx] // 16 == S_:
                        v = [lab[a, c] for a in range(max(0, yy - 2), min(h, yy + 3)) for c in range(max(0, xx - 2), min(w, xx + 3)) if lab[a, c] >= 0 and lab[a, c] // 16 == P_]
                        if v: lab[yy, xx] = max(set(v), key=v.count)
            for c in np.unique(sx):
                q = sy[sx == c]; y = min(int(q.mean()), Y - 2)
                if len(q) >= 3 and y >= 0 and lab[y, c] >= 0 and lab[y, c] // 16 in face: lab[y, c] = S_ * 16
    return lab


def boca_fixa(lab, cat, ss, cats):
    """a boca do sprite é um traço de 1 ou 2 px na posição da boca 3D. Por votação ela sumia de perfil e virava um borrão vermelho de frente"""
    ix = {c["nome"]: i for i, c in enumerate(cats)}; B, P = ix.get("boca", -9), ix.get("pele", -9); ys, xs = np.nonzero(cat == B); h, w = lab.shape
    if len(xs) < 4 or P < 0 or (xs.max() - xs.min()) / ss > 5: return lab      # tapada, ou retrato grande: aí tem pixel de sobra
    lab = lab.copy(); Y, X = int((ys.mean() + .5) // ss), int(xs.max() // ss); n = 2 if (xs.max() - xs.min()) / ss > 1. else 1
    for y, x in zip(*np.nonzero(lab // 16 == B)):
        v = [lab[a, c] for a in range(max(0, y - 2), min(h, y + 3)) for c in range(max(0, x - 2), min(w, x + 3)) if lab[a, c] >= 0 and lab[a, c] // 16 == P]
        if v: lab[y, x] = max(set(v), key=v.count)
    for x in range(X - n + 1, X + 1):
        if 0 <= Y < h and 0 <= x < w and lab[Y, x] >= 0 and lab[Y, x] // 16 in (P, B): lab[Y, x] = B * 16 + (min(int(cats[B]["nb"]) - 1, 1) if x == X and n > 1 else 0)
    return lab


def rotula(raw, cfg):
    """tudo o que não depende das cores da roupa: dá para pintar várias roupas com a mesma conta"""
    ss = int(raw["ss"])
    cat, band, N, Z, A, crev = shade_labels(raw, cfg)
    lab, Nf, Zf = vote(cat, band, N, Z, A, ss, cfg["cats"], crev)
    return boca_fixa(olho_fixo(clean(lab, cfg["cats"]), cat, ss, cfg["cats"]), cat, ss, cfg["cats"]), Nf, Zf


def stylize(raw, cfg):
    return finalize(*rotula(raw, cfg), raw, cfg)


def save_png(path, rgba):
    Image.fromarray(rgba, "RGBA").save(path, compress_level=6)


def load_raw(p):
    z = np.load(p, allow_pickle=False)
    return {k: z[k] for k in z.files}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True); ap.add_argument("--out", default="")
    ap.add_argument("--actions", default=""); ap.add_argument("--nopack", default="0")
    a = ap.parse_args()
    out = a.out or "/home/ruina/work/out/pixelB/" + a.id
    cfg = config(a.id)
    acts = [x for x in a.actions.split(",") if x]
    n = 0
    for p in sorted(glob.glob(os.path.join(out, "raw", "*.npz"))):
        nm = os.path.basename(p)[:-4]
        if acts and nm.rsplit("_", 1)[0] not in acts: continue
        save_png(os.path.join(out, "frames", nm + ".png"), stylize(load_raw(p), cfg)); n += 1
    print("estilizados", n)
    if a.nopack in ("0", ""):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import pixelB_pack
        pixelB_pack.pack(out, a.id)


if __name__ == "__main__":
    main()

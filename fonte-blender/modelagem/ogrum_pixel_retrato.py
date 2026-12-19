#!/usr/bin/env python3
"""Retratos PIXEL do Ogrum a partir do render de busto (ogrum_retrato.py) — cópia adaptada de ui_pixel_retrato.py
(mesmo método: redução por média, paleta k-means, brilho por cima, contorno 1 px, base do recorte aberta).
uso: python3 ogrum_pixel_retrato.py [dir_saida]"""
import sys, os, json
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
import pixelizar as PX

SRC = "/home/ruina/work/out/ogrum"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/pdm/assets/retratos"
CROPS = {"ogrum": {"busto": (46, 62, 440), "cabeca": (176, 86, 156)}}
SIZES = {"busto": [96, 64], "cabeca": [32, 24]}
GLOW = {"ogrum": [(220, 92, 14), (255, 168, 40), (255, 236, 150)]}
INKC = {"ogrum": (8, 5, 10)}
_PAL = {}
CHROMA = {"ogrum": 1.45}
CID = ["ogrum"]
EYE = [None]

def load(cid):
    im = Image.open(f"{SRC}/r_{cid}.png")
    a = np.asarray(im).astype(np.float32)
    mx = 65535.0 if a.max() > 255 else 255.0
    return a / mx


def glow_mask(arr, cid):
    rgb = arr[..., :3]
    mx = rgb.max(-1); mn = rgb.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    # magma / brasas: laranja saturado e claro
    m = (r > 0.55) & (r > g + 0.12) & (r > b + 0.35) & (sat > 0.45)
    return (m & (arr[..., 3] > 0.5)).astype(np.float32)


def eye_mask(arr):
    """brasas dos olhos: quase brancas, só na região da cabeça"""
    r, g = arr[..., 0], arr[..., 1]
    m = (r > 0.95) & (g > 0.88) & (arr[..., 3] > 0.5)
    m[230:] = False
    return m


def reduce(arr, box, n, cid):
    x0, y0, s = box
    c = arr[y0:y0 + s, x0:x0 + s]
    rgb = PX.srgb_to_lin(c[..., :3] * 255.0)
    al = c[..., 3:4]
    gm = glow_mask(c, cid)[..., None]
    pm = np.concatenate([rgb * al, al, gm], -1)
    k = s / n
    out = np.zeros((n, n, 5), np.float32)
    for j in range(n):
        for i in range(n):
            b = pm[int(j * k):int((j + 1) * k), int(i * k):int((i + 1) * k)]
            out[j, i] = b.reshape(-1, 5).mean(0)
    A = out[..., 3]
    col = out[..., :3] / np.maximum(A[..., None], 1e-5)
    em = eye_mask(c)
    E = np.zeros((n, n), bool)
    for j in range(n):
        for i in range(n):
            E[j, i] = em[int(j * k):int((j + 1) * k), int(i * k):int((i + 1) * k)].any()
    EYE[0] = E
    return col, A, out[..., 4]


def load_pal(cid):
    return json.load(open(f"/home/ruina/work/out/pixel/{cid}_paleta.json"))


def mode3(a, m):
    H, W = a.shape
    o = a.copy()
    for y in range(H):
        for x in range(W):
            if not m[y, x]: continue
            vs = [a[yy, xx] for yy in range(max(0, y - 1), min(H, y + 2)) for xx in range(max(0, x - 1), min(W, x + 2)) if m[yy, xx]]
            vals, cnt = np.unique(vs, return_counts=True)
            if cnt.max() >= 5 and a[y, x] != vals[cnt.argmax()]: o[y, x] = vals[cnt.argmax()]
    return o


def convert(cid, col, A, G, n):
    pal = load_pal(cid)
    cores = pal["cores"]; mats = pal["materiais"]
    rgb = np.array([c["rgb"] for c in cores], np.float32)
    plab = PX.rgb_to_oklab(rgb)
    mask = A > 0.5
    lab = PX.rgb_to_oklab(PX.lin_to_srgb(col))
    lab[..., 0] = np.clip((lab[..., 0] - 0.45) * 1.18 + 0.47, 0, 1)
    lab[..., 1:] *= 1.2
    # 1) material: cor da paleta mais próxima com peso baixo na luminância
    normais = [i for i, c in enumerate(cores) if c["papel"] == "tom"]
    d = ((lab[:, :, None, :] - plab[None, None, normais, :]) ** 2 * np.array([0.25, 1, 1])).sum(-1)
    matmap = np.array([cores[i]["mat"] for i in normais])[d.argmin(-1)]
    matmap = mode3(matmap, mask)
    # 2) nível dentro da rampa do material pela luminância
    H, W = mask.shape
    q = np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            M = mats[matmap[y, x]]
            r = M["rampa"]
            Ls = plab[r, 0]
            q[y, x] = r[int(np.abs(Ls - lab[y, x, 0]).argmin())]
    # 3) brilho (runas / seiva) por cima
    gi = [i for i in range(len(mats)) if mats[i]["brilho"]][0]
    gr = mats[gi]["rampa"]
    gmask = mask & (G > 0.16)
    for y, x in zip(*np.where(gmask)):
        q[y, x] = gr[2] if G[y, x] > 0.45 else gr[1]
        matmap[y, x] = gi
    # 4) limpeza de pixels isolados (exceto brilho)
    q2 = q.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if not mask[y, x] or gmask[y, x]: continue
            nb = [q[y + dy, x + dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if mask[y + dy, x + dx]]
            if len(nb) >= 3 and q[y, x] not in nb:
                vals, cnt = np.unique(nb, return_counts=True)
                if cnt.max() >= 2: q2[y, x] = vals[cnt.argmax()]
    q = q2
    m = mask.copy()
    for _ in range(2):
        nbc = sum(np.roll(np.roll(m, dy, 0), dx, 1) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        m = (m & ~(nbc <= 1)) | ((nbc >= 4) & ~m & (A > 0.25))
    out = np.zeros((H, W, 4), np.uint8)
    out[m, :3] = rgb[q[m]].astype(np.uint8)
    out[m, 3] = 255
    # 5) contorno colorido de 1 px por dentro (a borda de baixo do recorte fica aberta);
    #    nas bordas de cima/esquerda (luz) o contorno é o tom mais escuro da rampa, não o contorno
    pad = np.pad(m, 1)
    up_, dn, lf, rt = pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
    borda = m & ~(up_ & dn & lf & rt)
    for y, x in zip(*np.where(borda)):
        if y == H - 1: continue
        M = mats[matmap[y, x]]
        luz = (not up_[y, x]) and dn[y, x] and rt[y, x] and not (not lf[y, x] and False)
        if M["brilho"]: idx = M["rampa"][0]
        elif luz and lf[y, x]: idx = M["rampa"][min(1, len(M["rampa"]) - 1)]
        else: idx = M["contorno"]
        out[y, x, :3] = rgb[idx].astype(np.uint8)
    return out




def boost(col):
    lab = PX.rgb_to_oklab(PX.lin_to_srgb(col))
    lab[..., 0] = np.clip((lab[..., 0] - 0.5) * 1.25 + 0.5, 0, 1)
    ch = np.hypot(lab[..., 1], lab[..., 2])
    lab[..., 0] = np.where(ch < 0.03, lab[..., 0] * 0.86, lab[..., 0])   # basalto bem mais escuro que no render
    lab[..., 1:] *= CHROMA[CID[0]]
    return lab


def kpal(cid, lab, mask, k=18):
    if cid not in _PAL:
        X = lab[mask]
        chroma = np.hypot(X[:, 1], X[:, 2])
        w = 1.0 + 30.0 * chroma
        C, _ = PX.kmeans(X, k, w=w, iters=60, seed=3)
        C = C[np.argsort(C[:, 0])]
        _PAL[cid] = C
    return _PAL[cid]


def convert2(cid, col, A, G, n):
    CID[0] = cid
    mask = A > 0.5
    lab = boost(col)
    C = kpal(cid, lab, mask)
    d = ((lab[:, :, None, :] - C[None, None]) ** 2 * np.array([1.0, 1.6, 1.6])).sum(-1)
    q = d.argmin(-1)
    H, W = mask.shape
    # limpeza: pixel isolado vira a moda dos vizinhos
    for _ in range(1):
        q2 = q.copy()
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if not mask[y, x]: continue
                nb = [q[y + dy, x + dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if mask[y + dy, x + dx]]
                if len(nb) >= 3 and q[y, x] not in nb:
                    vals, cnt = np.unique(nb, return_counts=True)
                    if cnt.max() >= 2: q2[y, x] = vals[cnt.argmax()]
        q = q2
    pr = np.clip(PX.oklab_to_rgb(C), 0, 255).astype(np.uint8)
    m = mask.copy()
    for _ in range(2):
        nbc = sum(np.roll(np.roll(m, dy, 0), dx, 1) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        m = (m & ~(nbc <= 1)) | ((nbc >= 4) & ~m & (A > 0.25))
    # remove pedaços soltos (punho que entra no canto do recorte etc.)
    from collections import deque
    lab_cc = np.zeros(m.shape, int); comps = []
    for y0, x0 in zip(*np.where(m)):
        if lab_cc[y0, x0]: continue
        k = len(comps) + 1; dq = deque([(y0, x0)]); lab_cc[y0, x0] = k; n_ = 0
        while dq:
            y, x = dq.popleft(); n_ += 1
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab_cc[yy, xx]:
                    lab_cc[yy, xx] = k; dq.append((yy, xx))
        comps.append(n_)
    big = max(comps) if comps else 0
    for k, n_ in enumerate(comps):
        cm = lab_cc == k + 1
        borda_dir = cm[:, -1].any() or cm[-1, :].any()
        if n_ < 0.03 * big or (borda_dir and n_ < 0.15 * big): m[cm] = False
    q = np.clip(q, 0, len(C) - 1)
    out = np.zeros((H, W, 4), np.uint8)
    out[m, :3] = pr[q[m]]
    out[m, 3] = 255
    gl = GLOW[cid]
    for y, x in zip(*np.where(m & (G > 0.14))):
        out[y, x, :3] = gl[2] if G[y, x] > 0.5 else gl[1]
    if EYE[0] is not None:
        out[m & EYE[0], :3] = (255, 244, 190)
    # contorno 1 px por dentro: tinta escura; nas bordas de cima/esquerda (luz), o tom mais escuro da cor
    pad = np.pad(m, 1)
    up_, dn, lf, rt = pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
    borda = m & ~(up_ & dn & lf & rt)
    ink = np.array(INKC[cid], np.uint8)
    for y, x in zip(*np.where(borda)):
        if y == H - 1: continue
        if (not up_[y, x] or not lf[y, x]) and dn[y, x] and rt[y, x]:
            out[y, x, :3] = (out[y, x, :3] * 0.45 + ink * 0.55).astype(np.uint8)
        else:
            out[y, x, :3] = ink
    return out


def main():
    cid = "ogrum"
    arr = load(cid)
    for tipo, box in CROPS[cid].items():
        for n in SIZES[tipo]:
            col, A, G = reduce(arr, box, n, cid)
            img = convert2(cid, col, A, G, n)
            Image.fromarray(img, "RGBA").save(f"{OUT}/{cid}_{n}.png")
            print("ok", cid, n)


if __name__ == "__main__":
    main()

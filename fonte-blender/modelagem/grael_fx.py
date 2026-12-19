#!/usr/bin/env python3
"""FX do especial do GRAEL ("Dobre do Abismo"), desenhados à mão por código na linguagem de fx_build.py
(Cv indexado, paleta limitada, contorno de 1 px, alfa binário). Arte olhando para a DIREITA.

Saída: /home/ruina/pdm/assets/grael/pixel/fx_grael.json + fx_grael_0.png ; prévia em out/grael/fx_folha.png
  dobre_lancamento : clarão + anéis concêntricos no choque dos punhos (origem = ponto do choque)
  dobre_onda (loop): anel de som elíptico (~80 px de alto) com ecos atrás e entalhes girando (origem = centro do anel)
  dobre_fim        : o anel se abre em fragmentos e some (origem = centro do anel)
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, pal, to_rgba

OUT = "/home/ruina/pdm/assets/grael/pixel"
PREV = "/home/ruina/work/out/grael"
P_DOB = pal('#081428', '#1c3a68', '#3a6fae', '#78b2e6', '#c2eaff', '#ffffff', '#2c5a62', '#6aa8a0')
#            1 contorno  2 azul-esc  3 azul      4 azul-cl  5 pálido   6 branco   7 pátina-esc 8 pátina-cl


def band(cv, cx, cy, rx, ry, th_front, th_back, cols, gaps=None, half=None):
    """anel elíptico com espessura em PIXELS variável (frente = direita mais grossa). cols: (externa, meio, interna)."""
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    X = xx - cv.ox - cx + 0.5; Y = yy - cv.oy - cy + 0.5
    ang = np.degrees(np.arctan2(Y / ry, X / rx)) % 360
    front = np.clip(np.cos(np.radians(ang)) * 0.5 + 0.5, 0, 1) ** 1.5
    th = th_back + (th_front - th_back) * front
    def inside(t):
        a = np.maximum(rx - t, 0.5); b = np.maximum(ry - t, 0.5)
        return (X / a) ** 2 + (Y / b) ** 2 <= 1.0
    out = inside(0)
    m = out & ~inside(th)
    if half == "front": m &= X >= -1
    if gaps is not None: m &= ~gaps(ang)
    c = np.full(m.shape, cols[2], np.int32)
    c[~inside(th * 0.66)] = cols[1]
    c[~inside(th * 0.33)] = cols[0]
    cv.a[m] = c[m]


def onda():
    frames = []
    W, H = 64, 100
    rng = random.Random(9)
    motes = [(rng.uniform(0, 1), rng.uniform(-36, 36)) for _ in range(10)]
    for f in range(6):
        cv = Cv(W, H, 40, H // 2)
        ph = f / 6.0
        pul = [0, 1, 2, 1, 0, -1][f]
        back = cv.new()
        # partículas de som que ficam para trás
        for o, yv in motes:
            u = (o + ph) % 1.0
            x = -14 - u * 22; y = yv * (1 - 0.3 * u)
            c = 5 if u < 0.35 else (4 if u < 0.7 else 3)
            back.px(x, y, c)
            if u < 0.3: back.px(x + 1, y, 4)
        # ecos (crescentes atrás, mais escuros)
        for k, (dx, ry, th) in enumerate(((-8, 34 + pul, 3.2), (-15, 27 + pul, 2.4), (-21, 20, 1.8))):
            if k == 2 and f % 2: continue
            band(back, dx, 0, 9 - k, ry, th, th * 0.5, (4 - min(k, 1), 3, 2), half="front")
        back.outline(1, conn=4)
        cv.comp(back)
        ring = cv.new()
        ry = 40 + pul; rx = 12 + (1 if pul > 0 else 0)
        band(ring, 0, 0, rx, ry, 6.5, 2.5, (5, 4, 3))
        # brilho na borda da frente
        band(ring, 0, 0, rx, ry, 2.0, 0.0, (6, 6, 6), half="front",
             gaps=lambda a: ((a > 40) & (a < 320)) & ~((a > 354) | (a < 6)))
        # entalhes (padrão de ondas do elmo) girando pelo anel
        for j in range(10):
            a = math.radians(j * 36 + ph * 36)
            x = (rx - 3) * math.cos(a); y = (ry - 3) * math.sin(a)
            if math.cos(a) > -0.2:
                ring.px(x, y, 2); ring.px(x, y + (1 if math.sin(a) > 0 else -1), 2)
        # anel interno fino (pátina) — sopro do bronze
        band(ring, -2, 0, rx * 0.6, ry * 0.8, 1.6, 1.0, (8, 8, 7), half="front",
             gaps=lambda a: ((a > 60) & (a < 300)) | (((a + 360 * 0) // 24 % 2) == int(f % 2)))
        ring.outline(1, conn=4)
        cv.comp(ring)
        frames.append(cv)
    return frames, P_DOB


def lancamento():
    frames = []
    for f in range(6):
        cv = Cv(56, 56, 28, 28)
        L = cv.new()
        if f <= 1:  # clarão de choque em cruz achatada
            rr = 6 + 4 * f
            L.poly([(rr + 4, 0), (2, -2), (0, -rr), (-2, -2), (-rr, 0), (-2, 2), (0, rr), (2, 2)], 5)
            L.poly([(rr - 1, 0), (1, -1), (0, -rr + 4), (-1, -1), (-rr + 4, 0), (-1, 1), (0, rr - 4), (1, 1)], 6)
        for k in range(3):
            r = 4 + 7 * (f - k)
            if r < 3 or r > 26: continue
            th = max(1.5, 4.0 - 0.6 * (f - k))
            cols = (5, 4, 3) if f - k < 2 else (4, 3, 2)
            band(L, 0, 0, r * 0.62, r, th, th * 0.7, cols,
                 gaps=(lambda a, f=f: ((a.astype(int) // 30) % 3 == 0)) if f >= 3 else None)
        if 1 <= f <= 3:  # centelhas
            rng = random.Random(f)
            for _ in range(6):
                a = rng.uniform(0, 6.28); d = 9 + 4 * f + rng.uniform(-2, 2)
                x, y = math.cos(a) * d * 0.8, math.sin(a) * d
                L.px(x, y, 6); L.px(x + 1, y, 4); L.px(x - 1, y, 4)
        L.outline(1, conn=4)
        cv.comp(L)
        frames.append(cv)
    return frames, P_DOB


def fim():
    frames = []
    rng = random.Random(4)
    frags = [(rng.uniform(0, 360), rng.uniform(0.9, 1.4), rng.choice((1, 2))) for _ in range(22)]
    for f in range(6):
        cv = Cv(80, 120, 40, 60)
        L = cv.new()
        ry = 41 + 4 * f; rx = 13 + 2 * f
        if f < 4:
            thf = max(1.5, 5.5 - f)
            band(L, 0, 0, rx, ry, thf, max(0.8, thf * 0.5), (5, 4, 3) if f < 2 else (4, 3, 2),
                 gaps=lambda a, f=f: ((a.astype(int) + 7 * f) // 18 % 4) < f + 1)
        for a, sp, sz in frags:
            if f == 0: continue
            k = 1 + 0.18 * f * sp
            x = rx * k * math.cos(math.radians(a)); y = ry * k * math.sin(math.radians(a))
            x += 3 * f * sp
            c = 6 if f < 2 else (5 if f < 4 else 3)
            if f >= 5 and sz == 1: continue
            L.rect(x, y, sz, sz if f < 4 else 1, c)
        L.outline(1, conn=4)
        cv.comp(L)
        frames.append(cv)
    return frames, P_DOB


def build():
    anims = [("dobre_lancamento", False, lancamento()), ("dobre_onda", True, onda()), ("dobre_fim", False, fim())]
    items = []
    for name, loop, (frs, palette) in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, palette)
            ys, xs = np.nonzero(img[:, :, 3])
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 512; x = y = shelf = 0; pad = 1
    for it in sorted(items, key=lambda k: -k["img"].shape[0]):
        h, w = it["img"].shape[:2]
        if x + w + pad > PW: x = 0; y += shelf + pad; shelf = 0
        it["pos"] = (x + pad, y + pad); x += w + pad; shelf = max(shelf, h)
    PH = 1 << (y + shelf + 2 * pad - 1).bit_length()
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it["pos"], it["img"].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it["img"]
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(page, "RGBA").save(os.path.join(OUT, "fx_grael_0.png"), optimize=True)
    data = {"fps": 15, "animacoes": {}}
    for name, loop, _ in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        data["animacoes"][name] = {"loop": loop, "quadros": [
            {"pagina": 0, "rect": [int(t["pos"][0]), int(t["pos"][1]), int(t["img"].shape[1]), int(t["img"].shape[0])],
             "origem": [int(t["org"][0]), int(t["org"][1])]} for t in q]}
    data["notas"] = {"dobre_onda": "origem no centro do anel; anel ~82 px de alto, frente (borda grossa) para a direita",
                     "dobre_lancamento": "origem no ponto do choque dos punhos",
                     "dobre_fim": "origem no centro do anel (mesmo ponto da onda)"}
    json.dump(data, open(os.path.join(OUT, "fx_grael.json"), "w"), indent=1, ensure_ascii=False)
    # prévia 4x
    S = 4; rows = []
    for name, loop, _ in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        rows.append(q)
    cw = max(it["img"].shape[1] for it in items) + 6; rh = max(it["img"].shape[0] for it in items) + 6
    pv = Image.new("RGBA", (cw * 6 * S, rh * 3 * S), (60, 52, 84, 255))
    for r, q in enumerate(rows):
        for c, it in enumerate(q):
            im = Image.fromarray(it["img"], "RGBA"); im = im.resize((im.size[0] * S, im.size[1] * S), Image.NEAREST)
            pv.alpha_composite(im, ((c * cw + cw // 2 - it["org"][0]) * S, (r * rh + rh // 2 - it["org"][1]) * S))
    pv.convert("RGB").save(os.path.join(PREV, "fx_folha.png"))
    print("FX OK", {k: len(v["quadros"]) for k, v in data["animacoes"].items()}, page.shape)


if __name__ == "__main__":
    build()

#!/usr/bin/env python3
"""FX do especial da VESPERA ("PÓ DO ECLIPSE"), pixel art desenhada por código na mesma linguagem do fx_build.py
(contorno escuro, 3–4 tons, alfa binário). Usa só as utilidades de desenho do fx_build (Cv, blob, star_pts).

Saída: /home/ruina/pdm/assets/vespera/pixel/fx_vespera.json + fx_vespera_0.png
Prévia: /home/ruina/work/out/vespera/folha_fx_vespera.png (4x) + fx_vespera.gif
Animações (arte olhando para a DIREITA):
  eclipse_lancamento — eclipse (disco escuro com coroa prateada) se abre na frente das mãos e borrifa pó; origem = centro.
  eclipse_nuvem (loop) — nuvem de pó prateado/rosado cintilante (~64x40 px), flutua devagar; origem = centro da nuvem.
  eclipse_fim — a nuvem se desfaz em ciscos e brilhos; origem = centro.
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, blob, star_pts, to_rgba, pal

OUT_ASSET = "/home/ruina/pdm/assets/vespera/pixel"
OUT_PREV = "/home/ruina/work/out/vespera"
FPS = 15
P_ECL = pal("#140c30", "#3a3472", "#7a78b0", "#b8bcdc", "#e8eaf8", "#ffffff", "#e6a8c0", "#f6d4e0", "#9a5a84", "#221a4e")
#            1 contorno  2 índigo    3 lilás-cinza 4 prata  5 claro     6 branco   7 rosa     8 rosa-cl  9 rosa-esc 10 disco


def sparkle(cv, x, y, r, c, c2=None):
    """brilho de 4 pontas (cruz com miolo)."""
    for k in range(-r, r + 1):
        cv.px(x + k, y, c if abs(k) < r else (c2 or c)); cv.px(x, y + k, c if abs(k) < r else (c2 or c))
    if r >= 3:
        cv.px(x - 1, y - 1, c2 or c); cv.px(x + 1, y + 1, c2 or c); cv.px(x + 1, y - 1, c2 or c); cv.px(x - 1, y + 1, c2 or c)


def crescent(cv, x, y, r, c, phase=0.45):
    X, Y = x + cv.ox, y + cv.oy
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    a = (xx - X) ** 2 + (yy - Y) ** 2 <= r * r
    b = (xx - X - r * phase) ** 2 + (yy - Y + r * 0.2) ** 2 <= (r * 0.85) ** 2
    cv.a[a & ~b] = c


def cloud_layer(cv, t, scale=1.0, spread=1.0, rng_seed=5, cols_main=(5, 4, 3), holes=0.05):
    """corpo da nuvem: tufos numa elipse; t em [0,1) para o movimento periódico."""
    rng = random.Random(rng_seed)
    L = cv.new()
    parts = []
    for k in range(11):
        a = 2 * math.pi * k / 11 + rng.uniform(-0.2, 0.2)
        rx, ry = 22 * spread, 11 * spread
        w = 2 * math.pi * t + k * 1.7
        x = rx * math.cos(a) * rng.uniform(0.4, 1.0) + 1.6 * math.cos(w)
        y = ry * math.sin(a) * rng.uniform(0.4, 1.0) + 1.3 * math.sin(w * 1.0 + 0.5)
        r = rng.uniform(6.5, 9.5) * scale * (1 + 0.08 * math.sin(w))
        parts.append((x, y, r))
    parts.append((0, 0, 11 * scale))
    for (x, y, r) in parts:
        if r < 1: continue
        cols = cols_main if y < 0 else (cols_main[1], cols_main[2], 2)
        L.comp(blob(cv, x, y, r, random.Random(int(rng_seed * 97 + x * 7 + y * 3)), cols, 0.8, holes))
    return L


def nuvem():
    frames = []
    W, H = 96, 64
    rng = random.Random(3)
    motes = [(rng.uniform(-34, 34), rng.uniform(-20, 20), rng.choice((4, 5, 7, 8)), rng.uniform(0, 1)) for _ in range(26)]
    stars = [(rng.uniform(-22, 22), rng.uniform(-11, 11), rng.uniform(0, 1), rng.choice((6, 8))) for _ in range(9)]
    N = 8
    for f in range(N):
        t = f / N
        cv = Cv(W, H, W // 2, H // 2)
        L = cloud_layer(cv, t)
        # veios rosados dentro do pó (redemoinho)
        yy, xx = np.mgrid[0:H, 0:W]
        X, Y = xx - cv.ox, yy - cv.oy
        ang = np.arctan2(Y * 2, X); rr = np.hypot(X, Y * 2)
        swirl = np.sin(ang * 2 + rr * 0.22 - 2 * math.pi * t) > 0.82
        m = (L.a > 0) & swirl & (L.a != 0)
        L.a[m & (L.a >= 4)] = 8; L.a[m & (L.a == 3)] = 7
        L.outline(1, conn=4)
        cv.comp(L)
        # crescente prateado no meio (o "eclipse" do pó)
        crescent(cv, -3, -1, 5, 6, 0.5)
        # ciscos em volta, girando devagar
        for (mx, my, c, ph) in motes:
            a = 2 * math.pi * (t * 0.5 + ph)
            x = mx + 2.2 * math.cos(a); y = my + 1.5 * math.sin(a) - 1.5 * ((t + ph) % 1.0)
            if (abs(mx) / 34) ** 2 + (abs(my) / 20) ** 2 > 0.35:
                cv.px(x, y, c)
                if c in (5, 8) and ((f + int(ph * 8)) % 4 == 0): cv.px(x + 1, y, c)
        # cintilação
        for (sx, sy, ph, c) in stars:
            k = (f + int(ph * N)) % N
            if k < 3:
                sparkle(cv, sx, sy, (1, 3, 2)[k], 6 if k == 1 else c, c)
        frames.append(cv)
    return frames, P_ECL


def lancamento():
    frames = []
    W, H = 96, 80
    rng = random.Random(11)
    spray = [(rng.uniform(-0.9, 0.9), rng.uniform(1.2, 3.2), rng.choice((4, 5, 7, 8, 6))) for _ in range(40)]
    R = [2, 5, 9, 12, 13, 12, 10, 7, 4]
    for f in range(len(R)):
        cv = Cv(W, H, 30, H // 2)
        r = R[f]
        if f == 0:
            sparkle(cv, 0, 0, 3, 6, 5)
        else:
            # coroa: anel prateado irregular com raios curtos (eclipse)
            L = cv.new()
            if f <= 6:
                for k in range(16):
                    a = 2 * math.pi * k / 16 + f * 0.15
                    ln = r * (1.25 + 0.25 * ((k * 7) % 3)) if f < 6 else r * 1.15
                    L.line((r * 0.9 * math.cos(a), r * 0.9 * math.sin(a)), (ln * math.cos(a), ln * math.sin(a)), 4 if k % 2 else 5)
                L.disc(0, 0, r + 1, 5)
                L.disc(0, 0, r, 6 if f in (2, 3) else 4)
                L.disc(-1, 0, r - 1, 10)              # disco escuro (lua cobrindo)
                if r > 6: L.disc(-2, -1, max(1, r - 4), 2)
                if f >= 5:
                    yy, xx = np.mgrid[0:H, 0:W]
                    hole = ((xx - cv.ox) * 3 + (yy - cv.oy) * 5 + f * 11) % 7 < (f - 4)
                    L.a[hole & (L.a > 0)] = 0
                L.outline(1, conn=4)
            cv.comp(L)
            # crescente rosado na borda da frente
            if 2 <= f <= 6: crescent(cv, r * 0.25, 0, max(2, r - 2), 8, -0.55)
            # borrifo de pó para a frente (direita)
            for (vy, vx, c) in spray:
                tt = f - 0.5
                x = vx * tt * 4.0 + 2; y = vy * tt * 3.2 + 0.08 * tt * tt * vy * 6
                if tt > 0 and x < W - cv.ox - 2: cv.px(x, y, c)
                if tt > 1.5 and c in (5, 6): cv.px(x - 1, y, 4)
            if f in (2, 4, 6): sparkle(cv, r + 4, -r + 1, 2, 6, 8)
        frames.append(cv)
    return frames, P_ECL


def fim():
    frames = []
    W, H = 100, 72
    rng = random.Random(17)
    bits = [(rng.uniform(-26, 26), rng.uniform(-14, 14), rng.uniform(-1.5, 1.5), rng.uniform(-1.8, 0.4),
             rng.choice((3, 4, 5, 7, 8))) for _ in range(46)]
    N = 7
    for f in range(N):
        cv = Cv(W, H, W // 2, H // 2)
        if f < 3:
            L = cloud_layer(cv, 0.0, scale=1.0 - 0.22 * f, spread=1.0 + 0.18 * f, holes=0.06 + 0.2 * f,
                            cols_main=((6, 5, 4), (5, 4, 3), (4, 3, 2))[f])
            L.outline(1 if f < 2 else 2, conn=4)
            cv.comp(L)
        for (x0, y0, vx, vy, c) in bits:
            tt = f + 1
            x = x0 * (1 + 0.12 * tt) + vx * tt; y = y0 * (1 + 0.08 * tt) + vy * tt
            if f >= N - 2 and (int(x0 * 10) % 3 == 0): continue
            cv.px(x, y, c if f < N - 1 else 3)
        if f in (1, 3): sparkle(cv, 8, -6, 3, 6, 8); sparkle(cv, -12, 5, 2, 6, 5)
        if f == 5: sparkle(cv, -4, -9, 1, 5)
        frames.append(cv)
    return frames, P_ECL


def build():
    anims = [("eclipse_lancamento", False, lancamento()), ("eclipse_nuvem", True, nuvem()), ("eclipse_fim", False, fim())]
    items = []
    for name, loop, (frs, palette) in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, palette)
            ys, xs = np.nonzero(img[:, :, 3])
            if len(xs) == 0: raise SystemExit("quadro vazio %s %d" % (name, i))
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 512; pad = 1
    order = sorted(range(len(items)), key=lambda k: -items[k]["img"].shape[0])
    x = y = shelf = 0
    for k in order:
        h, w = items[k]["img"].shape[:2]
        if x + w + pad > PW: x = 0; y += shelf + pad; shelf = 0
        items[k]["pos"] = (x + pad, y + pad); x += w + pad; shelf = max(shelf, h)
    PH = 1 << (y + shelf + 2 * pad - 1).bit_length()
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it["pos"], it["img"].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it["img"]
    os.makedirs(OUT_ASSET, exist_ok=True); os.makedirs(OUT_PREV, exist_ok=True)
    Image.fromarray(page, "RGBA").save(os.path.join(OUT_ASSET, "fx_vespera_0.png"), optimize=True)
    data = {"fps": FPS, "pagina_png": ["fx_vespera_0.png"], "animacoes": {}}
    for name, loop, _ in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        data["animacoes"][name] = {"loop": loop, "quadros": [
            {"pagina": 0, "rect": [int(t["pos"][0]), int(t["pos"][1]), int(t["img"].shape[1]), int(t["img"].shape[0])],
             "origem": [int(t["org"][0]), int(t["org"][1])]} for t in q]}
    data["notas"] = {
        "eclipse_lancamento": "origem no centro do eclipse; ponha na frente das mãos dela (~0,45 m à frente, altura da cabeça)",
        "eclipse_nuvem": "origem no centro da nuvem (~64x40 px); voa reto e devagar na altura da cabeça; quem agacha passa por baixo",
        "eclipse_fim": "origem no centro; toca quando a nuvem acerta ou chega ao fim do alcance",
    }
    json.dump(data, open(os.path.join(OUT_ASSET, "fx_vespera.json"), "w"), indent=1, ensure_ascii=False)
    # prévia 4x
    SC = 4; rows = []
    for name, loop, _ in anims:
        its = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        Lx = max(it["org"][0] for it in its); Rx = max(it["img"].shape[1] - it["org"][0] for it in its)
        T = max(it["org"][1] for it in its); B = max(it["img"].shape[0] - it["org"][1] for it in its)
        cw, ch = Lx + Rx + 4, T + B + 4
        row = Image.new("RGBA", ((cw + 2) * len(its) + 2, ch + 12), (24, 20, 34, 255)); d = ImageDraw.Draw(row)
        d.text((2, 0), name, fill=(200, 200, 220, 255))
        for k, it in enumerate(its):
            ox = 2 + k * (cw + 2); oy = 10
            d.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], fill=(40, 34, 56, 255))
            gx, gy = ox + 2 + Lx, oy + 2 + T
            row.alpha_composite(Image.fromarray(it["img"], "RGBA"), (gx - it["org"][0], gy - it["org"][1]))
        rows.append(row)
    Wd = max(r.width for r in rows); Ht = sum(r.height + 2 for r in rows)
    sh = Image.new("RGBA", (Wd, Ht), (16, 13, 24, 255)); y = 0
    for r in rows: sh.alpha_composite(r, (0, y)); y += r.height + 2
    sh.resize((Wd * SC, Ht * SC), Image.NEAREST).save(os.path.join(OUT_PREV, "folha_fx_vespera.png"))
    print("FX OK", {k: len(v["quadros"]) for k, v in data["animacoes"].items()})


if __name__ == "__main__":
    build()

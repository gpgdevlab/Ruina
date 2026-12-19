#!/usr/bin/env python3
"""FX do especial do Ogrum ("Marretada de Brasa") em pixel art, desenhados por código na mesma linguagem dos FX do
jogo (fx_build.py: paleta indexada, contorno escuro, alfa binário, arte olhando para a DIREITA).

Saída: /home/ruina/pdm/assets/ogrum/pixel/fx_ogrum.json + fx_ogrum_0.png
Prévia: /home/ruina/work/out/ogrum/folha_fx_ogrum.png
  brasa_lancamento — faíscas e calor saindo do punho-bigorna enquanto ele carrega (origem = centro do punho)
  brasa_rastro     — loop, rastro de faíscas/calor ATRÁS dele durante a investida (origem = chão sob a bacia;
                     a arte fica à esquerda da origem, de x=-78 a +8, até ~100 px de altura)
  brasa_impacto    — explosão de faíscas, lascas de basalto e ferro (origem = ponto do impacto, na altura do punho)
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, star_pts, shard, pal, to_rgba

OUT_ASSET = "/home/ruina/pdm/assets/ogrum/pixel"
OUT_PREV = "/home/ruina/work/out/ogrum"
FPS = 15
P = pal("#2a0904", "#8e1e08", "#d6501a", "#ff8a1e", "#ffc844", "#fff0a0", "#ffffff",
        "#1c1b26", "#3a3848", "#625e74", "#94909e")
# 1 contorno, 2 vermelho-escuro, 3 laranja-vermelho, 4 laranja, 5 âmbar, 6 amarelo, 7 branco,
# 8 basalto-escuro, 9 basalto, 10 basalto-claro, 11 cinza (poeira)


def streak(cv, x, y, ang, ln, head=6, body=4, tail=3):
    """faísca riscada: cabeça clara, corpo e cauda mais escuros (cauda para trás da direção)."""
    ca, sa = math.cos(ang), math.sin(ang)
    n = max(1, int(round(ln)))
    for k in range(n + 1):
        t = k / max(1, n)
        c = head if t < 0.25 else (body if t < 0.65 else tail)
        cv.px(x - ca * k, y - sa * k, c)


def ember(cv, x, y, big=False, c=5):
    cv.px(x, y, c)
    if big:
        cv.px(x + 1, y, c); cv.px(x, y + 1, c); cv.px(x + 1, y + 1, 4)


def chip(cv, x, y, ang, s, cols=(10, 9, 8)):
    """lasca de basalto angulosa (triângulo/quadrilátero), 3 tons."""
    pts = []
    for i in range(4 if s > 2 else 3):
        a = ang + i * (2 * math.pi / (4 if s > 2 else 3)) + 0.3 * math.sin(i * 7 + ang)
        r = s * (0.7 + 0.5 * ((i * 37) % 5) / 5)
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    L = cv.new(); L.poly(pts, cols[1])
    L.px(pts[0][0], pts[0][1], cols[0])
    L.outline(1, conn=4)
    cv.comp(L)


# ------------------------------------------------------------------ brasa_lancamento
def lancamento():
    frames = []
    W = 44
    rng = random.Random(21)
    sparks = [(rng.uniform(-math.pi * 0.95, -math.pi * 0.05) if i % 3 else rng.uniform(-math.pi, math.pi),
               rng.uniform(0.6, 1.0), rng.uniform(0, 0.5)) for i in range(16)]
    for k in range(8):
        cv = Cv(W, W, W // 2, W // 2)
        t = k / 7
        # brilho do punho (pulsa): estrela de calor quadrada (bigorna) com miolo branco
        pul = [0.55, 0.85, 1.0, 0.9, 1.0, 0.85, 0.7, 0.5][k]
        ro = 7.5 * pul; ri = 4.5 * pul
        base = cv.new()
        base.poly(star_pts(0, 0, 4, ro, ri, math.pi / 4 + 0.15 * k, rng=random.Random(k), jit=0.12), 3)
        base.poly(star_pts(0, 0, 4, ro * 0.66, ri * 0.66, math.pi / 4 + 0.15 * k), 5)
        base.poly(star_pts(0, 0, 4, ro * 0.34, ri * 0.4, math.pi / 4), 6 if k % 2 else 7)
        base.outline(1)
        if k in (2, 4):          # estalo: anel quebrado
            r = base.new(); r.ring(0, 0, 11, 10, 4, 1, gaps=lambda g: (g % 45) < 18); cv.comp(r)
        cv.comp(base)
        # faíscas que saem para cima e para os lados (riscos com cauda), e brasas caindo
        sp = cv.new()
        for i, (a, v, d0) in enumerate(sparks):
            tt = t - d0
            if tt <= 0 or tt > 0.75: continue
            r = 5 + 26 * v * tt
            x, y = r * math.cos(a), r * math.sin(a) + 30 * tt * tt
            ln = 2 + int(4 * v * (1 - tt))
            streak(sp, x, y, math.atan2(math.sin(a) * 26 * v + 60 * tt, math.cos(a) * 26 * v), ln,
                   head=7 if tt < 0.3 else 6, body=5, tail=3 if tt < 0.5 else 2)
        sp.outline(1, conn=4)
        cv.comp(sp)
        for i in range(3):
            ember(cv, rng.uniform(-14, 14), rng.uniform(-14, 10) + 10 * t, big=(i == 0), c=5 if i else 6)
        frames.append(cv)
    return frames


# ------------------------------------------------------------------ brasa_rastro (loop)
def rastro():
    frames = []
    W, H, ox, oy = 96, 112, 84, 106          # origem no chão, arte para trás (esquerda)
    rng = random.Random(33)
    # partículas fixas no ciclo: cada uma desloca para trás (esquerda) e some; ciclo de 6 quadros sem emenda
    NF = 6
    parts = []
    for i in range(26):
        y = -rng.uniform(8, 96) if i % 4 else -rng.uniform(2, 14)
        parts.append((rng.uniform(0, 1), y, rng.uniform(0.7, 1.3), i))
    for k in range(NF):
        cv = Cv(W, H, ox, oy)
        ph = k / NF
        # ondas de calor (faixas onduladas laranja-escuro) atrás do corpo, três alturas
        heat = cv.new()
        for band, (yc, amp, ln) in enumerate(((-82, 3, 46), (-55, 4, 60), (-28, 3, 52))):
            for xx in range(ln):
                x = -14 - xx
                yy = yc + amp * math.sin((xx * 0.32) + 2 * math.pi * ph * 2 + band)
                fade = xx / ln
                if (xx + k * 3 + band * 5) % 9 < 6 - 4 * fade:
                    heat.px(x, yy, 3 if fade < 0.4 else 2)
                    if fade < 0.25: heat.px(x, yy - 1, 4)
        heat.outline(1, conn=4)
        cv.comp(heat)
        # faíscas riscadas voando para trás
        sp = cv.new()
        for u0, y, v, i in parts:
            u = (u0 + ph) % 1.0
            x = -10 - 66 * u * v
            yy = y + 10 * u * u * (1 if y < -20 else 0.3)
            ln = int(2 + 5 * (1 - u))
            if u > 0.92: continue
            streak(sp, x, yy, math.pi * 0.03, ln, head=7 if u < 0.25 else 6, body=5 if u < 0.6 else 4, tail=3)
        sp.outline(1, conn=4)
        cv.comp(sp)
        # brasas rolando no chão e lascas pequenas
        for i in range(5):
            u = (i / 5 + ph) % 1.0
            ember(cv, -16 - 60 * u, -1 - (i % 2), big=i % 2 == 0, c=5 if u < 0.5 else 4)
        for i in range(2):
            u = (i / 2 + ph + 0.25) % 1.0
            chip(cv, -24 - 50 * u, -3 - 6 * math.sin(math.pi * u), u * 6 + i, 2.2)
        frames.append(cv)
    return frames


# ------------------------------------------------------------------ brasa_impacto
def impacto():
    frames = []
    W = 96
    rng = random.Random(47)
    chips = [(rng.uniform(-1.3, 1.3), rng.uniform(0.7, 1.2), rng.uniform(2.2, 3.6)) for _ in range(9)]
    sparks = [(rng.uniform(-1.6, 1.6) + (0 if i % 4 else math.pi), rng.uniform(0.6, 1.1)) for i in range(22)]
    spec = ["pre", "estouro", "max", "anel", "lascas", "lascas2", "fim", "fim2"]
    for k, kind in enumerate(spec):
        cv = Cv(W, W, W // 2 - 10, W // 2)
        t = k / (len(spec) - 1)
        if kind == "pre":
            cv.poly(star_pts(0, 0, 4, 9, 3, 0.1, sx=1.2), 6)
            cv.poly(star_pts(0, 0, 4, 5, 2, 0.1), 7)
            cv.outline(1)
        if kind in ("estouro", "max"):
            big = kind == "max"
            ro = 20 if not big else 26; ri = 7 if not big else 9
            rr = random.Random(5)
            back = star_pts(0, 0, 9, ro * 1.05, ri * 1.2, 0.2, rr, 0.3, dirx=0.5)
            cv.poly(back, 2)
            out = star_pts(0, 0, 7, ro, ri, 0.0, random.Random(9), 0.25, dirx=0.45)
            cv.poly(out, 3)
            cv.poly([(x * 0.7, y * 0.7) for x, y in out], 4)
            cv.poly([(x * 0.46, y * 0.46) for x, y in out], 5)
            cv.poly([(x * 0.26, y * 0.26) for x, y in out], 6 if big else 7)
            if big:
                hole = cv.new(); hole.poly(star_pts(0, 0, 7, ri * 1.3, ri * 0.8, 0.45), 1)
                cv.a[hole.a > 0] = 0
                f = cv.a > 0; edge = np.zeros_like(f)
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)): edge |= np.roll(np.roll(hole.a > 0, dy, 0), dx, 1)
                cv.a[edge & f] = 7
            cv.outline(1)
        if kind in ("anel", "lascas", "lascas2", "fim", "fim2", "max"):
            # anel de choque de brasa achatado (o golpe é para a frente)
            rr_ = {"max": 24, "anel": 30, "lascas": 35, "lascas2": 38, "fim": 40, "fim2": 41}[kind]
            th = {"max": 1, "anel": 3, "lascas": 2, "lascas2": 1, "fim": 1, "fim2": 1}[kind]
            ring = cv.new()
            ring.ring(4, 0, rr_ * 0.75, rr_, 4 if kind in ("anel", "max") else 3, th,
                      gaps=lambda g: ((g + k * 13) % 40) < (8 + 6 * k))
            if kind == "anel":
                ring.ring(4, 0, rr_ * 0.75 - 2, rr_ - 2, 6, 1, gaps=lambda g: (g % 40) < 22)
            ring.outline(1, conn=4)
            cv.comp(ring)
        if kind in ("anel", "lascas", "lascas2", "fim", "fim2"):
            sp = cv.new()
            for a, v in sparks:
                r = 8 + 52 * v * (t - 0.25)
                if r < 6: continue
                x, y = r * math.cos(a) * (1.25 if math.cos(a) > 0 else 0.9), r * math.sin(a) + 26 * (t - 0.25) ** 2
                if kind.startswith("fim") and (int(a * 10) % 3 == 0): continue
                ln = 3 + int(5 * v * (1 - t))
                streak(sp, x, y, a + 0.3 * (t - 0.25), ln, head=7 if t < 0.6 else 6, body=5, tail=3 if t < 0.7 else 2)
            sp.outline(1, conn=4)
            cv.comp(sp)
            for a, v, s in chips:      # lascas de basalto e ferro voando para a frente e caindo
                r = 6 + 44 * v * (t - 0.25)
                x, y = r * math.cos(a) * 1.3 + 4, r * math.sin(a) + 40 * (t - 0.25) ** 2
                chip(cv, x, y, a * 3 + k, s * (1 - 0.3 * t), cols=(10, 9, 8) if int(s * 10) % 3 else (11, 10, 9))
        if kind == "anel":
            cv.poly(star_pts(0, 0, 4, 6, 2.5, 0.4), 6)
            cv.px(0, 0, 7)
        frames.append(cv)
    return frames


def build():
    anims = [("brasa_lancamento", False, lancamento()), ("brasa_rastro", True, rastro()), ("brasa_impacto", False, impacto())]
    items = []
    for name, loop, frs in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, P)
            ys, xs = np.nonzero(img[:, :, 3])
            if len(xs) == 0: raise SystemExit(f"quadro vazio: {name}[{i}]")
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
    os.makedirs(OUT_ASSET, exist_ok=True)
    for f in os.listdir(OUT_ASSET):
        if f.startswith("fx_ogrum_") and f.endswith(".png"): os.remove(os.path.join(OUT_ASSET, f))
    Image.fromarray(page, "RGBA").save(os.path.join(OUT_ASSET, "fx_ogrum_0.png"), optimize=True)
    data = {"fps": FPS, "animacoes": {}}
    for name, loop, frs in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        data["animacoes"][name] = {"loop": loop, "quadros": [
            {"pagina": 0, "rect": [int(it["pos"][0]), int(it["pos"][1]), int(it["img"].shape[1]), int(it["img"].shape[0])],
             "origem": [int(it["org"][0]), int(it["org"][1])]} for it in q]}
    data["notas"] = {
        "brasa_lancamento": "origem = centro do punho-bigorna (mão direita) nos quadros de carga do special",
        "brasa_rastro": "loop; origem = chão sob a bacia do Ogrum; a arte fica atrás dele (x de -78 a +8)",
        "brasa_impacto": "origem = ponto do impacto (frente do punho), golpe para a direita",
    }
    json.dump(data, open(os.path.join(OUT_ASSET, "fx_ogrum.json"), "w"), indent=1, ensure_ascii=False)
    # prévia 4x alinhada pela origem
    rows = []
    for name, loop, frs in anims:
        its = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        L = max(it["org"][0] for it in its); R = max(it["img"].shape[1] - it["org"][0] for it in its)
        T = max(it["org"][1] for it in its); B = max(it["img"].shape[0] - it["org"][1] for it in its)
        cw, ch = L + R + 4, T + B + 4
        row = Image.new("RGBA", ((cw + 2) * len(its) + 2, ch + 12), (24, 20, 34, 255))
        d = ImageDraw.Draw(row); d.text((2, 0), name, fill=(200, 200, 220, 255))
        for k, it in enumerate(its):
            ox = 2 + k * (cw + 2); oy = 10
            d.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], fill=(40, 34, 56, 255))
            gx, gy = ox + 2 + L, oy + 2 + T
            d.line([ox, gy, ox + cw - 1, gy], fill=(64, 56, 84, 255)); d.line([gx, oy, gx, oy + ch - 1], fill=(64, 56, 84, 255))
            row.alpha_composite(Image.fromarray(it["img"], "RGBA"), (gx - it["org"][0], gy - it["org"][1]))
        rows.append(row)
    Wd = max(r.width for r in rows); Ht = sum(r.height + 2 for r in rows)
    sheet = Image.new("RGBA", (Wd, Ht), (16, 13, 24, 255)); y = 0
    for r in rows: sheet.alpha_composite(r, (0, y)); y += r.height + 2
    sheet.resize((Wd * 3, Ht * 3), Image.NEAREST).save(os.path.join(OUT_PREV, "folha_fx_ogrum.png"))
    print("FX OK", {n: len(f) for n, _, f in anims}, page.shape)


if __name__ == "__main__":
    build()

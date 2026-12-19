#!/usr/bin/env python3
"""FX do especial do ODRANE ("Arpão das Profundezas") em pixel art desenhada por código, mesma linguagem do
fx_build.py (reaproveita a classe Cv de lá, só leitura).
Saída: /home/ruina/pdm/assets/odrane/pixel/fx_odrane.json + fx_odrane_0.png ; prévia out/odrane/folha_fx.png
Animações: arpao_lancamento (jato de bolhas/água na boca do lançador; origem = boca do cano),
           arpao_voo (loop; arpão farpado com corrente e bolhas; origem = PONTA do arpão, corpo para a esquerda),
           arpao_fim (bolhas/espirro do impacto; origem = ponto do impacto),
           arpao_corrente (extra, loop de 1 quadro: 2 elos de corrente, 12 px, para ladrilhar do lançador ao arpão;
                           origem = ponta esquerda, no meio da altura)."""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, star_pts, to_rgba, pal

OUT_ASSET = "/home/ruina/pdm/assets/odrane/pixel"
OUT_PREV = "/home/ruina/work/out/odrane"
FPS = 15
P = pal("#04121a", "#26323f", "#4a5e6e", "#8ea6b2", "#174a66", "#3f93b8", "#9fe0f2", "#f2ffff",
        "#169480", "#4ee6c6", "#ccffee")
# 1 contorno 2 ferro-esc 3 ferro 4 ferro-cl 5 água-esc 6 água 7 água-cl 8 branco 9 brilho-esc 10 brilho 11 brilho-cl


def bubble(cv, x, y, r):
    if r <= 0.6:
        cv.px(x, y, 7); return
    cv.disc(x, y, r, 6)
    if r >= 2: cv.disc(x + 0.3, y + 0.3, r - 1, 5)
    cv.px(x - max(1, r // 2), y - max(1, r // 2), 8)


def chain(cv, x0, x1, y0, ph, amp=1.2):
    """elos alternados (oval deitado / barra em pé), da direita (x1) para a esquerda (x0)."""
    x = x1; k = 0
    while x > x0:
        y = y0 + amp * math.sin(x * 0.35 + ph)
        if k % 2 == 0:
            cv.ring(x - 3, y, 3.4, 2.2, 3)
            cv.px(x - 4, y - 2, 4); cv.px(x - 3, y - 2, 4)
        else:
            cv.line((x - 5, y), (x - 1, y), 2, 1)
            cv.px(x - 3, y, 4)
        x -= 5; k += 1


def harpoon(cv, f):
    """arpão com a ponta em (0,0) apontando para a direita."""
    head = [(0, 0), (-10, -4), (-15, -8), (-12, -3), (-17, -2), (-17, 2), (-12, 3), (-15, 8), (-10, 4)]
    cv.poly(head, 3)
    cv.poly([(-1, 0), (-9, -3), (-12, -2), (-12, 0)], 4)
    cv.line((-2, 0), (-12, 0), 4)
    cv.line((-10, 4), (-14, 7), 2)
    cv.px(-14, -7, 4)
    # haste (3 px)
    cv.rect(-42, -1, 25, 1, 4)
    cv.rect(-42, 0, 25, 1, 3)
    cv.rect(-42, 1, 25, 1, 2)
    for xx in range(-40, -18, 5): cv.px(xx, 0, 2)
    # anel da cauda + olhal
    cv.rect(-45, -2, 3, 5, 3); cv.rect(-45, -2, 3, 1, 4)
    cv.ring(-48, 0, 2.5, 2, 3)
    # brilho abissal nas farpas (pulsa)
    if f % 2 == 0:
        cv.px(-15, -8, 10); cv.px(-15, 8, 10); cv.px(-14, -7, 11)
    else:
        cv.px(-15, -8, 9); cv.px(-15, 8, 9)
    cv.px(-6, -1, 11 if f % 2 == 0 else 10)


def arpao_voo():
    frames = []
    nf = 4
    rng = random.Random(3)
    bub = [(rng.uniform(0, 1), rng.uniform(-6, 6), rng.choice((0.5, 1, 1, 2))) for _ in range(9)]
    for f in range(nf):
        cv = Cv(96, 28, 84, 14)
        back = cv.new()
        # rastro de água (linhas de velocidade) e bolhas atrás
        for (o, yy, r) in bub:
            u = (o + f / nf) % 1.0
            x = -52 - u * 30
            y = yy * (0.5 + 0.6 * u) - 2 * u
            bubble(back, round(x), round(y), r if u < 0.75 else 0.5)
        for yy, x0, ln in ((-6, -22, 10), (6, -26, 12), (-5, -54, 8), (5, -60, 9)):
            xs = x0 - (f * 3) % 6
            back.line((xs - ln, yy), (xs, yy), 6)
            back.px(xs, yy, 7)
        back.outline(1, conn=4)
        cv.comp(back)
        mid = cv.new()
        chain(mid, -80, -50, 0, f * math.pi / 2)
        mid.outline(1, conn=8)
        cv.comp(mid)
        top = cv.new()
        harpoon(top, f)
        top.outline(1, conn=8)
        cv.comp(top)
        # brilho na frente da ponta (a água rasgando)
        if f % 2 == 1:
            cv.px(2, -2, 7); cv.px(2, 2, 7)
        frames.append(cv)
    return frames


def arpao_lancamento():
    frames = []
    rng = random.Random(11)
    for f in range(7):
        cv = Cv(72, 48, 8, 24)
        L = cv.new()
        if f == 0:
            L.poly(star_pts(1, 0, 6, 7, 3, 0.2, random.Random(1), 0.2, dirx=0.8), 10)
            L.poly(star_pts(1, 0, 6, 4, 2, 0.2), 11)
            L.ring(0, 0, 4, 5, 9)
        if 1 <= f <= 3:
            ln = (14, 26, 32)[f - 1]; w = (5, 7, 6)[f - 1]
            L.poly([(0, -3), (ln * 0.6, -w), (ln, -w * 0.4), (ln + 3, 0), (ln, w * 0.4), (ln * 0.6, w), (0, 3)], 6)
            L.poly([(0, -2), (ln * 0.55, -w * 0.55), (ln * 0.9, 0), (ln * 0.55, w * 0.55), (0, 2)], 7)
            L.line((0, 0), (ln * 0.8, 0), 8)
            if f >= 2:   # a ponta do jato se parte em gotas
                for k in range(5):
                    x = ln + 2 + rng.uniform(0, 10); y = rng.uniform(-w, w)
                    L.rect(round(x), round(y), 2, 1, 7)
            if f <= 2: L.ring(0, 0, 3 + f, 4 + f, 10)
        if f >= 2:   # bolhas subindo e se espalhando
            nb = (6, 9, 10, 8, 5)[min(f - 2, 4)]
            r2 = random.Random(40)
            for k in range(nb):
                ang = r2.uniform(-1.1, 1.1); sp = r2.uniform(3, 6)
                t = f - 1
                x = math.cos(ang) * sp * t * 0.9 + 2
                y = math.sin(ang) * sp * t * 0.55 - t * t * 0.45
                r = r2.choice((1, 1, 2, 2, 3)) if f < 5 else r2.choice((0.5, 1, 1))
                bubble(L, round(x), round(y), r)
        if 4 <= f <= 5:   # restos do jato
            for k in range(4):
                x = 20 + f * 3 + k * 5; y = (-1) ** k * (2 + k)
                L.rect(x, y, 2 if f == 4 else 1, 1, 6)
        L.outline(1, conn=8)
        cv.comp(L)
        frames.append(cv)
    return frames


def arpao_fim():
    frames = []
    for f in range(7):
        cv = Cv(64, 64, 32, 32)
        L = cv.new()
        r2 = random.Random(77)
        if f == 0:
            L.poly(star_pts(0, 0, 7, 12, 5, 0.3, random.Random(2), 0.3, dirx=-0.3), 7)
            L.poly(star_pts(0, 0, 7, 7, 3, 0.3), 8)
            L.disc(0, 0, 2, 11)
        elif f <= 2:
            R = 10 + f * 5
            L.poly(star_pts(0, 0, 9, R, R * 0.45, 0.1 + f, random.Random(5 + f), 0.35), 6)
            L.poly(star_pts(0, 0, 9, R * 0.6, R * 0.3, 0.1 + f, random.Random(5 + f), 0.3), 7)
            L.disc(0, 0, 4 - f, 8)
            L.ring(0, 0, R * 0.8, R * 0.7, 10, gaps=lambda a: (a // 30) % 2 == 1)
        # gotas e bolhas
        if f >= 1:
            for k in range(14):
                ang = r2.uniform(0, 2 * math.pi); sp = r2.uniform(3.5, 6.5)
                t = f
                x = math.cos(ang) * sp * t * (1 - 0.06 * t)
                y = math.sin(ang) * sp * t * 0.8 * (1 - 0.06 * t) - (t * t * 0.5 if f > 2 else 0)
                if f <= 2:
                    L.rect(round(x), round(y), 2, 1, 7)
                else:
                    r = r2.choice((1, 1, 2, 2, 3)) if f < 5 else r2.choice((0.5, 1))
                    if f == 6 and k % 2: continue
                    bubble(L, round(x * 0.8), round(y * 0.8), r)
        if f >= 3:   # espuma
            for k in range(6 if f < 5 else 3):
                a = k / 6 * 2 * math.pi + f
                L.px(round(math.cos(a) * (6 + f)), round(math.sin(a) * (4 + f) - f), 8 if f < 5 else 7)
        L.outline(1, conn=8)
        cv.comp(L)
        frames.append(cv)
    return frames


def arpao_corrente():
    cv = Cv(12, 8, 0, 4)
    L = cv.new()
    chain(L, 0, 12, 0, 0.0, amp=0.0)
    L.outline(1, conn=8)
    cv.comp(L)
    return [cv]


def build():
    anims = [("arpao_lancamento", False, arpao_lancamento()), ("arpao_voo", True, arpao_voo()),
             ("arpao_fim", False, arpao_fim()), ("arpao_corrente", True, arpao_corrente())]
    items = []
    for name, loop, frs in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, P)
            ys, xs = np.nonzero(img[:, :, 3])
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 256
    order = sorted(range(len(items)), key=lambda k: -items[k]["img"].shape[0])
    x = y = shelf = 0; pad = 1
    for k in order:
        h, w = items[k]["img"].shape[:2]
        if x + w + pad > PW: x = 0; y += shelf + pad; shelf = 0
        items[k]["pos"] = (x + pad, y + pad); x += w + pad; shelf = max(shelf, h)
    PH = y + shelf + 2 * pad; PH = (PH + 3) // 4 * 4
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it["pos"], it["img"].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it["img"]
    os.makedirs(OUT_ASSET, exist_ok=True)
    for f in os.listdir(OUT_ASSET):
        if f.startswith("fx_odrane_") and f.endswith(".png"): os.remove(os.path.join(OUT_ASSET, f))
    Image.fromarray(page, "RGBA").save(os.path.join(OUT_ASSET, "fx_odrane_0.png"), optimize=True)
    data = {"fps": FPS, "animacoes": {}}
    for name, loop, frs in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        data["animacoes"][name] = {"loop": loop, "quadros": [
            {"pagina": 0, "rect": [int(t["pos"][0]), int(t["pos"][1]), int(t["img"].shape[1]), int(t["img"].shape[0])],
             "origem": [int(t["org"][0]), int(t["org"][1])]} for t in q]}
    data["notas"] = {
        "arpao_lancamento": "origem = boca do cano do lançador (ponto de onde o arpão sai); jato para a direita",
        "arpao_voo": "origem = PONTA do arpão; haste + corrente se estendem ~82 px para a esquerda; altura ~18 px; cauda da haste em -48 px",
        "arpao_fim": "origem = ponto do impacto (centro do espirro)",
        "arpao_corrente": "opcional: 2 elos (12 px) para ladrilhar da boca do lançador até a cauda do arpão; origem na ponta esquerda",
    }
    json.dump(data, open(os.path.join(OUT_ASSET, "fx_odrane.json"), "w"), indent=1, ensure_ascii=False)
    # prévia 4x
    SC = 4; rows = []
    for name, loop, frs in anims:
        its = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        Lm = max(it["org"][0] for it in its); Rm = max(it["img"].shape[1] - it["org"][0] for it in its)
        T = max(it["org"][1] for it in its); B = max(it["img"].shape[0] - it["org"][1] for it in its)
        cw, ch = Lm + Rm + 4, T + B + 4
        row = Image.new("RGBA", ((cw + 2) * len(its) + 2, ch + 12), (24, 20, 34, 255)); d = ImageDraw.Draw(row)
        d.text((2, 0), name, fill=(200, 200, 220, 255))
        for k, it in enumerate(its):
            ox = 2 + k * (cw + 2); gx, gy = ox + 2 + Lm, 12 + T
            d.rectangle([ox, 10, ox + cw - 1, 10 + ch - 1], fill=(52, 44, 72, 255))
            d.line([gx, 10, gx, 10 + ch - 1], fill=(80, 70, 100, 255)); d.line([ox, gy, ox + cw - 1, gy], fill=(80, 70, 100, 255))
            row.alpha_composite(Image.fromarray(it["img"], "RGBA"), (gx - it["org"][0], gy - it["org"][1]))
        rows.append(row)
    Wd = max(r.width for r in rows); Ht = sum(r.height + 2 for r in rows)
    sh = Image.new("RGBA", (Wd, Ht), (16, 13, 24, 255)); yy = 0
    for r in rows: sh.alpha_composite(r, (0, yy)); yy += r.height + 2
    sh.resize((Wd * SC, Ht * SC), Image.NEAREST).save(os.path.join(OUT_PREV, "folha_fx.png"))
    print("FX ok", page.shape, {k: len(v["quadros"]) for k, v in data["animacoes"].items()})


if __name__ == "__main__":
    build()

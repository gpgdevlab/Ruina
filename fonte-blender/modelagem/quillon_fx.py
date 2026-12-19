#!/usr/bin/env python3
"""FX do especial do QUILLON ("Engrenagem Saltitante"), pixel art desenhada por código (mesma linguagem do fx_build.py:
paleta indexada, contorno escuro, alfa binário, arte olhando para a direita).
Saída: /home/ruina/pdm/assets/quillon/pixel/fx_quillon.json + fx_quillon_0.png ; prévia em out/quillon/fx/.
  engrenagem_lancamento (7q): vapor e faíscas saindo da janela do peito (origem = centro da janela)
  engrenagem_voo (loop 6q): engrenagem-serra de latão girando com cubo de rubi (origem = centro da engrenagem)
  engrenagem_fim (8q): engrenagem se partindo em dentes e molas (origem = centro da engrenagem)"""
import sys, os, math, random, json
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, pal, to_rgba, shard, blob, puff

OUT = "/home/ruina/pdm/assets/quillon/pixel"
PREV = "/home/ruina/work/out/quillon/fx"
FPS = 15
P = pal('#2a1206', '#7a4416', '#c07a2a', '#eab45a', '#fff0b0', '#b0142e', '#ff5a64', '#ece8f4', '#aaa2bc', '#6a6480',
        '#ffffff', '#3a1020')
# 1 contorno 2 latão-esc 3 latão 4 latão-cl 5 brilho 6 rubi 7 rubi-cl 8 vapor-cl 9 vapor 10 vapor-esc 11 branco
# 12 contorno do rubi
GEAR_R = 11


def gear(cv, cx, cy, r, teeth, rot, spokes=4, broken=None):
    """engrenagem-serra: dentes inclinados (serra), sombreado em faixas, 4 janelas vazadas, cubo de rubi."""
    pts = []
    for k in range(teeth):
        if broken and k in broken: 
            a = rot + 2 * math.pi * k / teeth
            pts += [((r * 0.72) * math.cos(a), (r * 0.72) * math.sin(a))]
            continue
        a0 = rot + 2 * math.pi * k / teeth; da = 2 * math.pi / teeth
        for fa, rr in ((0.0, 0.74), (0.55, 0.80), (0.70, 1.0), (0.80, 0.74)):
            a = a0 + fa * da; pts.append((rr * r * math.cos(a), rr * r * math.sin(a)))
    L = cv.new()
    L.poly([(cx + x, cy + y) for x, y in pts], 3)
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    X, Y = xx - cv.ox - cx, yy - cv.oy - cy
    f = L.a > 0
    v = (Y + 0.6 * X) / r
    L.a[f & (v < -0.55)] = 4
    L.a[f & (v > 0.55)] = 2
    # aro interno (sulco)
    R = np.sqrt(X ** 2 + Y ** 2)
    L.a[f & (np.abs(R - r * 0.62) < 0.55)] = 2
    # janelas vazadas entre os raios
    ang = (np.arctan2(Y, X) - rot) % (2 * math.pi / spokes)
    win = f & (R > r * 0.28) & (R < r * 0.56) & (ang > 0.35) & (ang < 2 * math.pi / spokes - 0.35)
    L.a[win] = 0
    # cubo de rubi
    L.a[f & (R <= r * 0.24)] = 6
    L.a[f & (R <= r * 0.24) & (v < -0.05)] = 7
    L.outline(1, conn=4)
    # brilho especular: 2 px no canto de cima/esquerda
    cv.comp(L)
    cv.px(cx - r * 0.45, cy - r * 0.62, 5); cv.px(cx - r * 0.55, cy - r * 0.52, 5)
    return cv


def spring(cv, x, y, ang, ln, c=4, amp=1.6, n=4):
    """mola: zigue-zague curto."""
    ca, sa = math.cos(ang), math.sin(ang); px_, py_ = -sa, ca
    prev = (x, y)
    for i in range(1, 2 * n + 1):
        t = i / (2 * n); s = amp * (1 if i % 2 else -1) if i < 2 * n else 0
        p = (x + ca * ln * t + px_ * s, y + sa * ln * t + py_ * s)
        cv.line(prev, p, c); prev = p


def voo():
    frames = []
    for f in range(6):
        cv = Cv(40, 30, 22, 15)
        back = cv.new()
        # rastro de faíscas de latão atrás (esquerda), em arco acompanhando o giro
        rng = random.Random(10 + f)
        for k in range(6):
            a = math.radians(140 + k * 16 + f * 7)
            rr = GEAR_R + 2 + (k % 2)
            x = rr * math.cos(a) - 2 - k * 1.2; y = rr * math.sin(a)
            back.px(x, y, 5 if k < 2 else (4 if k < 4 else 3))
            if k < 3: back.px(x - 1, y, 4)
        for k in range(3):
            back.line((-GEAR_R - 3 - k * 3 - (f % 2), -3 + k * 3), (-GEAR_R - 6 - k * 3 - (f % 2), -3 + k * 3), 3)
        back.outline(1, conn=4)
        cv.comp(back)
        gear(cv, 0, 0, GEAR_R, 12, math.radians(15 * f))
        frames.append(cv)
    return frames


def lancamento():
    frames = []
    rng = random.Random(5)
    sparks = [(rng.uniform(-0.9, 0.6), rng.uniform(6, 22), rng.choice((1, 2))) for _ in range(9)]
    for f in range(7):
        cv = Cv(64, 48, 14, 26)
        t = f / 6.0
        # clarão de rubi na janela (2 primeiros quadros)
        if f <= 2:
            L = cv.new(); rr = 4 + 3 * f
            pts = []
            for i in range(12):
                a = 2 * math.pi * i / 12; r_ = rr if i % 2 == 0 else rr * 0.45
                pts.append((r_ * math.cos(a) * 1.2, r_ * math.sin(a)))
            L.poly(pts, 7); L.disc(0, 0, max(1, rr * 0.35), 11)
            L.outline(12, conn=4); cv.comp(L)
        # vapor: tufos que saem para a frente e sobem, crescendo e se desfazendo
        steam = cv.new()
        for k, (dx, dy, r0) in enumerate(((6, -2, 3.0), (12, -6, 3.5), (4, -8, 2.5), (16, 1, 2.6), (9, -12, 2.4))):
            age = t * 1.25 - k * 0.12
            if age <= 0 or age > 1.05: continue
            x = dx * (0.6 + 1.6 * age) + 2; y = dy * (0.6 + 1.2 * age) - 6 * age
            r = r0 * (0.8 + 1.6 * age)
            cols = (8, 9, 10) if age < 0.6 else (9, 10, 10)
            steam.comp(puff(cv, x, y, r, random.Random(k * 7 + f), cols, squash=0.8))
        holes = cv.new(); holes.comp(steam)
        if t > 0.6:
            yy, xx = np.mgrid[0:cv.h, 0:cv.w]
            hm = (steam.a > 0) & (np.sin(xx * 1.3 + f) * np.cos(yy * 1.7 - f) > 1.4 - 1.6 * (t - 0.6))
            steam.a[hm] = 0
        steam.outline(1, conn=4)
        # faíscas: traços curtos para a frente
        sp = cv.new()
        for k, (ang, ln, w) in enumerate(sparks):
            age = t * 1.6 - (k % 3) * 0.1
            if age <= 0 or age > 1: continue
            d0 = 3 + ln * age; d1 = d0 + 3 + 3 * (1 - age)
            p0 = (math.cos(ang) * d0, math.sin(ang) * d0); p1 = (math.cos(ang) * d1, math.sin(ang) * d1)
            sp.line(p0, p1, 5 if age < 0.5 else 4)
            sp.px(*p1, 11 if age < 0.4 else 5)
        sp.outline(1, conn=4)
        cv.comp(steam); cv.comp(sp)
        frames.append(cv)
    return frames


def fim():
    frames = []
    rng = random.Random(21)
    teeth = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.7, 1.3), rng.uniform(-1.5, 1.5)) for _ in range(9)]
    springs = [(rng.uniform(-2.6, -0.3), rng.uniform(0.8, 1.2)) for _ in range(3)]
    for f in range(8):
        cv = Cv(72, 60, 36, 32)
        t = f / 7.0
        if f == 0:
            gear(cv, 0, 0, GEAR_R, 12, 0.3, broken={2, 3, 7})
            L = cv.new(); L.disc(5, -3, 3, 11); L.outline(5, conn=4); cv.comp(L)
            frames.append(cv); continue
        if f <= 2:      # metade da engrenagem ainda rodando antes de se desfazer
            half = cv.new(); gear(half, -1 - 2 * f, 2 * f, GEAR_R - 2 * f, 12, 0.3 + f * 0.5, broken={0, 1, 2, 3, 4, 5})
            cv.comp(half)
        # clarão
        if f <= 2:
            L = cv.new()
            for k in range(8):
                a = 2 * math.pi * k / 8 + 0.2
                shard(L, math.cos(a) * (6 + 5 * f), math.sin(a) * (6 + 5 * f), a, 5 - f, 5)
            L.outline(1, conn=4); cv.comp(L)
        # dentes voando (pequenos trapézios de latão) com gravidade
        D = cv.new()
        for k, (a, sp, spin) in enumerate(teeth):
            d = (6 + 30 * sp * t)
            x = math.cos(a) * d; y = math.sin(a) * d * 0.8 + 26 * t * t - 4
            r_ = spin * f
            tp = [(-1.8, -1.2), (1.8, -1.2), (1.2, 1.4), (-1.2, 1.4)]
            pts = [(x + px_ * math.cos(r_) - py_ * math.sin(r_), y + px_ * math.sin(r_) + py_ * math.cos(r_)) for px_, py_ in tp]
            if t < 0.95: D.poly(pts, 4 if k % 2 else 3)
        # molas soltas
        for k, (a, sp) in enumerate(springs):
            d = 4 + 20 * sp * t
            x = math.cos(a) * d; y = math.sin(a) * d + 22 * t * t - 3
            spring(D, x, y, a + f * 0.7, 6, 5 if k == 0 else 4)
        # cubo de rubi quica para cima
        if t < 0.9:
            D.disc(2 * f * 0.6, -8 * t + 18 * t * t, 2, 6); D.px(2 * f * 0.6 - 1, -8 * t + 18 * t * t - 1, 7)
        D.outline(1, conn=4)
        cv.comp(D)
        # fumacinha no fim
        if f >= 3:
            S = cv.new()
            for k in range(3):
                S.comp(puff(cv, -6 + 6 * k, -2 - 6 * (t - 0.4), 2 + 2.5 * (t - 0.3), random.Random(f * 3 + k), (9, 10, 10)))
            if f >= 6:
                S.a[(np.indices(S.a.shape).sum(0) + f) % 3 == 0] = 0
            S.outline(1, conn=4)
            back = cv.new(); back.comp(S); back.comp(cv); cv.a = back.a
        frames.append(cv)
    return frames


def build():
    anims = [("engrenagem_lancamento", False, lancamento()), ("engrenagem_voo", True, voo()),
             ("engrenagem_fim", False, fim())]
    items = []
    for name, loop, frs in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, P)
            ys, xs = np.nonzero(img[:, :, 3])
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 256; x = y = shelf = 0; pad = 1
    for it in sorted(items, key=lambda k: -k["img"].shape[0]):
        h, w = it["img"].shape[:2]
        if x + w + pad > PW: x = 0; y += shelf + pad; shelf = 0
        it["pos"] = (x + pad, y + pad); x += w + pad; shelf = max(shelf, h)
    PH = y + shelf + 2 * pad; PH = (PH + 3) // 4 * 4
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it["pos"], it["img"].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it["img"]
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    Image.fromarray(page, "RGBA").save(os.path.join(OUT, "fx_quillon_0.png"), optimize=True)
    data = {"fps": FPS, "animacoes": {}}
    for name, loop, frs in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        data["animacoes"][name] = {"loop": loop, "quadros": [
            {"pagina": 0, "rect": [int(it["pos"][0]), int(it["pos"][1]), int(it["img"].shape[1]), int(it["img"].shape[0])],
             "origem": [int(it["org"][0]), int(it["org"][1])]} for it in q]}
    data["notas"] = {"engrenagem_voo": "origem no centro da engrenagem (raio %d px, ~22 px de diâmetro); gira no sentido "
                     "horário (rola para a direita); o código faz o quique" % GEAR_R,
                     "engrenagem_lancamento": "origem no centro da janela do peito (ponto de saída do special)"}
    json.dump(data, open(os.path.join(OUT, "fx_quillon.json"), "w"), indent=1, ensure_ascii=False)
    # prévia 4x
    rows = []
    for name, loop, frs in anims:
        q = sorted([it for it in items if it["name"] == name], key=lambda t: t["i"])
        L_ = max(it["org"][0] for it in q); R_ = max(it["img"].shape[1] - it["org"][0] for it in q)
        T_ = max(it["org"][1] for it in q); B_ = max(it["img"].shape[0] - it["org"][1] for it in q)
        cw, ch = L_ + R_ + 4, T_ + B_ + 4
        row = Image.new("RGBA", ((cw + 2) * len(q) + 2, ch + 2), (40, 34, 56, 255))
        for k, it in enumerate(q):
            gx, gy = 2 + k * (cw + 2) + 2 + L_, 1 + 2 + T_
            row.alpha_composite(Image.fromarray(it["img"], "RGBA"), (gx - it["org"][0], gy - it["org"][1]))
        rows.append(row)
    W = max(r.width for r in rows); H = sum(r.height + 2 for r in rows)
    sh = Image.new("RGBA", (W, H), (16, 13, 24, 255)); yy = 0
    for r in rows: sh.alpha_composite(r, (0, yy)); yy += r.height + 2
    sh.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(PREV, "folha_fx_quillon.png"))
    print("FX OK", {n: len(f) for n, _, f in anims}, page.shape)


if __name__ == "__main__":
    build()

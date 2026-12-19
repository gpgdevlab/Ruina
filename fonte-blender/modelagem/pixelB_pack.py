"""Empacotador do formato PIXEL (pixelB): frames/*.png + meta/<acao>.json -> <id>.json + <id>_N.png.
uso: python3 pixelB_pack.py OUT_DIR ID [DEST_DIR]
- px_por_metro 63, fps 15, páginas <= 2048x2048, alfa só 0/255, quadros recortados (trim) com origem inteira.
- Inclui TODAS as ações que tiverem meta (ordem: lista do contrato, depois as demais em ordem alfabética).
- Propriedades customizadas da action (meta["props"], ex. "evento") são copiadas para animacoes.<acao>.
"""
import sys, os, json, glob
import numpy as np
from PIL import Image

ORDER = ["idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low",
         "block", "knockdown", "getup", "victory", "intro", "crouch", "crouch_down", "crouch_block", "crouch_punch",
         "crouch_kick", "jump", "jump_kick", "jump_punch", "special"]
PAGE, PAD = 2048, 1


def _place(page, w, h):
    best = None; sky = page["sky"]
    for i in range(len(sky)):
        x = sky[i][0]
        if x + w > PAGE: break
        y = 0; wl = w; j = i
        while wl > 0:
            if j >= len(sky): y = None; break
            y = max(y, sky[j][2]); wl -= sky[j][1]; j += 1
        if y is None or y + h > PAGE: continue
        if best is None or y + h < best[1] + best[2] or (y + h == best[1] + best[2] and x < best[0]):
            best = (x, y, h)
    return best


def _commit(page, x, y, w, h):
    new = []
    for (sx, sw, sy) in page["sky"]:
        a, b = sx, sx + sw
        if b <= x or a >= x + w: new.append((sx, sw, sy)); continue
        if a < x: new.append((a, x - a, sy))
        if b > x + w: new.append((x + w, b - (x + w), sy))
    new.append((x, w, y + h)); new.sort()
    merged = []
    for s in new:
        if merged and merged[-1][2] == s[2] and merged[-1][0] + merged[-1][1] == s[0]:
            merged[-1] = (merged[-1][0], merged[-1][1] + s[1], s[2])
        else: merged.append(s)
    page["sky"] = merged; page["h"] = max(page["h"], y + h)


def pack(src, cid, dest=None):
    dest = dest or src
    os.makedirs(dest, exist_ok=True)
    names = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(src, "meta", "*.json"))]
    names = [a for a in ORDER if a in names] + sorted(a for a in names if a not in ORDER)
    items, anims = [], {}
    for an in names:
        m = json.load(open(os.path.join(src, "meta", an + ".json")))
        A = {"loop": bool(m["loop"]), "quadros": [None] * len(m["quadros"])}
        for k, v in (m.get("props") or {}).items():
            if k not in ("loop", "quadros"): A[k] = v
        anims[an] = A
        for k, q in enumerate(m["quadros"]):
            im = Image.open(os.path.join(src, "frames", q["arquivo"])).convert("RGBA")
            arr = np.array(im); arr[..., 3] = np.where(arr[..., 3] >= 128, 255, 0)
            ys, xs = np.nonzero(arr[..., 3])
            if len(xs) == 0: x0 = y0 = 0; x1 = y1 = 1
            else: x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            im = Image.fromarray(arr[y0:y1, x0:x1], "RGBA")
            org = [int(q["origem"][0] - x0), int(q["origem"][1] - y0)]
            items.append((an, k, im, org, q["ossos"]))
    order = sorted(range(len(items)), key=lambda i: (-items[i][2].size[1], -items[i][2].size[0]))
    pages, pos = [], {}
    for i in order:
        w, h = items[i][2].size; w2, h2 = w + PAD, h + PAD
        r = None
        for pi, pg in enumerate(pages):
            r = _place(pg, w2, h2)
            if r: break
        if not r:
            pages.append({"sky": [(0, PAGE, 0)], "h": 0}); pi = len(pages) - 1; r = _place(pages[pi], w2, h2)
        x, y, _ = r; _commit(pages[pi], x, y, w2, h2); pos[i] = (pi, x, y)
    imgs = []
    for pg in pages:
        W = max(s[0] + s[1] for s in pg["sky"] if s[2] > 0)
        imgs.append(Image.new("RGBA", (min(PAGE, (W + 3) // 4 * 4), min(PAGE, (pg["h"] + 3) // 4 * 4)), (0, 0, 0, 0)))
    for i, (an, k, im, org, ossos) in enumerate(items):
        pi, x, y = pos[i]
        imgs[pi].paste(im, (x, y))
        anims[an]["quadros"][k] = {"pagina": pi, "rect": [int(x), int(y), im.size[0], im.size[1]],
                                   "origem": org, "ossos": ossos}
    for f in glob.glob(os.path.join(dest, "%s_*.png" % cid)): os.remove(f)
    for pi, im in enumerate(imgs):
        p = os.path.join(dest, "%s_%d.png" % (cid, pi)); im.save(p, optimize=True)
        print("pagina", p, im.size, os.path.getsize(p) // 1024, "KB")
    J = {"px_por_metro": 63, "fps": 15, "animacoes": anims}
    json.dump(J, open(os.path.join(dest, cid + ".json"), "w"), separators=(",", ":"))
    print("PACK %s: %d acoes, %d quadros, %d paginas" % (cid, len(anims), len(items), len(imgs)))
    return J


if __name__ == "__main__":
    pack(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)

"""Empacota os quadros renderizados em páginas de atlas + JSON do contrato.
uso: python3 sprite_pack.py RENDER_DIR ID DEST_DIR
RENDER_DIR tem frames/*.png e meta/<acao>.json (de sprite_common.render_actions)."""
import sys, os, json, glob
import numpy as np
from PIL import Image

src, cid, dest = sys.argv[1:4]
ACTIONS = ["idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round",
           "hit_high", "hit_low", "block", "knockdown", "victory"]
PAGE, PAD = 4096, 2
os.makedirs(dest, exist_ok=True)

items = []   # (acao, idx, img, origem, ossos)
anims = {}
for an in ACTIONS:
    mp = os.path.join(src, "meta", an + ".json")
    if not os.path.exists(mp): continue
    m = json.load(open(mp))
    anims[an] = {"loop": bool(m["loop"]), "quadros": [None] * len(m["quadros"])}
    for k, q in enumerate(m["quadros"]):
        im = Image.open(os.path.join(src, "frames", q["arquivo"])).convert("RGBA")
        a = np.asarray(im)[..., 3]
        ys, xs = np.nonzero(a > 0)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        im = im.crop((x0, y0, x1, y1))
        org = [round(q["origem"][0] - x0, 2), round(q["origem"][1] - y0, 2)]
        items.append((an, k, im, org, q["ossos"]))

# ---- empacotamento skyline (mais alto primeiro)
order = sorted(range(len(items)), key=lambda i: -items[i][2].size[1])
pages = []   # cada página: dict(sky=[(x, w, y)], used_h)


def place(page, w, h):
    best = None
    sky = page["sky"]
    for i in range(len(sky)):
        x = sky[i][0]
        if x + w > PAGE: break
        # altura = máximo dos segmentos cobertos
        y = 0; wl = w; j = i
        while wl > 0:
            if j >= len(sky): y = None; break
            y = max(y, sky[j][2]); wl -= sky[j][1]; j += 1
        if y is None or y + h > PAGE: continue
        if best is None or y + h < best[1] + best[2] or (y + h == best[1] + best[2] and x < best[0]):
            best = (x, y, h)
    return best


def commit(page, x, y, w, h):
    sky = page["sky"]; new = []
    for (sx, sw, sy) in sky:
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
    page["sky"] = merged
    page["h"] = max(page["h"], y + h)


pos = {}
for i in order:
    w, h = items[i][2].size; w2, h2 = w + PAD, h + PAD
    for pi, pg in enumerate(pages):
        r = place(pg, w2, h2)
        if r: break
    else:
        pages.append({"sky": [(0, PAGE, 0)], "h": 0}); pi = len(pages) - 1; r = place(pages[pi], w2, h2)
    x, y, _ = r
    commit(pages[pi], x, y, w2, h2)
    pos[i] = (pi, x, y)

imgs = []
for pi, pg in enumerate(pages):
    W = max(s[0] + s[1] for s in pg["sky"] if s[2] > 0)
    H = pg["h"]
    imgs.append(Image.new("RGBA", ((W + 3) // 4 * 4, (H + 3) // 4 * 4), (0, 0, 0, 0)))
for i, (an, k, im, org, ossos) in enumerate(items):
    pi, x, y = pos[i]
    imgs[pi].paste(im, (x, y))
    anims[an]["quadros"][k] = {"pagina": pi, "rect": [x, y, im.size[0], im.size[1]], "origem": org, "ossos": ossos}
for f in glob.glob(os.path.join(dest, "%s_*.png" % cid)): os.remove(f)
tot = 0
for pi, im in enumerate(imgs):
    p = os.path.join(dest, "%s_%d.png" % (cid, pi)); im.save(p, optimize=True); tot += os.path.getsize(p)
    print("pagina", p, im.size, os.path.getsize(p) // 1024, "KB")
J = {"px_por_metro": 252, "fps": 15, "animacoes": anims}
json.dump(J, open(os.path.join(dest, cid + ".json"), "w"), separators=(",", ":"))
print("quadros", len(items), "paginas", len(imgs), "total %.1f MB" % (tot / 1e6))

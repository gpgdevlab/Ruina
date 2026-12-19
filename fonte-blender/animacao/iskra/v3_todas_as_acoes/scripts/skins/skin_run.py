"""[agente E / skins] Gera as skins: estiliza todos os quadros, força a silhueta do normal e monta o atlas com o MESMO
layout do atlas normal (mesmos rect/origem do <id>.json), para o jogo só trocar a página PNG.

uso: python3 skin_run.py --id ysolde [--skins futurista,proprio] [--prev idle_00,jab_03] [--dest /home/ruina/pdm/assets]
  --prev: só faz uma prévia (rev/e/prev/<id>_prev.png) com os quadros pedidos (normal | skins), sem gravar atlas.
Saída: <dest>/<id>/pixel/skins/<skin>/<id>_0.png (+ _1... se o normal tiver mais páginas) e skin.json (nome/infos).
"""
import os, sys, json, argparse, time
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, "/root/anim3/iskra/scripts/render"); sys.path.insert(2, "/root/fb/vessra_skins")
import skin_lib as SL
import pixelB_style as ST

PDM = os.environ["B_PDM"]
PREV = os.environ.get("B_PREV", "/tmp")


def get_skins(cid, which):
    out = []
    for w in which:
        if w == "futurista":
            import skin_futurista as M; out.append(M.skin(cid))
        else:
            import skin_proprio as M; out.append(M.skin(cid))
    for s in out: SL.prep_cats(s["cats"])
    return out


def frame(cid, name, skin, base_cfg):
    ctx = SL.Ctx(cid, name, base_cfg)
    rgba = SL.stylize_skin(ctx, skin)
    base = np.array(Image.open(os.path.join(SL.BASE, cid, "frames", name + ".png")).convert("RGBA"))
    fill = min((c["line"] for c in skin["cats"]), key=lambda v: sum(v))
    out, miss = SL.match_alpha(rgba, base, fill)
    return out, base, miss


def preview(cid, skins, names, base_cfg, tag=""):
    rows = []
    for nm in names:
        ims = []
        for sk in [None] + skins:
            if sk is None:
                ims.append(np.array(Image.open(os.path.join(SL.BASE, cid, "frames", nm + ".png")).convert("RGBA")))
            else:
                ims.append(frame(cid, nm, sk, base_cfg)[0])
        rows.append(ims)
    W = sum(max(r[i].shape[1] for r in rows) + 8 for i in range(len(rows[0])))
    H = sum(max(im.shape[0] for im in r) + 8 for r in rows)
    can = Image.new("RGBA", (W, H), (58, 54, 72, 255)); y = 0
    for r in rows:
        x = 0; hh = max(im.shape[0] for im in r)
        for i, im in enumerate(r):
            p = Image.fromarray(im); can.paste(p, (x, y + hh - im.shape[0]), p)
            x += max(rr[i].shape[1] for rr in rows) + 8
        y += hh + 8
    can = can.resize((W * 3, H * 3), Image.NEAREST)
    p = os.path.join(PREV, "%s_prev%s.png" % (cid, tag)); can.save(p); print(p)


def build_atlas(cid, skin, base_cfg, dest):
    bj = json.load(open(os.path.join(PDM, cid, "pixel", cid + ".json")))
    pages = {}
    t0 = time.time(); nf = 0; miss_t = 0; bad = 0
    for an, A in bj["animacoes"].items():
        meta = json.load(open(os.path.join(SL.BASE, cid, "meta", an + ".json")))
        for k, q in enumerate(A["quadros"]):
            mq = meta["quadros"][k]
            name = mq["arquivo"][:-4]
            rgba, base, miss = frame(cid, name, skin, base_cfg); miss_t += miss
            x0 = mq["origem"][0] - q["origem"][0]; y0 = mq["origem"][1] - q["origem"][1]
            x, y, w, h = q["rect"]
            pi = q["pagina"]
            if pi not in pages:
                bp = Image.open(os.path.join(PDM, cid, "pixel", "%s_%d.png" % (cid, pi))).convert("RGBA")
                pages[pi] = [np.array(bp), np.zeros((bp.size[1], bp.size[0], 4), np.uint8)]
            crop = rgba[y0:y0 + h, x0:x0 + w]
            ref = pages[pi][0][y:y + h, x:x + w]
            if crop.shape != ref.shape or ((crop[..., 3] > 127) != (ref[..., 3] > 127)).any():
                bad += 1
            pages[pi][1][y:y + h, x:x + w] = crop
            nf += 1
    d = os.path.join(dest, cid, "pixel", "skins", skin["id"]); os.makedirs(d, exist_ok=True)
    tot = 0
    for pi, (ref, im) in pages.items():
        p = os.path.join(d, "%s_%d.png" % (cid, pi))
        Image.fromarray(im, "RGBA").save(p, optimize=True); tot += os.path.getsize(p)
    json.dump({"id": skin["id"], "nome": skin["nome"], "personagem": cid,
               "nota": "página com o MESMO layout de ../../%s_N.png; rects/origens/ossos vêm de ../../%s.json" % (cid, cid)},
              open(os.path.join(d, "skin.json"), "w"), ensure_ascii=False, indent=1)
    print("ATLAS %s/%s: %d quadros, %d px preenchidos, %d quadros com silhueta diferente, %d KB, %.0fs"
          % (cid, skin["id"], nf, miss_t, bad, tot // 1024, time.time() - t0), flush=True)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True); ap.add_argument("--skins", default="futurista,proprio")
    ap.add_argument("--prev", default=""); ap.add_argument("--dest", default=PDM); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    base_cfg = ST.config(a.id)
    skins = get_skins(a.id, a.skins.split(","))
    if a.prev:
        preview(a.id, skins, a.prev.split(","), base_cfg, a.tag); return
    for s in skins: build_atlas(a.id, s, base_cfg, a.dest)


if __name__ == "__main__":
    main()

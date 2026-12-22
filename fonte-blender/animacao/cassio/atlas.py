"""Junta os quadros renderizados no atlas do jogo e pinta as roupas extras a partir dos mesmos dados brutos.
Os ossos de cada quadro continuam os do jogo (são eles que acertam o golpe). uso: python atlas.py <render> <pasta pixel do jogo> <saida>"""
import sys, os, json, shutil
import numpy as np
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
import pixelB_style as ST, pixelB_pack as PK, pxchar_cassio as PX
ren, jogo, sai = sys.argv[1:4]; PASTAS = [("cassio", jogo + "/cassio.json", None), ("cassio_passinho", jogo + "/extra/cassio_passinho.json", ["passinho"])]
def pinta(x):
    raw, png, vis = x; cats = PX.visual(vis)
    for c in cats: c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
    ST.save_png(png, ST.stylize(ST.load_raw(raw), {"id": "cassio", "cats": cats}))
if __name__ == "__main__":
    F = sorted(f[:-4] for f in os.listdir(ren + "/raw")); L = []
    for v in ("normal", *PX.VISUAIS):
        os.makedirs(f"{sai}/q/{v}", exist_ok=True); L += [(f"{ren}/raw/{f}.npz", f"{sai}/q/{v}/{f}.png", v) for f in F]
    with ProcessPoolExecutor(4) as ex: list(ex.map(pinta, L, chunksize=16))
    for nome, js, so in PASTAS:
        old = json.load(open(js)); acoes = list(old["animacoes"]); ref = None
        for v in ("normal", *PX.VISUAIS):
            t = f"{sai}/t/{nome}_{v}"; shutil.rmtree(t, ignore_errors=True); os.makedirs(t + "/meta"); os.symlink(os.path.abspath(f"{sai}/q/{v}"), t + "/frames")
            for a in acoes: shutil.copy(f"{ren}/meta/{a}.json", t + "/meta/")
            PK.pack(t, nome); novo = json.load(open(f"{t}/{nome}.json")); D = {}
            for a in acoes:
                o, n = old["animacoes"][a], novo["animacoes"][a]; assert len(o["quadros"]) == len(n["quadros"]), a
                d = max(np.hypot(*(np.array(q["ossos"][b]) - p["ossos"][b])) for q, p in zip(o["quadros"], n["quadros"]) for b in q["ossos"]) * 63; assert d < 1.2, (a, d)
                D[a] = {**{k: x for k, x in o.items() if k != "quadros"}, "quadros": [{**n_, "ossos": o_["ossos"]} for o_, n_ in zip(o["quadros"], n["quadros"])]}
            novo["animacoes"] = D; assert ref is None or ref == novo, "layout mudou entre roupas"; ref = novo
            dst = sai + "/pixel" + ("" if v == "normal" else "/skins/" + v) + ("/extra" if so and v == "normal" else ""); os.makedirs(dst, exist_ok=True); n = 0
            while os.path.exists(f"{t}/{nome}_{n}.png"): shutil.copy(f"{t}/{nome}_{n}.png", dst); n += 1
            if v == "normal": json.dump(novo, open(f"{dst}/{nome}.json", "w"), separators=(",", ":"))
        print(nome, sum(len(a["quadros"]) for a in ref["animacoes"].values()), "quadros,", n, "página(s)")
    print("ATLAS OK")

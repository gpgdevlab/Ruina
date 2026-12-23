"""Folhas dos bichos das skins do VARKO: pinta os renders com a roupa e empacota em assets/varko/pixel/skins/<skin>/.
Os ossos e os eventos são copiados do lobo e da cabeça de lobo, porque são eles que acertam o golpe: skin não muda a luta.
uso: python varko_folhas.py <skin> <render do corpo> <render da cabeça gigante> <pasta assets/varko/pixel> <pasta de trabalho>
     varko_bicho = as ações lobo_*;  sucatao = a ação bocarra"""
import sys, os, json, shutil
import numpy as np
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
import pixelB_style as ST, pixelB_pack as PK, pxchar_varko as PX, pxchar_sucatao as PS
skin, corpo, cabeca, jogo, tmp = sys.argv[1:6]; ROUPA = PX.VISUAIS[skin]
def cats(cid):
    C = PX.visual(skin) if cid == "varko" else [dict(c, pal=ROUPA[c["nome"]], line=tuple(int(x * .38) for x in ROUPA[c["nome"]][0])) if c["nome"] in ROUPA else dict(c) for c in PS.CATS]
    for c in C: c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
    return C
def pinta(x):
    raw, png, cid = x; d = ST.load_raw(raw); m = {"id": cid, "cats": cats(cid)}; ST.save_png(png, ST.finalize(*ST.rotula(d, m), d, m))
if __name__ == "__main__":
    for cid, ren, nome, ref in (("varko", corpo, "varko_bicho", f"{jogo}/varko.json"), ("sucatao", cabeca, "sucatao", f"{jogo}/extra/sucatao.json")):
        t = f"{tmp}/{skin}_{nome}"; shutil.rmtree(t, ignore_errors=True); os.makedirs(t + "/frames"); shutil.copytree(ren + "/meta", t + "/meta")
        with ProcessPoolExecutor(4) as ex: list(ex.map(pinta, [(f"{ren}/raw/{f}", f"{t}/frames/{f[:-4]}.png", cid) for f in sorted(os.listdir(ren + "/raw"))]))
        PK.pack(t, nome); novo = json.load(open(f"{t}/{nome}.json")); velho = json.load(open(ref))["animacoes"]; pior = 0
        for a, n in novo["animacoes"].items():
            v = velho[a]; assert len(v["quadros"]) == len(n["quadros"]), a
            if cid == "varko": pior = max(pior, max(np.hypot(*(np.array(q["ossos"][b]) - p["ossos"][b])) * 63 for q, p in zip(v["quadros"], n["quadros"]) for b in q["ossos"] if b in p["ossos"] and b[:4] in ("hand", "foot", "head")))
            novo["animacoes"][a] = {**{k: x for k, x in v.items() if k != "quadros"}, "quadros": [{**n_, "ossos": v_["ossos"]} for v_, n_ in zip(v["quadros"], n["quadros"])]}
        assert pior < 1.3, ("pose fora do lugar", pior); dst = f"{jogo}/skins/{skin}"; json.dump(novo, open(f"{dst}/{nome}.json", "w"), separators=(",", ":")); k = 0
        while os.path.exists(f"{t}/{nome}_{k}.png"): shutil.copy(f"{t}/{nome}_{k}.png", dst); k += 1
        print("FOLHA", skin, nome, len(novo["animacoes"]), "ações,", sum(len(a["quadros"]) for a in novo["animacoes"].values()), "quadros,", k, "página(s), osso mais longe %.2f px" % pior)

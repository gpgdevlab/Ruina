"""Folhas, punho e retratos das skins do HEXAGOR que mudam o robô (hexagor_formas.py). Pinta os renders com as cores da forma e grava
hexagor_bicho (todas as ações) e punho.png em assets/hexagor/pixel/skins/<forma>/ e os retratos em assets/retratos/.
Os ossos e os eventos são copiados da folha normal, porque são eles que acertam o golpe: skin não muda a luta.
uso: python formas_folhas.py <forma> <pasta dos renders> <pasta assets> <pasta de trabalho>
     a pasta dos renders tem c*/ (as ações), t*/ (a transformação, em pedaços), pun/ (punho.py) e ret/ (retrato.py)"""
import sys, os, json, glob, shutil, types
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem"), A]
import numpy as np
from PIL import Image
import pixelB_style as ST, pixelB_pack as PK
from brilho import varre
from cores_formas import cores, FORMAS
FORMAS_PY = os.path.join(A, "..", "..", "modelagem", "hexagor_formas.py")
def pinta(x):
    raw, png, forma, quadro = x; c = {"id": "hexagor", "cats": cores(forma)}; im = ST.stylize(ST.load_raw(raw), c)
    if quadro is not None: im = varre(im, quadro, tuple(int(v) for v in c["cats"][[k["nome"] for k in c["cats"]].index("cristal")]["pal"][-1]))      # a faixa de luz do fim da transformação
    if png: ST.save_png(png, im)
    return im
def corta(im): ys, xs = np.nonzero(im[..., 3]); return Image.fromarray(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
AFUNDA, ERRO, SOBE = 3, 1.3, 9.5      # px: quanto o desenho pode descer para casar com os ossos; pose diferente que reprova; corpo mais alto que reprova
def acerta(novo, velho):
    """o pé desta forma pode ser mais comprido, e o corpo sobe para não furar o chão. Desce o desenho de volta para perto dos ossos da folha normal
    (os que acertam o golpe) e confere que, fora a altura, a pose é a mesma. Devolve {quadro: px a descer}
    A transformação fica de fora: ninguém luta nela, e as faíscas do encaixe seguem os ossos da própria forma."""
    desce = {}; erro = sobe = 0
    for a, M in novo.items():
        v = velho[a]["quadros"]; assert len(v) == len(M["quadros"]), (a, len(v), len(M["quadros"]))
        if a == "transforma": continue
        for k, (q, p) in enumerate(zip(M["quadros"], v)):
            d = {b: (np.array(q["ossos"][b]) - p["ossos"][b]) * 63 for b in q["ossos"] if b in p["ossos"]}; dy = float(d["pelvis"][1]); s = desce[a, k] = int(round(min(max(dy, -AFUNDA), AFUNDA)))
            erro = max(erro, max(float(np.hypot(x[0], x[1] - dy)) for x in d.values())); sobe = max(sobe, abs(dy - s))
    print("pose: erro %.2f px, corpo fora da altura %.1f px" % (erro, sobe), flush=True); assert erro < ERRO and sobe < SOBE; return desce
def main():
    forma, ren, jogo, tmp = sys.argv[1:5]; pix, dst = f"{jogo}/hexagor/pixel", f"{jogo}/hexagor/pixel/skins/{forma}"; t = f"{tmp}/{forma}"; [os.makedirs(d, exist_ok=True) for d in (t + "/frames", t + "/meta", dst)]; fila = []; partes = {}
    for d in sorted(glob.glob(ren + "/[ct][0-9]")):
        for m in glob.glob(d + "/meta/*.json"): M = json.load(open(m)); partes.setdefault(os.path.basename(m)[:-5], {**M, "quadros": []})["quadros"] += [q for q in M["quadros"] if q]
        fila += [(r, f"{t}/frames/{os.path.basename(r)[:-4]}.png", forma, int(r[-6:-4]) if "transforma_" in r else None) for r in glob.glob(d + "/raw/*.npz")]
    velho = {**json.load(open(pix + "/hexagor.json"))["animacoes"], **json.load(open(pix + "/extra/hexagor_gancho.json"))["animacoes"]}; assert set(partes) == set(velho), set(partes) ^ set(velho)
    for M in partes.values(): M["quadros"].sort(key=lambda q: q["arquivo"])
    desce = acerta(partes, velho); [json.dump(M, open(f"{t}/meta/{n}.json", "w")) for n, M in partes.items()]
    fila = [x for x in fila if not (os.path.exists(x[1]) and os.path.getmtime(x[1]) > max(os.path.getmtime(f) for f in (x[0], ST.__file__, FORMAS_PY)))]; print("pinta", len(fila), flush=True)      # só o que mudou
    with ProcessPoolExecutor(4) as ex: list(ex.map(pinta, fila, chunksize=8))
    PK.pack(t, "hexagor_bicho"); novo = json.load(open(t + "/hexagor_bicho.json"))
    for a, n in novo["animacoes"].items():
        v = velho[a]; novo["animacoes"][a] = {**{k: x for k, x in v.items() if k != "quadros"}, "quadros": [n_ if a == "transforma" else {**n_, "ossos": v_["ossos"], "origem": [n_["origem"][0], n_["origem"][1] - desce[a, k]]} for k, (v_, n_) in enumerate(zip(v["quadros"], n["quadros"]))]}
    json.dump(novo, open(dst + "/hexagor_bicho.json", "w"), separators=(",", ":")); pg = sorted(glob.glob(t + "/hexagor_bicho_*.png"))
    for p in glob.glob(dst + "/hexagor_bicho_*.png"): os.remove(p)
    for p in pg: shutil.copy(p, dst)
    corta(pinta((ren + "/pun/raw/special_05.npz", None, forma, None))).save(dst + "/punho.png")
    for n, ppm in ((96, 140), (64, 94), (32, 60), (24, 45)):      # o mesmo enquadramento de retrato.py
        r = f"{ren}/ret/r{n}"; q = json.load(open(r + "/meta/intro.json"))["quadros"][0]; h = q["ossos"]["head"]; x0, y0 = int(q["origem"][0] + h[0] * ppm - n * .52), int(q["origem"][1] - h[1] * ppm - n * (.46 if n > 32 else .60))
        Image.fromarray(pinta((glob.glob(r + "/raw/*.npz")[0], None, forma, None))).crop((x0, y0, x0 + n, y0 + n)).save(f"{jogo}/retratos/hexagor_{forma}_{n}.png")
    print("FORMA", forma, len(novo["animacoes"]), "ações,", sum(len(a["quadros"]) for a in novo["animacoes"].values()), "quadros,", len(pg), "página(s)")
if __name__ == "__main__": main()

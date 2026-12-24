"""Folhas, punho e retratos das skins do HEXAGOR que mudam o robô (hexagor_formas.py). Pinta os renders com as cores da forma e grava
hexagor_bicho (todas as ações) e punho.png em assets/hexagor/pixel/skins/<forma>/ e os retratos em assets/retratos/.
Os ossos e os eventos são copiados da folha normal, porque são eles que acertam o golpe: skin não muda a luta.
uso: python formas_folhas.py <forma> <pasta dos renders> <pasta assets> <pasta de trabalho>
     <forma> = normal refaz a folha da roupa normal, o gancho e o MODO FURTIVO (rode antes das outras: os ossos vêm dela)
     a pasta dos renders tem c*/ (as ações), t*/ (a transformação, em pedaços), pun/ (punho.py) e ret/ (retrato.py)"""
import sys, os, json, glob, shutil, subprocess
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem"), A]
import numpy as np
from PIL import Image
import pixelB_style as ST, pixelB_pack as PK
from brilho import varre
from cores_formas import cores, FORMAS
FORMAS_PY = os.path.join(A, "..", "..", "modelagem", "hexagor_formas.py")
EXTRAS = ("gancho", "rola")      # folhas à parte (pixel/extra)
def pinta(x):
    raw, png, forma, quadro = x; c = ST.config("hexagor") if forma == "normal" else {"id": "hexagor", "cats": cores(forma)}; im = ST.stylize(ST.load_raw(raw), c)
    if quadro is not None: im = varre(im, quadro) if forma == "normal" else varre(im, quadro, tuple(int(v) for v in c["cats"][[k["nome"] for k in c["cats"]].index("cristal")]["pal"][-1]))      # a faixa de luz do fim da transformação
    if png: ST.save_png(png, im)
    return im
def corta(im): ys, xs = np.nonzero(im[..., 3]); return Image.fromarray(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
AFUNDA, ERRO, SOBE = 3, 1.8, 9.5      # px: quanto o desenho pode descer para casar com os ossos; pose diferente que reprova; corpo mais alto que reprova
def acerta(novo, velho):
    """o pé desta forma pode ser mais comprido, e o corpo sobe para não furar o chão. Desce o desenho de volta para perto dos ossos da folha normal
    (os que acertam o golpe) e confere que, fora a altura, a pose é a mesma. Devolve {quadro: px a descer}
    A transformação fica de fora: ninguém luta nela, e as faíscas do encaixe seguem os ossos da própria forma.
    Espada encostada no chão também (e na rolada inteira, que não acerta ninguém): ela fica no lugar enquanto o corpo sobe ou desce."""
    desce = {}; erro = sobe = 0
    for a, M in novo.items():
        v = velho[a]["quadros"]; assert len(v) == len(M["quadros"]), (a, len(v), len(M["quadros"]))
        if a == "transforma": continue
        lim = 14 if a == "rola" else AFUNDA      # rolando, cada forma tem a sua grossura
        for k, (q, p) in enumerate(zip(M["quadros"], v)):
            d = {b: (np.array(q["ossos"][b]) - p["ossos"][b]) * 63 for b in q["ossos"] if b in p["ossos"] and not (b == "arma" and (a == "rola" or p["ossos"][b][1] < .15))}; dy = float(d["pelvis"][1]); s = desce[a, k] = int(round(min(max(dy, -lim), lim)))
            erro = max(erro, max(float(np.hypot(x[0], x[1] - dy)) for x in d.values())); sobe = max(sobe, abs(dy - s))
    print("pose: erro %.2f px, corpo fora da altura %.1f px" % (erro, sobe), flush=True); assert erro < ERRO and sobe < SOBE; return desce
def junta(ren, t, forma):
    """lê os pedaços do render: {ação: meta com todos os quadros} e a fila de pintura"""
    fila = []; partes = {}
    for d in sorted(glob.glob(ren + "/[ct][0-9]")):
        for m in glob.glob(d + "/meta/*.json"): M = json.load(open(m)); partes.setdefault(os.path.basename(m)[:-5], {**M, "quadros": []})["quadros"] += [q for q in M["quadros"] if q]
        fila += [(r, f"{t}/frames/{os.path.basename(r)[:-4]}.png", forma, int(r[-6:-4]) if "transforma_" in r else None) for r in glob.glob(d + "/raw/*.npz")]
    for M in partes.values(): M["quadros"].sort(key=lambda q: q["arquivo"])
    return partes, [x for x in fila if not (os.path.exists(x[1]) and os.path.getmtime(x[1]) > max(os.path.getmtime(f) for f in (x[0], ST.__file__, FORMAS_PY)))]      # só o que mudou
def normal(ren, jogo, tmp):
    """folha da roupa normal: os ossos são os do render novo; evento, laço e deslocamento continuam os da folha que está no jogo"""
    pix = f"{jogo}/hexagor/pixel"; partes, fila = junta(ren, tmp + "/normal", "normal"); os.makedirs(tmp + "/normal/frames", exist_ok=True); print("pinta", len(fila), flush=True)
    with ProcessPoolExecutor(4) as ex: list(ex.map(pinta, fila, chunksize=8))
    for nome, dst, so in (("hexagor", pix, [a for a in partes if a not in EXTRAS]), *(("hexagor_" + a, pix + "/extra", [a]) for a in EXTRAS)):
        if not set(so) & set(partes): continue      # dá para refazer só uma parte: basta a pasta ter só o render dela
        w = f"{tmp}/{nome}"; shutil.rmtree(w, ignore_errors=True); os.makedirs(w + "/meta"); os.symlink(os.path.abspath(tmp + "/normal/frames"), w + "/frames"); [json.dump(partes[a], open(f"{w}/meta/{a}.json", "w")) for a in so]
        PK.pack(w, nome); novo = json.load(open(f"{w}/{nome}.json")); velho = json.load(open(f"{dst}/{nome}.json")) if os.path.exists(f"{dst}/{nome}.json") else {**json.load(open(f"{pix}/extra/hexagor_gancho.json")), "animacoes": {}}; assert not set(velho["animacoes"]) - set(novo["animacoes"])
        for a, n in novo["animacoes"].items():
            if a not in velho["animacoes"]: print("  ação nova", a); novo["animacoes"][a] = {"loop": False, "quadros": n["quadros"]}; continue
            v = velho["animacoes"][a]; assert len(v["quadros"]) == len(n["quadros"]), a; d = [(q["ossos"]["head"][1] - p["ossos"]["head"][1]) * 63 for q, p in zip(n["quadros"], v["quadros"])]; print("  altura da cabeça mudou (px)", a, "%.1f a %.1f" % (min(d), max(d)))
            novo["animacoes"][a] = {**{k: x for k, x in v.items() if k != "quadros"}, "quadros": n["quadros"]}
        json.dump({**velho, "animacoes": novo["animacoes"]}, open(f"{dst}/{nome}.json", "w"), separators=(",", ":"))
        for p in glob.glob(f"{dst}/{nome}_[0-9].png"): os.remove(p)
        for p in glob.glob(f"{w}/{nome}_[0-9].png"): shutil.copy(p, dst)
        # o MODO FURTIVO repinta os mesmos quadros no mesmo lugar da folha
        f = w + "/furtivo"; os.makedirs(f); shutil.copy(f"{dst}/{nome}.json", w + "/hexagor.json"); [shutil.copy(p, w + "/hexagor_" + p[-5:]) for p in glob.glob(f"{w}/{nome}_[0-9].png") if p[-14:-5] != "/hexagor_"]
        subprocess.run([sys.executable, "-B", A + "/furtivo.py", w + "/hexagor.json", f] + sorted(glob.glob(ren + "/[ct][0-9]/raw")), check=True)
        for p in glob.glob(f"{pix}/skins/furtivo/{nome}_[0-9].png"): os.remove(p)
        for p in glob.glob(f + "/hexagor_[0-9].png"): shutil.copy(p, f"{pix}/skins/furtivo/{nome}_{p[-5:]}")
def main():
    forma, ren, jogo, tmp = sys.argv[1:5]
    if forma == "normal": return normal(ren, jogo, tmp)
    pix, dst = f"{jogo}/hexagor/pixel", f"{jogo}/hexagor/pixel/skins/{forma}"; t = f"{tmp}/{forma}"; [os.makedirs(d, exist_ok=True) for d in (t + "/frames", t + "/meta", dst)]; partes, fila = junta(ren, t, forma)
    velho = {**json.load(open(pix + "/hexagor.json"))["animacoes"], **{a: q for e in EXTRAS for a, q in json.load(open(f"{pix}/extra/hexagor_{e}.json"))["animacoes"].items()}}; assert set(partes) == set(velho), set(partes) ^ set(velho)
    desce = acerta(partes, velho); [json.dump(M, open(f"{t}/meta/{n}.json", "w")) for n, M in partes.items()]
    print("pinta", len(fila), flush=True)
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

"""Junta os quadros renderizados nos atlas do jogo e pinta as roupas extras a partir dos mesmos dados brutos.
Os ossos de cada quadro continuam os do jogo (são eles que acertam o golpe), a não ser com ossos=novos.
uso: python atlas.py <id> <render> <pasta pixel do jogo> <saida> [ossos=novos] [mais=ação,ação] [sem=<render sem a arma>] [solto=<render>:<nome>:<ação>:<altura do centro em metros>]
Refaz a folha principal e, se o jogo tiver, as extras do passinho, do gancho e da rolada. O render precisa ter todas as ações delas.
ossos=novos: a pose mudou de propósito (juntas.py, assenta.py); grava os ossos do render e mostra quanto cada ação andou.
mais=ação,ação: entram na folha principal ações que o jogo ainda não tem.
novo=ação: só uma animação que o jogo ainda não tem (gancho, rola); vira uma folha extra <id>_<ação>, sem comparar com nada.
muda=osso,osso: grava a posição nova desses ossos (só para os que não acertam golpe).
livre=ação,ação: a arma mudou de lugar de propósito nessas ações; não trava quando um osso anda muito.
sem: folha com o MESMO encaixe da normal, só sem a arma. solto: objeto que voa sozinho, com a origem no próprio centro."""
import sys, os, json, shutil, math, importlib
import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
import pixelB_style as ST, pixelB_pack as PK
cid, ren, jogo, sai = sys.argv[1:5]; OP = dict(a.split("=", 1) for a in sys.argv[5:]); PX = importlib.import_module("pxchar_" + cid); VIS = ("normal", *(v for v in PX.VISUAIS if v not in getattr(PX, "OUTRO_MODELO", ()))); PXM, PITCH = 63, math.radians(6)
def pinta(x):
    raw, pngs = x; d = ST.load_raw(raw); r = None
    for v in VIS:
        cats = PX.visual(v)
        for c in cats: c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
        r = r or ST.rotula(d, {"id": cid, "cats": cats}); ST.save_png(pngs[v], ST.finalize(*r, d, {"id": cid, "cats": cats}))      # sombra e olho saem uma vez só; a roupa troca as cores
def liga(a, b):
    try: os.symlink(a, b)
    except OSError: shutil.copytree(a, b)      # Windows sem permissão para atalho
def empacota(r, q, nome, acoes, v):
    t = f"{sai}/t/{nome}_{v}"; shutil.rmtree(t, ignore_errors=True); os.makedirs(t + "/meta"); liga(os.path.abspath(f"{q}/{v}"), t + "/frames")
    for a in acoes: shutil.copy(f"{r}/meta/{a}.json", t + "/meta/")
    PK.pack(t, nome); return t, json.load(open(f"{t}/{nome}.json"))
LIVRE = ("victory", "intro", "getup", "knockdown", *[x for x in OP.get("livre", "").split(",") if x])      # poses que não acertam ninguém (ou arma que mudou de lugar de propósito): a checagem de ossos é mais folgada
MAIS = [a for a in OP.get("mais", "").split(",") if a]; NOVOS = OP.get("ossos") == "novos"; TETO = 45      # px: osso que andou mais que isso é quadro trocado, não correção de pose
MUDA = OP.get("muda", "").split(",")      # ossos que mudaram de propósito (braço que empunha a arma de outro jeito)
pasta = lambda v, *s: "/".join([sai, "pixel", *(["skins", v] if v != "normal" else []), *s])
def guarda(t, nome, dst, js=None):
    os.makedirs(dst, exist_ok=True); n = 0
    while os.path.exists(f"{t}/{nome}_{n}.png"): shutil.copy(f"{t}/{nome}_{n}.png", dst); n += 1
    if js: json.dump(js, open(f"{dst}/{nome}.json", "w"), separators=(",", ":"))
    return n
if __name__ == "__main__":
    SOLTO = OP["solto"].split(":") if "solto" in OP else None; L = []
    for r, q in [(ren, "q")] + ([(OP["sem"], "qs")] if "sem" in OP else []) + ([(SOLTO[0], "qm")] if SOLTO else []):
        for v in VIS: os.makedirs(f"{sai}/{q}/{v}", exist_ok=True)
        L += [(f"{r}/raw/{f[:-4]}.npz", {v: f"{sai}/{q}/{v}/{f[:-4]}.png" for v in VIS}) for f in sorted(os.listdir(r + "/raw"))]
    with ProcessPoolExecutor(4) as ex: list(ex.map(pinta, L, chunksize=16))
    if "novo" in OP:
        nome, ref = cid + "_" + OP["novo"], None
        for v in VIS:
            t, js_ = empacota(ren, sai + "/q", nome, [OP["novo"]], v); assert ref is None or ref == js_, "layout mudou entre roupas"; ref = js_
            guarda(t, nome, pasta(v, *(["extra"] if v == "normal" else [])), js_ if v == "normal" else None)
        print(nome, len(ref["animacoes"][OP["novo"]]["quadros"]), "quadros\nATLAS OK"); sys.exit()
    for nome, js in [(cid, f"{jogo}/{cid}.json")] + [(f"{cid}_{x}", f"{jogo}/extra/{cid}_{x}.json") for x in ("passinho", "gancho", "rola")]:
        if not os.path.exists(js): continue
        old = json.load(open(js)); acoes = list(old["animacoes"]); acoes += [a for a in MAIS if nome == cid and a not in acoes]; ref = None; andou = {}
        for v in VIS:
            t, novo = empacota(ren, sai + "/q", nome, acoes, v); D = {}
            for a in acoes:
                if a not in old["animacoes"]: D[a] = {"loop": False, "quadros": novo["animacoes"][a]["quadros"]}; continue
                o, n = old["animacoes"][a], novo["animacoes"][a]; assert len(o["quadros"]) == len(n["quadros"]), a
                if NOVOS:
                    andou[a] = max((float(np.hypot(*(np.array(q["ossos"][b]) - p["ossos"][b]))) * PXM, b, k) for k, (q, p) in enumerate(zip(o["quadros"], n["quadros"])) for b in q["ossos"] if b in p["ossos"]); assert andou[a][0] < TETO or a in LIVRE, (a, andou[a])
                    D[a] = {**{k: x for k, x in o.items() if k != "quadros"}, "quadros": [{**n_, "ossos": {**o_["ossos"], **n_["ossos"]}} for o_, n_ in zip(o["quadros"], n["quadros"])]}; continue
                d = max((np.hypot(*(np.array(q["ossos"][b]) - p["ossos"][b])) * PXM / (1.3 if b[:4] in ("hand", "foot", "head", "arma") else 2.6) / (3 if a in LIVRE else 1), b) for q, p in zip(o["quadros"], n["quadros"]) for b in q["ossos"] if b in p["ossos"] and b not in MUDA); assert d[0] < 1, (a, d)      # limite apertado só para o que acerta golpe
                D[a] = {**{k: x for k, x in o.items() if k != "quadros"}, "quadros": [{**n_, "ossos": {**o_["ossos"], **{b: x for b, x in n_["ossos"].items() if b[:4] == "arma" or b in MUDA}}} for o_, n_ in zip(o["quadros"], n["quadros"])]}
            novo["animacoes"] = D; assert ref is None or ref == novo, "layout mudou entre roupas"; ref = novo
            extra = nome != cid; n = guarda(t, nome, pasta(v, *(["extra"] if extra and v == "normal" else [])), novo if v == "normal" else None)
            if "sem" in OP and all(os.path.exists(f"{OP['sem']}/meta/{a}.json") for a in acoes):      # a mesma folha sem a arma (o passinho não precisa: ninguém o faz de mãos vazias)
                P = {}; fora = 0
                for a in acoes:
                    for q, s in zip(novo["animacoes"][a]["quadros"], json.load(open(f"{OP['sem']}/meta/{a}.json"))["quadros"]):
                        p = q["pagina"]; P.setdefault(p, Image.new("RGBA", Image.open(f"{t}/{nome}_{p}.png").size)); im = Image.open(f"{sai}/qs/{v}/{s['arquivo']}").convert("RGBA"); x, y, w, h = q["rect"]; c = Image.new("RGBA", (w, h))
                        c.paste(im, (q["origem"][0] - int(s["origem"][0]), q["origem"][1] - int(s["origem"][1]))); fora += int((np.array(im)[..., 3] > 0).sum() - (np.array(c)[..., 3] > 0).sum()); P[p].paste(c, (x, y))
                ds = (["extra", "sem"] if extra and v == "normal" else ["sem"]); os.makedirs(pasta(v, *ds), exist_ok=True)
                for p, im in P.items(): im.save(pasta(v, *ds, f"{nome}_{p}.png"), optimize=True)
                assert fora < 40, ("a folha sem a arma ficou cortada", fora)
        print(nome, sum(len(a["quadros"]) for a in ref["animacoes"].values()), "quadros,", n, "página(s)", *(["| ossos andaram até (px):", " ".join("%s %.0f/%s" % (a, d, b) for a, (d, b, _) in sorted(andou.items(), key=lambda x: -x[1][0])[:8])] if andou else []))
    if SOLTO:
        r, nome, acao, alt = SOLTO; old = json.load(open(f"{jogo}/extra/{nome}.json")); ref = None
        for v in VIS:
            t, novo = empacota(r, sai + "/qm", nome, [acao], v); a = novo["animacoes"][acao]; a["loop"] = True; assert len(a["quadros"]) == len(old["animacoes"][acao]["quadros"])
            for q in a["quadros"]: q["origem"] = [q["origem"][0], int(round(q["origem"][1] - float(alt) * math.cos(PITCH) * PXM))]; q["ossos"] = {}
            assert ref is None or ref == novo; ref = novo; guarda(t, nome, pasta(v, "extra"), novo if v == "normal" else None)
        print(nome, "OK")
    print("ATLAS OK")

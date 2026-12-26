"""Monta as folhas de um lutador que o jogo ainda não tem, ou de uma skin com modelo próprio (corpo, cabelo e arma dela, não só outras cores).
uso: python atlas_novo.py <id> <render> <pasta pixel de saída> [skin=<nome>] [vis=<visual do pxchar>] [sem=<render sem a arma>] [solto=<render>:<nome>:<ação>,<ação>] [punho=1]
Sem skin: <id>.json, extra/<id>_{gancho,passinho,rola}.json, sem/ (mesmo encaixe da folha normal, sem a arma) e extra/<solto>.json.
Com skin: skins/<nome>/<id>_bicho.json com tudo junto; os ossos e eventos são os da folha normal, para o golpe acertar igual.
Com punho=1 o render é o de punho_poses.py: grava só sem/<folha>_punho.json, a guarda e os golpes de quem está sem a arma.
Com skin=<nome> proprio=1 a skin tem movimentos só dela (a Mãe, uma folha por máscara): os ossos são os do render.
Os eventos das ações vêm de PROPS em novos_20_12/golpes_<id>.py."""
import sys, os, json, shutil, importlib
import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, "..", "..", "pipeline"), os.path.join(A, "..", "..", "modelagem")]
import pixelB_style as ST, pixelB_pack as PK
cid, ren, sai = sys.argv[1:4]; OP = dict(a.split("=", 1) for a in sys.argv[4:]); PX = importlib.import_module("pxchar_" + cid); SK = OP.get("skin"); VIS = OP.get("vis", "normal"); EXTRAS = ("gancho", "passinho", "rola")
def props():
    f = os.path.join(A, "..", "novos_20_12", f"golpes_{cid}.py")
    if not os.path.exists(f): return None      # lutador mais antigo: as skins copiam os eventos da folha normal
    fonte = open(f).read(); i = fonte.find("\nPROPS ="); return eval(fonte[i + 8:].split("\n")[0]) if i >= 0 else {}
def pinta(x):
    raw, png = x; d = ST.load_raw(raw); cats = PX.visual(VIS)
    for c in cats: c["pal_a"] = np.array(c["pal"], np.float32); c["line_a"] = np.array(c["line"], np.float32); c["nb"] = len(c["pal"])
    ST.save_png(png, ST.finalize(*ST.rotula(d, {"id": cid, "cats": cats}), d, {"id": cid, "cats": cats}))
def monta(r, nome, acoes, t):
    """empacota as ações do render r em t/<nome>.json; quem pinta é o visual pedido"""
    shutil.rmtree(t, ignore_errors=True); os.makedirs(t + "/meta"); os.symlink(os.path.abspath(r + "/frames"), t + "/frames")
    for a in acoes: shutil.copy(f"{r}/meta/{a}.json", t + "/meta/")
    PK.pack(t, nome); return json.load(open(f"{t}/{nome}.json"))
def guarda(t, nome, dst, js):
    os.makedirs(dst, exist_ok=True); n = 0
    while os.path.exists(f"{t}/{nome}_{n}.png"): shutil.copy(f"{t}/{nome}_{n}.png", dst); n += 1
    json.dump(js, open(f"{dst}/{nome}.json", "w"), separators=(",", ":")); return n
if __name__ == "__main__":
    tmp = os.path.abspath(ren) + "_t"; soltos = OP["solto"].split(":") if "solto" in OP else None; L = []
    for r in [ren] + ([OP["sem"]] if "sem" in OP else []) + ([soltos[0]] if soltos else []): L += [(f"{r}/raw/{f}", f"{r}/frames/{f[:-4]}.png") for f in sorted(os.listdir(r + "/raw"))]
    if VIS != "normal" or "pinta" in OP:
        with ProcessPoolExecutor(4) as ex: list(ex.map(pinta, L, chunksize=16))
    todas = sorted(f[:-5] for f in os.listdir(ren + "/meta")); PR = {} if "proprio" in OP else props(); base = f"{sai}/skins/{SK}" if SK else sai
    folhas = [(cid + ("_bicho" if SK else "") + "_punho", todas, base + "/sem")] if "punho" in OP else [(cid + "_bicho", todas, base)] if SK else [(cid, [a for a in todas if a not in EXTRAS], base)] + [(f"{cid}_{a}", [a], base + "/extra") for a in EXTRAS if a in todas]
    velho = {}
    if SK and "punho" in OP: velho = json.load(open(f"{sai}/sem/{cid}_punho.json"))["animacoes"]
    elif SK and "proprio" not in OP:
        for j in [f"{sai}/{cid}.json"] + [f"{sai}/extra/{cid}_{a}.json" for a in EXTRAS]: velho.update(json.load(open(j))["animacoes"])
    for nome, acoes, dst in folhas:
        js = monta(ren, nome, acoes, tmp); D = js["animacoes"]
        for a in acoes:
            for k in ("chao", "origem_zero"): D[a].pop(k, None)
            D[a].update(PR.get(a, {}) if PR is not None else {k: v for k, v in velho[a].items() if k not in ("quadros", "chao", "origem_zero")} if SK else {})
            if SK and "proprio" not in OP:
                assert len(velho[a]["quadros"]) == len(D[a]["quadros"]), a
                for q, v in zip(D[a]["quadros"], velho[a]["quadros"]): q["ossos"] = v["ossos"]
        n = guarda(tmp, nome, dst, js); print(nome, sum(len(D[a]["quadros"]) for a in acoes), "quadros,", n, "página(s)")
        if "sem" in OP and (SK or nome == cid):      # a mesma folha sem a arma; ação que não foi renderizada sem ela continua com ela
            P = {}; fora = 0
            for a in acoes:
                m = f"{OP['sem']}/meta/{a}.json"; S = json.load(open(m))["quadros"] if os.path.exists(m) else None
                for k, q in enumerate(D[a]["quadros"]):
                    p = q["pagina"]; x, y, w, h = q["rect"]; de = Image.open(f"{tmp}/{nome}_{p}.png"); P.setdefault(p, Image.new("RGBA", de.size))
                    if S is None: P[p].paste(de.crop((x, y, x + w, y + h)), (x, y)); continue
                    s = S[k]; im = Image.open(f"{OP['sem']}/frames/{s['arquivo']}").convert("RGBA"); c = Image.new("RGBA", (w, h)); c.paste(im, (q["origem"][0] - int(s["origem"][0]), q["origem"][1] - int(s["origem"][1]))); fora += int((np.array(im)[..., 3] > 0).sum() - (np.array(c)[..., 3] > 0).sum()); P[p].paste(c, (x, y))
            os.makedirs(base + "/sem", exist_ok=True)
            for p, im in P.items(): im.save(f"{base}/sem/{nome}_{p}.png", optimize=True)
            assert fora < 60, ("a folha sem a arma ficou cortada", fora)
    if soltos:
        r, nome, acoes = soltos; js = monta(r, nome, acoes.split(","), tmp)
        for a, d in js["animacoes"].items():
            for k in ("chao", "origem_zero"): d.pop(k, None)
            d["loop"] = False
            for q in d["quadros"]:
                q["ossos"] = {}
                if a == "voo": q["origem"] = [q["rect"][2] // 2, q["rect"][3] // 2]
        guarda(tmp, nome, base if SK else base + "/extra", js); print(nome, "OK")
    shutil.rmtree(tmp, ignore_errors=True); print("ATLAS NOVO OK")

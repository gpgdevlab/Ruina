"""Troca só as ações mexidas no atlas (e nas roupas dos 12 antigos); o resto é copiado pixel a pixel. uso: remonta.py <id> <assets>"""
import sys, os, json, glob; sys.path.insert(0, r"C:\home\claude\pylib"); sys.path.insert(0, "pipeline")
import numpy as np
from PIL import Image
import pixelB_pack as PK
c, A = sys.argv[1:3]; D = f"{A}/{c}/pixel"; N = f"corr/rf/{c}"; plano = json.load(open("corr/plano.json")).get(c, {}); MUD = {a: set(v) for a, v in json.load(open(f"corr/mud3/{c}.json")).items()}; trocados = 0
J = json.load(open(f"{D}/{c}.json")); an = J["animacoes"]; ANT = "ysolde morrowen calyx grael vespera ogrum crysse quillon thallow odrane vessra iskra".split() if not os.environ.get("SEMROUPA") else []
abre = lambda d: {p: np.array(Image.open(f"{d}/{c}_{p}.png").convert("RGBA")) for p in range(20) if os.path.exists(f"{d}/{c}_{p}.png")}
pele = {"": abre(D)}
if c in ANT:
    for s in sorted(os.listdir(D + "/skins")): pele[s] = abre(f"{D}/skins/{s}")
    os.environ["B_BASE"] = "corr/rf"; os.environ["B_RPOS"] = "corr/pf"; os.environ["B_PDM"] = A; sys.path.insert(0, "corr/skins"); sys.path.insert(0, "modelagem")
    import skin_run as SR
    SK = {s["id"]: s for s in SR.get_skins(c, ["futurista", "proprio"])}; cfg = SR.ST.config(c); assert set(SK) == set(pele) - {""}, (set(SK), set(pele))
itens = []; difs = []; ruim = 0
for a, X in an.items():
    if a not in plano and a in MUD:
        plano[a] = list(range(len(X["quadros"]))); assert max(MUD[a]) < len(X["quadros"]), (a, max(MUD[a]), len(X["quadros"]))
    if a not in plano:
        for k, q in enumerate(X["quadros"]): x, y, w, h = q["rect"]; itens.append((a, k, {s: P[q["pagina"]][y:y + h, x:x + w].copy() for s, P in pele.items()}, dict(q)))
        continue
    mp = f"{N}/meta/{a}.json"; m = {q["i"]: q for q in json.load(open(mp))["quadros"]} if os.path.exists(mp) else {}; pos = plano[a]; velho = X["quadros"]; novo = []
    for k, p in enumerate(pos):
        usa = None
        if p == int(p):
            v = velho[int(p)]; x, y, w, h = v["rect"]; usa = (a, k, {s: P[v["pagina"]][y:y + h, x:x + w].copy() for s, P in pele.items()}, dict(v))
            if k not in m: itens.append(usa); novo.append(None); continue
        q = m[k]
        im = np.array(Image.open(f"{N}/frames/{q['arquivo']}").convert("RGBA")); im[..., 3] = np.where(im[..., 3] >= 128, 255, 0); ys, xs = np.nonzero(im[..., 3]); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        o = [int(q["origem"][0] - x0), int(q["origem"][1] - y0)]; im = im[y0:y1, x0:x1]; f = {"": im}
        if c in ANT:
            for s in SK:
                r, base, miss = SR.frame(c, q["arquivo"][:-4], SK[s], cfg); f[s] = r[y0:y1, x0:x1]
        if k in MUD.get(a, ()): usa = None; trocados += 1; f0 = dict(velho[int(p)]) if p == int(p) else {}; itens.append((a, k, f, {**f0, "origem": o, "ossos": q["ossos"]})); novo.append(None); continue
        if p == int(p):   # quadro que já existia: tem de sair igual ao do jogo
            v = velho[int(p)]; x, y, w, h = v["rect"]
            for s in f:
                old = pele[s][v["pagina"]][y:y + h, x:x + w]; W = max(w, im.shape[1]) + 60; H = max(h, im.shape[0]) + 60; T = np.zeros((2, H, W, 4), int)
                T[0, 30:30 + h, 30:30 + w] = old; dx, dy = 30 + v["origem"][0] - o[0], 30 + v["origem"][1] - o[1]
                if dx < 0 or dy < 0 or dy + im.shape[0] > H or dx + im.shape[1] > W: difs.append((a, k, s, 1.0)); continue
                T[1, dy:dy + im.shape[0], dx:dx + im.shape[1]] = f[s]; T[T[..., 3] == 0] = 0
                e = (np.abs(T[0] - T[1]).max(-1) > 0).sum() / max(1, (old[..., 3] > 0).sum()); difs.append((a, k, s, e))
        itens.append(usa or (a, k, f, {"origem": o, "ossos": q["ossos"]})); novo.append(None)
    X["quadros"] = novo
    if isinstance(X.get("evento"), dict): X["evento"] = {k: min(range(len(pos)), key=lambda i: abs(pos[i] - v)) for k, v in X["evento"].items()}
pages = []; pos = {}
for i in sorted(range(len(itens)), key=lambda i: (-itens[i][2][""].shape[0], -itens[i][2][""].shape[1])):
    h, w = itens[i][2][""].shape[:2]; r = None
    for pi, pg in enumerate(pages):
        r = PK._place(pg, w + PK.PAD, h + PK.PAD)
        if r: break
    if not r: pages.append({"sky": [(0, PK.PAGE, 0)], "h": 0}); pi = len(pages) - 1; r = PK._place(pages[pi], w + PK.PAD, h + PK.PAD)
    PK._commit(pages[pi], r[0], r[1], w + PK.PAD, h + PK.PAD); pos[i] = (pi, r[0], r[1])
tam = [(min(PK.PAGE, (max(s[0] + s[1] for s in g["sky"] if s[2] > 0) + 3) // 4 * 4), min(PK.PAGE, (g["h"] + 3) // 4 * 4)) for g in pages]
out = {s: [np.zeros((t[1], t[0], 4), np.uint8) for t in tam] for s in pele}
for i, (a, k, f, q) in enumerate(itens):
    pi, x, y = pos[i]; h, w = f[""].shape[:2]
    for s in pele: out[s][pi][y:y + h, x:x + w] = f[s]
    q = dict(q); q.update(pagina=pi, rect=[int(x), int(y), int(w), int(h)]); an[a]["quadros"][k] = q
for s in pele:
    d = D if s == "" else f"{D}/skins/{s}"
    for pi, im in enumerate(out[s]): Image.fromarray(im, "RGBA").save(f"{d}/{c}_{pi}.png", optimize=True)
    for pi in pele[s]:
        if pi >= len(tam): print("PAGINA SOBRANDO", d, pi)
json.dump(J, open(f"{D}/{c}.json", "w"), separators=(",", ":"))
e = [x[3] for x in difs]; print(c, "acoes", len(plano), "quadros", len(itens), "paginas", len(tam), "| quadros antigos iguais %d/%d, pior %.2f%%" % (sum(x == 0 for x in e), len(e), 100 * max(e or [0])), "trocados", trocados, [x for x in difs if x[3] > .02][:4])

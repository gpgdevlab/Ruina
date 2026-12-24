"""Mapa de luz dos lutadores: grava, para cada folha de sprites, quais pixels têm luz própria e como eles se comportam.
O jogo usa isso em shaders/luz.gdshaderinc: pixel aceso não escurece com o palco, pulsa e clareia o que está em volta.

Quem decide o que acende é a paleta (fonte-blender/modelagem/pxchar_<id>.py): categoria com glow=True acende, e luz="..." diz o jeito:
  fixa      respira devagar (olho, visor, pedra)          corrente  a luz corre pelo desenho (runa, elixir)
  brasa     esquenta e esfria em manchas (lava, magma)    raio      pisca seco (eletricidade)
  cristal   um reflexo passa de vez em quando (gelo)      chama     vira fogo vivo (só a lâmina do Vaelor, achada pelo osso "arma")
Rodar sempre depois do atlas.py:  python3 luz.py [id ...]      (sem id: todos)

Saída: luz/<mesmo nome>.png na pasta da folha normal. Serve para todas as roupas, porque roupa só troca as cores.
Folha própria de uma roupa (bicho do Varko, robôs do Hexagor) ganha o seu mapa em skins/<roupa>/luz/.
Cinza do mapa = tipo * 32 + nível * 8 + 4   (nível 3 = a cor mais clara da rampa; preto = sem luz)."""
import sys, os, json, glob, importlib
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(AQUI, "..", "modelagem")); ASSETS = os.path.join(AQUI, "..", "..", "assets")
TIPOS = {"fixa": 1, "corrente": 2, "brasa": 3, "raio": 4, "cristal": 5, "chama": 6}
OUTRA = {"ollo": "ollo", "sucatao": "sucatao"}      # folhas extras que têm paleta própria
LAMINA = {"vaelor": ("hand_r", "arma")}             # de quem a arma é fogo: osso da mão e osso da parte que bate
ARMA = {      # arma com energia desenhada na hora pelo jogo: jeito e as 5 cores, da borda para o miolo (material, tom)
    "vaelor": ("chama", [("lava", 0), ("lava", 1), ("energia", 0), ("energia", 1), ("energia", 2)]),
    "thor": ("raio", [("raio", 0), ("raio", 0), ("raio", 1), ("raio", 1), ("raio", 2)]),
}

abre = lambda p: np.array(Image.open(p).convert("RGBA"))
def paleta(pid, roupa, base=None):
    """categorias da paleta com as cores da roupa (a mesma troca que atlas.py e varko_folhas.py fazem)"""
    m = importlib.import_module("pxchar_" + pid)
    if pid == "hexagor":      # as formas (fóssil, enxame, maré, hidra) guardam as cores junto da modelagem
        sys.path.append(os.path.join(AQUI, "..", "animacao", "hexagor")); f = importlib.import_module("cores_formas")
        if roupa in f.FORMAS: return f.cores(roupa)
    if hasattr(m, "visual"): return m.visual(roupa)
    troca = getattr(importlib.import_module("pxchar_" + base), "VISUAIS", {}).get(roupa, {}) if base else {}
    return [dict(c, pal=troca[c["nome"]]) if c["nome"] in troca else c for c in m.CATS]
def acha(folhas, paletas):
    """rótulo de cada pixel aceso. A cor tem que bater em TODAS as roupas ao mesmo tempo: assim um branco de tecido não passa por luz."""
    r = np.zeros(folhas[0].shape[:2], np.uint8); fio = np.zeros(r.shape, bool)
    bate = lambda cores: np.logical_and.reduce([(f[..., :3] == tuple(c)).all(-1) & (f[..., 3] > 0) for f, c in zip(folhas, cores)])
    for k, c in enumerate(paletas[0]):
        if not c.get("glow"): continue
        for b in range(len(c["pal"])): r[bate([p[k]["pal"][b] for p in paletas])] = TIPOS[c.get("luz", "fixa")] * 32 + (3 - (len(c["pal"]) - 1 - b)) * 8 + 4
        fio |= bate([p[k]["line"] for p in paletas])
    return r, fio

def vizinhos(m, cruz=False):
    """quantos dos 8 (ou 4) vizinhos estão na máscara"""
    p = np.pad(m.astype(np.int8), 1); v = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    return v if cruz else v + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]
def lamina(r, fio, cheio, q, ossos, ppm):
    """separa a lâmina de fogo da lava do corpo. r = rótulos, fio = contorno da cor do fogo, cheio = onde há desenho.
    Devolve (miolo, contorno, [cabo x, y, ponta x, y]) no recorte do quadro."""
    h, w = r.shape; o = q["origem"]; mao, arma = (np.array([o[0] + q["ossos"][n][0] * ppm, o[1] - q["ossos"][n][1] * ppm]) for n in ossos)
    ys, xs = np.mgrid[0:h, 0:w] + .5; eixo = arma - mao; c = max(np.hypot(*eixo), 1e-6); eixo = eixo / c; centro = mao
    for passo in range(2):      # na segunda volta o eixo já é o da própria lâmina, não o dos ossos
        t = (xs - centro[0]) * eixo[0] + (ys - centro[1]) * eixo[1]; s = (ys - centro[1]) * eixo[0] - (xs - centro[0]) * eixo[1]
        largura = np.interp(t / c, [0., .1, .3, .6, .9, 1.05, 1.2, 1.3], [8, 9, 11, 13, 14, 13, 12, 9] if passo == 0 else [7, 8, 10, 12, 13, 12, 11, 8])
        a = (r > 0) & (t > c * .05) & (t < c * 1.26 + 2) & (np.abs(s) < largura); m = a & (vizinhos(a) >= 6)
        for _ in range(2): m = a & ((vizinhos(m) > 0) | m)      # só o que é maciço: rachadura fina de lava fica com o corpo
        if passo == 0 and m.sum() > 150:
            P = np.stack([xs[m], ys[m]], 1); meio = P.mean(0); e = np.linalg.svd(P - meio, full_matrices=False)[2][0]; e = e * np.sign(e @ eixo)
            if e @ eixo > .97: centro = meio + e * ((mao - meio) @ e); eixo = e
    borda = fio & (vizinhos(m, True) > 0); resto = cheio & ~m & ~borda; preso = resto & (vizinhos(resto) >= 7)
    for _ in range(14): preso = resto & ((vizinhos(preso) > 0) | preso)      # pixel que não chega ao corpo é sobra do contorno da lâmina
    perto = m | borda
    for _ in range(3): perto = perto | (vizinhos(perto) > 0)
    return m, borda | (resto & ~preso & perto), [round(float(v), 1) for v in (*(centro + eixo * c * .16), *(centro + eixo * c * 1.18))]

def grava(r, pasta, nome):
    if not r.any(): return 0
    os.makedirs(pasta + "/luz", exist_ok=True); Image.fromarray(r, "L").save(f"{pasta}/luz/{nome}", optimize=True); return int((r > 0).sum())
def faz(cid):
    px = f"{ASSETS}/{cid}/pixel"; roupas = [s for s in sorted(os.listdir(px + "/skins")) if os.path.isdir(f"{px}/skins/{s}")] if os.path.isdir(px + "/skins") else []; feito = []
    normais = sorted(p for d in ("", "/extra", "/sem") for p in glob.glob(f"{px}{d}/*.png") if not os.path.basename(p).startswith(("fx_", "efeitos")))      # efeito de especial tem luz própria no jogo
    for p in normais:      # folha normal com as irmãs de cada roupa
        nome = os.path.basename(p); sub = os.path.dirname(p)[len(px):]; pid = OUTRA.get(nome.rsplit("_", 1)[0], cid); f = [abre(p)]; pal = [paleta(pid, "normal", cid)]
        for s in roupas:
            irma = next((i for i in (f"{px}/skins/{s}{sub}/{nome}", f"{px}/skins/{s}/{nome}") if os.path.exists(i)), None)
            if irma is None or not hasattr(importlib.import_module("pxchar_" + pid), "VISUAIS") or s not in importlib.import_module("pxchar_" + pid).VISUAIS: continue
            im = abre(irma)
            if im.shape == f[0].shape: f.append(im); pal.append(paleta(pid, s, cid))
        r, fio = acha(f, pal); js = p[:p.rfind("_")] + ".json"
        if cid in LAMINA and os.path.exists(js):
            J = json.load(open(js)); n = int(nome[:-4].rsplit("_", 1)[1])
            for a in J["animacoes"].values():
                for q in a["quadros"]:
                    if q["pagina"] != n: continue
                    x, y, w, h = q["rect"]; c = r[y:y + h, x:x + w]; m, borda, q["lamina"] = lamina(c, fio[y:y + h, x:x + w], f[0][y:y + h, x:x + w, 3] > 0, q, LAMINA[cid], J["px_por_metro"])
                    c[m] = TIPOS["chama"] * 32 + np.where(c[m] // 32 == TIPOS["brasa"], 20, 28); c[borda] = TIPOS["chama"] * 32 + 4      # nível 3 = miolo, 2 = fogo, 0 = fio escuro da borda
            json.dump(J, open(js, "w"), separators=(",", ":"))
        sem = f"{px}/sem/{nome}"
        if cid in ARMA and not sub and os.path.exists(sem):      # o que some na folha de mãos vazias é a arma: diz se ela está à vista ou atrás do corpo
            J = json.load(open(js)); n = int(nome[:-4].rsplit("_", 1)[1]); muda = (abre(sem) != f[0]).any(-1); qs = [q for a in J["animacoes"].values() for q in a["quadros"] if q["pagina"] == n]
            conta = [int(muda[q["rect"][1]:q["rect"][1] + q["rect"][3], q["rect"][0]:q["rect"][0] + q["rect"][2]].sum()) for q in qs]; cheio = np.percentile(conta, 75)
            for q, k in zip(qs, conta): q["arma_a_vista"] = round(min(1., k / cheio), 2)
            json.dump(J, open(js, "w"), separators=(",", ":"))
        feito.append(f"{sub[1:] + '/' if sub else ''}{nome} {grava(r, os.path.dirname(p), nome)}")
    for s in roupas:      # folhas que só existem nessa roupa
        for p in sorted(glob.glob(f"{px}/skins/{s}/**/*.png", recursive=True)):
            nome = os.path.basename(p); irmas = [q for q in normais if os.path.basename(q) == nome]
            if "/luz/" in p or (irmas and Image.open(irmas[0]).size == Image.open(p).size): continue
            pid = OUTRA.get(nome.rsplit("_", 1)[0], cid); feito.append(f"{s}/{nome} {grava(acha([abre(p)], [paleta(pid, s, cid)])[0], os.path.dirname(p), nome)}")
    if cid in ARMA:
        tipo, tons = ARMA[cid]; cores = {s: {c["nome"]: c["pal"] for c in paleta(cid, s)} for s in ["normal"] + roupas}
        json.dump({"tipo": tipo, "cores": {s: ["%02x%02x%02x" % tuple(p[m][i]) for m, i in tons] for s, p in cores.items()}}, open(px + "/luz/arma.json", "w"), indent=1)
    return cid + ": " + ", ".join(feito)
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    ids = sys.argv[1:] or [i for i in sorted(os.listdir(ASSETS)) if os.path.isdir(f"{ASSETS}/{i}/pixel") and os.path.exists(os.path.join(AQUI, "..", "modelagem", f"pxchar_{i}.py"))]
    with ProcessPoolExecutor(4) as ex:
        for l in ex.map(faz, ids): print(l)

"""Confere se as folhas de sprites combinam entre si. Rodar depois de mexer em qualquer folha:  python3 confere_folhas.py
  - folha de roupa e folha "sem" (Thor sem o martelo) têm que ter o MESMO encaixe da normal: o jogo usa os recortes da normal nelas.
    Se uma for remontada e a outra não, o lutador aparece picotado, "girando" dentro do quadro (já aconteceu com o Thor).
  - mapa de luz (luz/) tem que ter o tamanho da folha e só acender onde existe desenho.
Sai com erro se achar alguma coisa."""
import os, sys, glob, json
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets")
alfa = lambda p: np.array(Image.open(p).convert("RGBA"))[..., 3] > 0
def lutador(cid):
    px = f"{ASSETS}/{cid}/pixel"; falhas = []; vistos = 0
    for js in glob.glob(f"{px}/{cid}.json") + glob.glob(f"{px}/extra/*.json") + glob.glob(f"{px}/skins/*/*.json"):
        if js.endswith("skin.json"): continue
        nome = os.path.basename(js)[:-5]; quadros = [q for a in json.load(open(js))["animacoes"].values() for q in a["quadros"]]
        for p in sorted(glob.glob(f"{js[:-5]}_[0-9].png")):
            n = int(p[-5]); base = alfa(p); irmas = [i for d in ([f"/skins/{js.split('/')[-2]}"] if "/skins/" in js else ["", "/skins/*"]) for s in ("", "/sem", "/extra") for i in glob.glob(f"{px}{d}{s}/{nome}_{n}.png") if os.path.abspath(i) != os.path.abspath(p) and not os.path.exists(f"{os.path.dirname(i)}/{nome}.json")]      # com json próprio, o encaixe é dela mesma
            for i in irmas:
                vistos += 1; b = alfa(i); curto = os.path.relpath(i, ASSETS)
                if b.shape != base.shape: falhas.append(f"{curto}: tamanho {b.shape[::-1]}, a normal tem {base.shape[::-1]}"); continue
                for q in quadros:      # em cada recorte, o desenho da irmã tem que cair em cima do da normal
                    if q["pagina"] != n: continue
                    x, y, w, h = q["rect"]; c = b[y:y + h, x:x + w]
                    if c.any() and (c & base[y:y + h, x:x + w]).sum() < c.sum() * .9: falhas.append(f"{curto}: desenho fora do lugar no recorte {q['rect']}"); break
    for l in glob.glob(f"{px}/**/luz/*.png", recursive=True):
        vistos += 1; p = l.replace("/luz/", "/"); m = np.array(Image.open(l)); curto = os.path.relpath(l, ASSETS)
        if not os.path.exists(p): falhas.append(f"{curto}: não tem folha")
        elif m.shape != alfa(p).shape: falhas.append(f"{curto}: tamanho diferente da folha (rode luz.py {cid})")
        elif (m[~alfa(p)] > 0).any(): falhas.append(f"{curto}: acende onde não tem desenho (rode luz.py {cid})")
    return vistos, falhas
if __name__ == "__main__":
    ids = sys.argv[1:] or [i for i in sorted(os.listdir(ASSETS)) if os.path.exists(f"{ASSETS}/{i}/pixel/{i}.json")]
    with ThreadPoolExecutor(4) as ex: r = list(ex.map(lutador, ids))
    for v, f in r:
        for l in f: print("FALHA", l)
    n = sum(len(f) for v, f in r); print(f"{len(ids)} lutadores, {sum(v for v, f in r)} folhas conferidas, FALHAS {n}"); sys.exit(n > 0)

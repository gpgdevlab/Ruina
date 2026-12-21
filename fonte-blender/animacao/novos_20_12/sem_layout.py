"""Folha do Thor sem martelo com o MESMO encaixe da normal: o jogo só troca a página enquanto o martelo voa."""
import json, os, glob, sys; sys.path.insert(0, r"C:\home\claude\pylib")
from PIL import Image
import numpy as np
J = json.load(open("atlas/thor/thor.json")); P = {}; fora = 0
for an, a in J["animacoes"].items():
    m = json.load(open("atlas/thor_sem/meta/%s.json" % an))["quadros"]; assert len(m) == len(a["quadros"]), an
    for q, s in zip(a["quadros"], m):
        p = q["pagina"]; tam = Image.open("atlas/thor/thor_%d.png" % p).size
        if p not in P: P[p] = Image.new("RGBA", tam)
        im = np.array(Image.open("atlas/thor_sem/frames/" + s["arquivo"]).convert("RGBA")); im[..., 3] = np.where(im[..., 3] >= 128, 255, 0)
        x, y, w, h = q["rect"]; c = Image.new("RGBA", (w, h)); dx, dy = q["origem"][0] - int(s["origem"][0]), q["origem"][1] - int(s["origem"][1]); i = Image.fromarray(im); c.paste(i, (dx, dy)); fora += int((im[..., 3] > 0).sum() - (np.array(c)[..., 3] > 0).sum()); P[p].paste(c, (x, y))
for p, im in P.items(): im.save("atlas/thor_sem/thor_%d.png" % p, optimize=True)
print("SEM MARTELO", len(P), "paginas; pixels cortados", fora)

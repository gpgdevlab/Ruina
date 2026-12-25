"""O Colosso de Ferro entra desligado: apaga a lanterna e a luz da antena nos primeiros quadros da apresentação, direto na folha.
uso: python colosso_apaga.py <pasta pixel>   (depois de atlas_novo.py e antes de ../../pipeline/luz.py, que lê a folha pronta)"""
import sys, json
import numpy as np
from PIL import Image
P = sys.argv[1]; J = json.load(open(P + "/colosso.json")); A = J["animacoes"]
ACESO = {(255, 168, 60): (58, 40, 44), (255, 236, 160): (92, 62, 50)}
APAGA = [0, 1, 2, 3, 4, 5, 7]            # o 6 acende um instante e falha; do 8 em diante fica aceso
usa = {}
for a, v in A.items():
    for i, q in enumerate(v["quadros"]): usa.setdefault((q["pagina"], *q["rect"]), set()).add((a, i))
pag = {}
for i in APAGA:
    q = A["intro"]["quadros"][i]; k = (q["pagina"], *q["rect"]); fora = [u for u in usa[k] if u[0] != "intro" or u[1] not in APAGA]
    assert not fora, ("quadro dividido com", fora)
    im = pag.setdefault(q["pagina"], np.array(Image.open(f"{P}/colosso_{q['pagina']}.png").convert("RGBA"))); x, y, w, h = q["rect"]; r = im[y:y + h, x:x + w]; n = 0
    for c, d in ACESO.items(): m = (r[..., :3] == c).all(-1) & (r[..., 3] > 0); r[m, :3] = d; n += int(m.sum())
    print("intro", i, n, "pixels apagados")
for p, im in pag.items(): Image.fromarray(im).save(f"{P}/colosso_{p}.png")

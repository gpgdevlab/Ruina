"""testes 2D a partir do JSON+atlas instalados: pulos de pose (px) e pedaços soltos (como pedacos.py).
uso: python3 testes.py <pasta pixel com solennar.json> <rótulo>"""
import json, sys, math, importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("ped", "/root/auditoria/pedacos.py")
src = open("/root/auditoria/pedacos.py").read().split("ids=")[0]
ns = {}; exec(src, ns); label = ns["label"]
base, rot = sys.argv[1], sys.argv[2]
d = json.load(open(f"{base}/solennar.json")); ppm = d["px_por_metro"]; A = d["animacoes"]
K = ("hand_l", "hand_r", "foot_l", "foot_r", "pelvis")
RAPIDOS = {"jab", "crouch_punch", "cross", "kick_front", "kick_round", "crouch_kick", "jump_kick", "jump_punch", "special"}
def dist(a, b): return max(math.hypot(a[k][0] - b[k][0], a[k][1] - b[k][1]) * ppm for k in K)
idle0 = A["idle"]["quadros"][0]["ossos"]; cr0 = A["crouch"]["quadros"][0]["ossos"]
GUARDA = ["walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block", "crouch_down", "victory"]
FIM_GUARDA = ["walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "intro", "special", "getup*"]
print(f"== {rot}")
tot_ruim = 0
for a, v in A.items():
    q = [x["ossos"] for x in v["quadros"]]
    js = [dist(x, y) for x, y in zip(q, q[1:])]
    big = [(i, round(j)) for i, j in enumerate(js) if j > 10]
    ini = dist(q[0], cr0 if a in ("crouch_block", "crouch_punch", "crouch_kick") else idle0) if a not in ("knockdown", "getup", "intro", "jump_kick", "jump_punch", "jump") else None
    fim = dist(q[-1], cr0 if a in ("crouch_down", "crouch_block", "crouch_punch", "crouch_kick") else idle0) if a in GUARDA + ["intro", "special", "crouch_punch", "crouch_kick", "jump"] and a not in ("block", "victory", "crouch_block") else None
    print(f"{a:13s} n={len(q):2d} maior salto={max(js) if js else 0:5.1f}px saltos>10: {big if big else '-'}"
          + (f"  idle->1o={ini:4.1f}" if ini is not None else "") + (f"  ultimo->guarda={fim:4.1f}" if fim is not None else ""))
# pedaços soltos
pags = {}; ped = 0; piores = []
for a, v in A.items():
    for k, r in enumerate(v["quadros"]):
        p = r["pagina"]
        if p not in pags: pags[p] = np.asarray(Image.open(f"{base}/solennar_{p}.png").convert("RGBA"))
        x, y, w, h = r["rect"]; m = pags[p][y:y + h, x:x + w, 3] > 0
        lab, n = label(m)
        if n <= 1: continue
        s = np.sort(np.bincount(lab.ravel())[1:])[::-1]
        sol = [int(z) for z in s[1:] if z >= 8]
        if sol: ped += 1; piores.append((sum(sol), a, k, sol[:3]))
piores.sort(reverse=True)
print("pedaços soltos (>=8px): quadros =", ped, "| piores:", [(a, k, s) for _, a, k, s in piores[:6]])

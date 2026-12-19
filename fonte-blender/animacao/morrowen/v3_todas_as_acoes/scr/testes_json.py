"""testes no JSON instalado: pulos de pose (px) e pedaços soltos.  python3 testes_json.py <pasta_pixel_com_morrowen.json> [rotulo]"""
import json, sys, math
import numpy as np
from PIL import Image
sys.argv += [""] if len(sys.argv) < 3 else []
base, rot = sys.argv[1], sys.argv[2]
d = json.load(open(f"{base}/morrowen.json")); A = d["animacoes"]; PX = d["px_por_metro"]
B = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
RAP = {"jab": ["hand_l", "hand_r"], "cross": ["hand_r", "hand_l"], "kick_front": ["foot_r", "foot_l"],
       "kick_round": ["foot_r", "foot_l"], "crouch_punch": ["hand_l", "hand_r"], "crouch_kick": ["foot_r", "foot_l"],
       "jump_punch": ["hand_l", "hand_r"], "jump_kick": ["foot_r", "foot_l"]}
def pico(qs, ossos):
    best = None
    for o in ossos:
        xs = [q["ossos"][o][0] for q in qs]; i = int(np.argmax(xs)); av = xs[i] - xs[0]
        if best is None or av > best[2] + 0.08: best = (o, i, av)
    return best
def dist(a, b, o): return math.hypot(a["ossos"][o][0] - b["ossos"][o][0], a["ossos"][o][1] - b["ossos"][o][1]) * PX
idle0 = A["idle"]["quadros"][0]
print(f"== pulos de pose ({rot}) — maior salto em px entre desenhos seguidos (limite 10; fora da conta: os desenhos da esticada do golpe até o pico)")
tot_ruim = []
for an, v in A.items():
    qs = v["quadros"]; exc = set()
    if an in RAP:
        o, i, _ = pico(qs, RAP[an]); exc = {i - 2, i - 1, i}   # a esticada do golpe (do recolhido ao pico, 2 a 3 desenhos)
    worst = (0, "", 0)
    for k in range(1, len(qs)):
        for o in B:
            dd = dist(qs[k - 1], qs[k], o)
            if dd > worst[0] and k not in exc: worst = (dd, o, k)
    if v.get("loop"):
        for o in B:
            dd = dist(qs[-1], qs[0], o)
            if dd > worst[0]: worst = (dd, o, 0)
    tr = ""
    if an not in ("knockdown", "getup", "jump", "jump_kick", "jump_punch", "crouch", "crouch_block", "crouch_punch", "crouch_kick", "idle", "intro", "crouch_down"):
        ta = max(dist(idle0, qs[0], o) for o in B); tb = max(dist(idle0, qs[-1], o) for o in B) if not v.get("loop") and an not in ("victory",) else 0
        tr = f" | troca idle->q0 {ta:.0f}px, fim->idle {tb:.0f}px"
        worst2 = max(ta, tb)
        if worst2 > 10: tot_ruim.append((an, "troca", round(worst2)))
    if worst[0] > 10: tot_ruim.append((an, worst[1], worst[2], round(worst[0])))
    print(f"{an:13s} {worst[0]:5.1f}px ({worst[1]} q{worst[2]}){tr}")
gu = A["getup"]["quadros"][0]; kd = A["knockdown"]["quadros"][-1]
print("knockdown fim -> getup q0: %.1f px" % max(dist(kd, gu, o) for o in B))
cr = A["crouch"]["quadros"][0]
for an in ("crouch_punch", "crouch_kick", "crouch_block"):
    q = A[an]["quadros"]; print(f"crouch -> {an} q0: {max(dist(cr, q[0], o) for o in B):.1f}px")
print("acima de 10 px:", tot_ruim)
# pedaços soltos
def label(m):
    from collections import deque
    h, w = m.shape; lab = np.zeros((h, w), int); n = 0
    for y in range(h):
        for x in range(w):
            if m[y, x] and not lab[y, x]:
                n += 1; st = [(y, x)]; lab[y, x] = n
                while st:
                    cy, cx = st.pop()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not lab[ny, nx]: lab[ny, nx] = n; st.append((ny, nx))
    return lab, n
pags = {}; sol = []
for an, v in A.items():
    for k, r in enumerate(v["quadros"]):
        p = r["pagina"]
        if p not in pags: pags[p] = np.asarray(Image.open(f"{base}/morrowen_{p}.png").convert("RGBA"))
        x, y, w, h = r["rect"]; lab, n = label(pags[p][y:y + h, x:x + w, 3] > 0)
        if n > 1:
            s = np.sort(np.bincount(lab.ravel())[1:])[::-1]
            ss = [int(z) for z in s[1:] if z >= 8]
            if ss: sol.append((an, k, ss[:3]))
print(f"== pedaços soltos (>=8 px) ({rot}): {len(sol)} quadros", sol[:8])

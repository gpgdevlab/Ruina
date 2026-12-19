"""Pulos de pose (px a 63 px/m) entre quadros seguidos e na troca idle<->ação, a partir do json.
uso: python3 medir.py <json> [ref_json]"""
import json, sys, math
j = json.load(open(sys.argv[1])); A = j["animacoes"]; ppm = j["px_por_metro"]
OS = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis", "head"]
GOLPE = {"jab": ["hand_l", "hand_r"], "cross": ["hand_r", "hand_l"], "kick_front": ["foot_r", "foot_l"],
         "kick_round": ["foot_r", "foot_l"], "crouch_punch": ["hand_l", "hand_r"], "crouch_kick": ["foot_r", "foot_l"],
         "jump_punch": ["hand_l", "hand_r"], "jump_kick": ["foot_r", "foot_l"], "special": ["hand_l"]}
def pico(qs, cands):
    best = None
    for o in cands:
        xs = [q["ossos"][o][0] for q in qs]; ip = max(range(len(xs)), key=lambda i: xs[i]); av = xs[ip] - xs[0]
        if best and av <= best[2] + 0.08: continue
        best = (o, ip, av, xs[ip])
    return best
def d(a, b, o): return math.dist(a["ossos"][o], b["ossos"][o]) * ppm
idle0 = A["idle"]["quadros"][0]
tot = 0
for an, v in A.items():
    qs = v["quadros"]; ex = set()
    pk = pico(qs, GOLPE[an]) if an in GOLPE else None
    if pk: ex = {pk[1], pk[1] - 1 if pk[1] > 0 else pk[1]}   # o quadro que chega ao ativo
    piores = []
    for i in range(1, len(qs)):
        m = max((d(qs[i - 1], qs[i], o), o) for o in OS)
        if m[0] > 10 and i not in ex and (i - 1) not in ex - {pk[1] if pk else -9}:
            piores.append("q%d-%d %s %.0f" % (i - 1, i, m[1], m[0]))
    tr = ""
    if not an.startswith(("jump", "crouch", "knock", "getup", "intro")) or an in ("crouch_down",):
        a0 = max((d(idle0, qs[0], o), o) for o in OS); a1 = max((d(idle0, qs[-1], o), o) for o in OS)
        tr = " idle->q0 %.0f(%s) fim->idle %.0f(%s)" % (a0[0], a0[1], a1[0], a1[1])
    mx = max([max(d(qs[i - 1], qs[i], o) for o in OS) for i in range(1, len(qs))] + [0])
    tot += len(piores)
    print("%-13s n=%2d maxsalto=%3.0f %s%s%s" % (an, len(qs), mx, ("ativo q%d %s x=%.2f" % (pk[1], pk[0], pk[3])) if pk else "",
          tr, ("  >10px: " + ", ".join(piores)) if piores else ""))
print("TOTAL saltos >10px fora do ativo:", tot)

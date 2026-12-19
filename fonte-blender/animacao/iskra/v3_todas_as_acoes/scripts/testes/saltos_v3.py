"""maior salto (px) de mãos/pés/pelve entre quadros seguidos, e entrada/saída vs idle (q0), a partir do json do jogo."""
import json, sys, math
B = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
def run(d):
    j = json.load(open(f"{d}/iskra.json")); ppm = j["px_por_metro"]; A = j["animacoes"]
    ref = {"crouch": A["crouch"]["quadros"][0], "jump": A["jump"]["quadros"][0], "idle": A["idle"]["quadros"][0]}
    def dist(a, b): return max(math.hypot(a["ossos"][k][0] - b["ossos"][k][0], a["ossos"][k][1] - b["ossos"][k][1]) * ppm for k in B)
    res = {}
    for an, v in A.items():
        q = v["quadros"]; m = max((dist(q[i], q[i + 1]) for i in range(len(q) - 1)), default=0)
        r = ref["crouch"] if an.startswith("crouch") and an != "crouch_down" else ref["jump"] if an.startswith("jump") and an != "jump" else ref["idle"]
        res[an] = (m, sum(dist(q[i], q[i + 1]) > 10 for i in range(len(q) - 1)), dist(r, q[0]), dist(ref["idle"], q[-1]), len(q))
    return res
o, n = run(sys.argv[1]), run(sys.argv[2])
print("%-13s %24s | %24s" % ("acao", "ANTES maxpx(>10) ent sai nq", "NOVO maxpx(>10) ent sai nq"))
for an in n:
    a = o.get(an); b = n[an]
    fa = "%5.1f(%2d) %5.1f %5.1f %2d" % a if a else "-"
    print("%-13s %24s | %5.1f(%2d) %5.1f %5.1f %2d" % ((an, fa) + b))

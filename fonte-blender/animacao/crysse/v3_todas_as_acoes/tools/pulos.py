"""pulos de pose no sprite (px de jogo, 63 px/m) a partir de <dir>/crysse.json: maior salto entre desenhos seguidos
de mão, pé e bacia, e troca idle<->ação (1o/último desenho contra o idle 0). uso: pulos.py <dir_com_json> [id]"""
import json, sys, math
d = sys.argv[1]; cid = sys.argv[2] if len(sys.argv) > 2 else "crysse"
J = json.load(open(f"{d}/{cid}.json")); A = J["animacoes"]; PPM = J["px_por_metro"]
PTS = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
ATIVO = {"jab": 2, "cross": 4, "kick_front": 4, "kick_round": 5, "crouch_punch": 2, "crouch_kick": 3, "jump_kick": 3, "jump_punch": 3}
def P(q, b): o = q["ossos"][b]; return o[0] * PPM, o[1] * PPM
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
FROM = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block", "jump",
        "special", "victory", "crouch_down"}
TO = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "special", "intro", "getup"}
FROMC = {"crouch_block", "crouch_punch", "crouch_kick"}; TOC = {"crouch_down", "crouch_punch", "crouch_kick"}
i0 = A["idle"]["quadros"][0]; c0 = A["crouch"]["quadros"][0]
tot_fora = 0
for an, v in A.items():
    q = v["quadros"]; worst = (0, None, None)
    for i in range(1, len(q)):
        for b in PTS:
            dd = dist(P(q[i], b), P(q[i - 1], b))
            at = an in ATIVO and i in (ATIVO[an] - 1, ATIVO[an])
            if dd > worst[0] and not at: worst = (dd, b, i)
    tr = []
    for tag, S, ref, k in (("ini", FROM, i0, 0), ("fim", TO, i0, -1), ("ini", FROMC, c0, 0), ("fim", TOC, c0, -1)):
        if an in S: tr.append("%s %.0f" % (tag, max(dist(P(q[k], b), P(ref, b)) for b in PTS)))
    fl = " <-- >10" if worst[0] > 10 else ""
    if worst[0] > 10: tot_fora += 1
    print("%-12s maior salto fora do ativo %4.1f px (%s q%s)  troca: %s%s" % (an, worst[0], worst[1], worst[2], ", ".join(tr) or "-", fl))
print("ações com salto > 10 px fora do ativo:", tot_fora)

"""pulos de pose (px a 63 px/m) entre quadros seguidos e na troca idle<->ação. uso: python3 g_test_pulos.py <grael.json>"""
import json, sys
d = json.load(open(sys.argv[1])); A = d["animacoes"]; ppm = d["px_por_metro"]
P = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
RAP = {"jab": "hand", "cross": "hand", "crouch_punch": "hand", "jump_punch": "hand",
       "kick_front": "foot", "kick_round": "foot", "crouch_kick": "foot", "jump_kick": "foot"}
DE_GUARDA = ["walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block",
             "knockdown", "victory", "special", "crouch_down"]
PARA_GUARDA = ["walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "special",
               "intro", "getup"]
def o(q, b): return q["ossos"][b]
def dist(q1, q2, b): return ((o(q1, b)[0] - o(q2, b)[0]) ** 2 + (o(q1, b)[1] - o(q2, b)[1]) ** 2) ** 0.5 * ppm
def pico(qs, kind):
    best = (-9, 0, "")
    for s in "lr":
        b = kind + "_" + s
        for i, q in enumerate(qs):
            if o(q, b)[0] > best[0]: best = (o(q, b)[0], i, b)
    return best[1], best[2]
tot = 0; linhas = []; GOL = []
for an, v in A.items():
    qs = v["quadros"]; ruins = []
    ex_in = set(); ex_out = set(); bex = ""
    if an in RAP:   # o membro que golpeia: a entrada no golpe (2 desenhos até o 1o ativo) e a 1a saída depois do último ativo
        k, bex = pico(qs, RAP[an])
        xs = [o(q, bex)[0] for q in qs]; mn = min(xs); corte = mn + (max(xs) - mn) * 0.9
        A_ = [i for i, x in enumerate(xs) if x >= corte]; a0, a1 = min(A_), max(A_)
        ex_in = {a0 - 1, a0}; ex_out = {a1}
        if an in ("kick_front", "kick_round", "crouch_kick", "jump_kick"): ex_in |= {a0 - 2}; ex_out |= {a1 + 1}
    pares = [(i, i + 1) for i in range(len(qs) - 1)]
    if v.get("loop"): pares.append((len(qs) - 1, 0))
    for i, j in pares:
        for b in P:
            if b == bex and (j in ex_in or i in ex_out):
                GOL.append(dist(qs[i], qs[j], b)); continue
            if an == "getup": continue   # a origem do getup é a do knockdown (desloca de propósito)
            dd = dist(qs[i], qs[j], b)
            if dd > 10: ruins.append("%d>%d %s %.0f" % (i, j, b, dd))
    idle0 = A["idle"]["quadros"][0]
    if an in DE_GUARDA:
        for b in P:
            dd = dist(idle0, qs[0], b)
            if dd > 10: ruins.append("idle>%s %.0f" % (b, dd))
    if an in PARA_GUARDA and an != "getup":
        for b in P:
            dd = dist(qs[-1], idle0, b)
            if dd > 10: ruins.append("fim>idle %s %.0f" % (b, dd))
    tot += len(ruins)
    linhas.append("%-13s %s" % (an, ", ".join(ruins[:6]) + (" (+%d)" % (len(ruins) - 6) if len(ruins) > 6 else "") if ruins else "ok"))
print("\n".join(linhas)); print("PULOS_TOTAL", tot, "| membro que golpeia na entrada/saída do golpe (isento): máx %.0f px" % max(GOL or [0]))

"""pulos de pose (px a 63 px/m) entre quadros seguidos e na troca idle<->ação, a partir do json (ossos).
Para os golpes separa o membro que golpeia (o quadro que entra no ativo é exceção pelo brief).
uso: python saltos.py <json> [limite]"""
import json, sys, math
d = json.load(open(sys.argv[1])); A = d["animacoes"]; ppm = d["px_por_metro"]
LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 10
B = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
STRIKE = {"jab": None, "cross": None, "crouch_punch": None, "jump_punch": None,
          "kick_front": None, "kick_round": None, "crouch_kick": None, "jump_kick": None}
def dist(a, b, k): return math.hypot(a[k][0] - b[k][0], a[k][1] - b[k][1]) * ppm
idle0 = A["idle"]["quadros"][0]["ossos"]
crouch0 = A["crouch"]["quadros"][0]["ossos"] if "crouch" in A else None
GUARD_IN = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block", "crouch_down",
            "jump", "special", "knockdown"}
GUARD_OUT = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "jump", "special"}
CR = {"crouch_block", "crouch_punch", "crouch_kick"}
tot = 0
for an, v in A.items():
    q = [x["ossos"] for x in v["quadros"]]
    lim_k = None; act_i = None
    if an in STRIKE:   # membro que golpeia = o que mais avança; quadro ativo = o de maior alcance
        lim_k = max(["hand_l", "hand_r", "foot_l", "foot_r"], key=lambda k: max(o[k][0] for o in q))
        mx = max(o[lim_k][0] for o in q); x0 = q[0][lim_k][0]
        act_i = next(i for i in range(len(q)) if q[i][lim_k][0] - x0 >= 0.95 * (mx - x0))
    worst = (0, None, None); wstrike = (0, None)
    for i in range(1, len(q)):
        for k in B:
            dd = dist(q[i - 1], q[i], k)
            if k == lim_k:
                if i != act_i and dd > wstrike[0]: wstrike = (dd, i)
                continue
            if dd > worst[0]: worst = (dd, i, k)
    if v.get("loop"):
        for k in B:
            dd = dist(q[-1], q[0], k)
            if dd > worst[0]: worst = (dd, "loop", k)
    tin = tout = 0
    ref = crouch0 if an in CR else idle0
    if ref is not None and (an in GUARD_IN or an in CR): tin = max(dist(ref, q[0], k) for k in B)
    if ref is not None and (an in GUARD_OUT or an in CR): tout = max(dist(ref, q[-1], k) for k in B)
    pel = max([dist(q[i - 1], q[i], "pelvis") for i in range(1, len(q))] or [0])
    flag = "  <<" if worst[0] > LIM or tin > LIM or tout > LIM else ""
    if flag: tot += 1
    s = f"  membro do golpe ({lim_k}) fora do ativo {wstrike[0]:4.1f}px (q{wstrike[1]})" if lim_k else ""
    print(f"{an:13s} bacia {pel:4.1f}  outros {worst[0]:5.1f}px (q{worst[1]} {worst[2]})  entra {tin:4.1f}  sai {tout:4.1f}{s}{flag}")
print("acima de", LIM, "px (bacia/outros membros/troca de ação):", tot)

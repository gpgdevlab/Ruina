"""pulos.py <dir_json> [id]: maior salto (px) de mão/pé/bacia entre quadros seguidos e na troca idle<->ação.
Exceção: o membro que golpeia na entrada do quadro ativo dos golpes rápidos (marcado com *)."""
import json, sys, math
d = sys.argv[1]; cid = sys.argv[2] if len(sys.argv) > 2 else "calyx"
j = json.load(open(f"{d}/{cid}.json")); A = j["animacoes"]; ppm = j["px_por_metro"]
B = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
GOLPE = {"jab": "hand_r", "cross": "hand_l", "kick_front": "foot_l", "kick_round": "foot_l", "crouch_punch": "hand_r",
         "crouch_kick": "foot_l", "jump_kick": "foot_l", "jump_punch": "hand_r", "special": "hand_r"}
GUARDA_INI = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block",
              "crouch_down", "jump", "special", "knockdown"}
GUARDA_FIM = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "getup",
              "intro", "special", "jump"}
def pos(q, b):
    o = q["ossos"][b]; return (o[0] * ppm, o[1] * ppm)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
idle0 = A["idle"]["quadros"][0]
ruins = []; linhas = []
for an, v in A.items():
    qs = v["quadros"]; pior = (0, "", 0)
    seq = list(zip(qs, qs[1:]))
    if v.get("loop"): seq.append((qs[-1], qs[0]))
    for k, (a, b) in enumerate(seq):
        for bn in B:
            dd = dist(pos(a, bn), pos(b, bn))
            ex = bn == GOLPE.get(an)
            if dd > pior[0] and not ex: pior = (dd, bn, k)
            if dd > 10 and not ex: ruins.append(f"{an} q{k}->q{k+1} {bn} {dd:.1f}px")
    tro = []
    if an in GUARDA_INI: tro.append(("idle->" + an, idle0, qs[0]))
    if an in GUARDA_FIM: tro.append((an + "->idle", qs[-1], idle0))
    pt = 0
    for nm, a, b in tro:
        for bn in B:
            dd = dist(pos(a, bn), pos(b, bn)); pt = max(pt, dd)
            if dd > 10: ruins.append(f"{nm} {bn} {dd:.1f}px")
    linhas.append(f"{an:13s} maior salto entre quadros {pior[0]:5.1f}px ({pior[1]} q{pior[2]})   troca com idle {pt:5.1f}px")
print("\n".join(linhas)); print("ACIMA DE 10 px:", len(ruins)); print("\n".join(ruins))

"""teste 2: pulos de pose (px) entre quadros seguidos e na troca idle<->ação. uso: t_pulos.py <pasta json> [ppm]"""
import json, sys, math
d = sys.argv[1]; ppm = 63.0
A = json.load(open(f"{d}/thallow.json"))["animacoes"]
OS = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
# golpes rápidos: o quadro que entra no ativo pode saltar (exceção do brief)
ATIVO = {"jab", "cross", "kick_front", "kick_round", "crouch_punch", "crouch_kick", "jump_punch", "jump_kick", "special"}
def p(q, o): return q["ossos"].get(o, [0, 0])
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1]) * ppm
idle0 = A["idle"]["quadros"][0]; cr0 = A.get("crouch", A["idle"])["quadros"][0]
BASE = {a: (cr0 if a.startswith("crouch") and a not in ("crouch_down",) else idle0) for a in A}
tot_bad = 0
for an, v in A.items():
    qs = v["quadros"]; worst = (0, "", 0); bad = []
    for i in range(1, len(qs) + (1 if v["loop"] else 0)):
        a, b = qs[i - 1], qs[i % len(qs)]
        for o in OS:
            dd = dist(p(a, o), p(b, o))
            if dd > worst[0]: worst = (dd, o, i)
            if dd > 10: bad.append((i, o, round(dd, 1)))
    # trocas com a guarda
    tr = []
    if an not in ("idle", "knockdown", "getup", "jump", "jump_kick", "jump_punch", "intro", "victory", "walk_fwd", "walk_back", "crouch"):
        for o in OS:
            tr.append(dist(p(qs[0], o), p(BASE[an], o)))
            if not an.startswith("hit") or True: tr.append(dist(p(qs[-1], o), p(BASE[an] if an != "crouch_down" else cr0, o)))
    trm = max(tr) if tr else 0
    exc = an in ATIVO
    nbad = [x for x in bad]
    print("PULOS %-13s maior %.1f px (%s q%d)  troca c/ guarda %.1f px  >10px: %s%s" % (an, worst[0], worst[1], worst[2], trm, nbad[:12], " (golpe: ativo pode)" if exc and nbad else ""))

"""teste 2: saltos de pose em px (63 px/m) entre quadros seguidos e na troca idle<->ação (1º e último quadro).
mãos, pés e bacia. uso: python3 saltos.py <json> [limite_px]"""
import json, sys, math
d = json.load(open(sys.argv[1]))["animacoes"]; ppm = 63.0; lim = float(sys.argv[2]) if len(sys.argv) > 2 else 10
B = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
RAP = {"jab", "cross", "kick_front", "kick_round", "crouch_punch", "crouch_kick", "jump_kick", "jump_punch", "special"}
LIVRE = {"knockdown", "getup", "jump", "jump_kick", "jump_punch", "intro", "victory"}   # não partem/voltam da guarda
CROUCH = {"crouch_block", "crouch_punch", "crouch_kick"}
def dist(a, b, o): return math.hypot(a[o][0] - b[o][0], a[o][1] - b[o][1]) * ppm
idle0 = d["idle"]["quadros"][0]["ossos"]; cr0 = d["crouch"]["quadros"][0]["ossos"]
ruins = []; total = 0
for n, a in d.items():
    q = [x["ossos"] for x in a["quadros"]]
    seq = list(zip(q, q[1:]))
    if a.get("loop"): seq.append((q[-1], q[0]))
    for i, (p, r) in enumerate(seq):
        for o in B:
            v = dist(p, r, o); total += 1
            if v > lim: ruins.append((round(v, 1), n, "q%d->q%d" % (i, (i + 1) % len(q)), o))
    ref = cr0 if n in CROUCH else idle0
    if n not in LIVRE and n not in ("idle", "crouch"):
        ends = [("ini", q[0])] + ([] if n in ("crouch_down",) else [("fim", q[-1])])
        for tag, e in ends:
            for o in B:
                v = dist(ref, e, o)
                if v > 2.5: ruins.append((round(v, 1), n, "guarda<->" + tag, o))
ruins.sort(reverse=True)
rap = [r for r in ruins if r[1] in RAP and "->" in r[2] and "guarda" not in r[2]]
outros = [r for r in ruins if r not in rap]
print("SALTOS > %.0f px (golpes, quadro rápido de ataque permitido): %d" % (lim, len(rap)), rap[:12])
print("SALTOS fora de golpe / troca com a guarda: %d" % len(outros), outros[:20])

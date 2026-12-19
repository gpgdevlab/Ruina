"""pulos de pose no JSON do jogo (px de tela, 63 px/m): mão/pé/bacia entre quadros seguidos e na troca idle<->ação.
uso: python3 o_pulos_json.py <pasta com ogrum.json>"""
import json, sys, math
d = json.load(open(sys.argv[1] + "/ogrum.json")); A = d["animacoes"]; ppm = d["px_por_metro"]
K = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
def P(q, k):
    o = q["ossos"][k]; return (o[0] * ppm, o[1] * ppm)
REF = {"crouch_block": "crouch", "crouch_punch": "crouch", "crouch_kick": "crouch", "crouch": "crouch"}
SKIP_TROCA = {"knockdown", "getup", "victory", "intro", "jump", "jump_kick", "jump_punch", "crouch_down"}
idle0 = A["idle"]["quadros"][0]
tot = 0
for an, v in A.items():
    qs = v["quadros"]; big = []
    for i in range(1, len(qs)):
        for k in K:
            a, b = P(qs[i - 1], k), P(qs[i], k); dd = math.dist(a, b)
            if dd > 10: big.append(f"{i-1}>{i}{k[0]}{k[-1]}:{dd:.0f}")
    r = A[REF.get(an, "idle")]["quadros"][0]
    tr = "-" if an in SKIP_TROCA else "%.0f/%.0f" % (max(math.dist(P(r, k), P(qs[0], k)) for k in K), max(math.dist(P(r, k), P(qs[-1], k)) for k in K))
    print(f"{an:13s} q={len(qs):2d} troca(ini/fim) {tr:7s} >10px: {len(big):2d}  {' '.join(big)}")
    tot += len(big)
print("TOTAL saltos >10px:", tot)

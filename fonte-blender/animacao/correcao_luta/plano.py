"""Lê os ossos do JSON e decide onde faltam quadros: {id: {acao: [posições no tempo antigo]}}. uso: plano.py assets saida.json"""
import json, sys, os, math
A, S = sys.argv[1:3]
IDS = "ysolde morrowen calyx grael vespera ogrum crysse quillon thallow odrane vessra iskra varko tisne roma limiar vaelor kessa nyra sael cassio".split()
AC = "jab cross kick_front kick_round hit_high hit_low knockdown getup crouch_punch crouch_kick jump jump_kick jump_punch".split(); LOC = ("knockdown", "getup", "jump", "jump_kick", "jump_punch")
B = ["hand_l", "hand_r", "foot_l", "foot_r", "head", "spine_03", "lowerarm_l", "lowerarm_r", "calf_l", "calf_r"]
def dif(a, b):
    P, Q = a["pelvis"], b["pelvis"]; s = math.dist(P, Q)
    for o in B: s += math.dist((a[o][0] - P[0], a[o][1] - P[1]), (b[o][0] - Q[0], b[o][1] - Q[1]))
    return s / 11
R = {}; tot = 0
for c in IDS:
    J = json.load(open(f"{A}/{c}/pixel/{c}.json"))["animacoes"]
    for a in AC:
        if a not in J: continue
        q = [x["ossos"] for x in J[a]["quadros"]]; n = len(q); d = [dif(q[i], q[i + 1]) for i in range(n - 1)]; med = max(sorted(d)[len(d) // 2], .01)
        pos = [0.0]; extra = 0
        for i in range(n - 1):
            k = 0
            if d[i] > .175 and d[i] / med > 2.2: k = math.ceil(d[i] / .17) - 1
            if a not in LOC:
                dx = abs(q[i + 1]["pelvis"][0] - q[i]["pelvis"][0])
                if dx > .098: k = max(k, math.ceil(dx / .095) - 1)
            k = min(k, 2); extra += k
            for j in range(1, k + 1): pos.append(i + j / (k + 1))
            pos.append(float(i + 1))
        if extra: R.setdefault(c, {})[a] = pos; tot += len(pos)
json.dump(R, open(S, "w"), indent=0)
for c in R: print(c, {a: "%d->%d" % (int(R[c][a][-1]) + 1, len(R[c][a])) for a in R[c]})
print("quadros a desenhar", tot, "acoes", sum(len(v) for v in R.values()))

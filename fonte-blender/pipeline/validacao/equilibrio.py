"""(18/12) Mecânica do corpo na tela: centro de massa (pesos de Dempster por segmento) de cada quadro x base de apoio
(pés no chão: do calcanhar -6 cm à ponta +18 cm). Também mede o joelho de apoio nos chutes (180 = travado).
uso: python equilibrio.py <dir_com_json> <id> [anim,...]"""
import json, sys, math
base, cid = sys.argv[1], sys.argv[2]
an_ = sys.argv[3].split(",") if len(sys.argv) > 3 else ["idle", "jab", "cross", "kick_front", "kick_round", "crouch_punch", "crouch_kick"]
j = json.load(open(f"{base}/{cid}.json"))
SEG = [("head", "neck_01", 0.081), ("spine_03", "pelvis", 0.497)]
for s in "lr":
    SEG += [("upperarm_" + s, "lowerarm_" + s, 0.028), ("lowerarm_" + s, "hand_" + s, 0.022),
            ("thigh_" + s, "calf_" + s, 0.100), ("calf_" + s, "foot_" + s, 0.061)]
def com(o):
    m = sum(w for *_, w in SEG)
    return sum((o[a][0] + o[b][0]) / 2 * w for a, b, w in SEG) / m
def knee(o, s):
    h, k, f = o["thigh_" + s], o["calf_" + s], o["foot_" + s]
    a = (h[0] - k[0], h[1] - k[1]); b = (f[0] - k[0], f[1] - k[1])
    return math.degrees(math.acos(max(-1, min(1, (a[0] * b[0] + a[1] * b[1]) / (math.hypot(*a) * math.hypot(*b) + 1e-9)))))
for an in an_:
    qs = j["animacoes"][an]["quadros"]; ruins = []; kmax = []
    for i, q in enumerate(qs):
        o = q["ossos"]; c = com(o)
        ch = [o["foot_" + s][0] for s in "lr" if o["foot_" + s][1] < 0.16]
        if not ch: continue
        lo, hi = min(ch) - 0.06, max(ch) + 0.18
        fora = max(lo - c, c - hi, 0)
        if fora > 0.01: ruins.append(f"q{i}:{fora*100:.0f}cm{'<' if c < lo else '>'}")
        if len(ch) == 1:
            s = "l" if o["foot_l"][1] < 0.16 else "r"; kmax.append(round(knee(o, s)))
    print(f"{an:13s} fora da base: {' '.join(ruins) if ruins else 'nunca'}" + (f"   joelho de apoio {min(kmax)}-{max(kmax)}°" if kmax else ""))

"""Testes no JSON (ossos projetados na tela, 63 px/m): saltos de pose entre quadros seguidos e na troca com a guarda,
e comprimento na tela do antebraço/canela (esticão de smear). uso: python3 v3_testes_json.py <vessra.json> [rótulo]"""
import json, sys, math
j = json.load(open(sys.argv[1])); A = j["animacoes"]; PPM = j.get("px_por_metro", 63)
lab = sys.argv[2] if len(sys.argv) > 2 else ""
PTS = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
# membro que golpeia e quadro em que fica esticado (só o salto PARA esse quadro e o anterior é perdoado)
GOLPE = {"jab": "hand_r", "cross": "hand_l", "kick_front": "foot_l", "kick_round": "foot_r", "crouch_punch": "hand_r",
         "crouch_kick": "foot_r", "jump_kick": "foot_r", "jump_punch": "hand_r", "special": "hand_r"}
FROM_G = ["jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block", "special", "crouch_down", "walk_fwd", "walk_back"]
TO_G = ["jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "special", "getup", "intro", "walk_fwd", "walk_back"]
FROM_C = ["crouch_punch", "crouch_kick", "crouch_block"]
TO_C = ["crouch_punch", "crouch_kick", "crouch_down"]


def d(a, b, k): return math.hypot(a[k][0] - b[k][0], a[k][1] - b[k][1]) * PPM


def ext_frames(an, bone):
    """quadros em que o membro está mais esticado (>= 92% do máximo da distância ao ombro/quadril)."""
    base = {"hand_l": "upperarm_l", "hand_r": "upperarm_r", "foot_l": "thigh_l", "foot_r": "thigh_r"}[bone]
    qs = A[an]["quadros"]
    L = [math.hypot(q["ossos"][bone][0] - q["ossos"][base][0], q["ossos"][bone][1] - q["ossos"][base][1]) for q in qs]
    m = max(L)
    return [i for i, x in enumerate(L) if x >= 0.92 * m]


out = []; fails = 0; perd = 0
for an, v in A.items():
    qs = v["quadros"]
    ok_steps = set()
    if an in GOLPE:
        ef = ext_frames(an, GOLPE[an]); i0 = ef[0]
        ok_steps = {(i0 - 1, i0), (i0 - 2, i0 - 1)} if an != "special" else {(1, 2), (2, 3), (3, 4), (4, 5), (5, 6)}
    worst = (0, "", -1)
    pairs = list(zip(range(len(qs) - 1), range(1, len(qs))))
    if v.get("loop"): pairs.append((len(qs) - 1, 0))
    for a, b in pairs:
        for k in PTS:
            x = d(qs[a]["ossos"], qs[b]["ossos"], k)
            if x > 10:
                # perdão: só o membro que golpeia (ida e volta do golpe rápido) e a mão da adaga nas 3 batidas
                if (k == GOLPE.get(an) and an != "special") or (an == "special" and k == "hand_r" and (a, b) in ok_steps):
                    perd += 1; continue
                fails += 1; out.append(f"  SALTO {an} q{a}->q{b} {k} {x:.1f}px")
            if x > worst[0]: worst = (x, k, a)
    out.append(f"{an:13s} maior salto {worst[0]:5.1f}px ({worst[1]} q{worst[2]})")
g0 = A["idle"]["quadros"][0]["ossos"]; c0 = A["crouch"]["quadros"][0]["ossos"]
for lst, ref, first, nm in ((FROM_G, g0, True, "guarda->"), (TO_G, g0, False, "->guarda"),
                             (FROM_C, c0, True, "agach->"), (TO_C, c0, False, "->agach")):
    for an in lst:
        q = A[an]["quadros"][0 if first else -1]["ossos"]
        m = max((d(q, ref, k), k) for k in PTS)
        flag = "  FALHA" if m[0] > 10 else ""
        if m[0] > 10: fails += 1
        out.append(f"troca {nm}{an:13s} {m[0]:5.1f}px ({m[1]}){flag}")
# esticão: comprimento 2D de antebraço/canela não pode pular mais de 20% entre quadros seguidos se o osso 3D for fixo
for an, v in A.items():
    qs = v["quadros"]; w = 0
    for s in "lr":
        for a_, b_ in (("lowerarm_", "hand_"), ("calf_", "foot_")):
            Ls = [math.hypot(q["ossos"][b_ + s][0] - q["ossos"][a_ + s][0], q["ossos"][b_ + s][1] - q["ossos"][a_ + s][1]) * PPM for q in qs]
            mx = max(Ls)
            for i in range(1, len(Ls)):
                if Ls[i] > Ls[i - 1] * 1.2 and Ls[i] > 0.9 * mx and Ls[i] - Ls[i - 1] > 3: w += 1
    if w: out.append(f"  aviso esticão 2D {an}: {w} (pode ser escorço; o 3D é medido no blend)")
print(f"== {lab}: saltos >10px fora do quadro ativo: {fails} (perdoados no quadro ativo: {perd})")
print("\n".join(out))

"""quanto a ponta visível (pixel mais à frente) passa do osso que o jogo mede, no quadro de maior alcance (m)."""
import json, sys
PREF = {"jab": ["hand_l"], "cross": ["hand_r"], "kick_front": ["foot_r"], "kick_round": ["foot_r"],
        "crouch_punch": ["hand_l", "hand_r"], "crouch_kick": ["foot_r"], "jump_punch": ["hand_l", "hand_r"], "jump_kick": ["foot_r"]}
for d in sys.argv[1:]:
    j = json.load(open(f"{d}/iskra.json")); ppm = j["px_por_metro"]; out = []
    for a, bs in PREF.items():
        best = None
        for q in j["animacoes"][a]["quadros"]:
            bx = max(q["ossos"][b][0] for b in bs if b in q["ossos"]); fr = (q["rect"][2] - q["origem"][0]) / ppm
            if best is None or bx > best[0]: best = (bx, fr)
        out.append(f"{a} osso {best[0]:.2f} ponta {best[1]:.2f} alem {best[1]-best[0]:+.2f}")
    print(d); print("  " + "\n  ".join(out))

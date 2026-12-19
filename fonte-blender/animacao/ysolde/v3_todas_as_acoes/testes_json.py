"""Testes no <id>.json: pulos de pose (mão, pé, bacia; px de jogo a 63 px/m) entre quadros seguidos e na troca
com a guarda/agachada, com a janela ativa dos golpes medida como o jogo mede (Sprites.medir_golpe).
uso: python3 testes_json.py <json> [limite_px]"""
import json, sys, math
jp = sys.argv[1]; LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
d = json.load(open(jp)); A = d["animacoes"]; PX = 63.0
PTS = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
GOLPES = {"jab": ["hand_l", "hand_r"], "cross": ["hand_r", "hand_l"], "kick_front": ["foot_r", "foot_l"],
          "kick_round": ["foot_r", "foot_l"], "crouch_punch": ["hand_l", "hand_r"], "crouch_kick": ["foot_r", "foot_l"],
          "jump_punch": ["hand_l", "hand_r"], "jump_kick": ["foot_r", "foot_l"], "special": ["hand_l", "hand_r"]}
def medir(qs, cand, lim=0.9):
    best = None
    for o in cand:
        xs = [q["ossos"][o][0] for q in qs]; ip = max(range(len(xs)), key=lambda i: xs[i])
        av = xs[ip] - xs[0]
        if best and av <= best["av"] + 0.08: continue
        mn = min(xs); corte = mn + (xs[ip] - mn) * lim; i0 = i1 = ip
        while i0 > 0 and xs[i0 - 1] >= corte: i0 -= 1
        while i1 < len(xs) - 1 and xs[i1 + 1] >= corte: i1 += 1
        best = dict(osso=o, i0=max(i0, ip - 1), i1=min(i1, ip + 1), pico=ip, alc=xs[ip], av=av)
    return best
def dist(a, b, k): return math.hypot(a[k][0] - b[k][0], a[k][1] - b[k][1]) * PX
ruins = []; linhas = []
idle0 = A["idle"]["quadros"][0]["ossos"]; cr0 = A["crouch"]["quadros"][0]["ossos"] if "crouch" in A else idle0
REF = {a: idle0 for a in A}
for a in ("crouch_down",): REF[a] = idle0
for a in ("crouch_block", "crouch_punch", "crouch_kick"): REF[a] = cr0
for an, v in A.items():
    qs = v["quadros"]; o = [q["ossos"] for q in qs]
    jan = None
    if an in GOLPES:
        m = medir(qs, GOLPES[an]); jan = (m["i0"] - 1, m["i1"] + 1)
        if an == "special":
            ev = v.get("evento", {}).get("lancar", m["pico"]); jan = (ev - 2, ev + 1)
        linhas.append(f"  {an:12s} ativo q{m['i0']}-q{m['i1']} (pico q{m['pico']}, {m['osso']}, alcance {m['alc']:.2f} m = {m['alc']*PX:.0f} px)")
    pior = (0, "")
    pares = list(zip(range(len(o) - 1), range(1, len(o))))
    if v.get("loop"): pares.append((len(o) - 1, 0))
    for i, j in pares:
        for k in PTS:
            dd = dist(o[i], o[j], k)
            isento = jan and jan[0] <= i < jan[1] and k in ("hand_l", "hand_r", "foot_l", "foot_r", "pelvis")
            if an in ("knockdown",) and k != "pelvis": isento = isento
            if dd > pior[0] and not isento: pior = (dd, f"q{i}->q{j} {k}")
            if dd > LIM and not isento: ruins.append(f"{an} q{i}->q{j} {k} {dd:.1f}px")
    # troca com a guarda
    tr = ""
    if an not in ("idle", "getup", "jump_kick", "jump_punch", "crouch", "knockdown") and not an.startswith("walk") or an in ("walk_fwd", "walk_back", "knockdown"):
        ref = REF.get(an, idle0)
        t0 = max(dist(o[0], ref, k) for k in PTS)
        t1 = max(dist(o[-1], ref, k) for k in PTS) if an not in ("block", "crouch_block", "crouch_down", "victory", "knockdown", "walk_fwd", "walk_back") else 0
        tr = f" troca guarda início {t0:.1f}px fim {t1:.1f}px"
        if t0 > LIM: ruins.append(f"{an} início x guarda {t0:.1f}px")
        if t1 > LIM: ruins.append(f"{an} fim x guarda {t1:.1f}px")
    print(f"{an:12s} {len(qs):2d} desenhos  maior pulo fora do ativo {pior[0]:5.1f}px ({pior[1]}){tr}")
print("janelas ativas (como o jogo mede):"); print("\n".join(linhas))
print(f"\nPULOS > {LIM:.0f}px fora do quadro ativo: {len(ruins)}")
for r in ruins: print("  ", r)

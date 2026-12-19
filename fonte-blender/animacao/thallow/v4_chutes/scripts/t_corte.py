"""pulo na troca golpe->guarda no ponto em que o jogo CORTA o golpe (lutador.gd: fim = ativo_fim + recup*vel).
replica Sprites.medir_golpe. uso: t_corte.py <pasta json>"""
import json, sys, math
A = json.load(open(f"{sys.argv[1]}/thallow.json"))["animacoes"]; fps = 15.0; ppm = 63
G = {"jab": ("jab", ["hand_l", "hand_r"], 1.5, 0.14), "direto": ("cross", ["hand_r", "hand_l"], 1.35, 0.26),
     "chute": ("kick_front", ["foot_r", "foot_l"], 1.45, 0.2), "chute_alto": ("kick_round", ["foot_r", "foot_l"], 1.3, 0.3),
     "soco_baixo": ("crouch_punch", ["hand_l", "hand_r"], 1.5, 0.14), "rasteira": ("crouch_kick", ["foot_r", "foot_l"], 1.3, 0.4)}
def medir(qs, cands, lim=0.9):
    best = None
    for o in cands:
        xs = [q["ossos"][o][0] for q in qs]; ip = max(range(len(xs)), key=lambda i: (xs[i], -i))
        av = xs[ip] - xs[0]
        if best and av <= best["av"] + 0.08: continue
        mn = min(xs); corte = mn + (xs[ip] - mn) * lim; i0 = i1 = ip
        while i0 > 0 and xs[i0 - 1] >= corte: i0 -= 1
        while i1 < len(xs) - 1 and xs[i1 + 1] >= corte: i1 += 1
        i1 = max(ip, min(i1, ip + 1)); i0 = max(i0, ip - 1)
        best = dict(o=o, i0=i0, i1=i1, ip=ip, av=av, alc=xs[ip])
    return best
for g, (an, c, vel, rec) in G.items():
    qs = A[an]["quadros"]; m = medir(qs, c)
    dur = len(qs) / fps; fim = min(dur, (m["i1"] + 1) / fps + rec * vel)
    iq = min(len(qs) - 1, int(math.floor(fim * fps - 1e-4)))
    base = (A["crouch"] if an.startswith("crouch") else A["idle"])["quadros"][0]["ossos"]
    d = {o: round(math.hypot(qs[iq]["ossos"][o][0] - base[o][0], qs[iq]["ossos"][o][1] - base[o][1]) * ppm, 1) for o in ("pelvis", "hand_l", "hand_r", "foot_l", "foot_r")}
    print(f"CORTE {g:10s} {an:12s} osso={m['o']} ativo q{m['i0']}-q{m['i1']} alcance {m['alc']:.2f} m  ultimo quadro visto q{iq}/{len(qs)-1}  salto p/ guarda: max {max(d.values())} px {d}")

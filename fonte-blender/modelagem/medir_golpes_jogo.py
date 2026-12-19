"""(18/12) Mede os golpes como o jogo (lutador.gd/_preparar_golpes + sprites.gd/medir_golpe): tempos reais em segundos
(arranque até a janela ativa, ativo, recuperação, total) e postura da guarda. uso: python medir_golpes_jogo.py"""
import json, os
A = "C:/ruina/jogo/assets/"
G = {"jab": ("jab", ["hand_l", "hand_r"], 1.5, 0.14), "direto": ("cross", ["hand_r", "hand_l"], 1.35, 0.26),
     "chute": ("kick_front", ["foot_r", "foot_l"], 1.45, 0.2), "chute_alto": ("kick_round", ["foot_r", "foot_l"], 1.3, 0.3),
     "soco_baixo": ("crouch_punch", ["hand_l", "hand_r"], 1.5, 0.14), "rasteira": ("crouch_kick", ["foot_r", "foot_l"], 1.3, 0.4),
     "soco_ar": ("jump_punch", ["hand_l", "hand_r"], 1.4, 0.0), "chute_ar": ("jump_kick", ["foot_r", "foot_l"], 1.3, 0.0)}
def medir(qs, cands, lim=0.85):
    best = {}
    for o in cands:
        xs = [q["ossos"].get(o, [0, 0])[0] for q in qs]
        ip = max(range(len(xs)), key=lambda i: (xs[i], -i))
        av = xs[ip] - xs[0]
        if best and av <= best["av"] + 0.08: continue
        mn = min(xs); c = mn + (xs[ip] - mn) * lim
        i0 = i1 = ip
        while i0 > 0 and xs[i0 - 1] >= c: i0 -= 1
        while i1 < len(xs) - 1 and xs[i1 + 1] >= c: i1 += 1
        i1 = min(max(i1, min(ip + 1, len(xs) - 1)), ip + 3); i0 = max(i0, ip - 3)
        best = dict(o=o, i0=i0, i1=i1, pico=ip, alc=xs[ip], av=av)
    return best
ids = sorted(d for d in os.listdir(A) if os.path.isfile(f"{A}{d}/pixel/{d}.json"))
print("tempos reais em s: arranque / ativo / recuperação / total   (alc = alcance da mão/pé à frente da bacia, m)")
for cid in ids:
    j = json.load(open(f"{A}{cid}/pixel/{cid}.json")); fps = j["fps"]; an = j["animacoes"]
    idle = an["idle"]["quadros"][0]["ossos"]
    def g(o): return idle.get(o, [0, 0])
    # guarda: altura das mãos (relativa ao pescoço) e base: distância entre os pés / altura da bacia
    maos = (g("hand_l")[1] + g("hand_r")[1]) / 2 - g("neck_01")[1]
    base = abs(g("foot_l")[0] - g("foot_r")[0]) / max(g("pelvis")[1], 0.1)
    print(f"\n{cid.upper()}  guarda: mãos {maos:+.2f} m do pescoço, base dos pés {base:.2f}x a altura da bacia")
    for nome, (anim, cands, vel, rec) in G.items():
        a = an.get(anim)
        if not a: print(f"  {nome:11s} (sem anim)"); continue
        qs = a["quadros"]; m = medir(qs, cands); dur = len(qs) / fps
        at0 = max(0.0, (m["i0"] - 0.5) / fps); at1 = (m["i1"] + 1.0) / fps
        fim = min(dur, at1 + rec * vel) if rec > 0 else dur
        pel = qs[m["pico"]]["ossos"]["pelvis"][0]
        print(f"  {nome:11s} {len(qs):2d}q  {at0/vel:.2f} / {(at1-at0)/vel:.2f} / {(fim-at1)/vel:.2f} / {fim/vel:.2f}s"
              f"  alc {m['alc']-pel:+.2f} m ({m['o']})")

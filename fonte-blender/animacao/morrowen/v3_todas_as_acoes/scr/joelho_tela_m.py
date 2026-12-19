"""(18/12) Joelho visto NA TELA (2D, como o jogador vê): para cada golpe de perna, o pior quadro em que a canela dobra
para a frente do eixo da coxa (hiperextensão aparente), e quadros com joelho muito fechado no ar (perna "dobrada ao
meio"). Positivo = dobra ao contrário. uso: python joelho_tela.py [<pasta com id.json> <id>]   (sem argumentos: todos os instalados no jogo)"""
import json, os, math, sys
A = "/root/anim3/jogo_morrowen/assets/"
ids = sorted(d for d in os.listdir(A) if os.path.isfile(f"{A}{d}/pixel/{d}.json"))
if len(sys.argv) > 2: ids = [sys.argv[2]]          # render de teste, antes de instalar
ANIMS = ["kick_front", "kick_round", "crouch_kick", "jump_kick"]
ANIMS_OK = lambda an: [a for a in ANIMS if a in an]
def ang(q, s):
    o = q["ossos"]; h, k, f = o["thigh_" + s], o["calf_" + s], o["foot_" + s]
    a = (k[0] - h[0], k[1] - h[1]); b = (f[0] - k[0], f[1] - k[1])
    cr = a[0] * b[1] - a[1] * b[0]; dt = a[0] * b[0] + a[1] * b[1]
    return math.degrees(math.atan2(cr, dt))          # >0: canela gira anti-horário = dobra ao contrário (olhando p/ direita)
print("pior dobra ao contrário (graus, quadro) por golpe — perna que chuta; acima de +10 já parece quebrado")
ruins = []
for cid in ids:
    an = json.load(open(f"{sys.argv[1]}/{cid}.json" if len(sys.argv) > 2 else f"{A}{cid}/pixel/{cid}.json"))["animacoes"]; lin = []
    for nm in ANIMS_OK(an):
        qs = an[nm]["quadros"]
        s = max("lr", key=lambda s: max(q["ossos"]["foot_" + s][0] for q in qs))
        v = [ang(q, s) for q in qs]; i = max(range(len(v)), key=lambda i: v[i])
        lin.append(f"{nm}:{v[i]:+4.0f}(q{i})"); 
        if v[i] > 10: ruins.append((cid, nm, round(v[i]), i))
    print(f"{cid:9s} " + "  ".join(lin))
print("\nquebrados (>10°):", len(ruins)); print(ruins)

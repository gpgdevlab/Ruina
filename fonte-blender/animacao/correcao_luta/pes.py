"""Mede os pés de cada lutador pelo desenho. uso: pes.py <assets> [saida.json]
 escorrega: pé no chão nos dois quadros e anda (m por quadro) | flutua: nenhum dos dois pés no chão num golpe em pé
 afunda: pé abaixo do chão | passo: na caminhada, quanto o pé apoiado anda por quadro x quanto o jogo anda"""
import json,sys,os,re,statistics as S
A=sys.argv[1]; R=[]; VEL={"limiar":.72,"nyra":1.12,"thor":.85}
CHAO="idle walk_fwd walk_back jab cross kick_front kick_round hit_high hit_low block crouch crouch_down crouch_block crouch_punch crouch_kick".split()
for c in sorted(os.listdir(A)):
    f=f"{A}/{c}/pixel/{c}.json"
    if not os.path.exists(f): continue
    J=json.load(open(f))["animacoes"]
    if "walk_fwd" not in J: continue
    g={p:min(q["ossos"][p][1] for a in("idle","walk_fwd","walk_back","jab") for q in J[a]["quadros"]) for p in("foot_l","foot_r")}
    for a in CHAO:
        if a not in J: continue
        Q=J[a]["quadros"]; N=len(Q); anda=a.startswith("walk"); lac=anda or a=="idle"; passo=[]
        for i in range(N):
            q=Q[i]["ossos"]; r=Q[(i+1)%N]["ossos"]
            alt={p:q[p][1]-g[p] for p in g}
            if min(alt.values())>.06: R.append((c,a,"flutua",i,round(min(alt.values()),3)))
            for p in g:
                if alt[p]<-.04: R.append((c,a,"afunda",i,round(alt[p],3)))
                if (i<N-1 or lac) and alt[p]<.03 and r[p][1]-g[p]<.03:
                    dx=r[p][0]-q[p][0]
                    if anda: passo.append(dx)
                    elif abs(dx)>.035: R.append((c,a,"escorrega",i,round(abs(dx),3)))
        if anda:
            v=(88 if a=="walk_fwd" else 70)*VEL.get(c,1)/63/(15*1.2); m=S.median(passo) if passo else 0
            R.append((c,a,"passo",len(passo),round(m,3),round(-v if a=="walk_fwd" else v,3)))
json.dump(R,open(sys.argv[2],"w")) if len(sys.argv)>2 else 0
print("%-9s %9s %7s %7s  passo frente(jogo)  passo tras(jogo)"%("","escorrega","flutua","afunda"))
for c in sorted({r[0] for r in R}):
    k=lambda t:[r for r in R if r[0]==c and r[2]==t]; w={r[1]:r for r in k("passo")}
    print("%-9s %9d %7d %7d  %s"%(c,len(k("escorrega")),len(k("flutua")),len(k("afunda")),"  ".join(f"{x[4]:+.3f}({x[5]:+.3f},n{x[3]})" for x in w.values())))
from collections import defaultdict
d=defaultdict(list)
for r in R:
    if r[2] in("escorrega","flutua","afunda"): d[r[1],r[2]].append((r[4],r[0],r[3]))
for k in sorted(d,key=lambda k:-len(d[k])): print(*k,len(d[k]),"piores:",sorted(d[k],key=lambda x:-abs(x[0]))[:4])

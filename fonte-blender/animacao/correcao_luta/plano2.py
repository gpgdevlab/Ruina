"""2ª passada: onde o quadro do meio era cópia de um vizinho, marca o vão para mistura de poses. uso: plano2.py <chk.json>"""
import json,re,sys,math,os
P=json.load(open("corr/plano.json")); M=json.load(open("corr/mistura.json")) if os.path.exists("corr/mistura.json") else {}
N={c:len for c in ()}
for r in [x for v in json.load(open(sys.argv[1])).values() if isinstance(v,list) for x in v]:
    if r["teste"] not in("salto","deslize"): continue
    a=r["alvo"]; c=r["id"].lower(); m=re.search(r"quadros (\d+)-(\d+)",str(r))
    if a not in("jab","cross","kick_front","kick_round","crouch_punch","crouch_kick","jump_punch","jump_kick","knockdown","getup") or not m: continue
    p=P.setdefault(c,{}).get(a)
    if p is None: q=json.load(open(f"corr/assets0/{c}/pixel/{c}.json"))["animacoes"][a]["quadros"]; p=[float(i) for i in range(len(q))]
    i=int(m[1]); A=math.floor(p[i]+1e-6); dentro=[x for x in p if A+1e-6<x<A+1-1e-6]
    n=max(1,len(dentro)); d=r.get("valor") or 0
    if (c,a) in(("grael","kick_round"),("odrane","kick_round")): n=2
    if [c,a,A] in [[c,a,x[0]] for x in M.get(c,{}).get(a,[])]: n=min(3,n+1)
    p=sorted([x for x in p if x not in dentro]+[A+(k+1)/(n+1) for k in range(n)]); P[c][a]=p
    L=M.setdefault(c,{}).setdefault(a,[]); L[:]=[x for x in L if x[0]!=A]+[[A,(c,a) in(("grael","kick_round"),("odrane","kick_round"),("vaelor","kick_round"))and d>.2]]
json.dump(P,open("corr/plano.json","w")); json.dump(M,open("corr/mistura.json","w")); print(len(M),sum(len(v) for v in M.values())); print(" ".join(M)); print(json.dumps(M))

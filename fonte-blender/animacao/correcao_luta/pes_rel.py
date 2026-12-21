import json,glob,os,sys
from collections import Counter,defaultdict
AR=("jump_punch","jump_kick","jump_planar")
def anal(d):
    O=[]
    for f in sorted(glob.glob(d+"/*.json")):
        J=json.load(open(f)); c=os.path.basename(f)[:-5]; I=J.pop("_idle")
        for a,L in J.items():
            for l,u in("lr","rl"):
                g=I[l][4]
                for i,q in enumerate(L):
                    p=q[l]; n=L[i+1][l] if i+1<len(L) else None; chao=p[4]<g+.03 and a not in AR
                    if p[0]>46: O.append((c,a,l,i,"tornozelo",round(p[0])))
                    if p[1]>50: O.append((c,a,l,i,"torcido",round(p[1])))
                    if chao and abs(p[7]-I[l][7])>28 : O.append((c,a,l,i,"sola de lado",round(p[7]-I[l][7])))
                    if chao and p[8]<g-.07: O.append((c,a,l,i,"dedos no chao",round(p[8]-g,2)))
                    if n and chao and n[4]<g+.03:
                        s=((n[2]-p[2])**2+(n[3]-p[3])**2)**.5; o=L[i][u][4]-I[u][4]>.06 or L[i+1][u][4]-I[u][4]>.06
                        if s>.05 and o: O.append((c,a,l,i,"apoio escorrega",round(s,2)))
                        gy=abs((n[6]-p[6]+180)%360-180)
                        if gy>30 and o: O.append((c,a,l,i,"apoio gira",round(gy)))
    return O
A,B=anal("corr/pg0"),anal("corr/"+(sys.argv[1] if len(sys.argv)>1 else "pg1")); print("ANTES",Counter(o[4] for o in A)); print("DEPOIS",Counter(o[4] for o in B))
d=defaultdict(list)
for c,a,l,i,t,v in B: d[c,a,l,t].append((v,i))
for k,v in sorted(d.items()): print(*k,"pior",max(v,key=lambda z:abs(z[0])),"n",len(v),"q",[x[1] for x in v][:12])

import re,glob,sys
from collections import Counter
def le(D):
    V,N,pr=Counter(),Counter(),[]
    for f in glob.glob(D+"/*.txt"):
        t=open(f,encoding="utf8",errors="replace").read()
        for a,b,w in re.findall(r"SOAK +\d+/\d+ (\w+) x (\w+) \| vence (\w+)",t): N[a]+=1; N[b]+=1; V[w]+=1
        m=re.search(r"SOAK FIM: \d+ partidas.*?(\d+) problemas, erros (\d+), avisos (\d+)",t)
        if not m or m.groups()!=("0","0","0") or "SCRIPT ERROR" in t: pr.append((f,m and m.groups()))
    return V,N,pr
R=[le(d) for d in sys.argv[1:]]
for c in sorted(R[0][1]): print(f"{c:9}"," -> ".join(f"{r[0][c]}/{r[1][c]}" for r in R))
for r in R: print("partidas",sum(r[1].values())//2,"problemas",r[2])

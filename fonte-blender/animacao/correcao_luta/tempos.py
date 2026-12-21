exec(open("corr/compara.py",encoding="utf8").read().split("print(len")[0])
import json,os
f="jogo_luta/data/tempos_golpes.json"; T=json.load(open(f)) if os.path.exists(f) else {}
for (c,g) in a:
    o,m=a[c,g],b[c,g]; r={}
    if n(m["prep"])>n(o["prep"])+(1 if "ativo" in o else 0): r["prep_max"]=int(o["prep"])
    if "ativo" in o:
        if n(m["ativo"])>n(o["ativo"])+2: r["ativo_max"]=int(o["ativo"])
        if n(m["recup"])>n(o["recup"])+1: r["recup"]=round(int(o["recup"])/60,3)
    if r: T.setdefault(c,{}).setdefault(g,{}).update(r)
json.dump(T,open(f,"w"),indent="\t"); print(sum(len(v) for v in T.values()))

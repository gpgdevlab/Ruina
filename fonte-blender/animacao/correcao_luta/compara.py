import re
def le(f):
    o={};c=None
    for l in open(f,encoding="utf8"):
        if l.startswith("=="): c=l[3:].strip(); continue
        if not l.split() or c is None: continue
        g=l.split()[0]; o[c,g]={k:v for k,v in re.findall(r"(pe|ag|alcance|prep|ativo|recup)=([\w.]+)",l)}
    return o
a=le("logs/medir_velho.txt"); b=le("logs/medir_novo.txt")
def n(x): return float(x.rstrip("m")) if x!="NUNCA" else -9
print(len(a),len(b))
for k in a:
    r=[]
    for q in a[k]:
        d=n(b[k][q])-n(a[k][q])
        if abs(d)>(.05 if q in("pe","ag","alcance") else 1): r.append(f"{q} {a[k][q]}->{b[k][q]}")
    if r: print(*k,"|",", ".join(r))

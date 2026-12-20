"""Divide as ações em N listas de tamanho parecido (lê os nomes do log do anima)."""
import sys, importlib, types, re
cid, n, only = sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else ""
src = open("golpes_%s.py" % cid, encoding="utf8").read()
nomes = only.split(",") if only else open("logs/acoes_%s.txt" % cid).read().split()
L = [[] for _ in range(min(n, len(nomes)))]
for i, a in enumerate(nomes): L[i % len(L)].append(a)
print("\n".join(",".join(x) for x in L))

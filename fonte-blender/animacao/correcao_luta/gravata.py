import sys,glob,os; sys.path.insert(0,"modelagem")
import numpy as np; from PIL import Image; from pxchar_cassio import CATS
C={c["nome"]:c for c in CATS}; a=C["vinho"]["pal"]; b=C["gravata"]["pal"]; print(a,b)
M={tuple(p):tuple(b[round(i*(len(b)-1)/(len(a)-1))]) for i,p in enumerate(a)}; M[tuple(C["vinho"]["line"])]=tuple(C["gravata"]["line"]); t=0
# copia nova: nao altera o arquivo ligado em outra pasta
for f in glob.glob("corr/r3/cassio.n*/frames/*.png")+glob.glob("retratos/cassion_[0-9]*.png"):
    I=Image.open(f).convert("RGBA"); x=np.array(I); I.close(); o=x.copy()
    for k,v in M.items(): m=(x[...,:3]==k).all(-1)&(x[...,3]>0); o[m,:3]=v; t+=int(m.sum())
    Image.fromarray(o).save(f+".tmp","PNG"); os.replace(f+".tmp",f)
print("pixels",t)

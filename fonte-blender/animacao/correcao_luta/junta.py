"""junta as partes desenhadas em separado. uso: junta.py id"""
import sys,os,json,glob,shutil
c=sys.argv[1]
for k,d in(("r3","rf"),("p3","pf"))[:1 if os.environ.get("SEMROUPA") else 2]:
    P=sorted(glob.glob(f"corr/{k}/{c}.*"))
    if not P: continue
    D=f"corr/{d}/{c}"
    for s in("frames","raw","meta"): os.makedirs(f"{D}/{s}",exist_ok=True)
    M={}
    for p in P:
        assert os.path.exists(p+"/FEITO"),p
        for s in("frames","raw"):
            for f in os.listdir(f"{p}/{s}"):
                t=f"{D}/{s}/{f}"
                if os.path.exists(t): os.remove(t)
                os.link(f"{p}/{s}/{f}",t)
        for f in os.listdir(p+"/meta"):
            m=json.load(open(f"{p}/meta/{f}")); 
            if f in M: M[f]["quadros"]={q["i"]:q for q in M[f]["quadros"]+m["quadros"]}.values()
            else: M[f]=m
            M[f]["quadros"]=sorted(M[f]["quadros"],key=lambda q:q["i"])
        for f in glob.glob(p+"/*.json"): shutil.copy(f,D)
    for f,m in M.items(): json.dump(m,open(f"{D}/meta/{f}","w"))

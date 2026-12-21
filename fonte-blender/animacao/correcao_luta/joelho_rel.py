import json,glob,os,sys
N=sys.argv[1]; T=[0,0]
for f in sorted(glob.glob(N+"/*.json")):
    c=os.path.basename(f)[:-5]; b=json.load(open(f)); a=json.load(open("corr/jo0/"+c+".json")) if os.path.exists("corr/jo0/"+c+".json") else {}; o=[]
    for n in b:
        for j in(0,1):
            x=[(v[j],i) for i,v in enumerate(b[n]) if v[j]<-6]; y=[v[j] for v in a.get(n,[]) if v[j]<-6]; T[0]+=len(y); T[1]+=len(x)
            if x: o.append(f"{n}/{'lr'[j]} {min(x)[0]:.0f}g x{len(x)} (antes {min(y) if y else 0:.0f} x{len(y)})")
    print(c,o)
print("quadros invertidos antes/depois",T,"arquivos",len(glob.glob(N+"/*.json")),len(glob.glob("corr/jo0/*.json")))

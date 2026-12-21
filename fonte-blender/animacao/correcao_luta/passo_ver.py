import json,glob,os,sys,re
B=sys.argv[1]
va={}
for f in glob.glob("jogo_luta/scripts/dados_*.gd")+["jogo_luta/scripts/personagens.gd"]:
    s=open(f,encoding="utf8").read()
    if "dados_" in f:
        m=re.search(r'"vel_andar":\s*([\d.]+)',s); va[os.path.basename(f)[6:-3]]=float(m[1]) if m else 1
    else:
        cur=None
        for l in s.splitlines():
            m=re.match(r'\s*"([A-Z]+)":\s*\{',l); cur=m[1].lower() if m else cur
            m=re.search(r'"vel_andar":\s*([\d.]+)',l)
            if m and cur: va.setdefault(cur,float(m[1]))
for f in sorted(glob.glob(B+"/*/pixel/*.json")):
    c=os.path.basename(f)[:-5]; J=json.load(open(f))["animacoes"]; r=[]
    if c!=f.replace("\\","/").split("/")[-3]: continue
    for a,V in(("walk_fwd",88),("walk_back",70)):
        q=[x["ossos"] for x in J[a]["quadros"]]; s=0; n=len(q)
        for i in range(n):
            o,p=q[i],q[(i+1)%n]; e="foot_l" if o["foot_l"][1]+p["foot_l"][1]<o["foot_r"][1]+p["foot_r"][1] else "foot_r"; s+=abs(p[e][0]-o[e][0])
        s/=n; v=V*va.get(c,1)/63; r.append("%.3fm/q vel %.2f"%(s,v/(s*15)))
    print(f"{c:9}",va.get(c,1),r)

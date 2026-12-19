import json,sys,numpy as np
from PIL import Image

def label(m):
    h,w=m.shape; lab=np.zeros((h,w),int); n=0
    for y in range(h):
        for x in range(w):
            if m[y,x] and not lab[y,x]:
                n+=1; st=[(y,x)]; lab[y,x]=n
                while st:
                    cy,cx=st.pop()
                    for dy in(-1,0,1):
                        for dx in(-1,0,1):
                            ny,nx=cy+dy,cx+dx
                            if 0<=ny<h and 0<=nx<w and m[ny,nx] and not lab[ny,nx]: lab[ny,nx]=n; st.append((ny,nx))
    return lab,n
ids='calyx crysse grael morrowen odrane ogrum quillon solennar thallow vespera vessra ysolde iskra'.split()
base=sys.argv[1]; out={}
for i in ids:
    d=json.load(open(f'{base}/assets/{i}/pixel/{i}.json')); pags={}; tot=0; ruins=[]
    for a,v in d['animacoes'].items():
        for k,r in enumerate(v['quadros']):
            p=r['pagina']
            if p not in pags: pags[p]=np.asarray(Image.open(f'{base}/assets/{i}/pixel/{i}_{p}.png').convert('RGBA'))
            x,y,w,h=r['rect']; m=pags[p][y:y+h,x:x+w,3]>0
            lab,n=label(m)
            if n<=1: continue
            s=np.bincount(lab.ravel())[1:]; s=np.sort(s)[::-1]
            sol=[int(z) for z in s[1:] if z>=8]
            if sol: tot+=1; ruins.append((sum(sol),a,k,sol[:4]))
    ruins.sort(reverse=True); out[i]=(tot,ruins[:6])
    print(i,'quadros com pedaço solto (>=8px):',tot,'| piores:',[(a,k,s) for _,a,k,s in ruins[:5]])
json.dump(out,open(sys.argv[2],'w'))

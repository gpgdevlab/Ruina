"""mostra os pedaços soltos (>=8 px, fora do maior) em vermelho, 4x. ped_ver.py out pasta acao:i,..."""
import sys,json,numpy as np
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
out,d=sys.argv[1],sys.argv[2]; js=json.load(open(f"{d}/thallow.json"))["animacoes"]; pg={}; ims=[]
for it in sys.argv[3].split(","):
    a,i=it.split(":"); q=js[a]["quadros"][int(i)]; p=q["pagina"]
    pg.setdefault(p,Image.open(f"{d}/thallow_{p}.png").convert("RGBA"))
    x,y,w,h=q["rect"]; im=np.array(pg[p].crop((x,y,x+w,y+h)))
    lab,n=label(im[...,3]>0); s=np.bincount(lab.ravel()); s[0]=0; big=s.argmax()
    for k in range(1,n+1):
        if k!=big and s[k]>=8: im[lab==k]=(255,0,0,255)
    ims.append(Image.fromarray(im))
W=sum(i.width+10 for i in ims); H=max(i.height for i in ims)
c=Image.new("RGBA",(W,H),(70,66,84,255)); x=0
for i in ims: c.alpha_composite(i,(x,0)); x+=i.width+10
c.resize((W*4,H*4),Image.NEAREST).save(out)

import sys,os
sys.path.insert(0,r"C:\home\ruina\pylib"); sys.path.insert(0,"C:/home/ruina/work/scripts")
import numpy as np
from PIL import Image
import ui_pixel_retrato as U
CFG={"vessra":dict(tinta=(20,14,12),chroma=.95,ganho=(.80,.79,.755)),"iskra":dict(tinta=(24,16,22),chroma=1.0,ganho=(.84,.85,.87))}
os.makedirs("out",exist_ok=True)
for cid,c in CFG.items():
    U.INKC[cid]=c["tinta"]; U.CHROMA[cid]=c["chroma"]; U.GLOW[cid]=[(220,110,20),(255,186,64),(255,240,190)]; U.CID[0]=cid
    for tipo in("busto","cabeca"):
        a=np.asarray(Image.open(f"{cid}_{tipo}.png")).astype(np.float32); a=a/(65535. if a.max()>255 else 255.); a[...,:3]=np.clip(a[...,:3]**1.25*np.array(c["ganho"],np.float32)*1.12,0,1)
        if cid=="iskra":   # manchas: a luz forte do retrato lavava o vermelho para rosa; volta ao tom do sprite
            r,g,b=a[...,0],a[...,1],a[...,2]; mx=np.maximum(g,b); s_=(r-mx)/np.maximum(r,1e-3)
            from PIL import ImageFilter
            sv=Image.fromarray((np.clip(s_,0,1)*255).astype(np.uint8)).filter(ImageFilter.MedianFilter(9 if tipo=="cabeca" else 5)); s_=np.asarray(sv)/255.
            cobre=(g-b)>.10      # cajado de cobre fica como esta
            k=(np.clip((s_-.20)/.06,0,1)*(~cobre))[...,None]; lum=np.clip(r,0,1)[...,None]
            cinza=a[...,:3].mean(-1,keepdims=True)*np.array([1.0,.985,.985],np.float32); base=np.where(cobre[...,None],a[...,:3],cinza)
            base=np.where(cinza<.42,base*.45,base)                      # cabelo e sombra do capuz bem escuros
            a[...,:3]=base*(1-k)+lum*np.array([.74,.07,.07],np.float32)*k
        for n in U.SIZES[tipo]:
            U.glow_mask=lambda arr,cid:np.zeros(arr.shape[:2],np.float32)
            col,A,G=U.reduce(a,(0,0,512),n,cid); Image.fromarray(U.convert2(cid,col,A,G,n),"RGBA").save(f"out/{cid}_{n}.png")
o=Image.new("RGB",(1560,800),(40,30,55)); P="C:/home/ruina/v4/teste/assets/"; import json
for j,cid in enumerate(CFG):
    for k,n in enumerate((96,64,32,24)):
        r=Image.open(f"out/{cid}_{n}.png").resize((384,384) if n==96 else (256,256),0); o.paste(r,((0,400,660,920)[k],j*400),r)
    d=json.load(open(P+f"{cid}/pixel/{cid}.json"))["animacoes"]["idle"]["quadros"][0]; x,y,w,h=d["rect"]; s=Image.open(P+f"{cid}/pixel/{cid}_0.png").convert("RGBA").crop((x,y,x+w,y+min(h,90))).resize((w*4,min(h,90)*4),0); o.paste(s,(1190,j*400+10),s)
o.save("prova.png")

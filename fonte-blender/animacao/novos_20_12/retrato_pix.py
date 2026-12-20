"""retratos 24/32/64/96 a partir de retratos/<id>_busto.png (64/96) e _cabeca.png (24/32). Ajuste tinta/ganho por lutador na linha de comando."""
import sys,os
sys.path.insert(0,r"C:\home\claude\pylib"); sys.path.insert(0,r"C:\home\claude\v4\novos\pipeline"); os.chdir(r"C:\home\claude\v4\novos\retratos")
import numpy as np
from PIL import Image
import ui_pixel_retrato as U
cid=sys.argv[1]; g=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
U.INKC[cid]=(20,14,22); U.CHROMA[cid]=1.05; U.GLOW[cid]=[(220,110,20),(255,186,64),(255,240,190)]; U.CID[0]=cid
U.glow_mask=lambda arr,c:np.zeros(arr.shape[:2],np.float32)
tiras=[]
for tipo in ("busto","cabeca"):
    a=np.asarray(Image.open(f"{cid}_{tipo}.png")).astype(np.float32); a=a/(65535. if a.max()>255 else 255.); a[...,:3]=np.clip(a[...,:3]**1.2*g,0,1)
    for n in U.SIZES[tipo]:
        col,A,G=U.reduce(a,(0,0,512),n,cid); im=Image.fromarray(U.convert2(cid,col,A,G,n),"RGBA"); im.save(f"{cid}_{n}.png"); tiras.append(im)
o=Image.new("RGB",(1200,384),(40,30,55)); x=0
for im in sorted(tiras,key=lambda i:-i.width): r=im.resize((288,288),0) if im.width>=64 else im.resize((192,192),0); o.paste(r,(x,10),r); x+=r.width+12
o.save(f"prova_{cid}.png"); print("RETRATOS OK",[i.size for i in tiras])

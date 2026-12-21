import sys,json; sys.path.insert(0,"modelagem")
import numpy as np; from PIL import Image,ImageDraw,ImageFont; from pxchar_cassio import CATS
C={c["nome"]:c for c in CATS}
OP={"PRETO":([(13,12,18),(27,26,36),(48,47,61),(86,85,104)],[(44,24,10),(72,42,16),(104,64,24),(146,96,40)]),"PRETO TOTAL":([(13,12,18),(27,26,36),(48,47,61),(86,85,104)],[(7,6,11),(17,16,24),(33,32,44),(62,61,78)]),"1 - PETRÓLEO ESCURO":([(8,32,38),(16,54,60),(30,84,88),(62,126,124)],[(5,18,24),(10,32,38),(20,54,60),(42,86,90)]),
"2 - AMEIXA":([(32,16,38),(56,28,60),(88,48,88),(134,84,128)],[(18,9,24),(34,16,38),(56,30,60),(90,56,92)]),
"3 - VERDE-MUSGO":([(26,32,20),(46,54,32),(74,84,50),(114,124,80)],[(14,18,12),(28,34,20),(48,56,34),(80,90,58)])}
def mapa(op):
    M={}
    for n,p in zip(("sobretudo","gola"),OP[op]):
        for a,b in zip(C[n]["pal"],p): M[tuple(a)]=b
        M[tuple(C[n]["line"])]=tuple(int(v*.38) for v in p[0])
    return M
def pinta(im,op):
    x=np.array(im.convert("RGBA")); o=x.copy()
    for k,v in mapa(op).items(): m=(x[...,:3]==k).all(-1)&(x[...,3]>0); o[m,:3]=v
    r,g,b=[x[...,i].astype(int) for i in range(3)]; p=mapa(op); lim=(o[...,:3]==x[...,:3]).all(-1)&(x[...,3]>0)&(g-r>=14)&(b-r>=14)&(abs(g-b)<=22)
    L=np.array(OP[op][0][0]); o[lim,:3]=L; pinta.n=int(lim.sum()); return Image.fromarray(o)
if __name__=="__main__":
    F=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",30); W=Image.new("RGB",(1800,1250),(92,92,108)); d=ImageDraw.Draw(W); D="jogo_luta/assets/cassio/pixel/"; J=json.load(open(D+"cassio.json"))["animacoes"]
    OP3=sys.argv[1].split("|"); 
    for n,op in enumerate(OP3):
        x=n*600; d.text((x+300,34),op,font=F,fill="white",anchor="mm"); T=Image.new("RGBA",(120,130)); f=J["idle"]["quadros"][0]; X,Y,w,h=f["rect"]
        im=pinta(Image.open(D+"cassio_%d.png"%f["pagina"]).convert("RGBA").crop((X,Y,X+w,Y+h)),op); T.paste(im,(56-f["origem"][0],124-f["origem"][1]),im); T=T.resize((600,650),0); W.paste(T,(x,60),T)
        p=pinta(Image.open("jogo_luta/assets/retratos/cassio_96.png"),op).resize((480,480),0); W.paste(p,(x+60,745),p)
    W.save(sys.argv[2])

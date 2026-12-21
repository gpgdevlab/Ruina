"""antes (em cima) x depois (embaixo). uso: lupa2.py saida pasta_nova id:acao:q ..."""
import sys,json
from PIL import Image,ImageDraw
o,A,*L=sys.argv[1:]; W,H=100,120; n=8; r=-(-len(L)//n); C=Image.new("RGB",(n*W*2,r*(H*4+14)),(44,42,54)); D=ImageDraw.Draw(C)
for i,x in enumerate(L):
    c,a,q=x.split(":"); q=int(q); f=json.load(open(f"jogo_luta/assets/{c}/pixel/{c}.json"))["animacoes"][a]["quadros"]; f=f[min(q,len(f)-1)]; X,Y,w,h=f["rect"]
    v=Image.open(f"jogo_luta/assets/{c}/pixel/{c}_{f['pagina']}.png").convert("RGBA").crop((X,Y,X+w,Y+h)); oo=f["origem"]
    try: m=[z for z in json.load(open(f"{A}/{c}/meta/{a}.json"))["quadros"] if z["i"]==q]
    except FileNotFoundError: m=[]
    if not m: print("falta",x); continue
    m=m[0]; nn=Image.open(f"{A}/{c}/frames/{m['arquivo']}").convert("RGBA")
    x0,y0=i%n*W*2,i//n*(H*4+14); D.text((x0,y0+1),x,fill=(255,230,120))
    for k,(im,og) in enumerate(((v,oo),(nn,m["origem"]))):
        T=Image.new("RGBA",(W,H),(70,68,84,255)); T.paste(im,(int(W/2-og[0]),int(H-9-og[1])),im); ImageDraw.Draw(T).line((0,H-9,W,H-9),fill=(130,130,150)); C.paste(T.convert("RGB").resize((W*2-4,H*2-2),0),(x0,y0+14+k*H*2))
C.save(o)

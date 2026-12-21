"""recorta quadros ampliados (metade de baixo do corpo). uso: lupa.py <saida> <pasta> id:acao:q ..."""
import sys,json
from PIL import Image,ImageDraw
o,A,*L=sys.argv[1:]; W,H,Z=130,125,4; n=9; r=-(-len(L)//n); C=Image.new("RGB",(n*W*2,r*(H*2+14)),(44,42,54)); D=ImageDraw.Draw(C)
for i,x in enumerate(L):
    c,a,q=x.split(":"); J=json.load(open(f"{A}/{c}/pixel/{c}.json"))["animacoes"]; Q=J[a]["quadros"]; f=Q[min(int(q),len(Q)-1)]; X,Y,w,h=f["rect"]
    im=Image.open(f"{A}/{c}/pixel/{c}_{f['pagina']}.png").convert("RGBA").crop((X,Y,X+w,Y+h)); T=Image.new("RGBA",(W,H),(70,68,84,255)); m=sum(p[0] for p in(f["ossos"]["foot_l"],f["ossos"]["foot_r"],f["ossos"]["pelvis"]))/3*63
    T.paste(im,(int(W/2-m-f["origem"][0]),H-8-f["origem"][1]),im); ImageDraw.Draw(T).line((0,H-8,W,H-8),fill=(120,120,140)); x0,y0=i%n*W*2,i//n*(H*2+14); C.paste(T.convert("RGB").resize((W*2-4,H*2),0),(x0,y0+14)); D.text((x0,y0+1),x,fill=(255,230,120))
C.save(o)

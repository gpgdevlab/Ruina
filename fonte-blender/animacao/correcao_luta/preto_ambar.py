import sys,json; sys.path.insert(0,"corr"); sys.path.insert(0,"modelagem")
from PIL import Image,ImageDraw,ImageFont; from casaco_cores import pinta
D="jogo_luta/assets/cassio/pixel/"; J=json.load(open(D+"cassio.json"))["animacoes"]; P={}
def q(a,i):
    f=J[a]["quadros"][i]; X,Y,w,h=f["rect"]; k=f["pagina"]
    if k not in P: P[k]=pinta(Image.open(D+f"cassio_{k}.png"),"PRETO")
    return P[k].crop((X,Y,X+w,Y+h)),f["origem"]
F=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",26); BG=(92,92,108)
def cel(a,i,W=150,H=136,ox=64):
    im,o=q(a,i); T=Image.new("RGB",(W,H),BG); T.paste(im,(ox-o[0],H-8-o[1]),im); return T
L=[("PARADO","idle",0),("ANDANDO","walk_fwd",5),("DIRETO","cross",5),("SOCO NO CORPO","kick_front",4),("PULO","jump",6),("AGACHADO","crouch",5),("PISTOLA","special",8),("VITÓRIA","victory",14)]
S=Image.new("RGB",(4*450,2*450),BG); d=ImageDraw.Draw(S)
for n,(t,a,i) in enumerate(L):
    x,y=n%4*450,n//4*450; S.paste(cel(a,min(i,len(J[a]["quadros"])-1)).resize((450,408),0),(x,y+42)); d.text((x+225,y+24),t,font=F,fill="white",anchor="mm")
S.save("cassio_preto_ambar.png")
G=[]
for a,r in (("idle",1),("walk_fwd",2),("cross",1),("idle",1),("kick_front",1),("idle",1),("jump",1),("special",1)):
    G+=[cel(a,i,170,150,66).resize((680,600),0) for _ in range(r) for i in range(len(J[a]["quadros"]))]
G[0].save("cassio_preto_ambar.gif",save_all=True,append_images=G[1:],duration=70,loop=0); print(len(G))

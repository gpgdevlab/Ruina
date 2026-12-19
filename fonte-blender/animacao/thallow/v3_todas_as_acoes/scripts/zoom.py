"""zoom.py out escala pasta acao:i,acao:i ..."""
import sys,json
from PIL import Image
out,sc,d=sys.argv[1],int(sys.argv[2]),sys.argv[3]; items=sys.argv[4].split(",")
js=json.load(open(f"{d}/thallow.json"))["animacoes"]; pg={}
ims=[]
for it in items:
    a,i=it.split(":"); q=js[a]["quadros"][int(i)]
    p=q["pagina"]; pg.setdefault(p,Image.open(f"{d}/thallow_{p}.png").convert("RGBA"))
    x,y,w,h=q["rect"]; ims.append((pg[p].crop((x,y,x+w,y+h)),q["origem"]))
CW,CH,OX,OY=150,130,60,120
img=Image.new("RGBA",(CW*len(ims),CH),(70,66,84,255))
for k,(im,o) in enumerate(ims): img.alpha_composite(im,(k*CW+OX-o[0],OY-o[1]))
img.resize((img.width*sc,img.height*sc),Image.NEAREST).save(out)

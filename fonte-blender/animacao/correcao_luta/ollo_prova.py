import json,glob
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",24); BG=(150,128,104); C=Image.new("RGB",(1800,1000),BG); d=ImageDraw.Draw(C)
G=sorted(glob.glob("atlas/ollo2v/g/frames/*.png"))
for n,f in enumerate(G):
    im=Image.open(f).convert("RGBA"); im=im.crop(im.getbbox()); s=min(2,340/im.width,320/im.height); im=im.resize((int(im.width*s),int(im.height*s)),0); C.paste(im,(n*360+180-im.width//2,370-im.height),im)
    d.text((n*360+180,24),f.split("\\")[-1][:-7].upper(),font=F,fill="white",anchor="mm")
D="jogo_luta/assets/cassio/pixel/"; J=json.load(open(D+"cassio.json"))["animacoes"]; q=J["idle"]["quadros"][0]; X,Y,w,h=q["rect"]; ca=Image.open(D+"cassio_0.png").convert("RGBA").crop((X,Y,X+w,Y+h))
T=Image.new("RGBA",(300,140)); T.paste(ca,(150-q["origem"][0],132-q["origem"][1]),ca)
for a,dx in (("idle",-80),("festeja",-120)):
    m=json.load(open(f"atlas/ollo2v/a/meta/{a}.json"))["quadros"][0]; o=Image.open("atlas/ollo2v/a/frames/"+m["arquivo"]).convert("RGBA"); T.paste(o,(150+dx-m["origem"][0],132-m["origem"][1]),o)
T=T.resize((1200,560),0); C.paste(T,(300,420),T); d.text((900,410),"TAMANHO NO JOGO",font=F,fill="white",anchor="mm"); C.save("ollo_novo.png")

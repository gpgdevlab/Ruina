import sys,json
from PIL import Image
R,o,*L=sys.argv[1:]; rows=[]
for x in L:
    c,a=x.split(":"); J=json.load(open(f"{R}/{c}/pixel/{c}.json"))["animacoes"][a]["quadros"]; r=Image.new("RGB",(len(J)*130,150),(70,68,84))
    for i,q in enumerate(J):
        X,Y,w,h=q["rect"]; s=Image.open(f"{R}/{c}/pixel/{c}_{q['pagina']}.png").convert("RGBA").crop((X,Y,X+w,Y+h)); r.paste(s,(i*130+60-q["origem"][0],138-q["origem"][1]),s)
    rows.append(r)
C=Image.new("RGB",(max(r.width for r in rows),len(rows)*152))
for i,r in enumerate(rows): C.paste(r,(0,i*152))
C.save(o)

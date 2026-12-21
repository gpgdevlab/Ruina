import sys,json
from PIL import Image
o,c,*L=sys.argv[1:]; K=4; C=Image.new("RGB",(len(L)*110*K//2,3*130*K//2),(70,68,84))
def cola(im,og,x,y):
    T=Image.new("RGB",(110,130),(70,68,84)); T.paste(im,(50-og[0],122-og[1]),im); C.paste(T.resize((220,260),0),(x,y))
for i,x in enumerate(L):
    a,q=x.split(":"); q=int(q)
    for j,R in enumerate(("jogo_thor/assets","tmp_vid")):
        F=json.load(open(f"{R}/{c}/pixel/{c}.json"))["animacoes"][a]["quadros"]; f=F[min(q,len(F)-1)]; X,Y,w,h=f["rect"]; cola(Image.open(f"{R}/{c}/pixel/{c}_{f['pagina']}.png").convert("RGBA").crop((X,Y,X+w,Y+h)),f["origem"],i*220,j*260)
    m=[z for z in json.load(open(f"corr/am4/{c}/meta/{a}.json"))["quadros"] if z["i"]==q][0]; cola(Image.open(f"corr/am4/{c}/frames/{m['arquivo']}").convert("RGBA"),m["origem"],i*220,520)
C.save(o)

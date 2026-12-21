import json,glob,os
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",22); BG=(92,92,108)
def atlas(R,c,a):
    o=[]
    for q in json.load(open(f"{R}/{c}/pixel/{c}.json"))["animacoes"][a]["quadros"]:
        x,y,w,h=q["rect"]; o.append((Image.open(f"{R}/{c}/pixel/{c}_{q['pagina']}.png").convert("RGBA").crop((x,y,x+w,y+h)),q["origem"]))
    return o
def cel(im,o,W=130,H=130,ox=55):
    T=Image.new("RGB",(W,H),BG); T.paste(im,(ox-o[0],H-8-o[1]),im); return T
R=[("COM ERRO",atlas("tmp_vid","calyx","kick_round")),("CORRIGIDO",atlas("jogo_luta/assets","calyx","kick_round"))]; N=len(R[1][1]); print(N,[len(r[1]) for r in R])
S=Image.new("RGB",(N*145,2*225),BG); d=ImageDraw.Draw(S)
for j,(t,Q) in enumerate(R):
    for i,(im,o) in enumerate(Q[:N]): S.paste(cel(im,o,145,190,60).crop((0,45,145,190)),(i*145,j*225+50))
    d.text((12,j*225+12),"CALYX - "+t,font=F,fill="white")
S=S.resize((S.width*1,S.height),0); S.save("logs/pernas_calyx.png")
D=json.load(open("corr/dif/calyx.json")); print("calyx",[x for x in D if x[0]=="kick_round"])
L=[]
for f in sorted(glob.glob("corr/dif/*.json")):
    c=os.path.basename(f)[:-5]; k=[i for a,i in json.load(open(f)) if a=="kick_round"]
    if k and c!="calyx": L.append((c,k[len(k)//2]))
W=Image.new("RGB",(7*270,((len(L)+6)//7)*420),BG); d=ImageDraw.Draw(W)
for n,(c,i) in enumerate(L):
    m=[z for z in json.load(open(f"corr/r3/{c}.9/meta/kick_round.json"))["quadros"] if z["i"]==i][0]; im=Image.open(f"corr/r3/{c}.9/frames/{m['arquivo']}").convert("RGBA")
    T=cel(im,m["origem"],135,190,58).resize((270,380),0); W.paste(T,(n%7*270,n//7*420+36)); d.text((n%7*270+135,n//7*420+18),c.upper(),font=F,fill="white",anchor="mm")
W.save("pernas_corrigidas.png"); print(len(L),L)

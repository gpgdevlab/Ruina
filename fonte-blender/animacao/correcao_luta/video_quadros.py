"""quadros do vídeo de antes e depois. uso: video_quadros.py <assets antes> <assets depois> <pasta> [teste]"""
import sys,os,json
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
A,B,D=sys.argv[1:4]; teste=len(sys.argv)>4; os.makedirs(D,exist_ok=True); W,H=1920,1080; FPS=30; K=6; CH=930
F=lambda n,b=False:ImageFont.truetype("C:/Windows/Fonts/"+("segoeuib.ttf" if b else "segoeui.ttf"),n)
CENAS=[("t","Ruína Arcana","Correção dos golpes: antes e depois"),
 ("t","Pés","O pé não dobra mais contra a canela nem patina ao andar"),
 ("c","VESSRA","walk_fwd","Andar: o passo acompanha o corpo"),("c","GRAEL","crouch_kick","Rasteira: pé de apoio firme"),("c","QUILLON","crouch","Agachar: pé de trás apoiado na ponta"),
 ("t","Quadril e tronco","O quadril gira primeiro, o tronco vem depois e o golpe estica por último"),
 ("c","VARKO","cross","Direto: o corpo entra no soco"),("c","CALYX","kick_round","Chute alto: o quadril acompanha a perna"),("c","CRYSSE","cross","Direto com a força vindo do quadril"),("c","THALLOW","kick_front","Chute frontal"),
 ("t","Roupas","O pano tem peso, balança com o corpo e para no chão"),
 ("c","CASSIO","cross","Sobretudo novo: reto, comprido e com balanço"),("c","KESSA","jump","Capa no salto"),("c","SAEL","kick_round","Rabo de cavalo e cachecol"),("c","THOR","knockdown","Queda: o corpo encosta no chão"),("c","VESPERA","getup","Levantar sem flutuar"),("c","OGRUM","kick_round","Avental com peso"),
 ("t","Na luta","Trecho gravado do jogo com as correções")]
@lru_cache(None)
def folha(R,c): return json.load(open(f"{R}/{c}/pixel/{c}.json"))
@lru_cache(None)
def pag(R,c,p): return Image.open(f"{R}/{c}/pixel/{c}_{p}.png").convert("RGBA")
def quadros(R,c,a):
    o=[]
    for q in folha(R,c)["animacoes"][a]["quadros"]:
        x,y,w,h=q["rect"]; o.append((pag(R,c,q["pagina"]).crop((x,y,x+w,y+h)).resize((w*K,h*K),0),q["origem"]))
    return o
fundo=Image.new("RGB",(W,H),(30,28,40)); d=ImageDraw.Draw(fundo); d.rectangle((0,CH,W,H),fill=(44,41,56)); d.line((W//2,150,W//2,CH),fill=(70,66,88),width=3)
n=0
def ritmo(R,c):   # antes o jogo tocava sempre a 1,2; agora segue o pé de apoio
    if R==A: return 1.2
    q=[x["ossos"] for x in folha(R,c)["animacoes"]["walk_fwd"]["quadros"]]; s_=0
    for i in range(len(q)):
        o,p=q[i],q[(i+1)%len(q)]; e="foot_l" if o["foot_l"][1]+p["foot_l"][1]<o["foot_r"][1]+p["foot_r"][1] else "foot_r"; s_+=abs(p[e][0]-o[e][0])
    return max(.7,min(2,88/63/(s_/len(q)*15)))
def poe(im,rep=1):
    global n
    p=f"{D}/{n:05d}.png"; im.save(p,compress_level=1); n+=1
    for _ in range(rep-1): os.link(p,f"{D}/{n:05d}.png"); n+=1
def centro(dr,y,t,f,c,x=W//2): dr.text((x,y),t,font=f,fill=c,anchor="mm")
for C in CENAS:
    if C[0]=="t":
        im=Image.new("RGB",(W,H),(30,28,40)); dr=ImageDraw.Draw(im); centro(dr,470,C[1],F(110,True),(255,236,190)); centro(dr,600,C[2],F(46),(214,208,226)); poe(im,1 if teste else 60); continue
    _,c,a,leg=C; Q=[quadros(R,c.lower(),a) for R in(A,B)]; loop=a in("walk_fwd","crouch"); dur=max(len(q) for q in Q)/15
    K=5 if a in("jump","knockdown") else 6; Q=[quadros(R,c.lower(),a) for R in(A,B)]; vj=1.333 if a in("cross","kick_round","kick_front","crouch_kick") else 1.0
    fases=[(vj,"velocidade do jogo",3.0/dur if loop else 2),(.4,"câmera lenta",3.0/(dur/.4) if loop else 1)]
    ox=[]
    for q in Q:   # deixa a figura inteira dentro da metade da tela
        e=min(-o[0]*K for i,o in q); r=max(i.width-o[0]*K for i,o in q); ox.append(-(e+r)//2)
    ant=None; anda=a=="walk_fwd"; rt=[ritmo(R,c.lower()) for R in(A,B)] if anda else [1,1]
    for vel,rot,rep in fases:
        T=dur/vel; tot=int(rep*T*FPS)+(0 if loop else int(rep)*8)
        for f in range(1 if teste else tot):
            if teste: f=int(T*FPS*.45)
            v=[]
            for q in Q:
                if loop: k=int(f/FPS*15*vel*(rt[len(v)]))%len(q)
                else: k=min(len(q)-1,int((f%(int(T*FPS)+8))/FPS*vel*15*len(q)/(dur*15)))
                v.append(k)
            ch=(tuple(v),rot)
            if ch==ant and not anda: os.link(f"{D}/{n-1:05d}.png",f"{D}/{n:05d}.png"); n+=1; continue
            ant=ch; im=fundo.copy(); dr=ImageDraw.Draw(im)
            if anda:   # o chão passa na velocidade real do corpo: o pé parado tem de andar junto com as marcas
                for j in(0,1):
                    of=int(f/FPS*vel*88*K)%160
                    for x in range(-160,W//2+160,160):
                        xx=x+160-of
                        if 0<=xx<W//2-20: dr.rectangle((j*W//2+xx,CH+14,j*W//2+xx+18,CH+26),fill=(110,104,134))
            for j,q in enumerate(Q):
                sp,o=q[v[j]]; cx=W//4+j*W//2; im.paste(sp,(cx+ox[j]-o[0]*K,CH-o[1]*K),sp)
                centro(dr,1010,("ANTES","DEPOIS")[j],F(52,True),((226,150,140),(150,222,170))[j],cx)
            d2=dr.line((W//2,150,W//2,CH),fill=(70,66,88),width=3); centro(dr,60,c.replace("CASSIO","CÁSSIO"),F(56,True),(255,236,190)); centro(dr,118,leg,F(38),(214,208,226)); centro(dr,1010,rot,F(34),(170,164,190)); poe(im)
print("quadros",n,"segundos",n/FPS)

import sys
sys.path.insert(0,'/root/anim4/ogrum/tools')
from tira2 import tira
from PIL import Image, ImageDraw
A='/root/anim4/ogrum/assets_antes/pixel'; N='/root/anim4/jogo_ogrum/assets/ogrum/pixel'
caps=sys.argv[1:]   # capturas 480x270 (antes, novo)
rows=[]
for esc in (1,3):
    a=tira(A,'ogrum','kick_round',esc); n=tira(N,'ogrum','kick_round',esc)
    rows.append(('kick_round 19/12 (em cima) x novo (embaixo) - %dx'%esc,a,n))
W=max(max(a.width,n.width) for _,a,n in rows)
H=sum(a.height+n.height+30 for _,a,n in rows)
capim=[Image.open(c).convert('RGBA') for c in caps]
if capim: H+=max(c.height for c in capim)+30; W=max(W,sum(c.width for c in capim)+10*len(capim))
out=Image.new('RGBA',(W,H),(16,16,24,255)); d=ImageDraw.Draw(out); y=0
for t,a,n in rows:
    d.text((4,y+4),t,fill=(255,230,120)); y+=20
    out.alpha_composite(a,(0,y)); y+=a.height+2; out.alpha_composite(n,(0,y)); y+=n.height+8
if capim:
    d.text((4,y+4),'jogo real 480x270, quadro ativo do chute forte: 19/12 (esq.) x novo (dir.)',fill=(255,230,120)); y+=20; x=0
    for c in capim: out.alpha_composite(c,(x,y)); x+=c.width+10
out.convert('RGB').save('/root/anim4/ogrum/antes_depois_chutes.png'); print(out.size)

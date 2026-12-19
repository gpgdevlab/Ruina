import json,sys
from PIL import Image, ImageDraw
d=json.load(open('/home/ruina/pdm/assets/fx/fx.json')); pg=Image.open('/home/ruina/pdm/assets/fx/fx_0.png')
names=sys.argv[1].split(','); SC=int(sys.argv[2]); out=sys.argv[3]
rows=[]
for n in names:
    q=d['animacoes'][n]['quadros']
    L=max(f['origem'][0] for f in q); R=max(f['rect'][2]-f['origem'][0] for f in q)
    T=max(f['origem'][1] for f in q); B=max(f['rect'][3]-f['origem'][1] for f in q)
    cw,ch=L+R+2,T+B+2
    row=Image.new('RGBA',((cw+1)*len(q),ch),(16,13,24,255))
    for k,f in enumerate(q):
        x,y,w,h=f['rect']; im=pg.crop((x,y,x+w,y+h))
        cell=Image.new('RGBA',(cw,ch),(46,40,62,255)); cell.alpha_composite(im,(1+L-f['origem'][0],1+T-f['origem'][1]))
        row.paste(cell,(k*(cw+1),0))
    rows.append(row.resize((row.width*SC,row.height*SC),Image.NEAREST))
W=max(r.width for r in rows); H=sum(r.height+8 for r in rows)
s=Image.new('RGBA',(W,H),(10,8,14,255)); y=0
for r in rows: s.paste(r,(0,y)); y+=r.height+8
s.save(out)

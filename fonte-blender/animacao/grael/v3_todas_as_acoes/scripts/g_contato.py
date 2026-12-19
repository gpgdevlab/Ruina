import sys,glob,os
from PIL import Image,ImageDraw
d,out,t0,t1,step=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])
box=(380,370,1100,780)
ts=[];t=t0
while t<=t1+1e-6: ts.append(t); t+=step
W=(box[2]-box[0])//3;H=(box[3]-box[1])//3;C=12
R=(len(ts)+C-1)//C
sh=Image.new("RGB",(W*C,(H+12)*R),(20,20,30));dr=ImageDraw.Draw(sh)
for i,t in enumerate(ts):
    p="%s/cap_%06.2f.png"%(d,t)
    if not os.path.exists(p): continue
    im=Image.open(p).convert("RGB").crop(box).resize((W,H),Image.NEAREST)
    x=(i%C)*W;y=(i//C)*(H+12);sh.paste(im,(x,y+12));dr.text((x+2,y),"%.2f"%t,fill=(255,255,0))
sh.save(out)

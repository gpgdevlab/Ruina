import sys, os
from PIL import Image, ImageDraw
d=sys.argv[1]; out=sys.argv[2]; esc=int(sys.argv[3]) if len(sys.argv)>3 else 3
fs=sys.argv[4].split(",") if len(sys.argv)>4 else sorted(f[:-4] for f in os.listdir(d+"/frames"))
ims=[Image.open(f"{d}/frames/{f}.png").convert("RGBA") for f in fs]
H=max(i.height for i in ims)+14; W=sum(i.width+6 for i in ims)
o=Image.new("RGBA",(W,H),(40,40,56,255)); x=0; dr=ImageDraw.Draw(o)
for f,i in zip(fs,ims):
    o.alpha_composite(i,(x,H-i.height)); dr.text((x,0),f,fill=(255,255,0,255)); x+=i.width+6
o=o.resize((o.width*esc,o.height*esc),Image.NEAREST); o.save(out); print(out,o.size)

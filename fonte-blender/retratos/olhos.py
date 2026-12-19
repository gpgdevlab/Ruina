import sys; sys.path.insert(0,r"C:\home\ruina\pylib")
from PIL import Image
P={"busto":((.508,.474),(.592,.472)),"cabeca":((.512,.700),(.678,.696))}
C=(166,226,240,255); E=(96,150,172,255); T=(22,14,20,255)
for n,t in((96,"busto"),(64,"busto"),(32,"cabeca"),(24,"cabeca")):
    im=Image.open(f"out/iskra_{n}.png").convert("RGBA"); w=2 if n in(96,32) else 1
    for fx,fy in P[t]:
        x=int(fx*n-(w-1)/2); y=int(fy*n)
        for i in range(-1,w+1): im.putpixel((x+i,y-1),T)          # palpebra/cilios
        for i in range(w): im.putpixel((x+i,y),C if i==w-1 or w==1 else E)
        im.putpixel((x-1,y),T); im.putpixel((x+w,y),T)
    im.save(f"out/iskra_{n}.png")
o=Image.new("RGB",(1500,400),(40,30,55)); x=0
for n in(96,64,32,24): r=Image.open(f"out/iskra_{n}.png"); z=384//n; r=r.resize((n*z,n*z),0); o.paste(r,(x,0),r); x+=376
o.save("isk.png")

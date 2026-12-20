"""o render do busto sai claro demais para as cores escuras do Varko: curva + saturação antes de pixelizar"""
import sys; sys.path.insert(0,r"C:\home\claude\pylib")
import numpy as np; from PIL import Image
for t in ("busto","cabeca"):
    p="retratos/varko_%s.png"%t; i=np.asarray(Image.open(p)).astype(np.float32); m=65535. if i.max()>255 else 255.; a=i/m
    c=a[...,:3]**2.3; l=c.mean(-1,keepdims=True); c=np.clip(l+(c-l)*1.9,0,1)
    Image.fromarray((np.dstack([c,a[...,3:]])*255).astype(np.uint8),"RGBA").save(p)

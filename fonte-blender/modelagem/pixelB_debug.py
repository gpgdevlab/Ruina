import sys, numpy as np, json
from PIL import Image
sys.path.insert(0,'/home/ruina/work/scripts')
import pixelB_style as ST
p=sys.argv[1]; cid=sys.argv[2]; outp=sys.argv[3]
r=ST.load_raw(p); cfg=ST.config(cid)
A=r['alpha']; alb=r['alb'].astype(np.float32); emi=r['emi'].astype(np.float32); N=r['nrm'].astype(np.float32)
names=np.concatenate([[""],r['matnames'].astype(str)]); mat=r['mat'].astype(int)
print(r['matnames'], r['luz'])
for i,n in enumerate(names):
    m=(mat==i)&A
    if m.sum()==0: continue
    a=alb[m]; print(n, m.sum(), 'alb med', np.median(a,0).round(3), 'p10', np.percentile(a,10,0).round(3),'p90',np.percentile(a,90,0).round(3), 'emi>0.12', (ST.lum(emi[m])>0.12).mean().round(3))
def srgb(x): x=np.clip(x,0,1); return (np.where(x<=0.0031308,x*12.92,1.055*x**(1/2.4)-0.055)*255).astype(np.uint8)
cat,band,_,_,_=ST.shade_labels(r,cfg)
cols=np.array([[230,60,60],[240,200,40],[60,160,240],[200,80,255],[60,220,90],[255,255,255]],np.uint8)
cv=np.zeros(cat.shape+(3,),np.uint8); cv[cat>=0]=cols[cat[cat>=0]]
bv=np.zeros(cat.shape+(3,),np.uint8); bv[cat>=0]=(40+band[cat>=0]*50).clip(0,255)[:,None]
ims=[srgb(alb)*A[...,None], cv, bv, ((N*0.5+0.5)*255).astype(np.uint8)*A[...,None], srgb(emi)]
H,W=cat.shape; S=Image.new('RGB',(W*6,H),(60,50,80))
for i,im in enumerate(ims): S.paste(Image.fromarray(im),(i*W,0))
px=ST.stylize(r,cfg); pim=Image.fromarray(px,'RGBA').resize((px.shape[1]*4,px.shape[0]*4),Image.NEAREST)
S.paste(pim,(5*W,0),pim)
S.save(outp)

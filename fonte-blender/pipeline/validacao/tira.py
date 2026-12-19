import json,sys
from PIL import Image,ImageDraw
def tira(base,i,acao,esc=3,skin=None):
    d=json.load(open(f'{base}/assets/{i}/pixel/{i}.json')); q=d['animacoes'][acao]['quadros']
    pags={}
    W=max(r['rect'][2] for r in q); H=max(r['rect'][3] for r in q); oy=max(r['origem'][1] for r in q); ox=max(r['origem'][0] for r in q)
    W2=max(r['rect'][2]-r['origem'][0] for r in q)+ox
    out=Image.new('RGBA',(W2*len(q),H+ (oy-min(r['origem'][1] for r in q))+4),(28,28,40,255))
    for k,r in enumerate(q):
        p=r['pagina']
        if p not in pags: pags[p]=Image.open(f'{base}/assets/{i}/pixel/{i}_{p}.png').convert('RGBA')
        x,y,w,h=r['rect']; im=pags[p].crop((x,y,x+w,y+h))
        out.alpha_composite(im,(k*W2+ox-r['origem'][0], oy-r['origem'][1]+2))
    return out.resize((out.width*esc,out.height*esc),Image.NEAREST), d['px_por_metro']
if __name__=='__main__':
    base,i,acao,dst=sys.argv[1:5]
    im,ppm=tira(base,i,acao); im.save(dst); print(dst,im.size,'ppm',ppm)

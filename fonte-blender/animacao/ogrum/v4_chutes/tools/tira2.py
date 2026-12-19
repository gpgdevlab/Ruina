import json,sys
from PIL import Image
def tira(pdir,i,acao,esc=3,frames=None):
    d=json.load(open(f'{pdir}/{i}.json')); q=d['animacoes'][acao]['quadros']
    if frames: q=[q[k] for k in frames]
    pags={}
    H=max(r['rect'][3] for r in q); oy=max(r['origem'][1] for r in q); ox=max(r['origem'][0] for r in q)
    W2=max(r['rect'][2]-r['origem'][0] for r in q)+ox
    hb=max(r['rect'][3]-r['origem'][1] for r in q)
    out=Image.new('RGBA',(W2*len(q),oy+hb+4),(28,28,40,255))
    for k,r in enumerate(q):
        p=r['pagina']
        if p not in pags: pags[p]=Image.open(f'{pdir}/{i}_{p}.png').convert('RGBA')
        x,y,w,h=r['rect']; im=pags[p].crop((x,y,x+w,y+h))
        out.alpha_composite(im,(k*W2+ox-r['origem'][0], oy-r['origem'][1]+2))
    return out.resize((out.width*esc,out.height*esc),Image.NEAREST)
if __name__=='__main__':
    pdir,i,acao,dst=sys.argv[1:5]; esc=int(sys.argv[5]) if len(sys.argv)>5 else 3
    fr=[int(x) for x in sys.argv[6].split(',')] if len(sys.argv)>6 else None
    im=tira(pdir,i,acao,esc,fr); im.save(dst); print(dst,im.size)

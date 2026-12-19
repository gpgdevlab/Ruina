import json,sys
from PIL import Image, ImageChops
a,b=sys.argv[1:3]
da=json.load(open(a+'/ogrum.json'));db=json.load(open(b+'/ogrum.json'))
ia=Image.open(a+'/ogrum_0.png').convert('RGBA'); ib=Image.open(b+'/ogrum_0.png').convert('RGBA')
for k in da['animacoes']:
    qa=da['animacoes'][k]['quadros']; qb=db['animacoes'][k]['quadros']
    dif=0
    for x,y in zip(qa,qb):
        ca=ia.crop(tuple(x['rect'][:2]+[x['rect'][0]+x['rect'][2],x['rect'][1]+x['rect'][3]]))
        cb=ib.crop(tuple(y['rect'][:2]+[y['rect'][0]+y['rect'][2],y['rect'][1]+y['rect'][3]]))
        if ca.size!=cb.size or x['origem']!=y['origem'] or ImageChops.difference(ca,cb).getbbox(): dif+=1
    print(k,len(qa),len(qb),'quadros diferentes:',dif)

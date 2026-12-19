import sys; sys.path.insert(0,'/root/auditoria')
from tira import tira
from PIL import Image
base=sys.argv[1]; acts=sys.argv[2].split(','); dst=sys.argv[3]; esc=int(sys.argv[4]) if len(sys.argv)>4 else 2
ims=[tira(base,'vespera',a,esc)[0] for a in acts]
W=max(i.width for i in ims); H=sum(i.height for i in ims)
o=Image.new('RGBA',(W,H),(20,20,28,255)); y=0
for i in ims: o.paste(i,(0,y)); y+=i.height
o.save(dst); print(dst,o.size)

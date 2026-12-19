#!/bin/bash
# iteração rápida: gera só kick_round (ou $1), renderiza e faz a tira comparando com 19/12
A=${1:-kick_round}; O=/root/anim4/thallow/it
cd /tmp
timeout 400 ~/bvenv/bin/python /root/anim4/thallow/scripts/thallow_v4.py -- --only $A --out $O/it.blend 2>&1 | grep -E "rror|Trace" | head
timeout 900 ~/bvenv/bin/python /home/ruina/work/scripts/pixel_render.py -- --id thallow --out $O/px --blend $O/it.blend --actions $A --threads 2 2>&1 | grep -E 'rror' 
cd $O; python3 ../scripts/tira4.py px $A novo.png 2; python3 ../scripts/tira4.py /root/anim4/jogo_thallow/assets/thallow/pixel $A velho.png 2
python3 -c "
from PIL import Image
a=Image.open('velho.png');b=Image.open('novo.png');o=Image.new('RGBA',(max(a.width,b.width),a.height+b.height));o.paste(a,(0,0));o.paste(b,(0,a.height));o.save('cmp.png')
W=260;z=o.crop((0,0,9*W,680));z.save('zoom.png')"
echo IT_OK

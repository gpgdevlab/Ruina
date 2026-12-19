"""folha_caps2.py <pasta> <saida_prefixo> <x0> : contato 1:1 a 480x270 (recorte 240x150 a partir de x0)."""
import sys, glob
from PIL import Image, ImageDraw
fs = sorted(glob.glob(sys.argv[1] + '/cap_*.png')); x0 = int(sys.argv[3])
for part in range(0, len(fs), 100):
    sub = fs[part:part + 100]; cols = 10; rows = (len(sub) + 9) // 10
    o = Image.new('RGB', (cols * 240, rows * 150), (20, 20, 30)); d = ImageDraw.Draw(o)
    for i, f in enumerate(sub):
        im = Image.open(f).convert('RGB').resize((480, 270), Image.BOX).crop((x0, 120, x0 + 240, 270))
        o.paste(im, ((i % cols) * 240, (i // cols) * 150)); d.text(((i % cols) * 240 + 2, (i // cols) * 150 + 2), f.split('cap_')[1][:-4], fill=(255, 255, 0))
    o.save('%s_%d.png' % (sys.argv[2], part // 100)); print(o.size)

"""folha_caps.py <pasta> <saida> : contato das capturas (480x270, recorte da luta) com o tempo de cada uma."""
import sys, glob
from PIL import Image, ImageDraw
fs = sorted(glob.glob(sys.argv[1] + '/cap_*.png'))
cw, ch = 200, 120; cols = 12; rows = (len(fs) + cols - 1) // cols
o = Image.new('RGB', (cols * cw, rows * ch), (20, 20, 30)); d = ImageDraw.Draw(o)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB').resize((480, 270), Image.BOX)
    xs = [x for x in range(0, 480)]  # recorte centrado na dupla
    c = im.crop((90, 130, 390, 270)).resize((cw, int(cw * 140 / 300)), Image.NEAREST)
    o.paste(c, ((i % cols) * cw, (i // cols) * ch)); d.text(((i % cols) * cw + 2, (i // cols) * ch + 2), f.split('cap_')[1][:-4], fill=(255, 255, 0))
o.save(sys.argv[2]); print(o.size)

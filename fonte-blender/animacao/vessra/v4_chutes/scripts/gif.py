"""gif.py <pasta_capturas> <saida.gif> t0:t1 [t0:t1 ...] — junta as capturas (480x270, sem ampliar) a 15 fps."""
import sys, glob
from PIL import Image
D, out = sys.argv[1], sys.argv[2]
win = [tuple(map(float, w.split(':'))) for w in sys.argv[3:]]
fs = sorted(glob.glob(D + '/cap_*.png'))
sel = [f for f in fs if any(a - 1e-3 <= float(f.split('cap_')[1][:-4]) <= b + 1e-3 for a, b in win)]
ims = [Image.open(f).convert('RGB').resize((480, 270), Image.BOX) for f in sel]
mos = Image.new('RGB', (480, 270 * 8))
for k in range(8): mos.paste(ims[k * len(ims) // 8], (0, 270 * k))
pal = mos.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
fr = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
fr[0].save(out, save_all=True, append_images=fr[1:], duration=67, loop=0, optimize=True)
import os; print(out, len(fr), 'quadros', round(len(fr) / 15, 2), 's', round(os.path.getsize(out) / 1e6, 2), 'MB')

"""tira_caps.py <pasta> <saida> <t0> <t1> [x0] [esc]: capturas entre t0 e t1 (480x270, recorte 200x150 de x0), lado a lado."""
import sys, glob
from PIL import Image, ImageDraw
D, out, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
x0 = int(sys.argv[5]) if len(sys.argv) > 5 else 120; esc = int(sys.argv[6]) if len(sys.argv) > 6 else 2
fs = [f for f in sorted(glob.glob(D + '/cap_*.png')) if t0 - 1e-3 <= float(f.split('cap_')[1][:-4]) <= t1 + 1e-3]
o = Image.new('RGB', (200 * esc * len(fs), 150 * esc + 14), (20, 20, 30)); d = ImageDraw.Draw(o)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB').resize((480, 270), Image.BOX).crop((x0, 120, x0 + 200, 270)).resize((200 * esc, 150 * esc), Image.NEAREST)
    o.paste(im, (i * 200 * esc, 14)); d.text((i * 200 * esc + 2, 1), f.split('cap_')[1][:-4], fill=(255, 255, 0))
o.save(out); print(out, len(fs))

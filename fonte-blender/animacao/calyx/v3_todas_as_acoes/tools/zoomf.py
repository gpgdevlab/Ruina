"""zoomf.py <out> <esc> <dir> acao:i,acao:i,..."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cmp import frames
from PIL import Image
out, esc, d, lst = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4].split(',')
ims = []
for it in lst:
    a, i = it.split(':'); ims.append(frames(d, a)[int(i)])
cw = max(max(f.width - o[0], o[0]) for f, o in ims) * 2 + 4; top = max(o[1] for f, o in ims) + 3; bot = max(f.height - o[1] for f, o in ims) + 3
im = Image.new('RGBA', (cw * len(ims), top + bot), (30, 30, 44, 255))
for k, (f, o) in enumerate(ims): im.alpha_composite(f, (k * cw + cw // 2 - o[0], top - o[1]))
im.resize((im.width * esc, im.height * esc), Image.NEAREST).save(out); print(out)

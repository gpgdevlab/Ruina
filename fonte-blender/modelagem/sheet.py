import sys
from PIL import Image
files, out = sys.argv[1:-1], sys.argv[-1]
ims = [Image.open(f) for f in files]
w, h = ims[0].size
cols = 4; rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (w * cols, h * rows))
for i, im in enumerate(ims): S.paste(im.convert("RGB"), ((i % cols) * w, (i // cols) * h))
S.save(out)

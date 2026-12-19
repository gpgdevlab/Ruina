import sys, glob, os
from PIL import Image
d, acts, dst = sys.argv[1], sys.argv[2].split(","), sys.argv[3]; esc = int(sys.argv[4]) if len(sys.argv) > 4 else 2
rows = []
for a in acts:
    fs = sorted(glob.glob(f"{d}/frames/{a}_[0-9][0-9].png"))
    ims = [Image.open(f).convert("RGBA") for f in fs]
    if not ims: continue
    H = max(i.height for i in ims); W = sum(i.width + 4 for i in ims)
    r = Image.new("RGBA", (W, H), (28, 28, 40, 255)); x = 0
    for i in ims: r.alpha_composite(i, (x, H - i.height)); x += i.width + 4
    rows.append(r)
W = max(r.width for r in rows); H = sum(r.height + 4 for r in rows)
o = Image.new("RGBA", (W, H), (14, 14, 20, 255)); y = 0
for r in rows: o.paste(r, (0, y)); y += r.height + 4
o = o.resize((o.width * esc, o.height * esc), Image.NEAREST); o.save(dst); print(dst, o.size)

"""python3 tiras.py <pasta_render> <saida.png> esc acao1,acao2  -> uma linha por ação, todos os quadros"""
import json, sys
from PIL import Image
sys.path.insert(0, "/root/anim3/morrowen/scr")
from folha import folha
base, dst, esc = sys.argv[1], sys.argv[2], int(sys.argv[3])
rows = []
for a in sys.argv[4].split(","):
    n = len(json.load(open(f"{base}/meta/{a}.json"))["quadros"])
    rows.append(folha(base, [(a, i) for i in range(n)], esc))
W = max(r.width for r in rows); H = sum(r.height for r in rows)
out = Image.new("RGBA", (W, H), (34, 36, 48, 255)); y = 0
for r in rows: out.alpha_composite(r, (0, y)); y += r.height
out.save(dst); print(dst, out.size)

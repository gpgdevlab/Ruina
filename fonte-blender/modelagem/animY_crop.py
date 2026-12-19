"""python3 animY_crop.py out.png scale acao i0 i1 [step] : quadros brutos lado a lado, mesmo enquadramento"""
import sys, json
from PIL import Image, ImageDraw
root = sys.argv[6] if len(sys.argv) > 6 and not sys.argv[6].isdigit() else "/home/ruina/work/out/sprites/ysolde"
out, sc, an, i0, i1 = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
step = int(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6].isdigit() else 1
m = json.load(open(f"{root}/meta/{an}.json")); Q = m["quadros"][i0:i1 + 1:step]
x0 = min(q["rect_canvas"][0] for q in Q); y0 = min(q["rect_canvas"][1] for q in Q)
x1 = max(q["rect_canvas"][0] + q["rect_canvas"][2] for q in Q); y1 = max(q["rect_canvas"][1] + q["rect_canvas"][3] for q in Q)
cw, ch = int((x1 - x0) * sc), int((y1 - y0) * sc)
S = Image.new("RGB", (cw * len(Q), ch), (70, 70, 80)); oc = m["origem_canvas"]
for k, q in enumerate(Q):
    im = Image.open(f"{root}/frames/{q['arquivo']}"); x, y = q["rect_canvas"][:2]
    t = Image.new("RGBA", (cw, ch), (90, 90, 100, 255) if k % 2 else (75, 75, 88, 255))
    t.alpha_composite(im.resize((int(im.size[0] * sc), int(im.size[1] * sc))), (int((x - x0) * sc), int((y - y0) * sc)))
    d = ImageDraw.Draw(t); gy = int((oc[1] - y0) * sc); gx = int((oc[0] - x0) * sc)
    d.line([(0, gy), (cw, gy)], fill=(255, 255, 0)); d.line([(gx, gy - 6), (gx, gy + 6)], fill=(255, 0, 0))
    d.text((2, 2), str(q["i"]), fill=(255, 255, 255)); S.paste(t.convert("RGB"), (k * cw, 0))
S.save(out); print(S.size)

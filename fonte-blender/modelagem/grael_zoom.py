"""Zoom de quadros escolhidos. uso: python3 grael_zoom.py saida.png acao:i,acao:i,... [escala]"""
import sys, json
from PIL import Image, ImageDraw
out = sys.argv[1]; sel = [x.split(":") for x in sys.argv[2].split(",")]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 5
d = "/home/ruina/work/out/pixelB/grael/"; j = json.load(open(d + "grael.json")); pages = {}
tiles = []
for an, i in sel:
    q = j["animacoes"][an]["quadros"][int(i)]; p = q["pagina"]
    if p not in pages: pages[p] = Image.open(d + "grael_%d.png" % p).convert("RGBA")
    x, y, w, h = q["rect"]; tiles.append((an + ":" + i, pages[p].crop((x, y, x + w, y + h)), q["origem"]))
up = max(t[2][1] for t in tiles); dn = max(t[1].size[1] - t[2][1] for t in tiles)
W = sum(t[1].size[0] + 6 for t in tiles)
im = Image.new("RGBA", (W * S, (up + dn + 12) * S), (70, 62, 92, 255)); dr = ImageDraw.Draw(im); x = 0
for nm, t, o in tiles:
    im.alpha_composite(t.resize((t.size[0] * S, t.size[1] * S), Image.NEAREST), (x * S, (up - o[1] + 10) * S))
    dr.text((x * S + 2, 2), nm, fill=(255, 255, 255, 255)); x += t.size[0] + 6
im.convert("RGB").save(out); print(im.size)

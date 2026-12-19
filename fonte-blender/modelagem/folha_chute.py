"""(18/12) Todos os quadros de um golpe de um lutador, ampliados, com os ossos da perna desenhados por cima
(quadril-joelho-tornozelo) e o ângulo do joelho. uso: python folha_chute.py <id> <anim> <saida.png>"""
import json, sys, math
from PIL import Image, ImageDraw
A = "C:/ruina/jogo/assets/"
cid, anim, out = sys.argv[1:4]
j = json.load(open(f"{A}{cid}/pixel/{cid}.json")); atl = Image.open(f"{A}{cid}/pixel/{cid}_0.png").convert("RGBA")
ppm = j["px_por_metro"]; qs = j["animacoes"][anim]["quadros"]; S = 4; CW, CH = 150, 135
o = Image.new("RGB", (CW * S * min(len(qs), 6), CH * S * ((len(qs) + 5) // 6)), (30, 30, 38)); d = ImageDraw.Draw(o)
for i, q in enumerate(qs):
    x, y, w, h = q["rect"]; ox, oy = q["origem"]
    im = atl.crop((x, y, x + w, y + h)).resize((w * S, h * S), Image.NEAREST)
    cx = (i % 6) * CW * S; cy = (i // 6) * CH * S; bx = cx + 45 * S; by = cy + (CH - 6) * S
    o.paste(im, (int(bx - ox * S), int(by - oy * S)), im)
    P = lambda n: (bx + q["ossos"][n][0] * ppm * S, by - q["ossos"][n][1] * ppm * S)
    txt = f"q{i}"
    for s, col in (("l", (255, 70, 70)), ("r", (70, 200, 255))):
        a, b, c = P("thigh_" + s), P("calf_" + s), P("foot_" + s)
        d.line([a, b, c], fill=col, width=3)
        v1 = (a[0] - b[0], a[1] - b[1]); v2 = (c[0] - b[0], c[1] - b[1])
        ang = math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1]))
        txt += f"  {s}:{ang:+.0f}"
    d.text((cx + 6, cy + 6), txt, fill=(255, 255, 0))
o.save(out); print(out)
